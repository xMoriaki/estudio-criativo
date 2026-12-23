"""Mede imagens de referência (Pinterest, prints, peças do cliente) e monta uma prancha para a ficha de direção.

Uso:  python tools/referencia.py <imagem ou pasta> [...] -o <pasta_saida> [--cores 5]

Para cada imagem: paleta (n cores com %), luminosidade média, contraste, saturação, temperatura (quente/fria/neutra),
respiro (% da área sem detalhe, onde caberia texto), lado da massa visual (esq/centro/dir, cima/meio/baixo).
Grava <saida>/referencias.json e <saida>/prancha-referencias.jpg, e imprime um resumo + a paleta comum do conjunto.
Só descreve; quem decide a direção é o diretor de arte.
"""
import argparse, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida  # noqa: F401
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

EXTS = (".jpg", ".jpeg", ".png", ".webp")


def paleta(im, n):
    q = im.convert("RGB").resize((160, int(160 * im.height / im.width) or 1)).quantize(n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:3 * n]; cont = sorted(q.getcolors(), reverse=True); tot = sum(c for c, _ in cont)
    return [{"hex": "#%02x%02x%02x" % tuple(pal[3 * i:3 * i + 3]), "pct": round(100 * c / tot, 1)} for c, i in cont]


def medir(caminho, n):
    im = Image.open(caminho).convert("RGB"); w, h = im.size
    peq = im.resize((300, max(1, int(300 * h / w))))
    a = np.asarray(peq, float) / 255
    lum = a @ [0.2126, 0.7152, 0.0722]
    hsv = np.asarray(peq.convert("HSV"), float) / 255
    quente = float((a[..., 0] - a[..., 2]).mean())
    temp = "quente" if quente > 0.06 else "fria" if quente < -0.04 else "neutra"
    bordas = np.asarray(peq.convert("L").filter(ImageFilter.FIND_EDGES), float)
    bordas = np.asarray(Image.fromarray(bordas.astype(np.uint8)).filter(ImageFilter.BoxBlur(6)), float)
    respiro = float((bordas < 10).mean())
    terc = lambda v: [float(x.sum()) for x in np.array_split(v, 3)]
    def lado(partes, nomes):
        tot = sum(partes) + 1e-6; k = int(np.argmax(partes))
        return nomes[k] if partes[k] / tot > 0.40 else nomes[1]
    massa_x = lado(terc(bordas.sum(axis=0)), ("esquerda", "centro", "direita"))
    massa_y = lado(terc(bordas.sum(axis=1)), ("cima", "meio", "baixo"))
    return {
        "arquivo": os.path.basename(caminho), "tamanho": [w, h], "proporcao": round(w / h, 3),
        "paleta": paleta(im, n), "luminosidade": round(float(lum.mean()), 2), "contraste": round(float(lum.std()), 2),
        "saturacao": round(float(hsv[..., 1].mean()), 2), "temperatura": temp,
        "respiro_pct": round(100 * respiro), "massa": f"{massa_x} / {massa_y}",
    }


def prancha(itens, caminhos, saida):
    th, gap, faixa, txt = 420, 24, 40, 70
    larg = [int(th * i["proporcao"]) for i in itens]
    W = sum(larg) + gap * (len(itens) + 1); H = th + faixa + txt + 2 * gap
    pr = Image.new("RGB", (W, H), "#151213"); dr = ImageDraw.Draw(pr); x = gap
    for it, c, lw in zip(itens, caminhos, larg):
        pr.paste(Image.open(c).convert("RGB").resize((lw, th), Image.LANCZOS), (x, gap))
        xx = x
        for p in it["paleta"]:
            pw = max(1, round(lw * p["pct"] / 100)); dr.rectangle([xx, gap + th, xx + pw, gap + th + faixa], fill=p["hex"]); xx += pw
        y = gap + th + faixa + 6
        for linha in (it["arquivo"][:30], f"lum {it['luminosidade']}  contr {it['contraste']}  sat {it['saturacao']}",
                      f"{it['temperatura']} · respiro {it['respiro_pct']}% · massa {it['massa']}"):
            dr.text((x, y), linha, fill="#e8e0dc"); y += 20
        x += lw + gap
    pr.save(saida, quality=88)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("entradas", nargs="+"); ap.add_argument("-o", "--saida", required=True)
    ap.add_argument("--cores", type=int, default=5); a = ap.parse_args()
    cam = []
    for e in a.entradas:
        cam += sorted(f for f in glob.glob(os.path.join(e, "*")) if f.lower().endswith(EXTS)) if os.path.isdir(e) else [e]
    if not cam:
        sys.exit("nenhuma imagem encontrada")
    os.makedirs(a.saida, exist_ok=True); itens, bons = [], []
    for c in cam:      # download pela metade não derruba a prancha inteira
        try:
            itens.append(medir(c, a.cores)); bons.append(c)
        except (OSError, SyntaxError) as e:
            print("fora (não abre):", c, "-", str(e)[:80])
    cam = bons
    if not cam:
        sys.exit("nenhuma imagem abriu")
    for it in itens:
        print(f"{it['arquivo'][:40]:40} {it['temperatura']:7} lum {it['luminosidade']:.2f} contr {it['contraste']:.2f} "
              f"sat {it['saturacao']:.2f} respiro {it['respiro_pct']:3}% massa {it['massa']:16} "
              + " ".join(p["hex"] for p in it["paleta"]))
    # paleta do conjunto: quantiza a soma das imagens
    mosaico = Image.new("RGB", (200 * len(cam), 200))
    for k, c in enumerate(cam):
        mosaico.paste(Image.open(c).convert("RGB").resize((200, 200)), (200 * k, 0))
    comum = paleta(mosaico, a.cores + 1)
    print("paleta do conjunto:", " ".join(f"{p['hex']} ({p['pct']}%)" for p in comum))
    json.dump({"imagens": itens, "paleta_conjunto": comum}, open(os.path.join(a.saida, "referencias.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    lote = 6
    for k in range(0, len(itens), lote):
        nome = "prancha-referencias.jpg" if len(itens) <= lote else f"prancha-referencias-{k // lote + 1}.jpg"
        prancha(itens[k:k + lote], cam[k:k + lote], os.path.join(a.saida, nome))
    print("gravado em", a.saida)


if __name__ == "__main__":
    main()
