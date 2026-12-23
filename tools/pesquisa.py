"""Pesquisa de repertório no Pinterest: várias buscas em paralelo + uma prancha numerada por busca.

Uso:  python tools/pesquisa.py -o <pasta> "estatua=marble statue poster design" "bolso=man empty pockets" ... [-n 24] [--min 1080x1350]
      python tools/pesquisa.py -o <pasta> --so-pranchas        (refaz as pranchas do que já foi baixado)

Cada busca é "apelido=termo" (em inglês rende mais). Saída: <pasta>/<apelido>/ e <pasta>/<apelido>_prancha.jpg.
SÓ REFERÊNCIA: nada daqui entra na peça publicada nem vai como --ref para o gerador. 12 buscas de 24 = ~20 s.
"""
import argparse, glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, saida  # noqa: F401
from PIL import Image, ImageDraw, ImageOps

EXTS = (".jpg", ".jpeg", ".png", ".webp")


def achar():
    return ambiente.programa_python("pinterest-dl") or sys.exit("pesquisa: pinterest-dl não encontrado (python instalar.py)")


def imagens(pasta): return sorted(x for x in glob.glob(os.path.join(glob.escape(pasta), "*")) if x.lower().endswith(EXTS))


def prancha(pasta, W=236, H=296, col=8):
    p = None; fs = imagens(pasta)
    if not fs: return None
    p = Image.new("RGB", (col * W, -(-len(fs) // col) * H), "#111"); d = ImageDraw.Draw(p)
    for i, x in enumerate(fs):
        q = (i % col * W, i // col * H)
        try:
            im = Image.open(x); im.draft("RGB", (2 * W, 2 * H)); p.paste(ImageOps.contain(im.convert("RGB"), (W - 4, H - 4)), q)
        except OSError: d.text((q[0] + 40, q[1] + 40), "ilegível", fill="white")
        d.rectangle((q[0], q[1], q[0] + 26, q[1] + 14), fill="red"); d.text((q[0] + 4, q[1] + 1), str(i), fill="white")
    sai = pasta.rstrip("/\\") + "_prancha.jpg"; p.save(sai, quality=88); return sai


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("buscas", nargs="*"); a.add_argument("-o", required=True); a.add_argument("-n", type=int, default=24)
    a.add_argument("--min", default="1080x1350"); a.add_argument("--so-pranchas", action="store_true"); o = a.parse_args()
    pares = []
    for b in o.buscas:
        ap, _, termo = b.partition("="); ap = ap.strip(); termo = termo.strip()
        if not ap or not termo or any(c in ap for c in '\\/:*?"<>|'): sys.exit('pesquisa: use "apelido=termo de busca": %r' % b)
        pares.append((ap, termo))
    if not pares and not o.so_pranchas: sys.exit("pesquisa: nenhuma busca informada")
    os.makedirs(o.o, exist_ok=True); falhas = 0
    if pares and not o.so_pranchas:
        exe = achar()

        def baixa(par):
            d = os.path.join(o.o, par[0])
            try: r = subprocess.run([exe, "search", par[1], "-n", str(o.n), "-r", o.min, "-o", d], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=100); erro = r.stderr[-200:] if r.returncode else ""
            except subprocess.TimeoutExpired: erro = "passou de 100 s"
            return par[0], len(imagens(d)), erro
        with ThreadPoolExecutor(4) as e:   # 4 por vez: rápido sem pesar no site nem na máquina
            for ap, n, erro in e.map(baixa, pares): falhas += not n; print("%-20s %3d imagens %s" % (ap, n, erro))
    alvos = [os.path.join(o.o, p[0]) for p in pares] or [d for d in sorted(glob.glob(os.path.join(glob.escape(o.o), "*"))) if os.path.isdir(d)]
    with ThreadPoolExecutor(4) as e:
        for s in e.map(prancha, alvos):
            if s: print("prancha:", s)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__": main()
