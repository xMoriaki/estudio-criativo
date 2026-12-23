"""Conferência da entrega: o PSD em faixa contra os PNGs das lâminas (pasta ou o próprio _laminas.zip).

Uso:  python tools/checkpsd.py <arquivo_TODAS.psd> <pasta_ou_zip_dos_pngs> <prefixo> [--lamina 1080]

Confere o padrão de saída e termina com OK ou FALHA (saída 1):
  - largura = lâmina × nº de lâminas; PNGs <prefixo>_01.png… no tamanho da lâmina, nem faltando nem sobrando;
  - um grupo por lâmina, cada um com camada de texto real (TySh, não rasterizada);
  - guias SÓ na moldura: verticais em 0, em cada divisa e na borda; horizontais em 0 e na altura;
  - prova do PSD igual aos PNGs (diferença máxima ≤ 2 por canal).
"""
import argparse, io, os, re, sys, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psdlib, saida


def pngs(origem, prefixo):
    """{número: imagem RGB} dos PNGs <prefixo>_NN.png de uma pasta ou de um zip."""
    padrao = re.compile(re.escape(prefixo) + r"_(\d{2})\.png$", re.I); achados = {}
    if origem.lower().endswith(".zip"):
        with zipfile.ZipFile(origem) as z:
            for n in z.namelist():
                m = padrao.search(os.path.basename(n))
                if m:
                    achados[int(m.group(1))] = Image.open(io.BytesIO(z.read(n))).convert("RGB")
    else:
        for n in os.listdir(origem):
            m = padrao.search(n)
            if m:
                achados[int(m.group(1))] = Image.open(os.path.join(origem, n)).convert("RGB")
    return achados


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("psd"); ap.add_argument("pngs"); ap.add_argument("prefixo")
    ap.add_argument("--lamina", type=int, default=1080); a = ap.parse_args()
    P = psdlib.ler(a.psd); W, H, LW = P["W"], P["H"], a.lamina; falhas = []
    n = W // LW
    print(f"PSD {os.path.basename(a.psd)}: {W}x{H}, {n} lâmina(s) de {LW}x{H}, {len(P['camadas'])} camadas")
    if W % LW:
        falhas.append(f"largura {W} não é múltipla de {LW}")
    # guias
    esperadas = {("V", float(x)) for x in range(0, W + 1, LW)} | {("H", 0.0), ("H", float(H))}
    guias = {(o, float(v)) for o, v in P["guias"]}
    print(f"guias: {len(guias)} — " + " ".join(f"{o}{v:g}" for o, v in sorted(guias)))
    if guias - esperadas:
        falhas.append("guias fora da moldura: " + ", ".join(f"{o}{v:g}" for o, v in sorted(guias - esperadas)))
    if esperadas - guias:
        falhas.append("faltam guias: " + ", ".join(f"{o}{v:g}" for o, v in sorted(esperadas - guias)))
    # grupos (só os de primeiro nível contam como lâmina)
    topo = [g for g in P["grupos"] if not any(g is not h and any(c is x for x in h["camadas"] for c in g["camadas"]) and len(h["camadas"]) > len(g["camadas"]) for h in P["grupos"])]
    print(f"grupos de primeiro nível: {len(topo)}")
    for g in topo:
        txt = [c for c in g["camadas"] if c["texto"]]
        print(f"  {g['nome']}: {len(txt)} texto(s), {len(g['camadas']) - len(txt)} outra(s)" + ("" if g["visivel"] else " [OCULTO]"))
        if not txt:
            falhas.append(f"grupo '{g['nome']}' sem camada de texto editável")
    if len(topo) != n:
        falhas.append(f"{len(topo)} grupo(s) para {n} lâmina(s)")
    soltas = [c["nome"] for c in P["camadas"] if c.get("grupo") is None and c["lsct"] is None and c["nome"] not in ("Background", "Fundo", "Plano de fundo")]
    if soltas:
        print("  camadas fora de grupo:", ", ".join(soltas[:8]))
    # PNGs × prova do PSD
    im = pngs(a.pngs, a.prefixo); comp = P["composta"]
    if sorted(im) != list(range(1, n + 1)):
        falhas.append(f"PNGs encontrados {sorted(im)}; esperados 1..{n}")
    if comp is None:
        falhas.append("PSD sem imagem composta legível (salvar com compatibilidade máxima)")
    maxd = 0
    for k in sorted(im):
        png = np.asarray(im[k]).astype(int)
        if png.shape != (H, LW, 3):
            falhas.append(f"{a.prefixo}_{k:02d}.png tem {png.shape[1]}x{png.shape[0]}, esperado {LW}x{H}"); continue
        if comp is None or k > n:
            continue
        dd = np.abs(comp[:, (k - 1) * LW:k * LW].astype(int) - png); maxd = max(maxd, int(dd.max()))
        print(f"  lâmina {k:02d}: dif. máx. PSD×PNG = {dd.max()} | pixels diferentes = {(dd.max(axis=2) > 2).sum()}")
    if maxd > 2:
        falhas.append(f"prova do PSD diferente dos PNGs (dif. máx. {maxd})")
    if falhas:
        print("FALHA:"); [print("  -", f) for f in falhas]; sys.exit(1)
    print("OK: padrão de saída conferido")


if __name__ == "__main__":
    main()
