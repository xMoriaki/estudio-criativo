"""Conferência de recorte. O RECORTE EM SI É FEITO NO PHOTOCRAFT, em máscara de camada (nunca aqui).

Uso:
  python tools/recorte.py --conferir <recorte.png> [--fundos "#0e0e10,#f3ede8,#3d7bff"] [-o prancha.jpg]
  python tools/recorte.py --preso <original.png> <mascara.png> [-o prancha.jpg]
      FUNDO PRESO: procura, DENTRO da máscara, área lisa com a cor do fundo do estúdio (vão de alça, argola, cabo).
      Saída 2 se achar. (Já aconteceu: a borda externa limpa e a alça do objeto cheia de fundo.)

Como recortar (diretrizes/consulta/tecnicas-photocraft.md, seção 1): objeto inteligente → select.subject →
select.refineEdge {..., output:"layerMask"} → sobras com edits quick/lasso subtract. Para conferir aqui,
exporte só a camada recortada como PNG com transparência (doc_export_layers, ou ocultar o resto e salvar .png).

Conferir: mede o alfa (área, semitransparência, ilhas soltas, buracos) e monta uma prancha do recorte sobre
fundos escuro, claro e de cor, em tamanho grande, para ver halo e franja. Os números orientam; o olho decide.
(O modo antigo, que recortava por cor em PIL, foi retirado em 2026-12-21: gerava halo e dentadas.)
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida


def componentes(mask):
    """Rotula regiões conectadas (4-vizinhança) sem scipy. Devolve (rótulos, tamanhos)."""
    H, W = mask.shape; rot = np.zeros((H, W), np.int32); tam = [0]; atual = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if rot[y0, x0]:
            continue
        atual += 1; pilha = [(y0, x0)]; rot[y0, x0] = atual; n = 0
        while pilha:
            y, x = pilha.pop(); n += 1
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not rot[yy, xx]:
                    rot[yy, xx] = atual; pilha.append((yy, xx))
        tam.append(n)
    return rot, np.array(tam)


def fundo_preso(im, dentro, minimo=350, tol=13.0):
    """im: RGB float; dentro: máscara bool. Ajusta o fundo do estúdio (superfície de 2º grau, por causa do degradê de luz)
    com os pixels de fora e devolve [(área, x0, y0, x1, y1)] das regiões internas lisas que têm a cor dele."""
    H, W = dentro.shape
    cresc = np.asarray(Image.fromarray((dentro * 255).astype("uint8")).filter(ImageFilter.MaxFilter(15))) > 0
    fy, fx = np.nonzero(~cresc)
    if len(fy) < 500:
        return []
    passo = max(1, len(fy) // 20000); fy, fx = fy[::passo], fx[::passo]
    base = lambda x, y: np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], -1)
    A = base(fx / W, fy / H); alvo = im[fy, fx]; ok = np.ones(len(fy), bool)
    for _ in range(3):  # descarta sombra de contato e sujeira
        coef, *_ = np.linalg.lstsq(A[ok], alvo[ok], rcond=None)
        res = np.abs(A @ coef - alvo).max(1); ok = res < max(6.0, 2.0 * np.median(res))
    yy, xx = np.mgrid[0:H, 0:W]; modelo = base(xx / W, yy / H) @ coef
    perto = np.abs(im - modelo).max(2) < tol
    cinza = Image.fromarray(np.clip(im.mean(2), 0, 255).astype("uint8"))
    liso = (np.asarray(cinza.filter(ImageFilter.MaxFilter(5)), float) - np.asarray(cinza.filter(ImageFilter.MinFilter(5)), float)) < 10
    m = Image.fromarray(((perto & liso & dentro) * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5))
    m = np.asarray(m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))) > 127
    rot, tam = componentes(m); out = []
    for k in np.nonzero(tam >= minimo)[0]:
        if k:
            y, x = np.nonzero(rot == k); out.append((int(tam[k]), int(x.min()), int(y.min()), int(x.max()), int(y.max())))
    return sorted(out, reverse=True)


def preso(a):
    im = Image.open(a.preso[0]).convert("RGB"); mk = Image.open(a.preso[1])
    mk = mk.getchannel("A") if "A" in mk.getbands() else mk.convert("L")
    if mk.size != im.size:
        sys.exit(f"tamanhos diferentes: imagem {im.size}, máscara {mk.size}")
    ach = fundo_preso(np.asarray(im, float), np.asarray(mk) > 128)
    if not ach:
        print("ok: nenhum fundo preso dentro do recorte"); return 0
    print(f"FUNDO PRESO em {len(ach)} área(s) da imagem original (confira: metal ou plástico da cor do fundo também acusa):")
    d = ImageDraw.Draw(im)
    for n, x0, y0, x1, y1 in ach:
        print(f"  {n} px em x {x0}–{x1}, y {y0}–{y1}"); d.rectangle((x0 - 4, y0 - 4, x1 + 4, y1 + 4), outline="#ff2020", width=4)
    if a.o:
        im.convert('RGB').save(saida.pasta(a.o), quality=88); print("prancha:", a.o)
    return 2


def conferir(a):
    im = Image.open(a.recorte).convert("RGBA"); al = np.asarray(im.getchannel("A"), float) / 255
    area = (al > 0.5).mean(); semi = ((al > 0.05) & (al < 0.95)).mean() / max(area, 1e-6)
    rot, tam = componentes((al > 0.5)[::2, ::2]); ilhas = int((tam[1:] < 0.002 * tam[1:].sum()).sum()) if len(tam) > 1 else 0
    rot2, tam2 = componentes((al <= 0.5)[::2, ::2])
    tocam = set(np.unique(np.concatenate([rot2[0], rot2[-1], rot2[:, 0], rot2[:, -1]])))
    buracos = sum(1 for k in range(1, len(tam2)) if k not in tocam and tam2[k] > 20)
    print(f"{a.recorte}: {im.size[0]}x{im.size[1]} | objeto {100 * area:.0f}% da área | borda semitransparente "
          f"{100 * semi:.1f}% | ilhas soltas {ilhas} | vãos internos {buracos}")
    if ilhas:
        print("  ATENÇÃO: há pedaços soltos (sujeira do fundo?) — subtraia da máscara com select.lasso, ou refaça com fuzziness maior")
    if semi > 0.25:
        print("  ATENÇÃO: muita semitransparência — fundo pouco liso ou refineEdge largo demais; confira o contorno")
    fundos = [f.strip() for f in a.fundos.split(",")]; th = 900
    esc = th / im.height; lw = int(im.width * esc); peq = im.resize((lw, th), Image.LANCZOS)
    pr = Image.new("RGB", ((lw + 30) * len(fundos) + 30, th + 60), "#202020")
    for k, f in enumerate(fundos):
        cx = 30 + k * (lw + 30); base = Image.new("RGB", (lw, th), f); base.paste(peq, (0, 0), peq); pr.paste(base, (cx, 30))
    arq = a.o or a.recorte.rsplit(".", 1)[0] + "_conferencia.jpg"
    pr.save(saida.pasta(arq), quality=88); print("prancha:", arq)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conferir", dest="recorte"); ap.add_argument("--fundos", default="#0e0e10,#f3ede8,#3d7bff"); ap.add_argument("-o")
    ap.add_argument("--preso", nargs=2, metavar=("ORIGINAL", "MASCARA"))
    a = ap.parse_args()
    if a.preso:
        sys.exit(preso(a))
    if not a.recorte:
        sys.exit(__doc__)
    conferir(a)


if __name__ == "__main__":
    main()
