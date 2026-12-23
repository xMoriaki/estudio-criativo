"""Prova no Photoshop DE VERDADE: abre uma cópia do PSD, manda redesenhar os textos e diz o que mudaria quando alguém editar.

Uso:  python tools/photoshop.py <arquivo.psd> [-o <pasta das provas>] [--espera 450]
O PSD aberto mostra a imagem que o PhotoCraft gravou; só ao editar o texto o Photoshop o desenha de novo, e aí a quebra de linha pode mudar
(já aconteceu de a última palavra ficar sozinha na linha). Trabalha só em cópia, nada é salvo no original.
O redesenho é provocado trocando e devolvendo a suavização: mexer no corpo nivelaria parágrafo com tamanhos misturados (alarme falso de 22/12/2026).
  AVISO QUEBRA   o parágrafo muda de forma ao ser editado: falta o modo linha a linha (tools/linhas.py; o pcserve.py já grava)
  AVISO FONTE    o Photoshop não achou a fonte da camada
  AVISO DESENHO  o Photoshop desenha a arte diferente da imagem gravada no PSD (efeito ou recorte que ele entende de outro jeito)
Saída: 0 = conferido (com ou sem aviso) · 3 = não deu para conferir (sem Photoshop, ou ele está aberto com trabalho do usuário) · 1 = falhou.
Só abre o Photoshop se ele estiver sem documento, e fecha se foi este script que abriu. 295 MB = ~40 s.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida
import numpy as np
import psdlib
from PIL import Image, ImageFilter

JSX = r'''(function(){
 var P=__P__, out=[], d=null, dl=app.displayDialogs, un=app.preferences.rulerUnits, ty=app.preferences.typeUnits;
 function png(n){var o=new PNGSaveOptions(); o.compression=1; d.saveAs(new File(P+n),o,true,Extension.LOWERCASE);}
 function q(s){return '"'+String(s).replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/[\x00-\x1f]/g," ")+'"';}
 function vai(p,vis){for(var i=0;i<p.layers.length;i++){var l=p.layers[i], v=vis&&l.visible; if(l.typename=="LayerSet"){vai(l,v);continue;} if(l.kind!=LayerKind.TEXT||!v)continue;
   var b=l.bounds,f="",e=""; try{f=l.textItem.font}catch(x){e="fonte: "+x.message} try{if(!l.allLocked){var k=l.textItem, z=k.antiAliasMethod; k.antiAliasMethod=(z==AntiAlias.SHARP?AntiAlias.SMOOTH:AntiAlias.SHARP); k.antiAliasMethod=z}}catch(x){e+=" redesenho: "+x.message}
   out.push('{"nome":'+q(l.name)+',"fonte":'+q(f)+',"erro":'+q(e)+',"caixa":['+[b[0].value,b[1].value,b[2].value,b[3].value].join(",")+'],"paragrafo":'+(l.textItem.kind==TextType.PARAGRAPHTEXT)+'}');}}
 var erro="";
 try{ app.displayDialogs=DialogModes.NO; app.preferences.rulerUnits=Units.PIXELS; app.preferences.typeUnits=TypeUnits.PIXELS;
  d=app.open(new File(P+"copia.psd")); png("aberto.png"); vai(d,true); png("redesenhado.png"); }catch(x){erro=x.message+" (linha "+x.line+")";}
 try{if(d)d.close(SaveOptions.DONOTSAVECHANGES)}catch(x){}
 app.preferences.rulerUnits=un; app.preferences.typeUnits=ty; app.displayDialogs=dl;
 var f=new File(P+"r.json"); f.encoding="UTF8"; f.open("w"); f.write('{"erro":'+q(erro)+',"textos":['+out.join(",")+']}'); f.close();
})();'''
PS = '''$ErrorActionPreference='Stop'; $antes=[bool](Get-Process Photoshop -ErrorAction SilentlyContinue)
if(-not (Test-Path 'Registry::HKEY_CLASSES_ROOT\\Photoshop.Application')){exit 3}
$a=New-Object -ComObject Photoshop.Application; if($a.Documents.Count -gt 0){exit 4}
$null=$a.DoJavaScriptFile('%s'); if(-not $antes -and $a.Documents.Count -eq 0){$a.Quit()}'''


def mudou(a, b, cx):
    """0 a 1: a maior mancha de tinta que apareceu ou sumiu. Palavra que troca de linha deixa um buraco do tamanho dela; medida 1% diferente, não."""
    l, t, r, c = (round(v) for v in cx); l, t, r, c = max(0, l - 60), max(0, t - 10), min(a.width, r + 60), min(a.height, c + 10)
    if r - l < 8 or c - t < 8:
        return 0.0
    T = []
    for i in (a, b):      # tinta = contraste local; borrar na largura de meia palavra curta
        g = i.crop((l, t, r, c)).convert("L"); x = np.abs(np.asarray(g, float) - np.asarray(g.filter(ImageFilter.GaussianBlur(9)), float))
        T.append(np.asarray(Image.fromarray(np.clip(x * 2, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(11)), float))
    return float(np.abs(T[0] - T[1]).max() / max(np.percentile(T[0], 90), 4))


def abertos():
    """Photoshops que uma automação abriu (o do usuário não tem /Automation na linha de comando)."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='Photoshop.exe'\" | ? {$_.CommandLine -match '/Automation'} | % {$_.ProcessId}"], capture_output=True, text=True)
    return set(r.stdout.split())


def conferir(psd, provas=None, espera=None):
    """a prova, com segunda tentativa quando o Photoshop falha ao abrir (aconteceu com arquivo bom, logo ao iniciar)."""
    s, av = _conferir(psd, provas, espera)
    if s == "falha" and "não abriu" in av[0]:
        time.sleep(10); s, av = _conferir(psd, provas, espera)
    return s, av


def _conferir(psd, provas=None, espera=None):
    """(situação, avisos). situação: "ok", "sem" (não conferido, motivo no aviso) ou "falha"."""
    if os.name != "nt":
        return "sem", ["só no Windows"]
    espera = espera or 150 + round(os.path.getsize(psd) / 2**20); antes = abertos()      # a frio e com pouca memória, 295 MB passou de 150 s
    def passou(extra=""):
        for i in abertos() - antes: subprocess.run(["taskkill", "/PID", i, "/F"], capture_output=True)      # só o que este script abriu
        return "falha", [f"{extra}o Photoshop passou de {espera} s: repetir com --espera maior, ou com mais memória livre"]
    with tempfile.TemporaryDirectory(prefix="wf_ps_", ignore_cleanup_errors=True) as d:
        shutil.copyfile(psd, os.path.join(d, "copia.psd")); j = os.path.join(d, "vai.jsx")
        with open(j, "w", encoding="utf-8-sig") as f: f.write(JSX.replace("__P__", json.dumps(d.replace("\\", "/") + "/")))
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS % j.replace("'", "''")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=espera)
        except subprocess.TimeoutExpired:
            return passou()
        if r.returncode not in (0, 3, 4) and not os.path.exists(os.path.join(d, "r.json")):      # o Photoshop 2020 caiu uma vez abrindo um PSD bom (22/12/2026)
            time.sleep(8)
            try:
                r = subprocess.run(r.args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=espera)
            except subprocess.TimeoutExpired:
                return passou("caiu e, na segunda tentativa, ")
        for _ in range(20):      # o Photoshop 2020 às vezes fecha a janela e fica preso ao sair, segurando 3 GB: encerrar o que ESTE script abriu
            meu = abertos() - antes
            if not meu or r.returncode == 4: break
            time.sleep(1)
        else:
            for i in meu: subprocess.run(["taskkill", "/PID", i, "/F"], capture_output=True)
        if r.returncode in (3, 4):
            return "sem", ["Photoshop não instalado" if r.returncode == 3 else "o Photoshop está aberto com documento do usuário: não mexi"]
        if not os.path.exists(os.path.join(d, "r.json")):
            return "falha", ["o Photoshop não respondeu: " + (r.stderr or "").strip()[:200]]
        R = saida.ler_json(os.path.join(d, "r.json"))
        if R["erro"]:
            return "falha", ["o Photoshop não abriu o PSD: " + R["erro"]]
        a, b = (Image.open(os.path.join(d, n + ".png")).convert("RGB") for n in ("aberto", "redesenhado")); av = []; g = psdlib.ler(psd)["composta"]
        if g is not None and g.shape[:2] == (a.height, a.width):
            dif = (np.abs(np.asarray(a, np.int16) - g[..., :3].astype(np.int16)).max(2) > 40).reshape(-1)
            if dif.mean() > 0.0002: av.append(f"DESENHO: {dif.mean():.2%} da arte sai diferente no Photoshop; comparar photoshop.png (-o) com o preview")
        for t in R["textos"]:
            onde = f"'{t['nome']}' em x {t['caixa'][0]:.0f}"
            if t["erro"]: av.append(f"FONTE {onde}: {t['fonte'] or '?'} {t['erro']}")
            m = mudou(a, b, t["caixa"])
            if t["paragrafo"] and m > LIMITE: av.append(f"QUEBRA {onde}: as linhas mudam quando o texto for editado no Photoshop ({m:.2f}). Rodar tools/linhas.py no PSD; se continuar, mudar a largura da caixa")
        if provas:
            os.makedirs(provas, exist_ok=True); b.save(os.path.join(provas, "photoshop.png"))
        conferir.medidas = [(t["nome"], round(t["caixa"][0]), round(mudou(a, b, t["caixa"]), 3), t["paragrafo"]) for t in R["textos"]]
        return "ok", av


LIMITE = 0.65      # medido em 22/12/2026: parágrafo que mudou de linha, 0,98 a 1,05; que não mudou, até 0,33


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("psd"); ap.add_argument("-o"); ap.add_argument("--espera", type=int, help="segundos; padrão 150 + 1 por MB"); ap.add_argument("--medidas", action="store_true", help="mostra quanto cada texto mudou"); o = ap.parse_args()
    if not os.path.isfile(o.psd):
        sys.exit("não achei " + o.psd)
    s, av = conferir(o.psd, o.o, o.espera)
    if o.medidas:
        for m in getattr(conferir, "medidas", []): print("  ", *m)
    for x in av: print("AVISO", x)
    print({"ok": f"Photoshop: abriu e redesenhou, {len(av)} aviso(s)", "sem": "Photoshop: não conferido", "falha": "Photoshop: FALHOU"}[s]); sys.exit({"ok": 0, "sem": 3, "falha": 1}[s])


if __name__ == "__main__":
    main()
