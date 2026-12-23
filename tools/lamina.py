"""As funções que todo roteiro de carrossel repetia: texto, foto, objeto recortado, degradê, grão, grupo da lâmina, prova e faixa.

Uso num roteiro (só a CENA de cada lâmina é escrita no projeto; a cara é sempre deste caso, nunca daqui):
  import sys; sys.path.insert(0, ".../PhotoCraft/tools"); from lamina import Lamina, cabe, rodar
  def l1(s):
      s.foto("in/x/capa_original.png", "FOTO", limpa=True)              # limpa = tira a textura falsa de imagem de IA
      s.t("Título", 72, 400, "Jost-Bold", cabe("Jost-Bold", "Título", 936), "#111111", "TITULO")
      s.cx("Corpo de texto.", 72, 700, 500, 150, "Jost-Light", 34, "#111111", "CORPO", neg=("texto",), fneg="Jost-SemiBold")
  rodar({1: ("01_capa", l1), ...}, "<Cliente>_<tema>", prova="out/_rascunho/x/")
Na linha de comando do roteiro:  python monta.py 1 3     provas l1.png e l3.png, uma lâmina por processo, em paralelo
                                 python monta.py faixa   faixa.png + <Cliente>_<tema>_TODAS.psd com as guias, na pasta de prova
Depois: python tools/entregar.py. Coordenadas sempre dentro da lâmina (0–1080); o deslocamento na faixa é somado aqui.

Tamanho: rodar(..., tamanho=(1080, 1920)) para story e outros; padrão 1080×1350. Largura que não é 1080: passar --lamina ao entregar.py. Uma lâmina só = peça única.
Grão: só quando a linguagem pede (foto, filme, impresso): rodar(..., grao=(14, 0.55)). Medido em 22/12/2026: 6% a 30% mexe menos de 1 nível
em 255 (não se vê); 14% a 55% mexe 2 a 4, lê como filme e cobre o plástico da IA. Vetor, interface e peça limpa ficam sem. A camada tem o tamanho da LÂMINA: preenchimento sem forma cobre a faixa inteira e somava ~200 MB ao PSD.
"""
import functools, math, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontes, saida
from pcserve import PC, TRAB
from PIL import Image, ImageFont

LW, LH = 1080, 1350


@functools.lru_cache(None)
def _indice(): return fontes.indice()


def cabe(fonte, texto, largura, tracking=0):
    """corpo em que a tinta do texto mede `largura`, já com o tracking (milésimos, como no Photoshop)."""
    arq = _indice().get(fonte) or sys.exit(f"fonte {fonte} não instalada: python tools/fontes.py instalar <pasta>")
    b = ImageFont.truetype(arq, 400).getbbox(texto)
    return round(400 * largura / (b[2] - b[0] + 400 * tracking / 1000 * (len(texto) - 1)), 1)


def folga(txt, w, corpo, mede, sobra=0.01):
    """largura de caixa que quebra o texto no MESMO lugar no PhotoCraft e no Photoshop. A quebra igual vem do linhas.py; isto cobre a palavra que
    cabe "por um fio", porque a medida dos dois difere em 1 ou 2 px. Devolve (largura, linhas); fica o mais perto possível de w, com `sobra` dos dois lados."""
    P = txt.split(" ")
    def linhas(w):
        L = [[P[0]]]
        for p in P[1:]:
            L[-1].append(p) if mede(" ".join(L[-1] + [p])) <= w else L.append([p])
        return [" ".join(l) for l in L]
    def janela(L):      # a caixa pode ter de a até b sem mudar a quebra
        a = max(map(mede, L)); b = min([mede(l + " " + n.split(" ")[0]) for l, n in zip(L, L[1:])] or [9e9]); return a * (1 + sobra), b * (1 - sobra)
    melhor = None
    for passo in range(0, round(w * 0.25), 2):
        for q in (w + passo, w - passo):
            L = linhas(q); a, b = janela(L)
            if a <= b:
                x = min(max(w, a), b)
                if melhor is None or abs(x - w) < abs(melhor[0] - w): melhor = (round(x, 1), L)
        if melhor and passo > abs(melhor[0] - w): break
    return melhor or (w, linhas(w))


class Lamina:
    def __init__(s, pc, ox=0): s.pc, s.ox, s.ids = pc, ox, []
    def add(s, i): s.ids.append(i); return i
    def props(s, i, **k): s.pc("layer.setProps", layers=[i], **k)
    def _area(s): s.pc("select.rect", x=s.ox, y=0, width=LW, height=LH)
    def _solta(s): s.pc.tenta("select.deselect")

    def fundo(s, cor, nome="FUNDO"): return s.forma(nome, kind="rect", rect=[0, 0, LW, LH], fill=cor)

    def foto(s, arq, nome, centro=None, escala=None, limpa=False):
        """escala None = cobre a lâmina. limpa=True, só em imagem de IA: cópia com Desfoque de Superfície (filtro inteligente) que
        aparece apenas nas áreas claras (Mesclar Se). Some o desenho de 'digital' da pele, da parede e do papel; cabelo e madeira escuros
        ficam como estão. Não usar em tecido claro, concreto ou textura que é o assunto, nem em foto REAL de pessoa."""
        centro = centro or (LW / 2, LH / 2)
        if escala is None:
            w, h = Image.open(os.path.join(TRAB, arq)).size; escala = round(100 * max(LW / w, LH / h) + 0.1, 1)
        i = s.add(s.pc.colocar(arq, (s.ox + centro[0], centro[1]), escala)["layer"]); s.props(i, name=nome)
        if limpa:
            j = s.add(s.pc("layer.duplicate", layer=i, name=nome + " LIMPA")["layer"]); s.pc("layer.select", layer=j)
            s.pc("filter.blur.surfaceBlur", radius=4, threshold=16); s.pc("layer.layerStyle.blendingOptions", layer=j, blendIf={"channel": "gray", "thisLayer": [70, 130, 255, 255]})
        return i

    def objeto(s, arq, centro, escala, nome, borda=-30, toca="", giro=0, eixo=None, fora=None, tirar_verde=True):
        """imagem em fundo chapado, recortada em máscara (verde.py). toca = lados em que o objeto sangra: e, d, c, b."""
        from verde import pontos, recortar
        f = os.path.join(TRAB, arq); w, h = Image.open(f).size; e = escala / 100; X, Y = s.ox + centro[0] - w * e / 2, centro[1] - h * e / 2
        ex, ey = eixo or centro; rx, ry = s.ox + ex, ey; a = math.radians(giro)
        gp = lambda x, y: [rx + (x - rx) * math.cos(a) - (y - ry) * math.sin(a), ry + (x - rx) * math.sin(a) + (y - ry) * math.cos(a)]
        i = s.add(s.pc.colocar(arq, (s.ox + centro[0], centro[1]), escala)["layer"]); s.props(i, name=nome)
        if giro:
            s.gira(i, giro, eixo or centro)
        p = [[round(v) for v in gp(*q)] for q in pontos(f, X, Y, e, n=22)]; p = [q for q in p if s.ox + 3 <= q[0] < s.ox + LW - 3 and 3 <= q[1] < LH - 3]
        m = {k: (-40 if k in toca else 5) for k in "edcb"}; x0, x1, y0, y1 = X + m["e"], X + w * e - m["d"], Y + m["c"], Y + h * e - m["b"]
        r = recortar(s.pc, i, p, 10 ** 6, LH, borda, dentro=[gp(x0, y0), gp(x1, y0), gp(x1, y1), gp(x0, y1)],
                     fora=[[s.ox + x, y] for x, y in fora] if fora else None, tirar_verde=tirar_verde)
        if r != i:
            s.add(r)
        return i

    def _sem_enter(s, txt, nome):
        if "\n" in txt or "\r" in txt:
            raise ValueError(f"'{nome}': Enter no texto dobra a quebra no Photoshop; uma camada por linha, ou s.cx com a largura que quebra no lugar")
    def _caixa(s, r): b = r["boundsLTRB"]; return r["layer"], [b[0] - s.ox, b[1], b[2] - s.ox, b[3]]
    def t(s, txt, x, y, fonte, corpo, cor, nome, **k):
        """linha de texto. Devolve (camada, [e, c, d, b]) com a tinta medida: posicionar a próxima palavra por ela."""
        s._sem_enter(txt, nome)
        r = s.pc("type.create", text=txt, x=s.ox + x, y=y, font=fonte, size=corpo, color=cor, name=nome, **k); s.add(r["layer"]); return s._caixa(r)
    def cx(s, txt, x, y, w, h, fonte, corpo, cor, nome, neg=(), fneg=None, **k):
        """parágrafo em caixa (nunca Enter: a largura quebra a linha). neg = trechos que saem na fonte fneg."""
        s._sem_enter(txt, nome); falta = [n for n in neg if n not in txt]
        if falta:
            raise ValueError(f"'{nome}': neg pede {falta}, que não está no texto (conferir acento e maiúscula)")
        F = lambda f: ImageFont.truetype(_indice()[f], 200)
        if fonte in _indice() and not str(k.get("align", "")).startswith("justify"):
            tr = k.get("tracking", 0) * corpo / 1000; f1, f2 = F(fonte), F(fneg) if fneg in _indice() else None
            extra = sum((f2.getlength(n) - f1.getlength(n)) for n in neg) / max(1, len(txt)) if f2 else 0      # negrito é mais largo: reparte
            novo, _ = folga(txt, w, corpo, lambda t: (f1.getlength(t) + extra * len(t)) * corpo / 200 + tr * len(t))
            if abs(novo - w) >= 1:
                print(f"'{nome}': caixa de {w} para {novo:.0f} px, para quebrar igual no Photoshop"); x += {"center": (w - novo) / 2, "right": w - novo}.get(k.get("align"), 0); w = novo
        r = s.pc("type.create", text=txt, box=[s.ox + x, y, w, h], font=fonte, size=corpo, color=cor, name=nome, **k); s.add(r["layer"])
        for n in neg:
            a = txt.index(n); s.pc("type.setStyle", layer=r["layer"], range=[a, a + len(n)], font=fneg)
        return s._caixa(r)

    def forma(s, nome, **k):
        if "rect" in k:
            k["rect"] = [k["rect"][0] + s.ox, *k["rect"][1:]]
        nos = sum(len(q["knots"]) for q in (k.get("path") or {}).get("subpaths", []))
        if nos > 4000:      # passando disso o PhotoCraft recusa, ou trava com pedido muito grande
            raise ValueError(f"'{nome}': {nos} nós numa forma só (limite 4000). Dividir em camadas, ou usar s.bolas")
        return s.add(s.pc("shape.create", name=nome, **k)["layer"])
    def bolas(s, pontos, cor, nome):
        """muitos círculos editáveis: pontos = [(x, y, raio)...]. Meio-tom, dado em pontos, confete. Uma camada a cada 900."""
        def um(x, y, r):
            x += s.ox; c = .5523 * r
            return {"closed": True, "knots": [{"anchor": [round(x + a, 2), round(y + b, 2)], "in": [round(x + a - e, 2), round(y + b - f, 2)], "out": [round(x + a + e, 2), round(y + b + f, 2)], "smooth": True}
                                              for a, b, e, f in ((0, -r, c, 0), (r, 0, 0, c), (0, r, -c, 0), (-r, 0, 0, -c))]}
        P = list(pontos); return [s.forma(nome + (f" {j // 900 + 1}" if len(P) > 900 else ""), kind="path", path={"subpaths": [um(*q) for q in P[j:j + 900]]}, fill=cor) for j in range(0, len(P), 900)]
    def fio(s, x, y, w, h, cor, nome="FIO"): return s.forma(nome, kind="rect", rect=[x, y, w, h], fill=cor)
    def gira(s, i, graus, eixo): s.pc("edit.transform", layer=i, rotate=graus, reference=[s.ox + eixo[0], eixo[1]])
    def sombra(s, i, cor, op, dist, tam, ang=120, **k): s.pc("layer.layerStyle.dropShadow", layer=i, color=cor, opacity=op, angle=ang, useGlobalLight=False, distance=dist, size=tam, **k)

    def degrade(s, cor, angulo, transp, nome, modo="Multiply"):
        s._area(); i = s.pc("layer.newFillLayer.gradient", **{"from": cor, "to": cor, "angle": angulo, "stops": [[0, cor], [1, cor]], "transparency": transp})["layer"]
        s._solta(); s.props(i, name=nome, blend=modo); return s.add(i)

    def grao(s, ruido=14, opacidade=0.55):
        i = s.forma("GRAO", kind="rect", rect=[0, 0, LW, LH], fill="#808080"); s.ids.remove(i)
        i = s.pc("layer.smartObjects.convertToSmartObject")["layer"]; s.pc("filter.noise.addNoise", amount=ruido, distribution="gaussian", monochromatic=True)
        s.props(i, blend="Overlay", opacity=opacidade, name="GRAO"); return s.add(i)

    def fecha(s, nome):
        """junta tudo no grupo da lâmina, com máscara: nada vaza para a vizinha."""
        s.pc("layer.select", layers=s.ids); g = s.pc("layer.groupLayers", name=nome, mode="normal")["layer"]
        s._area(); s.pc("layer.layerMask.revealSelection"); s._solta(); return g


def montar(pc, laminas, numeros, grao=None, classe=Lamina):
    for k, n in enumerate(numeros):
        nome, cena = laminas[n]; s = classe(pc, LW * k); cena(s)
        if grao and grao[0]:
            s.grao(*grao)
        s.fecha(nome)


def rodar(laminas, entrega, prova, fundo="#ffffff", grao=None, classe=Lamina, args=None, tamanho=(1080, 1350)):
    """classe = subclasse de Lamina com o que é deste caso (assinatura, atalhos)."""
    global LW, LH; LW, LH = map(int, tamanho)
    args = sys.argv[1:] if args is None else args; N = sorted(laminas); t = time.time(); prova = prova.replace(os.sep, "/").rstrip("/") + "/"
    if args == ["faixa"]:
        if N != list(range(1, len(N) + 1)):
            sys.exit(f"lâminas {N}: a faixa pede 1..{len(N)} sem pular")
        pc = PC(600); W = LW * len(N); pc.novo(W, LH, fundo, entrega); montar(pc, laminas, N, grao, classe)
        for x in range(0, W + 1, LW): pc("view.newGuide", orientation="vertical", position=x)
        for y in (0, LH): pc("view.newGuide", orientation="horizontal", position=y)
        pc.salvar(prova + "faixa.png"); psd = f"{prova}{entrega}_TODAS.psd"; pc.salvar(psd, trocar=True); pc.fechar()
        print(f"{psd}: {os.path.getsize(os.path.join(TRAB, psd)) / 2**20:.0f} MB em {time.time() - t:.0f} s"); return
    pedidas = " ".join(args).replace(",", " ").split()
    if [a for a in pedidas if not a.isdigit() or int(a) not in laminas]:
        sys.exit(f"uso: monta.py [números | faixa]. Este carrossel tem as lâminas {N}")
    quais = list(dict.fromkeys(int(a) for a in pedidas)) or N
    if len(quais) == 1:
        n = quais[0]; pc = PC(); pc.novo(LW, LH, fundo); montar(pc, laminas, [n], grao, classe); pc.salvar(f"{prova}l{n}.png"); pc.fechar(); print("ok", n); return
    ruim = 0
    for k in range(0, len(quais), 4):              # 4 PhotoCraft por vez: mais que isso disputa memória
        for n, p in [(n, subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(sys.argv[0]), str(n)])) for n in quais[k:k + 4]]:
            if p.wait():
                ruim = 1; print("FALHOU a lâmina", n)
    print(f"{len(quais)} prova(s) em {time.time() - t:.0f} s"); sys.exit(ruim)
