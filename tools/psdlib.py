"""Leitura de PSD (8 bits, RGB) sem dependências além de numpy: guias, camadas, grupos, pixels de cada camada e a imagem composta.

Feito para os PSDs em faixa que o PhotoCraft grava (uma lâmina por grupo). Usado por checkpsd, acabamento e fontes.
"""
import re, struct
import numpy as np


class Leitor:
    def __init__(self, dados):
        self.d, self.p = dados, 0

    def r(self, fmt):
        v = struct.unpack_from(">" + fmt, self.d, self.p)
        self.p += struct.calcsize(">" + fmt)
        return v if len(v) > 1 else v[0]


def _rle(buf, i, w):
    out = bytearray()
    while len(out) < w:
        n = buf[i]; i += 1
        if n < 128:
            out += buf[i:i + n + 1]; i += n + 1
        elif n > 128:
            out += bytes([buf[i]]) * (257 - n); i += 1
    return out[:w], i


def _canal(buf, comp, h, w):
    """Decodifica um canal (comp 0 = cru, 1 = RLE)."""
    if h <= 0 or w <= 0:
        return np.zeros((max(h, 0), max(w, 0)), np.uint8)
    if comp == 0:
        return np.frombuffer(buf, np.uint8, count=h * w).reshape(h, w)
    if comp == 1:
        cont = struct.unpack_from(">%dH" % h, buf, 0)
        i = 2 * h; linhas = []
        for n in cont:
            linha, _ = _rle(buf, i, w); linhas.append(np.frombuffer(bytes(linha), np.uint8)); i += n
        return np.vstack(linhas)
    return None  # zip: não usado pelo PhotoCraft


def textos_tysh(bloco):
    """Texto e nomes PostScript de fontes de um bloco TySh (busca direta nos dados do motor de texto)."""
    texto = None
    m = bloco.find(b"Txt TEXT")
    if m >= 0:
        n = struct.unpack_from(">I", bloco, m + 8)[0]
        texto = bloco[m + 12:m + 12 + 2 * n].decode("utf-16-be", "replace").rstrip("\x00")
    fontes = []
    for mm in re.finditer(rb"/Name \(\xfe\xff((?:\\.|[^)\\])*)\)", bloco, re.S):
        raw = re.sub(rb"\\(.)", rb"\1", mm.group(1))
        try:
            nome = raw.decode("utf-16-be")
        except UnicodeDecodeError:
            continue
        if nome and " " not in nome and nome not in fontes and nome not in FONTES_INTERNAS_PS:
            fontes.append(nome)
    return texto, fontes


def paragrafos_tysh(bloco):
    """(parágrafos no texto, parágrafos declarados no estilo, tipo: 'ponto' ou 'caixa').

    O PhotoCraft grava várias linhas (separadas por quebra manual) num ParagraphRun só; o Photoshop, ao abrir,
    dobra a quebra e o título "vaza". A marca do problema é: quebra manual + UM run de parágrafo só.
    (O Photoshop também grava quebras dentro de um run, mas sempre com mais de um run: não é problema.)
    Linhas vazias (quebra dobrada) não contam como parágrafo."""
    texto, _ = textos_tysh(bloco)
    partes = [x for x in (texto or "").split("\r") if x.strip()]
    i = bloco.find(b"/ParagraphRun")
    rl = re.search(rb"/RunLengthArray \[([ \d]+)\]", bloco[i:]) if i >= 0 else None
    runs = len(rl.group(1).split()) if rl else 1
    st = re.search(rb"/ShapeType (\d)", bloco)
    return len(partes), runs, ("caixa" if st and st.group(1) == b"1" else "ponto")


# Nomes que o Photoshop grava no FontSet de toda camada de texto sem que o texto use:
# caracteres invisíveis, regras de quebra (kinsoku) e a fonte padrão dele (Myriad Pro).
# Nosso workflow só usa Google Fonts, então ignorar estes não esconde fonte real.
FONTES_INTERNAS_PS = {"AdobeInvisFont", "PhotoshopKinsokuHard", "PhotoshopKinsokuSoft", "MyriadPro-Regular"}


def ler(caminho, pixels=True):
    d = open(caminho, "rb").read(); L = Leitor(d)
    sig, ver = L.r("4sH"); L.p += 6
    ch, H, W, prof, modo = L.r("HIIHH")
    if sig != b"8BPS" or prof != 8:
        raise SystemExit(f"PSD não suportado: {sig} profundidade {prof}")
    n_ = L.r("I"); L.p += n_  # modo de cor
    fim = L.p + L.r("I"); guias = []
    while L.p < fim:
        _, rid = L.r("4sH"); nl = d[L.p]; L.p += 1 + nl + ((1 + nl) % 2); sz = L.r("I")
        blk = d[L.p:L.p + sz]; L.p += sz + (sz % 2)
        if rid == 1032:
            n = struct.unpack_from(">I", blk, 12)[0]
            for k in range(n):
                loc, dirn = struct.unpack_from(">iB", blk, 16 + 5 * k)
                guias.append(("V" if dirn == 0 else "H", loc / 32))
    lm = L.r("I"); fim_lm = L.p + lm
    camadas = []
    if lm:
        L.r("I"); n = abs(L.r("h"))
        for _ in range(n):
            t, l, b, r, nc = L.r("iiiiH"); canais = [L.r("hI") for _ in range(nc)]
            _, modo_b, opac, _, flags, _ = L.r("4s4sBBBB"); ex = L.r("I"); xe = L.p + ex
            n_ = L.r("I"); mask = None  # máscara de camada: retângulo, cor padrão e flags
            if n_ >= 18:
                mt, ml, mb, mr, mdef, mflags = struct.unpack_from(">iiiiBB", d, L.p)
                mask = {"bounds": (ml, mt, mr, mb), "padrao": mdef, "desligada": bool(mflags & 2)}
            L.p += n_; n_ = L.r("I"); L.p += n_
            nl = d[L.p]; nome = d[L.p + 1:L.p + 1 + nl].decode("latin1"); L.p += ((1 + nl + 3) // 4) * 4
            c = {"nome": nome, "bounds": (l, t, r, b), "lsct": None, "texto": False, "forma": False,
                 "conteudo": None, "fontes": [], "opacidade": opac, "visivel": not (flags & 2),
                 "modo": modo_b.decode("latin1"), "canais": canais, "mascara": mask}
            while L.p < xe:
                _, chave, ln = L.r("4s4sI"); val = d[L.p:L.p + ln]
                if chave == b"luni":
                    k = struct.unpack_from(">I", val)[0]; c["nome"] = val[4:4 + 2 * k].decode("utf-16-be")
                elif chave == b"lsct":
                    c["lsct"] = struct.unpack_from(">I", val)[0]
                elif chave == b"TySh":
                    c["texto"] = True; c["conteudo"], c["fontes"] = textos_tysh(val)
                    a_, b_ = struct.unpack_from(">2d", val, 2)  # matriz do texto: girado = não medir linhas na horizontal
                    c["girado"] = abs(b_) > 0.36 * abs(a_)
                    c["paragrafos"], c["runs_paragrafo"], c["tipo_texto"] = paragrafos_tysh(val)
                elif chave in (b"vmsk", b"vsms", b"SoCo", b"GdFl"):
                    c["forma"] = True
                L.p += ln
            L.p = xe; camadas.append(c)
        # dados de imagem das camadas, na mesma ordem
        for c in camadas:
            l, t, r, b = c["bounds"]; w, h = r - l, b - t; px = {}
            for cid, tam in c["canais"]:
                comp = struct.unpack_from(">H", d, L.p)[0]
                if pixels and cid in (-1, 0, 1, 2) and tam > 2:
                    px[cid] = _canal(d[L.p + 2:L.p + tam], comp, h, w)
                elif pixels and cid == -2 and tam > 2 and c["mascara"]:
                    ml, mt, mr, mb = c["mascara"]["bounds"]
                    c["mascara"]["px"] = _canal(d[L.p + 2:L.p + tam], comp, mb - mt, mr - ml)
                L.p += tam
            c["px"] = px if pixels else None
    # árvore: camadas vêm de baixo para cima; lsct 3 abre (fim do grupo), 1/2 fecha com o nome
    grupos, pilha = [], []
    for c in camadas:
        if c["lsct"] == 3:
            pilha.append([])
        elif c["lsct"] in (1, 2):
            membros = pilha.pop() if pilha else []
            g = {"nome": c["nome"], "camadas": membros, "visivel": c["visivel"]}; grupos.append(g)
            if not c["visivel"]:  # grupo oculto esconde tudo o que está dentro
                for m in membros:
                    m["visivel"] = False
            if pilha:
                pilha[-1].extend(membros)
        else:
            c["grupo"] = None
            if pilha:
                pilha[-1].append(c)
    for g in grupos:
        for c in g["camadas"]:
            c.setdefault("grupo", g["nome"])
            if c.get("grupo") is None:
                c["grupo"] = g["nome"]
    comp = None
    if pixels:
        L.p = fim_lm; tipo = L.r("H")
        if tipo == 1:
            cont = np.frombuffer(d, ">u2", count=ch * H, offset=L.p).astype(int); L.p += 2 * ch * H
            img = np.zeros((ch, H, W), np.uint8); k = 0
            for cc in range(ch):
                for y in range(H):
                    linha, _ = _rle(d, L.p, W); img[cc, y] = np.frombuffer(bytes(linha), np.uint8)
                    L.p += cont[k]; k += 1
            comp = np.transpose(img[:3], (1, 2, 0))
        elif tipo == 0:
            img = np.frombuffer(d, np.uint8, count=ch * H * W, offset=L.p).reshape(ch, H, W)
            comp = np.transpose(img[:3], (1, 2, 0))
    return {"W": W, "H": H, "canais": ch, "guias": guias, "camadas": camadas,
            "grupos": list(reversed(grupos)), "composta": comp}


def alfa(c):
    """Cobertura visível (0–255) da camada no recorte dos seus bounds: transparência × máscara de camada.

    Com a máscara aplicada, um título "atrás do objeto" (texto mascarado) só conta onde aparece de fato."""
    px = c.get("px") or {}
    l, t, r, b = c["bounds"]
    a = px[-1] if -1 in px else np.full((b - t, r - l), 255, np.uint8)
    m = c.get("mascara")
    if m and not m["desligada"] and "px" in m and a.size:
        ml, mt, mr, mb = m["bounds"]
        cheia = np.full(a.shape, m["padrao"], np.uint8)
        x0, y0, x1, y1 = max(l, ml), max(t, mt), min(r, mr), min(b, mb)
        if x0 < x1 and y0 < y1:
            cheia[y0 - t:y1 - t, x0 - l:x1 - l] = m["px"][y0 - mt:y1 - mt, x0 - ml:x1 - ml]
        a = (a.astype(np.uint16) * cheia // 255).astype(np.uint8)
    return a
