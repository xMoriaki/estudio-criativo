"""Integrar um recorte (pessoa, mão, objeto) à foto de fundo: mede os dois e gera os passos NÃO destrutivos do PhotoCraft.

  python tools/integrar.py --fundo prova_sem_recorte.png --objeto recorte.png --centro 1620,760 --escala 60 --camada 420
                           [--forca 0.6 --luz auto|graus --contato --sem-borda]

  --fundo    prova exportada do documento SEM o recorte (doc_save .png), no tamanho do documento
  --objeto   o PNG recortado (com transparência), o mesmo que foi colocado
  --centro / --escala   como foi colocado (doc_place center/scale) — a conta usa isso para achar a área do fundo
  --camada   id da camada do recorte no PhotoCraft (os ajustes nascem recortados nela)

O que sai (tudo editável, em camadas de ajuste recortadas e estilo de camada):
  1. Curvas: o preto e o branco do recorte (luminância, igual nos 3 canais) andam em direção aos da cena em volta, e o meio
     de cada canal recebe a dominante de cor da luz da cena (--forca 0 = nada, 1 = igual). A cor própria do objeto fica.
  2. Matiz/Saturação: se o recorte estiver mais saturado que a cena, baixa a diferença.
  3. Contraluz (borda de luz): estilo Sombra interna em Tela, na cor das altas luzes da cena, vindo do lado da luz.
     A direção da luz é estimada pelo lado mais claro do fundo em volta (ou --luz em graus: 0 = da direita, 90 = de cima).
  4. --contato: sombra de contato (elipse desfocada em Multiplicar) sob a base do recorte, ATRÁS dele. Só quando ele
     encosta numa superfície; objeto segurado ou flutuando não tem.
Cuidado do PhotoCraft: o que é colocado acima de uma camada de ajuste recortada entra no grupo de recorte dela (some fora
da base); e soltar uma base depois solta os ajustes presos nela. Por isso o 1º passo já solta o recorte.
Rodar de novo na mesma camada empilha ajustes repetidos: apague as camadas "INTEGRAR" antes. O contraluz SUBSTITUI o estilo
da camada do recorte (use --sem-borda se ela já tiver estilo que deva ficar).
Depois: olhe a prévia; ajuste a opacidade das camadas "INTEGRAR" (é o controle fino). Imagem de IA nunca como paciente real.
"""
import argparse, colorsys, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida

from PIL import Image


def par(s):
    return [float(v) for v in s.split(",")]


def pct(vals, p):
    v = sorted(vals); return v[min(len(v) - 1, max(0, int(p * (len(v) - 1))))]


def lum(p):
    return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]


def pixels(im):
    return list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())


def main():
    ap = argparse.ArgumentParser(description="integrar recorte ao fundo (veja o topo do arquivo)")
    ap.add_argument("--fundo", required=True); ap.add_argument("--objeto", required=True)
    ap.add_argument("--centro", required=True); ap.add_argument("--escala", type=float, default=100)
    ap.add_argument("--camada", type=int, required=True); ap.add_argument("--forca", type=float, default=0.6)
    ap.add_argument("--luz", default="auto"); ap.add_argument("--contato", action="store_true"); ap.add_argument("--sem-borda", action="store_true")
    o = saida.negativos(ap).parse_args()

    fundo = Image.open(o.fundo).convert("RGB"); obj = Image.open(o.objeto).convert("RGBA")
    s = o.escala / 100; w, h = obj.width * s, obj.height * s; cx, cy = par(o.centro)
    x0, y0 = cx - w / 2, cy - h / 2
    alfa = obj.getchannel("A"); bb = alfa.point(lambda v: 255 if v > 128 else 0).getbbox() or alfa.point(lambda v: 255 if v > 60 else 0).getbbox()
    if not bb: sys.exit("o recorte é quase todo transparente: não dá para medir a cor dele")
    # caixa real do recorte no documento
    L, T, R, B = x0 + bb[0] * s, y0 + bb[1] * s, x0 + bb[2] * s, y0 + bb[3] * s
    # pixels do recorte (opacos)
    pq = obj.copy(); pq.thumbnail((240, 240)); v = pixels(pq); op = [p[:3] for p in v if p[3] > 200] or [p[:3] for p in v if p[3] > 60]   # vidro e véu: usa o que houver
    if not op: sys.exit("o recorte é quase todo transparente: não dá para medir a cor dele")
    # fundo em volta: a caixa aumentada 35%, recortada no documento
    mx, my = (R - L) * 0.35, (B - T) * 0.35
    area = [max(0, int(L - mx)), max(0, int(T - my)), min(fundo.width, int(R + mx)), min(fundo.height, int(B + my))]
    if area[2] - area[0] < 2 or area[3] - area[1] < 2: sys.exit("com esse --centro e --escala o recorte fica fora da prova %dx%d" % fundo.size)
    fz = fundo.crop(area); fz.thumbnail((240, 240)); fp = pixels(fz)

    # 1º passo: o recorte vira base (sem recorte). Se ficasse dentro do grupo de recorte de outra camada, soltá-lo DEPOIS
    # soltaria também os ajustes presos nele (mania do PhotoCraft)
    passos = [{"id": "layer.setProps", "params": {"layers": [o.camada], "clipped": False}},
              {"id": "layer.select", "params": {"layer": o.camada}}]
    # 0. sombra de contato ANTES dos ajustes: criada depois, nasceria entre o objeto e os ajustes presos nele, e soltá-la
    #    prenderia os ajustes nela
    if o.contato:
        larg = (R - L) * 0.8; alt = max(10, larg * 0.09)
        passos += [{"id": "layer.select", "params": {"layer": o.camada}},
                   {"id": "shape.create", "params": {"kind": "ellipse", "rect": [round((L + R) / 2 - larg / 2), round(B - alt * 0.6), round(larg), round(alt)],
                                                     "fill": "#000000", "name": "INTEGRAR sombra de contato"}},
                   {"id": "layer.smartObjects.convertToSmartObject", "params": {}},
                   {"id": "filter.blur.gaussianBlur", "params": {"radius": round(alt * 0.45, 1)}},
                   {"id": "layer.setProps", "params": {"blend": "Multiply", "opacity": 0.55, "clipped": False}},
                   # nasce acima da ativa (às vezes dentro de um grupo de recorte): vai para logo abaixo do objeto, sem recorte
                   {"id": "layer.moveTo", "params": {"target": o.camada, "position": "below"}},
                   {"id": "layer.setProps", "params": {"clipped": False}}]
    passos.append({"id": "layer.select", "params": {"layer": o.camada}})
    # 1. curvas por canal
    mo = [sum(p[c] for p in op) / len(op) for c in range(3)]; mf = [sum(p[c] for p in fp) / len(fp) for c in range(3)]
    lo, lf = lum(mo), lum(mf)
    # contraste: o preto e o branco (luminância) do recorte vão em direção aos da cena; a inclinação fica entre 0,6 e 1,1
    # (recorte de IA costuma vir duro demais: comprimir pode muito, esticar quase nada). Igual nos 3 canais: não muda a cor.
    ol = [lum(p) for p in op]; fl = [lum(p) for p in fp]
    p2, p98 = pct(ol, 0.02), pct(ol, 0.98)
    y0 = p2 + o.forca * (pct(fl, 0.02) - p2); y1 = p98 + o.forca * (pct(fl, 0.98) - p98)
    k = max(0.6, min(1.1, (y1 - y0) / max(1, p98 - p2))); f = lambda x: y0 + (x - p2) * k
    curvas = {"points": [[0, round(max(0, min(255, f(0))))], [255, round(max(0, min(255, f(255))))]]}
    # cor: o meio de cada canal recebe a dominante da luz da cena (diferença de dominante cena − recorte), no máximo ±25
    for c, nome in enumerate(("red", "green", "blue")):
        tom = max(-25, min(25, o.forca * 0.6 * ((mf[c] - lf) - (mo[c] - lo))))
        curvas[nome] = [[0, 0], [128, round(128 + tom)], [255, 255]]
    passos.append({"id": "layer.newAdjustmentLayer.curves", "params": {**curvas, "clipToPrevious": True, "name": "INTEGRAR cor e contraste"}})
    # 2. saturação
    sat = lambda ps: sum(colorsys.rgb_to_hsv(*[v / 255 for v in p])[1] for p in ps) / len(ps)
    so, sf = sat(op), sat(fp)
    if so > sf + 0.06:
        passos.append({"id": "layer.newAdjustmentLayer.hueSaturation",
                       "params": {"saturation": -round(min(60, (so - sf) * 100 * o.forca * 1.2)), "clipToPrevious": True, "name": "INTEGRAR saturação"}})
    # 3. contraluz
    if o.luz == "auto":  # metades da vizinhança larga (1x o tamanho do recorte em volta): o lado mais claro é o da luz
        ax, ay = (R - L), (B - T)
        viz = fundo.crop((max(0, int(L - ax)), max(0, int(T - ay)), min(fundo.width, int(R + ax)), min(fundo.height, int(B + ay))))
        viz.thumbnail((200, 200)); vw, vh = viz.size; vp = pixels(viz)
        med = lambda f: sum(lum(p) for i, p in enumerate(vp) if f(i % vw, i // vw)) / max(1, sum(1 for i in range(len(vp)) if f(i % vw, i // vw)))
        dx = med(lambda x, y: x >= vw / 2) - med(lambda x, y: x < vw / 2); dy = med(lambda x, y: y < vh / 2) - med(lambda x, y: y >= vh / 2)
        ang = round(math.degrees(math.atan2(dy, dx))) % 360 if abs(dx) + abs(dy) > 3 else 90
        sys.stderr.write("luz estimada em %d° (0 = da direita, 90 = de cima, 180 = da esquerda): CONFIRA olhando a foto e passe --luz se errar\n" % ang)
    else:
        ang = int(float(o.luz))
    claros = sorted(fp, key=lum)[-max(1, len(fp) // 20):]
    cor_luz = "#%02x%02x%02x" % tuple(round(sum(p[c] for p in claros) / len(claros)) for c in range(3))
    if not o.sem_borda:
        tam = max(4, round(min(R - L, B - T) * 0.025))
        passos += [{"id": "layer.select", "params": {"layer": o.camada}},
                   {"id": "layer.layerStyle.replace", "params": {"layer": o.camada, "effects": [
                       {"kind": "innerShadow", "params": {"color": cor_luz, "blend": "screen", "opacity": 55, "angle": ang, "useGlobalLight": False,
                                                          "distance": max(2, tam // 2), "choke": 0, "size": tam}}]}}]
    info = {"luz_graus": ang, "cor_da_luz": cor_luz, "saturacao_recorte": round(so, 2), "saturacao_fundo": round(sf, 2),
            "caixa_recorte": [round(L), round(T), round(R), round(B)]}
    sys.stderr.write(json.dumps(info, ensure_ascii=False) + "\n")
    print(json.dumps(passos, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
