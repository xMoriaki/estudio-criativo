"""Formas vetoriais medidas para o PhotoCraft: gera os passos (JSON) de shape.create para colar no command_batch.

Tudo sai como CAMADA DE FORMA editável (caminho vetorial), nunca pixel. Medidas em px do documento.

  python tools/formas.py setores --centro 540,700 --raio 300 --partes 45,30,25 --cores "#E4002B,#1B1B1B,#BDBDBD" [--miolo 0.55 --gap 6 --rot 0]
        pizza/rosca: uma camada por fatia, na ordem das partes (soma vira 360°; começa no alto, sentido horário)
  python tools/formas.py arco --centro 540,700 --raio 300 --de 0 --ate 270 --espessura 18 --cor "#E4002B" [--ponta round]
        arco aberto como traço (anel de progresso, medidor); graus a partir do alto, sentido horário
  python tools/formas.py linha --pontos "120,900 300,760 480,820 700,560 960,480" --cor "#E4002B" [--espessura 6 --suave --tracejado 3,2]
        gráfico de linha / rota: polilinha (ou curva suave Catmull-Rom com --suave), pontas redondas
  python tools/formas.py barras --base 1100 --x 140 --largura 120 --gap 40 --valores 300,520,410 --cor "#E4002B" [--raio 16]
        barras verticais de altura em px (o job converte o dado em px: escala explícita, nada inventado)
  python tools/formas.py pilula --caixa 140,1120,420,96 --cor "#E4002B"         botão/etiqueta (o texto entra por type.create por cima)
  python tools/formas.py chevron --centro 540,600 --largura 200 --altura 110 --espessura 34 --cor "#fff" [--para baixo]

Peças de composição:
  celular  --caixa x,y,altura [--cor "#111" --tela "#fff" --sem-ilha]   aparelho em vetor; conteúdo: layer.select na TELA e recorte nela
  fio      --alturas 300,700,500,900 [--lamina 1080 --x0 0 --cor --espessura 3 --tracejado 0.01,3]
           linha que atravessa o carrossel: entra na lâmina i na altura i e sai na i+1 (n+1 alturas), tangente horizontal nas divisas
  chamada  --ponto px,py --ate tx,ty [--titulo T --sub S --fonte PS --fonte-sub PS --corpo 21 --corpo-sub 19 --cor --cor-sub]
           ponto no detalhe + linha com cotovelo + título/subtítulo (o ponto TEM que cair no detalhe: confira na prévia)
  cantos   --caixa x,y,w,h [--tam 46 --espessura 3 --todos --cor]      cantos de visor (enquadramento fotográfico)
  plano    [--x0 0 --lamina 1080 --altura 1350 --lado baixo|topo --entra 360 --cx 0.6 --rx 0.95 --ry 520 --cor]
           campo de cor que invade a lâmina por uma borda em curva, recortado na lâmina (não vaza para a vizinha)
  grade    --caixa x,y,w,h --colunas 6 --linhas 8 [--cor --espessura 1]   grade aparente (uma camada); use opacidade baixa
  pontos   --caixa x,y,w,h [--passo 24 --raio 2.5 --cor]                 matriz de pontos (textura técnica) numa camada só
  tabela   --x 80 --y 300 --linhas "38%|legenda;12 mil|outra" [--passo 170 --col 420 --largura-leg 520 --fonte PS --fonte-leg PS
           --corpo 110 --corpo-leg 26 --cor --cor-leg --divisoria "#cccccc"]   número herói + legenda alinhada ao topo + divisórias
  conexao  --de l,t,r,b --para x,y [--eixo auto|h|v --destaque --folga 10 --cor --espessura 3]   curva em S ligando caixa a um ponto
  selo     --centro cx,cy --raio 130 [--pontas 16 --interno 0.84 --rot 0 --cor --textos "OFERTA!|50 ANOS" --fonte PS --corpo 40
           --cor-texto --entrelinha 1.05]                               estrela/explosão + texto central editável
  pilulas  --x 80 --y 1150 --itens "12 DEZ|19H|SÃO PAULO" --fonte PS [--corpo 26 --altura 64 --gap 14 --cor --cor-texto
           --espessura 2 --largura-max 920 --cheia]                     cápsulas contornadas medidas pela fonte real, quebram de linha
  horizonte --caixa x,y,w,h --linha 820 [--fuga 540 --raios 16 --faixas 9 --cor "#1b1b1b" --espessura 1.5 --chao "#d8cfc0"]
           linha do horizonte + chão em perspectiva (raios ao ponto de fuga, faixas que se apertam perto do horizonte),
           cortado na caixa (uma lâmina). --chao pinta o piso abaixo do horizonte numa camada separada. Pouse objetos
           com a base na grade e a sombra de contato (integrar.py --contato) seguindo as faixas
  medir    --texto "PALAVRA" --fonte PS [--corpo 100 | --largura 900]   largura/altura de maiúscula; com --largura, o corpo que ocupa essa largura
  contraste --texto-cor "#fff" (--fundo "#8a8a8a" | --png prova.png --caixa x,y,w,h) [--cor "#E4002B"]
           contraste WCAG do texto com o fundo; com --png mede o fundo REAL sob a caixa (pior caso = percentil 90 do contraste);
           com --cor diz o tom mais próximo da cor da marca que chega a 4,5:1 (e 3:1 para texto grande).
           Os pixels da cor do próprio texto saem da conta; o ideal é medir uma prova com o texto oculto
Textos: --fonte é o nome PostScript (ex.: Sora-ExtraBold); a medida usa o TTF instalado (PIL), sem tracking.

Saída: JSON de uma lista de passos [{"id":"shape.create","params":{...}}, ...]; com --nome, prefixo dos nomes das camadas.
Cole em mcp photocraft command_batch {"steps": <saída>}. Antes, layer.select na camada sob a qual as formas devem nascer
(no PhotoCraft a camada nova nasce ACIMA DA ATIVA).
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida

K = 0.5522847498  # controle de Bézier para 1/4 de círculo


def par(s):
    return [float(v) for v in s.split(",")]


def ponto(cx, cy, r, ang):  # ângulo em graus a partir do alto, sentido horário
    a = math.radians(ang)
    return [cx + r * math.sin(a), cy - r * math.cos(a)]


def arco_knots(cx, cy, r, a0, a1):
    """Knots de Bézier para o arco a0→a1 (graus, horário), em trechos de no máximo 90°."""
    n = max(1, math.ceil(abs(a1 - a0) / 90 - 1e-9)); passo = (a1 - a0) / n
    h = 4 / 3 * math.tan(math.radians(passo) / 4) * r
    ks = []
    for i in range(n + 1):
        a = a0 + i * passo; p = ponto(cx, cy, r, a); t = [math.cos(math.radians(a)), math.sin(math.radians(a))]  # tangente horária
        k = {"anchor": p, "smooth": True}
        if i > 0: k["in"] = [p[0] - t[0] * h, p[1] - t[1] * h]
        if i < n: k["out"] = [p[0] + t[0] * h, p[1] + t[1] * h]
        ks.append(k)
    return ks


def forma(nome, subpaths, cor, stroke=None):
    p = {"kind": "path", "path": {"subpaths": subpaths}, "fill": cor if stroke is None else None, "name": nome}
    if stroke: p["stroke"] = stroke
    return {"id": "shape.create", "params": p}


def setores(o):
    cx, cy = par(o.centro); R = o.raio; ri = R * o.miolo; vs = par(o.partes); cores = o.cores.split(",")
    if any(v <= 0 for v in vs): sys.exit("partes precisam ser positivas")
    tot = sum(vs); a = o.rot; passos = []
    for i, v in enumerate(vs):
        ang = 360 * v / tot; g = math.degrees(o.gap / R) / 2 if o.gap else 0
        a0, a1 = a + g, a + ang - g; a += ang
        if a1 <= a0: continue
        fora = arco_knots(cx, cy, R, a0, a1)
        if ri > 0:
            gi = math.degrees(o.gap / ri) / 2 - math.degrees(o.gap / R) / 2 if o.gap else 0
            knots = fora + arco_knots(cx, cy, ri, a1 - gi, a0 + gi)  # volta por dentro (passo negativo: tangentes já invertem)
        else:
            knots = fora + [{"anchor": [cx, cy]}]
        for k in knots: k.pop("smooth", None)
        passos.append(forma("%s %d (%g)" % (o.nome or "SETOR", i + 1, v), [{"closed": True, "knots": knots}], cores[i % len(cores)].strip()))
    return passos


def arco(o):
    cx, cy = par(o.centro)
    return [forma(o.nome or "ARCO", [{"closed": False, "knots": arco_knots(cx, cy, o.raio, o.de, o.ate)}], o.cor,
                  {"width": o.espessura, "color": o.cor, "cap": o.ponta, "join": "round", "align": "center"})]


def catmull(pts):
    ks = []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]; t = [(b[0] - a[0]) / 6, (b[1] - a[1]) / 6]
        ks.append({"anchor": p, "in": [p[0] - t[0], p[1] - t[1]], "out": [p[0] + t[0], p[1] + t[1]], "smooth": True})
    return ks


def linha(o):
    pts = [par(q) for q in o.pontos.split()]
    if len(pts) < 2: sys.exit("--pontos precisa de 2 ou mais pontos 'x,y'")
    ks = catmull(pts) if o.suave else [{"anchor": p} for p in pts]
    st = {"width": o.espessura, "color": o.cor, "cap": "round", "join": "round", "align": "center"}
    if o.tracejado: st["dashes"] = par(o.tracejado); st["cap"] = "round"
    return [forma(o.nome or "LINHA", [{"closed": False, "knots": ks}], o.cor, st)]


def barras(o):
    vs = par(o.valores); r = o.raio; out = []
    for i, v in enumerate(vs):
        x = o.x + i * (o.largura + o.gap)
        out.append({"id": "shape.create", "params": {"kind": "roundedRect" if r else "rect", "rect": [x, o.base - v, o.largura, v],
                    **({"radii": [r, r, 0, 0]} if r else {}), "fill": o.cor, "name": "%s %d" % (o.nome or "BARRA", i + 1)}})
    return out


def pilula(o):
    x, y, w, h = par(o.caixa)
    return [{"id": "shape.create", "params": {"kind": "roundedRect", "rect": [x, y, w, h], "radii": h / 2, "fill": o.cor, "name": o.nome or "PÍLULA"}}]


def chevron(o):
    cx, cy = par(o.centro); w, h, e = (o.largura_alvo or 200) / 2, o.altura, o.espessura; s = 1 if o.para == "cima" else -1
    topo = cy - s * h / 2; base = cy + s * h / 2
    ks = [[cx - w, base], [cx, topo], [cx + w, base], [cx + w - e, base], [cx, topo + s * e * 1.25], [cx - w + e, base]]
    return [forma(o.nome or "CHEVRON", [{"closed": True, "knots": [{"anchor": p} for p in ks]}], o.cor)]


# ---------------- texto: medida pela fonte real ----------------
_FONTES = {}


def fonte_ttf(ps, corpo):
    import tempfile
    from PIL import ImageFont
    if ps not in _FONTES:
        cache = os.path.join(tempfile.gettempdir(), "photocraft_fontes_indice.json")
        try:
            with open(cache, encoding="utf-8") as f: idx = json.load(f)
        except (OSError, ValueError):
            idx = {}
        if not os.path.exists(idx.get(ps, "")):      # fonte nova, ou o arquivo mudou de lugar: refaz o índice
            import fontes
            idx = fontes.indice(); tmp = "%s.%d" % (cache, os.getpid())
            with open(tmp, "w", encoding="utf-8") as f: json.dump(idx, f)
            try: os.replace(tmp, cache)
            except OSError: os.remove(tmp)
        if ps not in idx: sys.exit("fonte não instalada: %s (veja: python tools/fontes.py info)" % ps)
        _FONTES[ps] = idx[ps]
    return ImageFont.truetype(_FONTES[ps], max(1, int(round(corpo))))


def medida(texto, ps, corpo):
    f = fonte_ttf(ps, corpo); cap = f.getbbox("H")
    return f.getlength(texto), cap[3] - cap[1]


def texto(t, x, y, ps, corpo, cor, nome=None, align=None):
    p = {"text": t, "x": x, "y": y, "font": ps, "size": corpo, "color": cor}
    if nome: p["name"] = nome
    if align: p["align"] = align
    return {"id": "type.create", "params": p}


def elipse_knots(cx, cy, rx, ry):
    kx, ky = rx * K, ry * K
    return [{"anchor": [cx, cy - ry], "in": [cx - kx, cy - ry], "out": [cx + kx, cy - ry]},
            {"anchor": [cx + rx, cy], "in": [cx + rx, cy - ky], "out": [cx + rx, cy + ky]},
            {"anchor": [cx, cy + ry], "in": [cx + kx, cy + ry], "out": [cx - kx, cy + ry]},
            {"anchor": [cx - rx, cy], "in": [cx - rx, cy + ky], "out": [cx - rx, cy - ky]}]


def traco(cor, w, cap="round", dashes=None):
    st = {"width": w, "color": cor, "cap": cap, "join": "round", "align": "center"}
    if dashes: st["dashes"] = dashes
    return st


# ---------------- peças ----------------
def celular(o):
    x, y, h = par(o.caixa); w = h * 0.485; r = 0.16 * w; b = 0.04 * w; nm = o.nome or "CELULAR"
    out = [{"id": "shape.create", "params": {"kind": "roundedRect", "rect": [x, y, w, h], "radii": r, "fill": o.cor, "name": nm + " · corpo"}},
           {"id": "shape.create", "params": {"kind": "roundedRect", "rect": [x + b, y + b, w - 2 * b, h - 2 * b], "radii": r - b,
                                             "fill": o.tela, "name": nm + " · tela (recorte o conteúdo aqui)"}}]
    if not o.sem_ilha:
        iw, ih = w * 0.3, h * 0.032
        out.append({"id": "shape.create", "params": {"kind": "roundedRect", "rect": [x + (w - iw) / 2, y + b + h * 0.018, iw, ih],
                                                     "radii": ih / 2, "fill": o.cor, "name": nm + " · ilha"}})
    return out


def fio(o):
    hs = par(o.alturas); L = o.lamina; c = L * 0.45; ks = []
    if len(hs) < 2: sys.exit("--alturas: n+1 valores (um por divisa, das bordas incluídas)")
    for i, hy in enumerate(hs):
        x = o.x0 + i * L; k = {"anchor": [x, hy], "smooth": True}
        if i > 0: k["in"] = [x - c, hy]
        if i < len(hs) - 1: k["out"] = [x + c, hy]
        ks.append(k)
    return [forma(o.nome or "FIO CONTÍNUO", [{"closed": False, "knots": ks}], o.cor,
                  traco(o.cor, o.espessura, dashes=par(o.tracejado) if o.tracejado else None))]


def chamada(o):
    px, py = par(o.ponto); tx, ty = par(o.ate); sg = 1 if tx >= px else -1; r = o.raio; nm = o.nome or "CHAMADA"
    kx = tx - sg * min(abs(tx - px) * 0.5, 90)
    dx, dy = kx - px, ty - py; d = math.hypot(dx, dy) or 1
    ini = [px + dx / d * r * 2.2, py + dy / d * r * 2.2]
    out = [forma(nm + " · ponto", [{"closed": True, "knots": elipse_knots(px, py, r, r)}], o.cor),
           forma(nm + " · aro", [{"closed": True, "knots": elipse_knots(px, py, r * 2, r * 2)}], o.cor, traco(o.cor, max(1.5, r * 0.3))),
           forma(nm + " · linha", [{"closed": False, "knots": [{"anchor": ini}, {"anchor": [kx, ty]}, {"anchor": [tx, ty]}]}], o.cor,
                 traco(o.cor, max(1.5, r * 0.3)))]
    if o.titulo:
        fx = tx + sg * 14; al = None if sg > 0 else "right"
        _, cap = medida(o.titulo, o.fonte, o.corpo)
        out.append(texto(o.titulo, fx, ty + cap / 2, o.fonte, o.corpo, o.cor, nm + " · título", al))
        if o.sub:
            _, cap2 = medida(o.sub, o.fonte_sub or o.fonte, o.corpo_sub)
            out.append(texto(o.sub, fx, ty + cap / 2 + o.corpo_sub * 1.45, o.fonte_sub or o.fonte, o.corpo_sub, o.cor_sub or o.cor,
                             nm + " · subtítulo", al))
    return out


def cantos(o):
    x, y, w, h = par(o.caixa); t = o.tam
    subs = [[[x, y + t], [x, y], [x + t, y]], [[x + w, y + h - t], [x + w, y + h], [x + w - t, y + h]]]
    if o.todos: subs += [[[x + w - t, y], [x + w, y], [x + w, y + t]], [[x + t, y + h], [x, y + h], [x, y + h - t]]]
    return [forma(o.nome or "CANTOS DE VISOR", [{"closed": False, "knots": [{"anchor": p} for p in s]} for s in subs], o.cor,
                  traco(o.cor, o.espessura, cap="square"))]


def plano(o):
    L, H, x0 = o.lamina, o.altura, o.x0; cx = x0 + (o.cx if o.cx > 2 else o.cx * L); rx = o.rx if o.rx > 2 else o.rx * L; ry = o.ry
    cy = H - o.entra + ry if o.lado == "baixo" else o.entra - ry
    ret = [{"anchor": [x0, 0]}, {"anchor": [x0 + L, 0]}, {"anchor": [x0 + L, H]}, {"anchor": [x0, H]}]
    return [{"id": "shape.create", "params": {"kind": "path", "name": o.nome or "PLANO CURVO", "fill": o.cor, "path": {"subpaths": [
        {"closed": True, "op": "combine", "knots": ret}, {"closed": True, "op": "intersect", "knots": elipse_knots(cx, cy, rx, ry)}]}}}]


def grade(o):
    x, y, w, h = par(o.caixa); subs = []
    for i in range(o.colunas + 1):
        xx = x + w * i / o.colunas; subs.append({"closed": False, "knots": [{"anchor": [xx, y]}, {"anchor": [xx, y + h]}]})
    for j in range(o.linhas + 1):
        yy = y + h * j / o.linhas; subs.append({"closed": False, "knots": [{"anchor": [x, yy]}, {"anchor": [x + w, yy]}]})
    return [forma(o.nome or "GRADE", subs, o.cor, traco(o.cor, o.espessura, cap="butt"))]


def pontos(o):
    x, y, w, h = par(o.caixa); p = o.passo; d = 2 * o.raio; subs = []; n = int(h // p) + 1
    for j in range(n):
        yy = y + j * p; subs.append({"closed": False, "knots": [{"anchor": [x, yy]}, {"anchor": [x + (w // p) * p + 0.01, yy]}]})
    return [forma(o.nome or "PONTOS", subs, o.cor, traco(o.cor, d, dashes=[0.001, p / d]))]


def tabela(o):
    out = []; ps = o.fonte; pl = o.fonte_leg or o.fonte; nm = o.nome or "TABELA"
    linhas = [l.split("|", 1) for l in o.linhas.split(";") if l.strip()]
    larg = max(medida(n.strip(), ps, o.corpo)[0] for n, _ in linhas)
    if o.col < o.x + larg + 32:  # a legenda nunca encosta no número mais largo
        sys.stderr.write("tabela: --col %g encostava no número mais largo; usei %g\n" % (o.col, o.x + larg + 32)); o.col = o.x + larg + 32
    for i, (num, leg) in enumerate(linhas):
        topo = o.y + i * o.passo; _, cap = medida(num, ps, o.corpo); _, capl = medida(leg, pl, o.corpo_leg)
        out.append(texto(num.strip(), o.x, topo + cap, ps, o.corpo, o.cor, "%s %d · número" % (nm, i + 1)))
        out.append({"id": "type.create", "params": {"text": leg.strip(), "box": [o.col, topo, o.largura_leg, o.passo],
                    "font": pl, "size": o.corpo_leg, "color": o.cor_leg or o.cor, "name": "%s %d · legenda" % (nm, i + 1)}})
        if o.divisoria and i > 0:
            yy = topo - (o.passo - cap) / 2
            out.append(forma("%s divisória %d" % (nm, i), [{"closed": False, "knots": [{"anchor": [o.x, yy]}, {"anchor": [o.col + o.largura_leg, yy]}]}],
                             o.divisoria, traco(o.divisoria, 1.5, cap="butt")))
    return out


def conexao(o):
    l, t, r, b = par(o.de); px, py = par(o.para); cx, cy = (l + r) / 2, (t + b) / 2; nm = o.nome or "CONEXÃO"
    eixo = o.eixo if o.eixo != "auto" else ("h" if abs(px - cx) >= abs(py - cy) else "v")
    if eixo == "h":
        s = [r if px > cx else l, cy]; m = (px - s[0]) * 0.5; c1, c2 = [s[0] + m, s[1]], [px - m, py]
    else:
        s = [cx, b if py > cy else t]; m = (py - s[1]) * 0.5; c1, c2 = [s[0], s[1] + m], [px, py - m]
    out = [forma(nm, [{"closed": False, "knots": [{"anchor": s, "out": c1}, {"anchor": [px, py], "in": c2}]}], o.cor, traco(o.cor, o.espessura)),
           forma(nm + " · ponta", [{"closed": True, "knots": elipse_knots(px, py, o.espessura * 2, o.espessura * 2)}], o.cor)]
    if o.destaque:
        f = o.folga
        out.insert(0, {"id": "shape.create", "params": {"kind": "roundedRect", "rect": [l - f, t - f, r - l + 2 * f, b - t + 2 * f], "radii": f,
                       "fill": None, "stroke": traco(o.cor, o.espessura), "name": nm + " · destaque"}})
    return out


def selo(o):
    cx, cy = par(o.centro); R = o.raio; nm = o.nome or "SELO"
    out = [{"id": "shape.create", "params": {"kind": "star", "rect": [cx - R, cy - R, 2 * R, 2 * R], "sides": o.pontas, "starRatio": o.interno,
                                             "fill": o.cor, "name": nm}}]
    if o.rot: out.append({"id": "edit.transform", "params": {"rotate": o.rot}})
    if o.textos:
        ls = [t for t in o.textos.split("|")]; _, cap = medida(ls[0], o.fonte, o.corpo); passo = o.corpo * o.entrelinha
        b0 = cy - (len(ls) - 1) * passo / 2 + cap / 2
        for i, t in enumerate(ls):
            out.append(texto(t, cx, b0 + i * passo, o.fonte, o.corpo, o.cor_texto or "#ffffff", "%s · texto %d" % (nm, i + 1), "center"))
    return out


def pilulas(o):
    itens = [t.strip() for t in o.itens.split("|") if t.strip()]; h = o.altura; pad = h * 0.5; x, y = o.x, o.y; out = []
    for i, t in enumerate(itens):
        tw, cap = medida(t, o.fonte, o.corpo); w = tw + 2 * pad
        if x > o.x and x + w > o.x + o.largura_max: x, y = o.x, y + h + o.gap
        p = {"kind": "roundedRect", "rect": [x, y, w, h], "radii": h / 2, "name": "%s %d" % (o.nome or "PÍLULA", i + 1)}
        if o.cheia: p["fill"] = o.cor
        else: p.update({"fill": None, "stroke": traco(o.cor, o.espessura, cap="butt")})
        out.append({"id": "shape.create", "params": p})
        ct = o.cor_texto or ("#ffffff" if o.cheia else o.cor)  # cheia: texto claro sobre a cor; contorno: texto na cor do contorno
        out.append(texto(t, x + pad, y + h / 2 + cap / 2, o.fonte, o.corpo, ct, "%s %d · texto" % (o.nome or "PÍLULA", i + 1)))
        x += w + o.gap
    return out


def medir(o):
    if o.largura_alvo:
        w1, _ = medida(o.texto, o.fonte, 100); c = 100 * o.largura_alvo / w1; w, cap = medida(o.texto, o.fonte, c)
        return {"corpo": round(c, 1), "largura": round(w, 1), "maiuscula": cap}
    w, cap = medida(o.texto, o.fonte, o.corpo)
    return {"corpo": o.corpo, "largura": round(w, 1), "maiuscula": cap}


def horizonte(o):
    x, y, w, h = par(o.caixa); H = o.linha; B = y + h; L, R = x, x + w
    vx = x + w / 2 if o.fuga is None else o.fuga; nm = o.nome or "HORIZONTE"
    if not (y < H < B): sys.exit("horizonte: --linha precisa ficar dentro da caixa (entre o topo e a base)")
    subs = [
        {"closed": False, "knots": [{"anchor": [L, H]}, {"anchor": [R, H]}]}]
    n = o.raios
    for i in range(n + 1):
        xb = (L - w) + 3 * w * i / n  # pés espalhados além da caixa: os raios laterais saem pelas bordas
        t = 1.0; xe = xb
        if xb < L: t = (L - vx) / (xb - vx); xe = L
        elif xb > R: t = (R - vx) / (xb - vx); xe = R
        ye = H + (B - H) * t
        if ye - H < 2: continue
        x0r, y0r = vx, H
        if not (L <= vx <= R):  # fuga fora da lâmina: o raio só começa onde entra nela
            borda = R if vx > R else L
            if (xe - vx) == 0 or not (min(vx, xe) <= borda <= max(vx, xe)): continue
            u = (borda - vx) / (xe - vx); x0r, y0r = borda, H + (ye - H) * u
        subs.append({"closed": False, "knots": [{"anchor": [x0r, y0r]}, {"anchor": [xe, ye]}]})
    for k in range(o.faixas):
        yy = H + (B - H) / (1 + k * 0.6)
        if yy - H < 4: break
        subs.append({"closed": False, "knots": [{"anchor": [L, yy]}, {"anchor": [R, yy]}]})
    out = []
    if o.chao:
        out.append({"id": "shape.create", "params": {"kind": "rect", "rect": [L, H, w, B - H], "fill": o.chao, "name": nm + " · chão"}})
    out.append(forma(nm, subs, o.cor, traco(o.cor, o.espessura, cap="butt")))
    return out


def lum(h):
    h = h.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def razao(a, b):
    a, b = max(a, b), min(a, b); return (a + 0.05) / (b + 0.05)


def ajustar(cor, lf, alvo):
    """tom da mesma cor (misturando com preto ou branco) mais próximo do original que atinge o alvo."""
    h = cor.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h; rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    melhor = None
    for alvo_cor in (0, 255):
        for k in range(0, 101):
            m = [round(v + (alvo_cor - v) * k / 100) for v in rgb]; hx = "#%02x%02x%02x" % tuple(m)
            if razao(lum(hx), lf) >= alvo:
                if melhor is None or k < melhor[0]: melhor = (k, hx)
                break
    # misturar mais de 60% já não é "a cor da marca": melhor admitir que não há tom próximo que passe
    return melhor[1] if melhor and melhor[0] <= 60 else "nenhum tom próximo passa: troque a cor do texto ou mexa no fundo"


def contraste(o):
    lt = lum(o.texto_cor); res = {"texto": o.texto_cor}
    if o.png:
        from PIL import Image
        im = Image.open(o.png).convert("RGB")
        x, y, w, h = [int(v) for v in par(o.caixa)]
        cx0, cy0, cx1, cy1 = max(0, x), max(0, y), min(im.width, x + w), min(im.height, y + h)  # fora da prova não conta (viraria preto)
        if cx1 <= cx0 or cy1 <= cy0: sys.exit("contraste: --caixa fora da prova %dx%d" % im.size)
        im = im.crop((cx0, cy0, cx1, cy1)); im.thumbnail((200, 200))
        px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
        hx = o.texto_cor.lstrip("#"); hx = "".join(c * 2 for c in hx) if len(hx) == 3 else hx; tc = [int(hx[i:i + 2], 16) for i in (0, 2, 4)]
        dist = lambda p: sum(abs(a - b) for a, b in zip(p, tc))
        med = sorted(px, key=dist)[len(px) // 2]  # cor típica do fundo
        corte = max(45, dist(med) * 0.5)  # tira o texto e a borda suavizada dele (mistura texto↔fundo)
        fundo = [p for p in px if dist(p) > corte]
        tirado = 1 - len(fundo) / len(px); res["pixels_do_texto_descartados"] = "%d%%" % round(100 * tirado)
        if tirado > 0.12:
            res["aviso"] = "muito pixel parecido com o texto: meça uma prova SEM o texto (camada oculta); o fundo pode estar perto da cor do texto"
        pares = sorted((razao(lt, l), l) for l in (lum("#%02x%02x%02x" % p) for p in (fundo or px)))
        r, lf = pares[len(pares) // 10]  # pior caso = 10% dos pixels do fundo com menos contraste (e a luminância deles)
        res.update({"fundo_medio_lum": round(sum(l for _, l in pares) / len(pares), 3), "contraste_mediano": round(pares[len(pares) // 2][0], 2),
                    "contraste_pior_10pct": round(r, 2)})
    else:
        lf = lum(o.fundo); r = razao(lt, lf); res["fundo"] = o.fundo; res["contraste"] = round(r, 2)
    res["passa_texto_corrido_4.5"] = r >= 4.5; res["passa_titulo_3"] = r >= 3
    if r < 4.5:
        res["alternativa"] = "branco" if razao(1, lf) >= razao(0, lf) else "preto (#111)"
        if o.cor: res["tom_da_marca_4.5"] = ajustar(o.cor, lf, 4.5); res["tom_da_marca_3"] = ajustar(o.cor, lf, 3)
        if o.png: res["ou"] = "escurecer/clarear o fundo sob o texto (degradê, Tela/Multiplicar local) até o pior caso passar"
    return res


def arred(v):
    if isinstance(v, float): return round(v, 1) if abs(v) >= 10 else round(v, 4)
    if isinstance(v, list): return [arred(x) for x in v]
    if isinstance(v, dict): return {k: arred(x) for k, x in v.items()}
    return v


def main():
    ap = argparse.ArgumentParser(description="formas vetoriais medidas para o PhotoCraft (veja o topo do arquivo)")
    TIPOS = ["setores", "arco", "linha", "barras", "pilula", "chevron", "celular", "fio", "chamada", "cantos", "plano", "grade",
             "pontos", "tabela", "conexao", "selo", "pilulas", "medir", "contraste", "horizonte"]
    ap.add_argument("tipo", choices=TIPOS)
    A = ap.add_argument
    A("--centro"); A("--raio", type=float, default=0); A("--partes")
    A("--cores", default="#000000"); A("--miolo", type=float, default=0); A("--gap", type=float, default=None)
    A("--rot", type=float, default=0); A("--de"); A("--ate")
    A("--espessura", type=float, default=None); A("--cor", default="#000000"); A("--ponta", default="round")
    A("--pontos"); A("--suave", action="store_true"); A("--tracejado")
    A("--base", type=float); A("--x", type=float); A("--y", type=float); A("--largura", dest="largura_alvo", type=float)
    A("--valores"); A("--altura", type=float, default=None)
    A("--caixa"); A("--para"); A("--nome")
    A("--tela", default="#ffffff"); A("--sem-ilha", action="store_true")
    A("--alturas"); A("--lamina", type=float, default=1080); A("--x0", type=float, default=0)
    A("--ponto"); A("--titulo"); A("--sub"); A("--fonte"); A("--fonte-sub"); A("--corpo", type=float, default=None)
    A("--corpo-sub", type=float, default=19); A("--cor-sub")
    A("--tam", type=float, default=46); A("--todos", action="store_true")
    A("--lado", default="baixo"); A("--entra", type=float, default=360); A("--cx", type=float, default=0.6)
    A("--rx", type=float, default=0.95); A("--ry", type=float, default=520)
    A("--colunas", type=int, default=6); A("--linhas")
    A("--passo", type=float, default=None)
    A("--col", type=float, default=420); A("--largura-leg", type=float, default=520); A("--fonte-leg")
    A("--corpo-leg", type=float, default=26); A("--cor-leg"); A("--divisoria")
    A("--eixo", default="auto"); A("--destaque", action="store_true"); A("--folga", type=float, default=10)
    A("--pontas", type=int, default=16); A("--interno", type=float, default=0.84); A("--textos"); A("--cor-texto")
    A("--entrelinha", type=float, default=1.05)
    A("--itens"); A("--largura-max", type=float, default=920); A("--cheia", action="store_true")
    A("--linha", type=float); A("--fuga", type=float); A("--raios", type=int, default=16); A("--faixas", type=int, default=9); A("--chao")
    A("--texto"); A("--texto-cor"); A("--fundo"); A("--png")
    A("--largura-barra", dest="largura", type=float, default=120)
    o = saida.negativos(ap).parse_args()
    t = o.tipo
    # padrões por tipo (a mesma opção serve a peças diferentes)
    o.largura = o.largura if t != "barras" or o.largura_alvo is None else o.largura_alvo
    o.gap = o.gap if o.gap is not None else {"barras": 40, "pilulas": 14}.get(t, 0)
    o.espessura = o.espessura if o.espessura is not None else {"fio": 3, "cantos": 3, "grade": 1, "conexao": 3, "pilulas": 2, "horizonte": 1.5, "chevron": 34}.get(t, 6)
    o.altura = o.altura if o.altura is not None else {"plano": 1350, "pilulas": 64, "chevron": 110}.get(t, 100)
    o.corpo = o.corpo if o.corpo is not None else {"chamada": 21, "tabela": 110, "selo": 40, "pilulas": 26}.get(t, 100)
    o.passo = o.passo if o.passo is not None else {"pontos": 24, "tabela": 170}.get(t, 24)
    o.para = o.para or "cima"
    if t == "pontos": o.raio = o.raio or 2.5
    if t == "chamada": o.raio = o.raio or 7
    if t == "selo": o.raio = o.raio or 130
    if t == "grade": o.linhas = int(o.linhas or 8)
    if t == "barras" and (o.base is None or o.x is None or not o.valores): sys.exit("barras: --base, --x e --valores")
    need = {"setores": ["centro", "partes"], "arco": ["centro"], "linha": ["pontos"], "pilula": ["caixa"], "chevron": ["centro"],
            "celular": ["caixa"], "fio": ["alturas"], "chamada": ["ponto", "ate"], "cantos": ["caixa"], "grade": ["caixa"],
            "pontos": ["caixa"], "tabela": ["x", "y", "linhas", "fonte"], "conexao": ["de", "para"], "selo": ["centro"],
            "pilulas": ["x", "y", "itens", "fonte"], "medir": ["texto", "fonte"], "contraste": ["texto_cor"], "horizonte": ["caixa", "linha"]}
    for k in need.get(t, []):
        if getattr(o, k) in (None, ""): sys.exit("%s: falta --%s" % (t, k))
    if t == "chamada" and o.titulo and not o.fonte: sys.exit("chamada com --titulo pede --fonte")
    if t == "selo" and o.textos and not o.fonte: sys.exit("selo com --textos pede --fonte")
    if t == "arco": o.de, o.ate = float(o.de or 0), float(o.ate or 270)
    if t == "contraste" and not (o.fundo or (o.png and o.caixa)): sys.exit("contraste: --fundo ou --png com --caixa")
    if t == "contraste" and o.cor == "#000000": o.cor = None
    if t == "pontos": t = "pontos_"
    if t in ("setores", "arco") and o.raio <= 0: sys.exit("--raio maior que zero")
    fn = {"pontos_": pontos, "linha": linha}.get(t) or globals()[t]
    print(json.dumps(arred(fn(o)), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
