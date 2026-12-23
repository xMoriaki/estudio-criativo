"""Acerta no PSD o que o Photoshop entende diferente do PhotoCraft: quebra de linha dos parágrafos e formas de traço aberto.

Uso:  python tools/linhas.py <arquivo.psd> -o <novo.psd>      (o original é lido, nunca alterado)
O PhotoCraft quebra linha a linha mas não escreve isso no arquivo; sem a informação, o Photoshop usa "todas as linhas", que mexe nos espaços e
desce ou sobe palavras (22/12/2026: 7 das 9 entregas mudavam). O pcserve.py já faz isto em todo PSD que grava; use aqui em PSD antigo ou feito pelo MCP.
Forma com vários traços abertos (cantos de visor): o Photoshop soma os pedaços e FECHA cada um, e o canto vira triângulo. Aqui eles são marcados como
partes do mesmo desenho, e ficam abertos.
Troca só espaço em branco dos dados de texto pela chave /EveryLineComposer false: o arquivo fica do MESMO tamanho e nenhuma outra parte muda.
"""
import argparse, os, re, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida  # noqa: F401

CHAVE = b"/EveryLineComposer false"
FOLHA = re.compile(rb"/AutoHyphenate (?:true|false)\s+/AutoLeading [\d.]+\s+/LeadingType 0\s+>>\s+>>")      # fim das propriedades de cada parágrafo


def trocar(d):
    """(bytes novos do mesmo tamanho, parágrafos marcados, parágrafos sem espaço para marcar)"""
    n = [0, 0]
    def um(m):
        a = m.group(0); h, l = re.match(rb"/AutoHyphenate (\w+)\s+/AutoLeading ([\d.]+)", a).groups()
        for novo in (b"/AutoHyphenate " + h + b"\n/AutoLeading " + l + b"\n/LeadingType 0\n" + CHAVE + b"\n>>\n>>",
                     b"/AutoHyphenate " + h + b"\n/AutoLeading " + l + b"\n" + CHAVE + b"\n>>\n>>"):      # LeadingType 0 é o padrão
            if len(novo) <= len(a):
                n[0] += 1; i = len(novo) - 5; return novo[:i] + b" " * (len(a) - len(novo)) + novo[i:]
        n[1] += 1; return a
    return FOLHA.sub(um, d), n[0], n[1]


def blocos(d, chave):
    """(posição, tamanho) do bloco `chave` em cada camada do PSD."""
    u = lambda o: struct.unpack_from(">I", d, o)[0]; o = 26
    for _ in range(2): o += 4 + u(o)
    if not u(o) or not u(o + 4): return
    o += 8; n = abs(struct.unpack_from(">h", d, o)[0]); o += 2
    for _ in range(n):
        o += 18 + 6 * struct.unpack_from(">H", d, o + 16)[0] + 12; fim = o + 4 + u(o); q = o + 4; q += 4 + u(q); q += 4 + u(q); q += (d[q] + 4) // 4 * 4; o = fim
        while q < fim - 11:
            if d[q:q + 4] not in (b"8BIM", b"8B64"): q += 1; continue
            if d[q + 4:q + 8] == chave: yield q + 12, u(q + 8)
            q += 12 + u(q + 8)


def abertos(d):
    """marca os traços abertos de uma mesma forma como um desenho só. (bytes, formas acertadas)"""
    d = bytearray(d); n = 0; achados = [x for c in (b"vmsk", b"vsms") for x in blocos(bytes(d), c)]
    for a, l in achados:
        subs = [(o, struct.unpack_from(">H", d, o)[0]) for o in range(a + 8, a + 8 + (l - 8) // 26 * 26, 26) if struct.unpack_from(">H", d, o)[0] in (0, 3)]
        if len(subs) > 1 and all(t == 3 for _, t in subs) and any(d[o + 4:o + 6] == b"\0\1" for o, _ in subs[1:]):
            n += 1
            for o, _ in subs[1:]: d[o + 4:o + 6] = b"\xff\xff"
    return bytes(d), n


def gravar(origem, destino=None):
    """destino None = no próprio arquivo (só para PSD que o roteiro acabou de criar)."""
    with open(origem, "rb") as f: d = f.read()
    novo, feitos, nao = trocar(d); novo, formas = abertos(novo)
    if len(novo) != len(d): raise RuntimeError("linhas.py: o tamanho mudaria; nada foi gravado")
    if destino: shutil.copyfile(origem, saida.pasta(destino))
    if novo != d:
        tmp = (destino or origem) + ".tmp"
        with open(tmp, "wb") as f: f.write(novo)
        os.replace(tmp, destino or origem)
    return feitos, nao, b"Txt2" in d, formas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("psd"); ap.add_argument("-o", required=True); a = ap.parse_args()
    if not os.path.isfile(a.psd): sys.exit("não achei " + a.psd)
    if os.path.exists(a.o) and os.path.samefile(a.psd, a.o): sys.exit("o novo não pode ser o próprio original")
    f, n, ps, fo = gravar(a.psd, a.o); print(f"{f} parágrafo(s) em linha a linha, {fo} forma(s) de traço aberto" + (f", {n} sem espaço para marcar" if n else "") + ("; já passou pelo Photoshop (Txt2): conferir com photoshop.py" if ps else ""))


if __name__ == "__main__":
    main()
