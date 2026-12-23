"""QUATRO PEÇAS, QUATRO LINGUAGENS, as mesmas ferramentas: guache infantil, colagem, cartaz de duas tintas e infográfico. Textos inventados.
Serve para ver a técnica (ilustração com título girado, letras soltas uma a uma, meio-tom em vetor, 1.440 pontos) e como a linguagem muda com o assunto.
Não é ponto de partida: a próxima peça tem outro caso.
Antes: python tools/fontes.py instalar exemplos/quatro_linguagens/material/fontes_usadas
Uso, da pasta do estúdio: python exemplos/quatro_linguagens/monta.py conto|jazz|feira|ler [1 | faixa]     (sem o final: a prova; faixa: o PSD)"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "..", "tools"))
import pcserve
from lamina import cabe, rodar
D = "in/_exemplo_quatro/"


def conto(s):      # história para crianças na biblioteca: guache, noite, título torto de propósito
    G = "Grandstander-ExtraBold"; s.foto(D + "caracol_original.jpg", "ILUSTRACAO guache")
    i, b = s.t("Sábado tem", 66, 226, G, cabe(G, "Sábado tem", 930, -15), "#F8EBCF", "TITULO 1", tracking=-15); s.gira(i, -1.5, (540, 226))
    i, b = s.t("história", 72, 392, G, 158, "#F4B93A", "TITULO 2", tracking=-15); s.gira(i, -1.5, (540, 392))
    s.cx("Às 10h, na biblioteca do bairro. Traga o travesseiro.", 704, 300, 330, 190, G, 34, "#F8EBCF", "CONVITE", leading=42)


def jazz(s):      # noite de sopro na praça: colagem de papel, cada letra é um recorte empurrado pelo trompete
    R, F = "RammettoOne-Regular", "FamiljenGrotesk-Bold"; s.foto(D + "jazz_original.jpg", "COLAGEM papel")
    papel = lambda i: s.sombra(i, "#7A1F3A", 45, 5, 6, 120)
    i, b = s.t("Noite de", 430, 874, R, 116, "#141414", "TITULO 1", tracking=-20); papel(i); x = 66
    for k, (c, cor, dy, g) in enumerate(zip("sopro", ("#17348F", "#141414", "#F7EFE0", "#17348F", "#141414"), (16, 18, -6, -6, -30), (-5, 3, -4, 5, -7))):
        i, b = s.t(c, x, 1130 + dy, R, 280, cor, f"SOPRO {k + 1} {c}"); w = b[2] - b[0]
        s.pc("edit.transform", layer=i, dx=x - b[0]); s.gira(i, g, (x + w / 2, 1050)); papel(i); x += w + 15
    s.t("Sexta, 21h, no coreto da praça.", 72, 1277, F, 36, "#141414", "QUANDO"); s.t("Entrada livre", 1008, 1277, F, 36, "#141414", "ENTRADA", align="right")


def feira(s):      # feira de sábado: cartaz de rua, duas tintas que se misturam, tomate em meio-tom de vetor
    V, A = "#C9281C", "#1B2A5C"; s.fundo("#F5CF3C", "PAPEL"); tinta = lambda i: s.props(i, blend="Multiply")
    pontos = [(540 + (dx + dy % 2 * .5) * 23, 440 + dy * 20, 12.5 * max(.2, 1 - (((dx * 23) ** 2 + (dy * 20) ** 2) ** .5 / 385) ** 2.4) ** .5)
              for dy in range(-22, 23) for dx in range(-20, 21) if (dx * 23) ** 2 + (dy * 20) ** 2 < 376 ** 2]
    for i in s.bolas(pontos, "#E8442E", "TOMATE em meio-tom"): tinta(i)

    def linha(t, f, y, cor, nome, **k):      # cada linha no corpo que enche a largura
        i, b = s.t(t, 60, y, f, cabe(f, t, 960), cor, nome, **k); s.pc("edit.transform", layer=i, dx=60 - b[0]); tinta(i)
    linha("SÁBADO TEM", "Anton-Regular", 284, V, "LINHA 1"); linha("FEIRA", "AlfaSlabOne-Regular", 662, A, "LINHA 2", verticalScale=155)
    linha("PASTEL, CALDO DE CANA", "SixCaps", 884, A, "LINHA 3"); linha("E FIADO SÓ AMANHÃ", "AlfaSlabOne-Regular", 1006, V, "LINHA 4")


def ler(s):      # dez minutos de leitura num dia: o número vira imagem, um ponto por minuto
    N, L, P = "#16324F", "#F0532D", 21.5; B, M = "FamiljenGrotesk-Bold", "FamiljenGrotesk-Medium"; x0, y0 = 158, 770; s.fundo("#F3EFE6", "FUNDO")
    s.t("Seu dia tem", 68, 360, B, 104, N, "TITULO 1", tracking=-20); s.t("1.440 minutos.", 68, 468, B, 104, N, "TITULO 2", tracking=-20)
    s.t("Ler pede 10.", 68, 576, B, 104, L, "TITULO 3", tracking=-20); s.t("Cada ponto é um minuto.", 72, 660, M, 34, N, "LEGENDA"); dia, leitura = [], []
    for m in range(1440):
        a = 1260 <= m < 1270; (leitura if a else dia).append((x0 + m % 40 * P, y0 + m // 40 * P, 9.6 if a else 5.6))
    s.bolas(dia, N, "1430 MINUTOS"); s.bolas(leitura, L, "10 MINUTOS DE LEITURA")
    for h in (0, 6, 12, 18): s.t(f"{h}h", 120, y0 + h * 1.5 * P + 9, M, 30, N, f"HORA {h}", align="right")
    s.t("21h", 120, y0 + 31 * P + 11, B, 34, "#BF3512", "HORA 21", align="right")


PECAS = {"conto": (conto, {}), "jazz": (jazz, {}), "feira": (feira, {"tamanho": (1080, 1080), "grao": (14, .55)}), "ler": (ler, {"tamanho": (1080, 1920)})}
if __name__ == "__main__":
    n = sys.argv.pop(1) if len(sys.argv) > 1 and sys.argv[1] in PECAS else os.environ.get("PECA", "")
    if n not in PECAS: sys.exit(__doc__)
    os.environ["PECA"] = n      # o rodar() abre este mesmo roteiro de novo para fazer as provas em paralelo
    pcserve.material(os.path.join(AQUI, "material"), os.path.join(pcserve.TRAB, D)); rodar({1: ("01_" + n, PECAS[n][0])}, "Exemplo_" + n, f"out/_rascunho/exemplo_quatro/{n}/", **PECAS[n][1])
