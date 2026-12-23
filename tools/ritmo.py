"""Ritmo do carrossel: mede se as lâminas repetem o mesmo molde (massa no mesmo lugar) ou se a composição varia.

Uso:  python tools/ritmo.py <arquivo_TODAS.psd | preview.jpg/png em faixa> [--lamina 1080] [--limite 0.60] [--serie 0.45]

Para cada lâmina monta um mapa de massa (o que difere do fundo, com texto e imagem juntos) numa grade 9 × 11 e compara as
lâminas entre si (correlação: 1 = mesmo molde, 0 = composições sem relação). Também mede o fundo (claro/escuro/cor).
  AVISO MOLDE     3 ou mais lâminas SEGUIDAS com semelhança acima do limite
  AVISO SERIE     semelhança média do carrossel inteiro acima de --serie
  AVISO TEXTO     4 ou mais lâminas seguidas com o texto no mesmo lugar (só PSD; a assinatura fixa não conta). O mapa de massa não vê
                  isso quando o fundo muda: um carrossel passou com 0,14 e tinha 4 lâminas com título em cima e corpo embaixo
  AVISO FUNDO     todas as lâminas com luminosidade parecida (sem respiro nem virada)
Só informa. Repetir ou manter o fundo pode ser a ideia (série, comparação, sistema, calma): o aviso pergunta se foi de propósito, não manda variar.
Limites calibrados em 6 carrosséis (média): variados de 0,15 a 0,47; com cara de molde, 0,71 e 0,83.
"""
import argparse, collections, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida  # noqa: F401


def faixa(caminho, lw):
    if caminho.lower().endswith(".psd"):
        import psdlib
        P = psdlib.ler(caminho)
        if P["composta"] is None:
            sys.exit("PSD sem imagem composta: salvar de novo (compatibilidade máxima)")
        im = Image.fromarray(P["composta"]); n = P["W"] // lw
    else:
        im = Image.open(caminho).convert("RGB"); n = im.width // lw if im.width % lw == 0 and im.height >= 600 else max(1, round(im.width / (im.height * 0.8)))      # tamanho real: story e quadrado também; reduzida: supõe 4:5
    return [im.crop((round(k * im.width / n), 0, round((k + 1) * im.width / n), im.height)).resize((270, 338), Image.BOX) for k in range(n)]


def lugar_do_texto(caminho, lw):
    """sobreposição (0 a 1) das áreas de texto entre lâminas, sem o que se repete na mesma posição em mais da metade delas."""
    import psdlib
    P = psdlib.ler(caminho, pixels=False); n, H = P["W"] // lw, P["H"]; T = [[] for _ in range(n)]
    for c in P["camadas"]:
        l, t, r, b = c["bounds"]
        if c["texto"] and c["visivel"] and r > l and b > t:
            k = min(n - 1, max(0, (l + r) // 2 // lw)); T[k].append((l - k * lw, t, r - k * lw, b))
    pos = collections.Counter(q for x in T for q in {(round(l / 12), round(b / 12)) for l, _, _, b in x}); G = []
    for x in T:
        g = np.zeros((22, 18))
        for l, t, r, b in x:
            if pos[(round(l / 12), round(b / 12))] <= n / 2:
                g[int(max(t, 0) / H * 22):int(np.ceil(min(b, H) / H * 22)), int(max(l, 0) / lw * 18):int(np.ceil(min(r, lw) / lw * 18))] = 1
        G.append(g)
    return [float(np.minimum(a, b).sum() / max(np.maximum(a, b).sum(), 1)) for a, b in zip(G, G[1:])]


def massa(im):
    a = np.asarray(im, float); b = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    fundo = np.median(b, 0); d = np.clip(np.sqrt(((a - fundo) ** 2).sum(2)) / 160, 0, 1)
    g = np.asarray(Image.fromarray((d * 255).astype("uint8")).resize((9, 11), Image.BOX), float) / 255
    return fundo, g


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo"); ap.add_argument("--lamina", type=int, default=1080); ap.add_argument("--limite", type=float, default=0.60); ap.add_argument("--serie", type=float, default=0.45)
    a = ap.parse_args()
    L = faixa(a.arquivo, a.lamina); n = len(L)
    if n < 2:
        print("peça única: não há ritmo a medir"); return
    M = [massa(x) for x in L]; V = [g.ravel() - g.mean() for _, g in M]
    sim = np.array([[float(p @ q / (np.linalg.norm(p) * np.linalg.norm(q) + 1e-9)) for q in V] for p in V])
    lum = [float(f @ (0.2126, 0.7152, 0.0722)) for f, _ in M]
    media = float(sim[np.triu_indices(n, 1)].mean())
    print(f"{os.path.basename(a.arquivo)}: {n} lâminas | semelhança média {media:.2f}")
    print("  vizinhas:", "  ".join(f"{k + 1:02d}-{k + 2:02d} {sim[k, k + 1]:.2f}" for k in range(n - 1)))
    print("  fundo (0-255):", " ".join(f"{v:.0f}" for v in lum))
    av = 0; k = 0
    while k < n - 1:
        j = k
        while j < n - 1 and sim[j, j + 1] > a.limite:
            j += 1
        if j - k + 1 >= 3:
            av += 1; print(f"  AVISO MOLDE lâminas {k + 1:02d} a {j + 1:02d} no mesmo molde: é a ideia ou é hábito?")
        k = max(j, k + 1)
    if a.arquivo.lower().endswith(".psd"):
        txt = lugar_do_texto(a.arquivo, a.lamina); print("  lugar do texto:", "  ".join(f"{k + 1:02d}-{k + 2:02d} {v:.2f}" for k, v in enumerate(txt))); k = 0
        while k < len(txt):
            j = k
            while j < len(txt) and txt[j] >= 0.42:
                j += 1
            if j - k >= 3:
                av += 1; print(f"  AVISO TEXTO lâminas {k + 1:02d} a {j + 1:02d} com o texto no mesmo lugar: é a ideia ou é hábito?")
            k = max(j, k + 1)
    if n >= 3 and media > a.serie:
        av += 1; print("  AVISO SERIE a série inteira repete a composição: é a ideia ou é hábito?")
    if n >= 4 and max(lum) - min(lum) < 40:
        av += 1; print("  AVISO FUNDO todas as lâminas com a mesma luminosidade: é a ideia ou é hábito?")
    if not av:
        print("  ok: a composição varia")


if __name__ == "__main__":
    main()
