"""Contorno medido -> caminho de caneta para o PhotoCraft. O RECORTE É FEITO NO PHOTOCRAFT (máscara); aqui só se mede.

Para objeto de borda dura (produto, aparelho, móvel, embalagem) em fundo de estúdio liso, onde o Select Subject
falha (seleciona tudo) e a varinha deixa sombra, pés cortados e serrilhado. Mede a borda por uma "chave" que
separa objeto de fundo E de sombra, traça, suaviza, simplifica e devolve um caminho Bézier em coordenadas do
documento, pronto para `path.set` + `path.toSelection` (+ `layer.layerMask.revealSelection`).

Uso:
  python tools/contorno.py <imagem_original> --camada X Y ESCALA [opções] -o passos.json [--previa previa.jpg]
    --camada X Y ESCALA   canto superior esquerdo da camada no documento e escala (ex.: 249 21 0.65; doc_place
                          devolve bounds e scale; ESCALA = scale/100)
    --chave quente|croma|fundo   o que separa o objeto:
                          quente = R-B (bege, madeira, pele, dourado, laranja sobre fundo/sombra neutros)
                          croma  = saturação (qualquer objeto colorido sobre fundo cinza)
                          fundo  = distância de cor ao fundo medido nas bordas (objeto neutro sobre fundo colorido)
    --limiar N            corte da chave (padrão: automático, a meio caminho entre fundo e objeto)
    --de-y / --ate-y      faixa de linhas (imagem) onde está o corpo; acima/abaixo fica de fora (ex.: antenas finas,
                          que ficam com a varinha)
    --furo-claro L        também mede um "furo" neutro e claro dentro do corpo (tela, vidro, visor) com brilho
                          médio > L; sai como 2º caminho (para pintar só o vidro, nunca um retângulo)
    --recuo PX            encolhe a borda PX pixels da imagem (tira filete/halo do fundo); padrão 1
    --suave N             passadas de suavização do contorno (padrão 6; poeira/ruído na borda pede mais)
    --eps PX              tolerância da simplificação (padrão 1.0 px da imagem)
    --quina GRAUS         ângulo acima do qual o nó vira quina (sem alças); padrão 55
    --zona X0 Y0 X1 Y1 L  limiar próprio numa caixa da imagem (repetível): pés/pontas encostados na sombra
    --fora X0 Y0 X1 Y1    caixa da imagem que nunca é objeto (repetível): sombra de contato debaixo do corpo
    --furos N             o fundo cercado pelo objeto (laço de cabo, argola, ornamento vazado) com área >= N px
                          sai da seleção (2º path.set + toSelection subtract)
    --soma X0 Y0 X1 Y1 CHAVE L   numa caixa, soma o que outra chave separa (ponta de metal num cabo colorido)
    --elipse CX CY RX RY / --poligono "x,y x,y ..."   peças geométricas medidas (imagem) somadas à máscara, para
                          cromado/metal que reflete o fundo (pés de relógio, ponta de plugue); medir a borda pela
                          luminância linha a linha antes; repetíveis
    --png-mascara M.png   também grava o recorte como PNG de alfa no tamanho da imagem (caminho grande demais para o
                          command_batch): doc_place com o MESMO centro/escala do objeto, select.loadSelection
                          {channel:"transparency"}, revealSelection no objeto, apagar a camada da máscara
    --ilhas N             também guarda as peças soltas com área >= N px (moedas caindo, gotas); viram subcaminhos

Saída (-o): {"corpo": [nós], "furo": [nós]?, "passos": [...command_batch...]} . Os "passos" adicionam o corpo
à seleção atual (mode add) e revelam na máscara da camada informada com --layer-id, se houver.
--previa: contorno desenhado sobre a imagem + 8 zooms (2x) nos extremos (meio de cada lado e as 4 quinas),
para conferir ANTES de aplicar.
Depois de aplicar, conferir a lâmina em zoom (todas as bordas) e com `python tools/recorte.py --conferir`.
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida


def chave(im, tipo):
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    if tipo == 'quente':
        k = r - b
    elif tipo == 'croma':
        k = im.max(2) - im.min(2)
    else:  # fundo: distância ao fundo medido nas bordas
        borda = np.concatenate([im[:8].reshape(-1, 3), im[-8:].reshape(-1, 3), im[:, :8].reshape(-1, 3), im[:, -8:].reshape(-1, 3)])
        fb = np.median(borda, 0)
        k = np.sqrt(((im - fb) ** 2).sum(2))
    k8 = Image.fromarray(np.clip(k * 2, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2))
    return np.asarray(k8).astype(float) / 2   # escala útil 0–127 (antes saturava em 64 e um --limiar alto zerava tudo)


def aberto(m):
    img = Image.fromarray((m * 255).astype('uint8'))
    img = img.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))   # tira pontos
    img = img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))   # fecha frestas
    return np.asarray(img) > 127


def limpa(m):
    a = aberto(m)
    inv = Image.fromarray(((~a) * 255).astype('uint8')).copy()   # .copy(): floodfill não age em array somente-leitura
    for p in ((0, 0), (inv.width - 1, 0), (0, inv.height - 1), (inv.width - 1, inv.height - 1)):
        if inv.getpixel(p) == 255:
            ImageDraw.floodfill(inv, p, 128)
    return np.asarray(inv) != 128   # o que o fundo não alcança = objeto, buracos preenchidos


def maior(m):
    h, w = m.shape; lab = np.zeros(m.shape, np.int32); n = 0; best = (0, 0)
    for y0, x0 in zip(*np.nonzero(m[::3, ::3])):
        y0 *= 3; x0 *= 3
        if lab[y0, x0]:
            continue
        n += 1; st = [(y0, x0)]; lab[y0, x0] = n; c = 0
        while st:
            y, x = st.pop(); c += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n; st.append((yy, xx))
        if c > best[0]:
            best = (c, n)
    return lab == best[1] if best[1] else m


def pecas(m, minimo):
    """todas as peças com área >= minimo (moedas no ar, gotas, fagulhas), maior primeiro."""
    h, w = m.shape; lab = np.zeros(m.shape, np.int32); n = 0; tam = {}
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1; st = [(y0, x0)]; lab[y0, x0] = n; c = 0
        while st:
            y, x = st.pop(); c += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n; st.append((yy, xx))
        tam[n] = c
    return [lab == k for k, c in sorted(tam.items(), key=lambda t: -t[1]) if c >= minimo]


def encolhe(m, px):
    if px <= 0:
        return m
    img = Image.fromarray((m * 255).astype('uint8'))
    for _ in range(int(px)):
        img = img.filter(ImageFilter.MinFilter(3))
    return np.asarray(img) > 127


def traca(m):
    """Moore-neighbor: contorno externo (x, y) em pixels."""
    ys, xs = np.nonzero(m)
    i = np.lexsort((xs, ys))[0]; start = (int(xs[i]), int(ys[i]))
    viz = [(-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1)]
    H, W = m.shape
    pts = [start]; cur = start; back = 0
    for _ in range(400000):
        prox = None
        for k in range(8):
            d = (back + k) % 8; nx = (cur[0] + viz[d][0], cur[1] + viz[d][1])
            if 0 <= nx[1] < H and 0 <= nx[0] < W and m[nx[1], nx[0]]:
                prox = nx; volta = (d + 5) % 8; break
        if prox is None:                                   # pixel isolado
            break
        if cur == start and len(pts) > 1 and prox == pts[1]:   # só termina ao REPETIR o 1º passo: num pico fino o traço passa
            pts.pop(); break                                   # pelo início no meio do caminho, e parar ali cortava metade do objeto
        back = volta; cur = prox; pts.append(cur)
    return np.array(pts, float)


def suaviza(p, it):
    for _ in range(it):
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
    return p


def dp(p, eps):
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]; ab = b - a; n = math.hypot(*ab); q = p - a
    d = np.abs(ab[0] * q[:, 1] - ab[1] * q[:, 0]) / n if n else np.hypot(q[:, 0], q[:, 1])
    i = int(d.argmax())
    if d[i] > eps:
        return np.vstack([dp(p[:i + 1], eps)[:-1], dp(p[i:], eps)])
    return np.vstack([a, b])


def nos(m, a, it=None, eps=None):
    c = suaviza(traca(m), a.suave if it is None else it)
    s = dp(np.vstack([c, c[:1]]), a.eps if eps is None else eps)[:-1]
    X, Y, S = a.camada
    P = [np.array([X + (x + .5) * S, Y + (y + .5) * S]) for x, y in s]
    out = []
    for i, p in enumerate(P):
        p0, p1 = P[i - 1], P[(i + 1) % len(P)]
        v0, v1 = p - p0, p1 - p
        ang = math.degrees(abs(math.atan2(v0[0] * v1[1] - v0[1] * v1[0], v0 @ v1)))
        r = lambda v: [round(float(v[0]), 2), round(float(v[1]), 2)]
        if ang > a.quina:   # quina viva
            out.append({"anchor": r(p), "in": r(p), "out": r(p), "smooth": False})
        else:               # Catmull-Rom -> Bézier
            t = (p1 - p0) / 6
            out.append({"anchor": r(p), "in": r(p - t), "out": r(p + t), "smooth": True})
    return out


def bezier_img(knots, cam, passos=10):
    X, Y, S = cam; P = lambda q: ((q[0] - X) / S - .5, (q[1] - Y) / S - .5); out = []
    ks = [k if isinstance(k, dict) else {'anchor': k, 'in': k, 'out': k} for k in knots]
    for i in range(len(ks)):
        a, b = ks[i], ks[(i + 1) % len(ks)]
        p0, p1, p2, p3 = P(a['anchor']), P(a.get('out', a['anchor'])), P(b.get('in', b['anchor'])), P(b['anchor'])
        for j in range(passos):
            t = j / passos; u = 1 - t
            out.append(tuple(u ** 3 * p0[c] + 3 * u * u * t * p1[c] + 3 * u * t * t * p2[c] + t ** 3 * p3[c] for c in (0, 1)))
    return out


def mascara_png(res, cam, tam, arq, sup=4):
    """o caminho final (corpo + peças - furos) rasterizado com suavização, no tamanho da imagem original:
    colocar com o MESMO centro e escala do objeto e carregar a transparência como seleção."""
    w, h = tam; g = Image.new('L', (w * sup, h * sup), 0); d = ImageDraw.Draw(g)
    for k in [res['corpo']] + res.get('ilhas', []):
        if len(k) > 2: d.polygon([(x * sup + sup / 2, y * sup + sup / 2) for x, y in bezier_img(k, cam)], fill=255)
    for k in res.get('furos', []):
        if len(k) > 2: d.polygon([(x * sup + sup / 2, y * sup + sup / 2) for x, y in bezier_img(k, cam)], fill=0)
    a = g.resize((w, h), Image.LANCZOS)
    o = Image.new('RGBA', (w, h), (255, 255, 255, 0)); o.putalpha(a); o.save(saida.pasta(arq))


def previa(im, cam, caminhos, arq):
    X, Y, S = cam
    base = Image.fromarray(im.astype('uint8')).convert('RGB'); d = ImageDraw.Draw(base)
    for k, cor in caminhos:
        pts = [(x + .5, y + .5) for x, y in bezier_img(k, cam)]   # a curva real, não retas entre âncoras
        d.line(pts + pts[:1], fill=cor, width=1)
    k = caminhos[0][0]; pts = np.array([[(n['anchor'][0] - X) / S, (n['anchor'][1] - Y) / S] for n in k])
    zs = []   # 8 extremos: esquerda, direita, topo, base e os 4 cantos (meio de cada lado + quinas)
    x, y = pts[:, 0], pts[:, 1]; cy0 = (y.min() + y.max()) / 2; cx0 = (x.min() + x.max()) / 2
    alvos = [np.argmin(np.abs(y - cy0) + (x > cx0) * 1e6), np.argmin(np.abs(y - cy0) + (x < cx0) * 1e6),
             np.argmin(np.abs(x - cx0) + (y > cy0) * 1e6), np.argmin(np.abs(x - cx0) + (y < cy0) * 1e6),
             np.argmin(x + y), np.argmax(x - y), np.argmax(y - x), np.argmax(x + y)]
    for j in alvos:
        cx, cy = pts[j]; bx = (int(cx) - 50, int(cy) - 50, int(cx) + 50, int(cy) + 50)
        zs.append(base.crop(bx).resize((200, 200), Image.NEAREST))
    w = 540; h = int(base.height * w / base.width)
    pr = Image.new('RGB', (w + 2 * 205, max(h, 4 * 205)), (30, 30, 30)); pr.paste(base.resize((w, h)), (0, 0))
    for i, z in enumerate(zs):
        pr.paste(z, (w + 5 + (i % 2) * 205, (i // 2) * 205))
    pr.save(saida.pasta(arq), quality=90)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('imagem'); ap.add_argument('--camada', nargs=3, type=float, required=True)
    ap.add_argument('--chave', choices=['quente', 'croma', 'fundo'], default='croma')
    ap.add_argument('--limiar', type=float); ap.add_argument('--de-y', type=int, default=0); ap.add_argument('--ate-y', type=int)
    ap.add_argument('--furo-claro', type=float); ap.add_argument('--recuo', type=float, default=1)
    ap.add_argument('--suave', type=int, default=6); ap.add_argument('--eps', type=float, default=1.0)
    ap.add_argument('--quina', type=float, default=55); ap.add_argument('--layer-id', type=int)
    ap.add_argument('--zona', nargs=5, type=float, action='append', metavar=('X0', 'Y0', 'X1', 'Y1', 'LIMIAR'),
                    help='limiar próprio dentro da caixa (imagem); repetível')
    ap.add_argument('--fora', nargs=4, type=float, action='append', metavar=('X0', 'Y0', 'X1', 'Y1'),
                    help='caixa (imagem) que fica fora do objeto; repetível')
    ap.add_argument('--furos', type=int, help='tira da seleção o fundo cercado pelo objeto com área >= N px')
    ap.add_argument('--soma', nargs=6, action='append', metavar=('X0', 'Y0', 'X1', 'Y1', 'CHAVE', 'LIMIAR'),
                    help='numa caixa, soma o que outra chave separa (ponta de metal num cabo colorido); repetível')
    ap.add_argument('--elipse', nargs=4, type=float, action='append', metavar=('CX', 'CY', 'RX', 'RY'),
                    help='soma uma elipse (imagem) à máscara; repetível')
    ap.add_argument('--poligono', action='append', metavar='"x,y x,y ..."', help='soma um polígono (imagem); repetível')
    ap.add_argument('--png-mascara', help='grava o recorte como PNG (alfa) do tamanho da imagem: atalho quando o caminho é grande')
    ap.add_argument('--ilhas', type=int, help='mantém também peças soltas com área >= N px (moedas, gotas)')
    ap.add_argument('-o', required=True); ap.add_argument('--previa')
    a = ap.parse_args()

    im = np.asarray(Image.open(a.imagem).convert('RGB')).astype(float)
    k = chave(im, a.chave)
    borda = np.concatenate([k[:10].ravel(), k[-10:].ravel(), k[:, :10].ravel(), k[:, -10:].ravel()])
    fundo = float(np.percentile(borda, 95))
    if fundo > float(np.percentile(borda, 50)) + 15:   # objeto encosta na borda (mão que entra do lado): mediana
        fundo = float(np.percentile(borda, 50)) + 3
        print('aviso: o objeto encosta na borda da imagem; fundo medido pela mediana da borda')
    if a.limiar is None:
        obj = min(float(np.percentile(k, 90)), 64.0)   # 64 = teto da escala antiga, onde o automático foi calibrado
        a.limiar = fundo + (obj - fundo) * 0.35
    m = k > a.limiar
    for x0, y0, x1, y1, lim in (a.zona or []):          # limiar próprio numa área (pés junto da sombra)
        m[int(y0):int(y1), int(x0):int(x1)] = k[int(y0):int(y1), int(x0):int(x1)] > lim
    for x0, y0, x1, y1, ch, lim in (a.soma or []):
        x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
        m[y0:y1, x0:x1] |= chave(im[y0:y1, x0:x1], ch) > float(lim)
    if a.elipse or a.poligono:   # peça geométrica medida à mão (pé cromado, ponta de metal): soma à máscara
        g = Image.new('L', (m.shape[1], m.shape[0]), 0); dr = ImageDraw.Draw(g)
        for cx, cy, rx, ry in (a.elipse or []):
            dr.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
        for pts in (a.poligono or []):
            dr.polygon([tuple(map(float, q.split(','))) for q in pts.split()], fill=255)
        m |= np.asarray(g) > 127
    for x0, y0, x1, y1 in (a.fora or []):               # área que nunca é objeto (sombra debaixo do corpo)
        m[int(y0):int(y1), int(x0):int(x1)] = False
    if not m.any():
        raise SystemExit(f'nada acima do limiar {a.limiar:.1f} (chave vai até {k.max():.1f}); baixe o --limiar')
    m[:a.de_y] = False
    if a.ate_y:
        m[a.ate_y:] = False
    limpo = limpa(m)
    if not encolhe(limpo, a.recuo).any():
        raise SystemExit('não sobrou objeto: confira --de-y/--ate-y (linhas da imagem), --fora e --recuo')
    if a.ilhas:
        todas = pecas(limpo, a.ilhas) or [maior(limpo)]; corpo = todas[0]
    else:
        corpo = maior(limpo); todas = [corpo]
    res = {"limiar": round(a.limiar, 2), "fundo_p95": round(fundo, 2), "corpo": nos(encolhe(corpo, a.recuo), a)}
    res["ilhas"] = [nos(encolhe(p, min(a.recuo, 1)), a, it=min(a.suave, 6)) for p in todas[1:]]
    ys, xs = np.nonzero(corpo)
    print(f'chave {a.chave}: fundo p95 {fundo:.1f}, limiar {a.limiar:.1f}; corpo (imagem) x {xs.min()}–{xs.max()}, '
          f'y {ys.min()}–{ys.max()}; {len(res["corpo"])} nós; {len(res["ilhas"])} peça(s) solta(s)')
    cam = [(res["corpo"], (255, 40, 40))] + [(k, (40, 120, 255)) for k in res["ilhas"] if len(k) > 2]
    res["furos"] = []
    if a.furos:   # fundo cercado pelo objeto (laço de cabo, argola, vazado de ornamento): sai da seleção
        dentro = np.zeros(m.shape, bool)
        for p in todas:
            dentro |= p
        vaz = dentro & ~aberto(m) & (chave(im, 'fundo') < 30)   # só o que tem a cor do fundo (não o miolo escuro)
        vaz = np.asarray(Image.fromarray((vaz * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3))) > 127
        for p in pecas(vaz & dentro, a.furos):
            k = nos(p, a, it=min(a.suave, 4))
            if len(k) > 2:
                res["furos"].append(k); cam.append((k, (255, 0, 255)))
        print(f'furos: {len(res["furos"])}')
    if a.furo_claro is not None:
        L = np.asarray(Image.fromarray(im.mean(2).astype('uint8')).filter(ImageFilter.BoxBlur(6))).astype(float)
        furo = maior(limpa((~m) & corpo & (L > a.furo_claro)))
        res["furo"] = nos(furo, a, it=max(a.suave * 6, 30), eps=1.2)
        cam.append((res["furo"], (40, 255, 40)))
        print(f'furo: {len(res["furo"])} nós')
    subs = [{"closed": True, "knots": res["corpo"]}] + [{"closed": True, "knots": k} for k in res["ilhas"] if len(k) > 2]
    passos = [{"id": "path.set", "params": {"path": {"subpaths": subs}}},
              {"id": "path.toSelection", "params": {"mode": "add", "feather": 0}}]
    if res["furos"]:
        passos += [{"id": "path.set", "params": {"path": {"subpaths": [{"closed": True, "knots": k} for k in res["furos"]]}}},
                   {"id": "path.toSelection", "params": {"mode": "subtract", "feather": 0}}]
    if a.layer_id:
        passos.append({"id": "layer.layerMask.revealSelection", "params": {"layer": a.layer_id}})
    res["passos"] = passos
    if a.png_mascara:
        mascara_png(res, a.camada, (im.shape[1], im.shape[0]), a.png_mascara); print('máscara ->', a.png_mascara)
    from recorte import fundo_preso   # vão de alça/argola que ficou cheio de fundo
    g = Image.new('L', (im.shape[1], im.shape[0]), 0); dr = ImageDraw.Draw(g)
    for kk in [res["corpo"]] + res["ilhas"]:
        if len(kk) > 2: dr.polygon(bezier_img(kk, a.camada), fill=255)
    for kk in res["furos"]: dr.polygon(bezier_img(kk, a.camada), fill=0)
    for n, x0, y0, x1, y1 in fundo_preso(im, np.asarray(g) > 127):
        print(f'ATENÇÃO fundo preso: {n} px em x {x0}–{x1}, y {y0}–{y1} — use --furos {max(12, n // 3)} ou --fora')
    json.dump(res, open(saida.pasta(a.o), 'w'))
    print('passos ->', a.o)
    if a.previa:
        previa(im, a.camada, cam, a.previa); print('prévia ->', a.previa)


if __name__ == '__main__':
    main()
