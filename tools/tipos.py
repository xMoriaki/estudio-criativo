"""Estudo de tipografia ANTES de montar: baixa candidatas do Google Fonts e compara com o título real sobre a lâmina real.

Uso:
  python tools/tipos.py baixar "Special Gothic Condensed One" "Jost:800,500" -o <projeto>/fontes
  python tools/tipos.py comparar <lamina_sem_texto.png> --caixa X Y LARG ALT --texto "Linha 1|Linha 2" [--cor "#EDE6D8"]
                        [--girar -90] --fontes a.ttf b.ttf c.ttf -o prancha.jpg
Romana com uma palavra em itálico: marcar *palavra* no texto e dar o par "romana.ttf+italica.ttf". --aperto -0.04 (tracking em
fração do corpo) e --entre 0.9 (entrelinha) simulam o ajuste final. Largura condensada ou peso fino que a API não dá pronto:
  python tools/tipos.py cortar "Noto Serif Display" --eixos wdth=62.5,wght=300 [--italico] -o <projeto>/fontes   (fonte variável → TTF fixo)
Só compara (nunca é peça): a composição final é texto editável no PhotoCraft.
Funciona sem chave. Com GOOGLE_FONTS_API_KEY (opcional, nunca mostrada), "baixar" também lista os pesos que existem. Fonte nova: python tools/fontes.py instalar <pasta>, e abrir um
PhotoCraft à parte (photocraft-cli run/serve), que relê as fontes ao iniciar; o do MCP só vê a fonte depois de reiniciar a IA.
"""
import argparse, json, os, re, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida  # noqa: E402
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


def chave():
    k = os.environ.get("GOOGLE_FONTS_API_KEY")
    if not k and os.name == "nt":
        import winreg
        try:
            k = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "GOOGLE_FONTS_API_KEY")[0]
        except OSError:
            pass
    return k


def pega(url, arq):
    """grava só depois de baixar tudo: a rede que cai no meio deixava um arquivo vazio que passava por fonte pronta."""
    try:
        b = urllib.request.urlopen(url.replace("http:", "https:"), timeout=60).read()
    except Exception as e:
        sys.exit(f"não baixou {os.path.basename(arq)}: {type(e).__name__}; repetir o comando")
    with open(saida.pasta(arq), "wb") as f:
        f.write(b)


def css(nome, eixos, agente="Mozilla/4.0"):
    """endereço do TTF pela folha de estilo pública do Google Fonts (sem chave). None = essa família ou esse peso não existe."""
    q = urllib.parse.urlencode({"family": nome + (":" + eixos if eixos else "")}, safe=":,@;")
    try:
        t = urllib.request.urlopen(urllib.request.Request("https://fonts.googleapis.com/css2?" + q, headers={"User-Agent": agente}), timeout=40).read().decode()
    except urllib.error.HTTPError as e:
        if e.code in (400, 404): return None
        sys.exit(f"Google Fonts respondeu {e.code}: repetir")
    except OSError as e:
        sys.exit(f"Google Fonts fora do ar ou sem internet: {type(e).__name__}")
    return next(iter(re.findall(r"url\((https://[^)]+\.ttf)\)", t)), None)


def sem_chave(a):
    os.makedirs(a.o, exist_ok=True)
    for q in a.familias:
        nome, _, pesos = q.partition(":"); nome = " ".join(nome.split())
        for v in [x.strip() for x in (pesos or "400").split(",") if x.strip()]:
            n = re.sub(r"\D", "", v) or "400"; it = "italic" in v; u = css(nome, f"ital,wght@1,{n}" if it else f"wght@{n}")
            u = u or (css(nome, "ital@1" if it else "") if n == "400" else None)      # família de um peso só
            if not u:
                print(f"{nome}: sem {v} no Google Fonts (conferir o nome exato e o peso em fonts.google.com)"); continue
            p = os.path.join(a.o, f"{nome.replace(' ', '')}-{ {'400': 'regular', '400italic': 'italic'}.get(n + 'italic' * it, n + 'italic' * it)}.ttf")
            if not os.path.exists(p) or not os.path.getsize(p):
                pega(u, p)
            print(p)


def baixar(a):
    if not chave():
        return sem_chave(a)
    try:
        d = json.load(urllib.request.urlopen("https://www.googleapis.com/webfonts/v1/webfonts?key=" + chave(), timeout=40))
    except Exception as e:  # não imprimir a exceção: a URL dela leva a chave
        sys.exit(f"API do Google Fonts falhou: {type(e).__name__} {getattr(e, 'code', '')}")
    F = {x["family"].lower(): x for x in d["items"]}; os.makedirs(a.o, exist_ok=True)
    for q in a.familias:
        nome, _, pesos = q.partition(":"); f = F.get(nome.strip().lower())
        if not f:
            print(f"{nome}: não existe no Google Fonts"); continue
        for v in ([{"400": "regular", "400italic": "italic"}.get(v.strip(), v.strip()) for v in pesos.split(",") if v.strip()] if pesos else f["variants"]):
            if v not in f["files"]:
                print(f"{nome}: sem {v} (tem {', '.join(f['variants'])})"); continue
            p = os.path.join(a.o, f"{nome.replace(' ', '')}-{v}.ttf")
            if not os.path.exists(p) or not os.path.getsize(p):
                pega(f["files"][v], p)
            print(p)


def mancha(par, linhas, w, h, aperto=0.0, entre=1.0):
    """bloco no maior tamanho que cabe em w x h (pela tinta). par = "romana.ttf+italica.ttf"; *palavra* sai na segunda fonte."""
    r, _, it = par.partition("+"); it = it or r

    def faz(s):
        F = [ImageFont.truetype(r, max(8, int(s))), ImageFont.truetype(it, max(8, int(s)))]; W = 0; L = []
        for t in linhas:
            x, k, itens = s, 0, []
            for c in t:
                if c == "*":
                    k ^= 1; continue
                itens.append((x, c, k)); x += F[k].getlength(c) + aperto * s
            L.append(itens); W = max(W, x)
        im = Image.new("L", (int(W + 2 * s), int(s * (entre * len(linhas) + 2))), 0); d = ImageDraw.Draw(im)
        for n, itens in enumerate(L):
            for x, c, k in itens:
                d.text((x, s * (1.3 + entre * n)), c, font=F[k], fill=255, anchor="ls")
        return im.crop(im.getbbox())
    m = faz(200); return faz(200 * min(w / m.width, h / m.height) * .99)


def comparar(a):
    if not a.texto.replace("|", "").strip():
        sys.exit("--texto vazio")
    ok = []
    for t in a.fontes:
        if not all(os.path.exists(q) for q in t.split("+")):
            print("não existe:", t); continue
        falta = sorted({c for c in a.texto if not c.isspace() and c not in "|*"} - set.intersection(*({chr(k) for k in TTFont(q).getBestCmap()} for q in t.split("+"))))
        if falta:      # sem ç ou ã a letra sairia trocada na peça
            print(f"fora: {os.path.basename(t)} não tem {' '.join(falta)}"); continue
        ok.append(t)
    if not ok:
        sys.exit("nenhuma fonte serve")
    a.fontes = ok
    x, y, w, h = a.caixa; base = Image.open(a.lamina).convert("RGB"); lado = 720; esc = lado / base.width; alt = round(base.height * esc)
    n = len(a.fontes); col = min(3, n); lin = -(-n // col); pr = Image.new("RGB", (col * (lado + 12), lin * (alt + 46)), "white"); d = ImageDraw.Draw(pr)
    rot = ImageFont.truetype(a.fontes[0].split("+")[0], 26); gir = bool(a.girar % 180)
    for i, t in enumerate(a.fontes):
        im = base.copy(); m = mancha(t, a.texto.split("|"), *((h, w) if gir else (w, h)), a.aperto, a.entre)
        if a.girar:
            m = m.rotate(a.girar, expand=True)
        im.paste(Image.new("RGB", m.size, a.cor), (x, y), m); px, py = (i % col) * (lado + 12), (i // col) * (alt + 46)
        d.text((px + 8, py + 8), f"{i + 1}  {os.path.splitext(os.path.basename(t.split('+')[0]))[0]}", font=rot, fill="black"); pr.paste(im.resize((lado, alt), Image.LANCZOS), (px, py + 44))
    pr.save(saida.pasta(a.o), quality=90); print("prancha:", a.o)


def cortar(a):
    if not chave():
        sys.exit("cortar pede a chave do Google Fonts (GOOGLE_FONTS_API_KEY). Sem ela: baixar a família em fonts.google.com, ou escolher um peso com 'baixar'")
    """fonte variável do Google Fonts → um TTF fixo na largura/peso pedidos, com nome PostScript próprio."""
    from fontTools.varLib import instancer
    try:
        d = json.load(urllib.request.urlopen("https://www.googleapis.com/webfonts/v1/webfonts?capability=VF&key=" + chave(), timeout=40))
    except Exception as e:
        sys.exit(f"API do Google Fonts falhou: {type(e).__name__} {getattr(e, 'code', '')}")
    f = next((x for x in d["items"] if x["family"].lower() == a.familia.lower()), None)
    if not f or "axes" not in f:
        sys.exit(f"{a.familia}: não é variável no Google Fonts")
    eixos = {k: float(v) for k, v in (x.split("=") for x in a.eixos.split(","))}; tem = {x["tag"]: (x["start"], x["end"]) for x in f["axes"]}
    for k, v in eixos.items():
        if k not in tem or not tem[k][0] <= v <= tem[k][1]:
            sys.exit(f"eixo {k}={v} fora do que a fonte tem: {tem}")
    os.makedirs(a.o, exist_ok=True); bruto = os.path.join(a.o, "_variavel.ttf"); u = f["files"]["italic" if a.italico else "regular"]
    pega(u, bruto)
    t = TTFont(bruto); fim = {x.axisTag: x.defaultValue for x in t["fvar"].axes}; fim.update(eixos); t = instancer.instantiateVariableFont(t, fim)
    suf = "".join(k[:2].capitalize() + f"{v:g}".replace(".", "") for k, v in eixos.items()) + ("Italic" if a.italico else ""); fam = f"{a.familia} {suf}"; ps = a.familia.replace(" ", "") + "-" + suf
    for n in list(t["name"].names):
        if n.nameID in (16, 17, 21, 22, 25):
            t["name"].removeNames(nameID=n.nameID)
    for i, v in ((1, fam), (2, "Regular"), (3, ps), (4, fam), (6, ps)):
        t["name"].setName(v, i, 3, 1, 0x409); t["name"].setName(v, i, 1, 0, 0)
    t["OS/2"].fsSelection = 64; t["head"].macStyle = 0; t["OS/2"].usWeightClass = 400     # cada corte é uma família própria: nada de negrito falso
    if "STAT" in t:
        del t["STAT"]
    p = os.path.join(a.o, ps + ".ttf"); t.save(p); os.remove(bruto); print(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="modo", required=True)
    b = sp.add_parser("baixar"); b.add_argument("familias", nargs="+"); b.add_argument("-o", required=True)
    k = sp.add_parser("cortar"); k.add_argument("familia"); k.add_argument("--eixos", required=True); k.add_argument("--italico", action="store_true"); k.add_argument("-o", required=True)
    c = sp.add_parser("comparar"); c.add_argument("lamina"); c.add_argument("--caixa", nargs=4, type=int, required=True); c.add_argument("--texto", required=True)
    c.add_argument("--cor", default="#ffffff"); c.add_argument("--aperto", type=float, default=0); c.add_argument("--entre", type=float, default=1.0); c.add_argument("--girar", type=float, default=0); c.add_argument("--fontes", nargs="+", required=True); c.add_argument("-o", required=True)
    a = ap.parse_args(); {"baixar": baixar, "comparar": comparar, "cortar": cortar}[a.modo](a)


if __name__ == "__main__":
    main()
