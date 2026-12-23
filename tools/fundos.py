"""Fundos, texturas e mapas calculados, sempre em cinza. Quem dá a cor é o PhotoCraft (Mapa de Gradiente recortado na camada),
então a paleta continua editável e o mesmo fundo serve a qualquer peça.

  python tools/fundos.py clarao -o f.png --ponto 0.7,0.2,0.6,1 [--ponto x,y,raio,força ...]   luz suave (x, y e raio em fração da largura/altura)
  python tools/fundos.py nevoa  -o f.png [--escala 0.5 --detalhe 4 --contraste 1.2]            nuvem, fumaça, mancha
  python tools/fundos.py seda   -o f.png [--escala 0.6 --dobra 0.35]                           pano, líquido, mármore
  python tools/fundos.py faixas -o f.png [--angulo 30 --repete 1 --onda 0]                     degradê reto, listras, persiana
  python tools/fundos.py leque  -o f.png [--centro 0.5,0.5 --raios 1]                          degradê em volta de um ponto, raios de sol
  python tools/fundos.py aura   -o f.png --forma recorte.png [--alcance 0.03]                  brilho em volta de QUALQUER forma (usa a transparência do PNG)
  python tools/fundos.py papel  -o f.png [--força 0.5]      python tools/fundos.py grao -o f.png [--força 0.5]     em cinza médio: modo Sobrepor
  python tools/fundos.py rasgo  -o m.png [--lado baixo --altura 0.5 --aspero 0.04]             máscara de papel rasgado (branco = fica)
  python tools/fundos.py relevo -o m.png [--tipo canaleta|onda|fosco --passo 28 --deitado]     mapa para filter.distort.displace (cinza 128 = parado)
Em todos: --tam 1080x1350 e --semente 1 (outro número = outro desenho).
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida
import numpy as np
from PIL import Image, ImageFilter


def ruido(h, w, celulas, sorte):
    """grade pequena de números ao acaso, ampliada com curva suave: 0 a 1."""
    ny = max(2, round(celulas * h / w)) + 3; g = Image.fromarray(sorte.random((ny, celulas + 3)).astype("f4"), "F")
    k = w / celulas; dx, dy = sorte.random(2)
    return np.asarray(g.resize((w, h), Image.BICUBIC, box=(1 + dx, 1 + dy, 1 + dx + w / k, min(ny - .01, 1 + dy + h / k))))


def camadas(h, w, escala, n, sorte):
    """soma de ruídos cada vez menores e mais fracos; a escala é o tamanho da mancha maior, em larguras."""
    s = sum(ruido(h, w, max(2, round(2 ** k / escala)), sorte) / 2 ** k for k in range(n)); return estica(s)


def estica(a): lo, hi = np.percentile(a, (0.5, 99.5)); return np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1)


def busca(a, x, y):
    """lê a imagem em posições quebradas (interpolação de quatro vizinhos)."""
    h, w = a.shape; x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001); i, j = y.astype(int), x.astype(int); v, u = y - i, x - j
    return (a[i, j] * (1 - u) + a[i, j + 1] * u) * (1 - v) + (a[i + 1, j] * (1 - u) + a[i + 1, j + 1] * u) * v


def clarao(a, X, Y, sorte):
    h, w = X.shape; s = np.zeros((h, w))
    for x, y, r, f in a.ponto or [(0.5, 0.4, 0.7, 1.0)]:
        d = np.hypot(X - x * w, Y - y * h) / max(r * w, 1); s = 1 - (1 - s) * (1 - f * np.exp(-2.5 * d * d))      # luzes se somam sem estourar
    return s


def nevoa(a, X, Y, sorte): return np.clip((camadas(*X.shape, a.escala, a.detalhe, sorte) - .5) * a.contraste + .5, 0, 1)


def seda(a, X, Y, sorte):
    h, w = X.shape; base, p, q = (camadas(h, w, a.escala, 3, sorte) for _ in range(3)); k = a.dobra * w
    t = busca(base, X + (p - .5) * k * 2, Y + (q - .5) * k * 2); return estica(np.sin(t * 9 + p * 4))


def faixas(a, X, Y, sorte):
    h, w = X.shape; r = np.radians(a.angulo); t = X * np.cos(r) + Y * np.sin(r); n = -X * np.sin(r) + Y * np.cos(r)
    t = t + a.onda * w * np.sin(n / w * 2 * np.pi); t = (t - t.min()) / (np.ptp(t) or 1) * a.repete
    return t if a.repete == 1 else t % 1


def leque(a, X, Y, sorte):
    h, w = X.shape; t = np.arctan2(Y - a.centro[1] * h, X - a.centro[0] * w); return .5 - .5 * np.cos(t * a.raios)


def aura(a, X, Y, sorte):
    if not a.forma: sys.exit("aura pede --forma <png com transparência>")
    h, w = X.shape; im = Image.open(a.forma); im = im.getchannel("A") if "A" in im.getbands() else im.convert("L"); im = im.resize((w, h), Image.LANCZOS)
    s = np.zeros((h, w))
    for k, f in ((.25, .9), (1, .6), (3, .4), (8, .25)):      # brilho de verdade: núcleo forte e cauda longa
        s = 1 - (1 - s) * (1 - f * np.asarray(im.filter(ImageFilter.GaussianBlur(a.alcance * w * k)), "f4") / 255)
    return s


def grao(a, X, Y, sorte): return .5 + sorte.normal(0, .16, X.shape) * a.forca


def papel(a, X, Y, sorte):
    h, w = X.shape; polpa = camadas(h, w, .02, 3, sorte) - .5; fibra = Image.fromarray(sorte.random((h, w)).astype("f4"), "F")
    f = sum(np.asarray(fibra.resize(t, Image.BILINEAR).resize((w, h), Image.BICUBIC)) for t in ((w // 14, h), (w, h // 14)))
    luz = np.asarray(Image.fromarray((polpa * .7 + (f - 1) * .8).astype("f4"), "F")); return .5 + (luz - np.roll(luz, (1, 1), (0, 1))) * a.forca * 2.2 + polpa * a.forca * .18


def rasgo(a, X, Y, sorte):
    h, w = X.shape; deitado = a.lado in ("baixo", "cima"); n = w if deitado else h; linha = np.zeros(n)
    for k in range(7):
        c = 3 * 2 ** k; linha += np.interp(np.arange(n), np.linspace(0, n, c + 1), sorte.random(c + 1) - .5) / 1.8 ** k
    corte = (a.altura + linha * a.aspero * 2) * (h if deitado else w); d = Y if deitado else X
    corte = corte[None, :] if deitado else corte[:, None]; s = np.clip(corte - d + .5, 0, 1); return s if a.lado in ("cima", "esquerda") else 1 - s


def relevo(a, X, Y, sorte):
    d = Y if a.deitado else X
    if a.tipo == "fosco": return np.clip(.5 + (camadas(*X.shape, a.passo / X.shape[1] * 2, 2, sorte) - .5) * .9, 0, 1)
    if a.tipo == "onda": return .5 + .5 * np.sin(d / a.passo * 2 * np.pi)
    return (d % a.passo) / a.passo      # canaleta: cada gomo desloca de um lado ao outro, como vidro canelado


TIPOS = {f.__name__: f for f in (clarao, nevoa, seda, faixas, leque, aura, papel, grao, rasgo, relevo)}


def numeros(n):
    def le(t):
        v = [float(x) for x in t.split(",")]
        if len(v) != n: raise argparse.ArgumentTypeError(f"são {n} números separados por vírgula")
        return v
    return le


def main():
    p = saida.negativos(argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter))
    p.add_argument("tipo_de_fundo", choices=TIPOS); p.add_argument("-o", required=True); p.add_argument("--tam", default="1080x1350"); p.add_argument("--semente", type=int, default=1)
    p.add_argument("--ponto", action="append", type=numeros(4)); p.add_argument("--centro", type=numeros(2), default=[.5, .5]); p.add_argument("--forma")
    for n, v in (("escala", .5), ("contraste", 1.2), ("dobra", .35), ("angulo", 30), ("onda", 0), ("alcance", .03), ("altura", .5), ("aspero", .04), ("passo", 28)): p.add_argument("--" + n, type=float, default=v)
    p.add_argument("--força", "--forca", dest="forca", type=float, default=.5)
    for n, v in (("detalhe", 4), ("repete", 1), ("raios", 1)): p.add_argument("--" + n, type=int, default=v)
    p.add_argument("--lado", choices=("baixo", "cima", "esquerda", "direita"), default="baixo"); p.add_argument("--tipo", choices=("canaleta", "onda", "fosco"), default="canaleta"); p.add_argument("--deitado", action="store_true")
    a = p.parse_args()
    try: w, h = (int(x) for x in a.tam.lower().split("x")); assert 8 <= w <= 20000 and 8 <= h <= 20000
    except (ValueError, AssertionError): sys.exit("--tam é LARGURAxALTURA, de 8 a 20000 (ex.: 1080x1350)")
    if a.escala <= 0 or a.passo <= 0 or a.detalhe < 1 or a.repete < 1: sys.exit("escala, passo, detalhe e repete têm de ser maiores que zero")
    Y, X = np.mgrid[0:h, 0:w].astype("f4"); sorte = np.random.default_rng(a.semente); s = TIPOS[a.tipo_de_fundo](a, X, Y, sorte)
    if a.tipo_de_fundo in ("clarao", "nevoa", "seda", "faixas", "leque", "aura"): s = s + (sorte.random(s.shape) - .5) / 255      # sem isto o degradê sai em degraus
    Image.fromarray((np.clip(s, 0, 1) * 255 + .5).astype("u1"), "L").save(saida.pasta(a.o)); print(a.o)


if __name__ == "__main__":
    main()
