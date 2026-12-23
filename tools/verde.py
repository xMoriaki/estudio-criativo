"""Pontos do fundo chapado (verde ou outra cor lisa) para o select.colorRange, inclusive DENTRO dos vãos (alça, cabo, tesoura).

  from verde import pontos;  pts = pontos("objeto.png", X, Y, ESCALA)   → [[x, y], ...] já em coordenadas do documento
  recortar(pc, layer, pts)  → máscara de camada + ajuste que tira o reflexo verde (receita do tecnicas-photocraft.md §1)
OBJETO COM VERDE (planta, jaleco, embalagem): o verde dele some junto. Gerar em fundo magenta e usar recortar(..., tirar_verde=False).
Pessoa real, cabelo, vidro e tecido fino: não é o caso deste método; ver §1 do guia (select.subject + refineEdge).
X, Y = canto superior esquerdo da camada no documento; ESCALA = escala do doc_place / 100.
"""
import numpy as np
from PIL import Image, ImageFilter


def pontos(img, X=0, Y=0, S=1.0, n=14):
    im = Image.open(img).convert("RGB"); a = np.asarray(im, float); h, w = a.shape[:2]
    cor = np.median(np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3), a[-8:, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3)]), 0)
    m = np.sqrt(((a - cor) ** 2).sum(2)) < 40
    m = np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MinFilter(9))) > 0
    if m.mean() < .05:
        raise SystemExit(f"{img}: não tem fundo chapado (só {m.mean():.0%} da cor dos cantos); recortar com select.subject/object ou contorno.py")
    if (~m).mean() < .01:
        raise SystemExit(f"{img}: só há fundo, nenhum objeto")
    ys, xs = np.nonzero(m[::4, ::4]); p = np.stack([xs, ys], 1) * 4.0; sel = [p[0]]; d = np.hypot(*(p - p[0]).T)
    from recorte import componentes
    rot, tam = componentes(m[::4, ::4])            # um ponto em cada região separada (os vãos)
    for k in np.argsort(-tam)[:12]:
        if k and tam[k] >= 6:
            y, x = np.nonzero(rot == k); i = len(y) // 2; q = np.array([x[i], y[i]]) * 4.0; sel.append(q); d = np.minimum(d, np.hypot(*(p - q).T))
    while len(sel) < n:                             # e o resto espalhado
        i = int(d.argmax()); sel.append(p[i]); d = np.minimum(d, np.hypot(*(p - p[i]).T))
    return [[round(X + x * S), round(Y + y * S)] for x, y in sel]


def recortar(pc, camada, pts, W, H, borda=-30, raio=2, dentro=None, fora=None, tirar_verde=True):
    """dentro=[[x, y], ...]: polígono que limita a máscara; usar a caixa da imagem com 5 px de folga nos lados que o objeto NÃO
    toca, senão a beirada da imagem vira um filete fantasma quando a camada tem sombra (tesoura, 21/12/2026).
    GIRAR ANTES DE RECORTAR: a seleção só alcança a tela; máscara feita antes do giro termina na borda e aparece cortada."""
    pc.tenta("select.deselect"); pc("layer.select", layer=camada)
    pts = [p for p in pts if 0 <= p[0] < W and 0 <= p[1] < H]
    if not pts:
        raise RuntimeError("nenhum ponto do fundo cai dentro da lâmina: o objeto cobre tudo ou a escala/centro está errada")
    pc("select.colorRange", points=pts, fuzziness=70, invert=True, sampleAllLayers=False)
    if dentro:
        pc("select.lasso", points=dentro, polygonal=True, mode="intersect")
    if fora:      # polígono a tirar (ex.: brilho solto no canto)
        pc("select.lasso", points=fora, polygonal=True, mode="subtract")
    pc("select.refineEdge", radius=raio, smooth=4, contrast=15, shiftEdge=borda, output="layerMask")
    if not tirar_verde:
        pc.tenta("select.deselect"); return camada
    r = pc("layer.newAdjustmentLayer.hueSaturation", greens={"hue": 0, "saturation": -100, "lightness": -30, "range": [50, 75, 165, 195]},
           clipToPrevious=True, name="TIRA REFLEXO VERDE")
    pc.tenta("select.deselect"); return r["layer"]
