"""Conferência final de recorte: 8 zooms 2× (meio dos 4 lados + 4 quinas) na PROVA do documento.

Uso: python tools/zoomrecorte.py <prova.png> <mascara.png> X Y ESCALA <saida.jpg>
  prova.png   = doc_save em .png do documento (achatado)
  mascara.png = a do contorno.py --png-mascara (alfa no tamanho da imagem original)
  X Y ESCALA  = canto da camada no documento e escala do doc_place (scale/100)
Olhar: halo, sobra de fundo, borda serrilhada, peça cortada e sombra assentada.
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida
if len(sys.argv) != 7:
    sys.exit(__doc__)
prova, mask, X, Y, S, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
im = Image.open(prova).convert('RGB'); mk = Image.open(mask)
a = np.array(mk.getchannel('A') if 'A' in mk.getbands() else mk.convert('L')) > 128
if not a.any():
    sys.exit('máscara vazia: ' + mask)
ys, xs = np.nonzero(a)
def d(x, y): return X + (x + .5) * S, Y + (y + .5) * S
pts = []
cx = (xs.min() + xs.max()) // 2; cy = (ys.min() + ys.max()) // 2
cx = xs[np.argmin(np.abs(xs - cx))]; cy = ys[np.argmin(np.abs(ys - cy))]   # vão no meio (tesoura, alça): a coluna/linha mais próxima com objeto
col = ys[xs == cx]; row = xs[ys == cy]
pts += [d(cx, col.min()), d(cx, col.max()), d(row.min(), cy), d(row.max(), cy)]
for qx, qy in [(xs.min(), ys.min()), (xs.max(), ys.min()), (xs.min(), ys.max()), (xs.max(), ys.max())]:
    i = np.argmin((xs - qx) ** 2 + (ys - qy) ** 2); pts.append(d(xs[i], ys[i]))
R = 90; T = 360
sheet = Image.new('RGB', (T * 4, T * 2), 'white')
for k, (px, py) in enumerate(pts):
    c = im.crop((int(px - R), int(py - R), int(px + R), int(py + R))).resize((T, T), Image.LANCZOS)
    sheet.paste(c, ((k % 4) * T, (k // 4) * T))
sheet.save(saida.pasta(out), quality=90)
