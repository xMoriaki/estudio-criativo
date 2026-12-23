"""Revisão de acabamento tipográfico de um PSD em faixa gravado pelo PhotoCraft.

Uso:  python tools/acabamento.py <arquivo.psd> [--lamina 1080] [--margem 60] [--prancha saida.jpg] [--feed feed.jpg]

Lê cada camada de texto (bounds, pixels e texto) e a imagem composta do PSD, e aponta por lâmina:
  ERRO   CRUZA      texto atravessando a divisa entre lâminas ou saindo da arte
  ERRO   COLIDE     tinta de duas camadas de texto se tocando
  AVISO  ENCOSTA    dois blocos de texto a menos de 6 px um do outro
  AVISO  MARGEM     texto a menos de --margem px da borda da lâmina
  AVISO  CONTRASTE  contraste tinta × fundo baixo (texto pequeno < 4,5:1; grande < 3:1), medido nos pixels reais
  ERRO   CONTRASTE  o mesmo, quando o texto pequeno fica abaixo de 3:1 (não se lê)
  AVISO  PEQUENO    tinta da linha abaixo de 22 px no corpo (mais de 60 letras) ou de 16 px em rótulo/rodapé: some no feed
  AVISO  VIUVA      última linha de um bloco com menos de 20% da largura da maior linha
  AVISO  LINHAS     linhas do MESMO bloco encostando (acento na descendente) ou apertadas (folga < 3% da altura da linha)
  AVISO  QUEBRA     quebra manual (Enter) num parágrafo só: o Photoshop dobra a quebra ao abrir; use caixa de texto sem Enter
--feed grava a prévia no tamanho real do feed (cada lâmina a 390 px de largura): o que exige zoom ali não é lido no celular.
A máscara de camada do texto conta (título "atrás do objeto" só é medido onde aparece) e camadas em grupo oculto ficam de fora.
Os números orientam; o olho decide. Saída 0 = sem erros, 2 = há ERRO.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psdlib, saida


def luminancia(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def contraste(l1, l2):
    a, b = np.maximum(l1, l2), np.minimum(l1, l2)
    return (a + 0.05) / (b + 0.05)


def _bandas(mask):
    linhas = mask.any(axis=1); bandas = []; y = 0; h = len(linhas)
    while y < h:
        if linhas[y]:
            y0 = y
            while y < h and linhas[y]:
                y += 1
            bandas.append([y0, y])
        else:
            y += 1
    return bandas


def faixas(mask):
    """Linhas de texto pela projeção horizontal da tinta. Faixa baixa (acento, pingo, til) vai para a linha
    mais próxima, não para a de cima: senão o acento da linha 2 vira parte da linha 1 e a folga sai errada."""
    bandas = _bandas(mask)
    if not bandas:
        return []
    alt = max(b - a for a, b in bandas)
    grandes = [b for b in bandas if b[1] - b[0] >= 0.45 * alt]
    for b in bandas:
        if b in grandes:
            continue
        perto = min(grandes, key=lambda g: max(g[0] - b[1], b[0] - g[1], 0))
        if max(perto[0] - b[1], b[0] - perto[1]) < 0.5 * alt:
            perto[0], perto[1] = min(perto[0], b[0]), max(perto[1], b[1])
        else:
            grandes.append(b)
    grandes.sort()
    out = []
    for a, b in grandes:
        cols = np.where(mask[a:b].any(axis=0))[0]
        out.append((a, b, int(cols[0]), int(cols[-1]) + 1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("psd"); ap.add_argument("--lamina", type=int, default=1080)
    ap.add_argument("--margem", type=int, default=60); ap.add_argument("--prancha"); ap.add_argument("--feed")
    a = ap.parse_args()
    P = psdlib.ler(a.psd); comp = P["composta"]; W, H = P["W"], P["H"]; LW = a.lamina
    textos = [c for c in P["camadas"] if c["texto"] and c["visivel"] and c["bounds"][2] > c["bounds"][0]]
    achados = []  # (nivel, lamina, codigo, msg, bounds)

    def add(nivel, lam, cod, msg, bb):
        achados.append((nivel, lam, cod, msg, bb))

    info = []
    for c in textos:
        l, t, r, b = c["bounds"]; m = psdlib.alfa(c) > 128
        lam = l // LW + 1; nome = c["nome"]
        if l < 0 or t < 0 or r > W or b > H or (r - 1) // LW != l // LW:
            add("ERRO", lam, "CRUZA", f"'{nome}' atravessa a divisa ou sai da arte {c['bounds']}", c["bounds"])
        x0, x1 = (lam - 1) * LW, lam * LW
        dist = min(l - x0, x1 - r, t, H - b)
        if dist < a.margem:
            add("AVISO", lam, "MARGEM", f"'{nome}' a {dist} px da borda", c["bounds"])
        if c.get("paragrafos", 1) >= 2 and c.get("runs_paragrafo", 1) == 1:
            add("AVISO", lam, "QUEBRA", f"'{nome}': {c['paragrafos']} linhas com Enter num parágrafo só; no Photoshop a quebra dobra. "
                "Refaça como caixa de texto (box) sem Enter, com a largura forçando a quebra", c["bounds"])
        bandas = faixas(m)
        px_ = c.get("px") or {}
        glifo = (px_[-1] > 128) if -1 in px_ else m  # sem a máscara: texto atrás do objeto não abre falso vão
        bl = faixas(glifo)
        if len(bl) >= 2 and not c.get("girado"):
            altl = float(np.median([bb - aa for aa, bb, _, _ in bl]))
            folga_min = max(3, round(0.03 * altl))
            for k in range(len(bl) - 1):
                g = bl[k + 1][0] - bl[k][1]
                if g <= 1:
                    add("AVISO", lam, "LINHAS", f"'{nome}': linhas {k + 1} e {k + 2} encostando (acento ou descendente tocando). Suba a entrelinha", c["bounds"])
                elif g < folga_min:
                    add("AVISO", lam, "LINHAS", f"'{nome}': linhas {k + 1} e {k + 2} a {g} px (mínimo {folga_min}): lê como erro no celular", c["bounds"])
        # só em texto gravado pelo PhotoCraft (um run): no do Photoshop, quebra dentro do run nem sempre vira linha
        if c.get("tipo_texto") == "ponto" and c.get("runs_paragrafo", 1) == 1 and c.get("paragrafos", 1) >= 2 and len(bl) < c["paragrafos"]:
            add("AVISO", lam, "LINHAS", f"'{nome}': {c['paragrafos']} linhas no texto, {len(bl)} na tinta: linhas grudadas", c["bounds"])
        if bandas and not c.get("girado"):
            menor = min(bb - aa for aa, bb, _, _ in bandas)
            corrido = len((c["conteudo"] or "").strip()) > 60; piso = 22 if corrido else 16
            if menor < piso:
                add("AVISO", lam, "PEQUENO", f"'{nome}' tem linha com {menor} px de tinta (mínimo {piso} para {'corpo' if corrido else 'rótulo'}): aumente ou tire", c["bounds"])
            if len(bandas) >= 2:
                larg = [x1_ - x0_ for _, _, x0_, x1_ in bandas]
                if larg[-1] < 0.2 * max(larg):
                    add("AVISO", lam, "VIUVA", f"'{nome}': última linha com {larg[-1]} px de {max(larg)} px", c["bounds"])
        dentro = l >= 0 and t >= 0 and r <= W and b <= H  # fora da arte já é ERRO CRUZA; não dá para medir
        if comp is not None and m.any() and dentro:
            reg = comp[t:b, l:r].astype(float)
            al = psdlib.alfa(c)
            tinta = np.median(reg[al > 230] if (al > 230).any() else reg[m], axis=0)
            # fundo: anel de 8 px em volta da caixa + os vãos dentro dela
            T, B, L_, R = max(t - 8, 0), min(b + 8, H), max(l - 8, 0), min(r + 8, W)
            viz = comp[T:B, L_:R].astype(float); fora = np.ones(viz.shape[:2], bool)
            dil = np.zeros_like(m)
            for dy in (-2, 0, 2):
                for dx in (-2, 0, 2):
                    dil |= np.roll(np.roll(m, dy, 0), dx, 1)
            fora[t - T:t - T + m.shape[0], l - L_:l - L_ + m.shape[1]] = ~dil
            fundo = viz[fora]
            if len(fundo):
                cr = contraste(luminancia(tinta), luminancia(fundo))
                pior = float(np.percentile(cr, 10)); med = float(np.median(cr))
                altura = np.median([bb - aa for aa, bb, _, _ in bandas]) if bandas else b - t
                limite = 3.0 if altura >= 40 else 4.5
                if pior < limite:
                    # texto pequeno abaixo de 3:1 não se lê no celular: não é gosto, é erro
                    add("ERRO" if limite > 3 and med < 3 else "AVISO", lam, "CONTRASTE", f"'{nome}' contraste {med:.1f}:1 (pior 10%: {pior:.1f}:1, mínimo {limite}:1)", c["bounds"])
        info.append((c, m, lam))
    # pares na mesma lâmina
    for i in range(len(info)):
        for j in range(i + 1, len(info)):
            c1, m1, l1 = info[i]; c2, m2, l2 = info[j]
            if l1 != l2:
                continue
            a1, b1 = c1["bounds"], c2["bounds"]
            ix0, iy0, ix1, iy1 = max(a1[0], b1[0]), max(a1[1], b1[1]), min(a1[2], b1[2]), min(a1[3], b1[3])
            if ix0 < ix1 and iy0 < iy1:
                s1 = m1[iy0 - a1[1]:iy1 - a1[1], ix0 - a1[0]:ix1 - a1[0]]
                s2 = m2[iy0 - b1[1]:iy1 - b1[1], ix0 - b1[0]:ix1 - b1[0]]
                if (s1 & s2).any():
                    add("ERRO", l1, "COLIDE", f"'{c1['nome']}' × '{c2['nome']}'", (ix0, iy0, ix1, iy1)); continue
            hsob = min(a1[2], b1[2]) - max(a1[0], b1[0]) > 0
            vsob = min(a1[3], b1[3]) - max(a1[1], b1[1]) > 0
            gap = None
            if hsob and not vsob:
                gap = max(b1[1] - a1[3], a1[1] - b1[3])
            elif vsob and not hsob:
                gap = max(b1[0] - a1[2], a1[0] - b1[2])
            if gap is not None and gap < 6:
                bb = (min(a1[0], b1[0]), min(a1[1], b1[1]), max(a1[2], b1[2]), max(a1[3], b1[3]))
                add("AVISO", l1, "ENCOSTA", f"'{c1['nome']}' e '{c2['nome']}' a {gap} px", bb)
    n = W // LW
    print(f"{os.path.basename(a.psd)}: {len(textos)} camadas de texto em {n} lâminas")
    for lam in range(1, n + 1):
        it = [x for x in achados if x[1] == lam]
        print(f"  lâmina {lam:02d}: " + ("ok" if not it else f"{len(it)} ponto(s)"))
        for nivel, _, cod, msg, _ in sorted(it, key=lambda x: x[0] != "ERRO"):
            print(f"    {nivel:5} {cod:9} {msg}")
    erros = sum(1 for x in achados if x[0] == "ERRO")
    print(f"total: {erros} erro(s), {len(achados) - erros} aviso(s)")
    if a.prancha and comp is not None:
        from PIL import Image, ImageDraw
        im = Image.fromarray(comp.copy()); dr = ImageDraw.Draw(im)
        for nivel, _, cod, _, bb in achados:
            cor = (255, 40, 40) if nivel == "ERRO" else (255, 200, 0)
            dr.rectangle([bb[0] - 4, bb[1] - 4, bb[2] + 4, bb[3] + 4], outline=cor, width=4)
            dr.text((bb[0], max(bb[1] - 18, 0)), cod, fill=cor)
        im.thumbnail((4000, 4000)); im.save(saida.pasta(a.prancha), quality=85)
        print("prancha:", a.prancha)
    if a.feed and comp is not None:
        from PIL import Image
        im = Image.fromarray(comp); esc = 390 / LW
        fd = im.resize((round(W * esc), round(H * esc)), Image.LANCZOS)
        tela = Image.new("RGB", (fd.width + 16 * (n - 1), fd.height), (255, 255, 255))
        for k in range(n):  # 16 px entre lâminas, como o espaço do carrossel no app
            tela.paste(fd.crop((round(k * 390), 0, round((k + 1) * 390), fd.height)), (k * 406, 0))
        tela.save(saida.pasta(a.feed), quality=90)
        print("feed (390 px por lâmina, tamanho real no celular):", a.feed)
    sys.exit(2 if erros else 0)


if __name__ == "__main__":
    main()
