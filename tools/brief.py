"""Brief de imagem: uma ficha de direção por imagem do carrossel, que vira prompt do gerador (Codex; reserva Nano Banana) e buscas do Pinterest.

Uso:
  python tools/brief.py modelo > in/<projeto>/brief_capa.json        (gera uma ficha em branco para preencher)
  python tools/brief.py <ficha.json>                                   (mostra prompt e buscas)
  python tools/brief.py <ficha.json> --gerar -o <pasta> [--via nano]   (gera pelo Codex, tools/codex_img.py; --via nano = reserva agy)
  python tools/brief.py <ficha.json> --pinterest -o <pasta> [-n 30]    (baixa referências com pinterest-dl, -r 1080x1350)

Escreva os campos descritivos em inglês (o gerador e o Pinterest respondem melhor). Obrigatórios: "nome", "assunto" e "linguagem"
(a técnica da imagem, que muda de peça para peça: python tools/conceito.py linguagens).
Regra de conteúdo: imagem de IA nunca como paciente, caso ou clínica reais.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida  # noqa: E402

CAMPOS = {  # em branco de propósito: exemplo pronto vira estilo da casa. Vazio não entra no pedido
    "nome": "capa",
    "linguagem": "",       # a técnica, com nome: "flat vector illustration, 4 solid colors", "gouache painting", "documentary photograph, direct flash", "claymation render"
    "assunto": "",         # o que se vê
    "acao": "",
    "enquadramento": "",
    "lente": "",           # só em fotografia
    "luz": "",
    "fundo": "",
    "paleta": "",
    "clima": "",
    "espaco_texto": "",    # onde fica vazio, e quanto ("upper 40% calm and empty")
    "textura": "",
    "evitar": "text, logos, watermark",
    "lamina": "1080x1350",
    "foco": "centro",
    "buscas_extra": [],
}


def prompt(f):
    """a linguagem abre o pedido; sem ela, nada é presumido (até 22/12/2026 todo pedido terminava em 'Photorealistic editorial photograph')."""
    partes = [x for x in (f.get("linguagem"), f["assunto"]) if x]
    for k, pre in (("acao", ""), ("enquadramento", ""), ("lente", "shot on "), ("luz", "lighting: "), ("fundo", "background: "),
                   ("paleta", "color palette: "), ("clima", "mood: "), ("textura", ""), ("espaco_texto", "composition: ")):
        if f.get(k):
            partes.append(pre + f[k])
    p = ", ".join(partes) + "."
    if f.get("evitar"):
        p += " Avoid: " + f["evitar"] + "."
    return p


def buscas(f):
    base, ling, clima = (str(f.get(k) or "").split(",")[0].strip() for k in ("assunto", "linguagem", "clima"))
    vistas = []
    for x in (f"{base} {ling}", f"{base} {clima}", f"{ling} poster design" if ling else "", base, *f.get("buscas_extra", [])):
        x = " ".join(x.split()[:9])      # busca longa volta vazia
        if x and x not in vistas:
            vistas.append(x)
    return vistas


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); return
    if sys.argv[1] == "modelo":
        print(json.dumps(CAMPOS, ensure_ascii=False, indent=1)); return
    f = saida.ler_json(sys.argv[1])
    for k in ("nome", "assunto", "linguagem"):
        if not f.get(k):
            sys.exit(f"campo obrigatório ausente: {k}")
    args = sys.argv[2:]
    def valor(op, padrao=None):
        if op not in args:
            return padrao
        i = args.index(op) + 1
        return args[i] if i < len(args) and not args[i].startswith("--") else sys.exit(f"{op} pede um valor")
    destino = valor("-o"); ruim = 0
    p = prompt(f); qs = buscas(f)
    print("PROMPT:\n " + p + "\n\nBUSCAS NO PINTEREST:")
    for q in qs:
        print("  -", q)
    aqui = os.path.dirname(os.path.abspath(__file__))
    if "--gerar" in args:
        if not destino:
            sys.exit("--gerar pede -o <pasta>")
        via = valor("--via", "codex")
        gerador = {"codex": "codex_img.py", "nano": "nano.py"}.get(via)
        if not gerador:
            sys.exit("--via codex (principal) ou nano (reserva)")
        sys.stdout.flush(); ruim |= subprocess.run([sys.executable, os.path.join(aqui, gerador), p, "-o", destino, "--nome", f["nome"],
                        "--lamina", f.get("lamina", "1080x1350"), "--foco", f.get("foco", "centro")]).returncode != 0
    if "--pinterest" in args:
        if not destino:
            sys.exit("--pinterest pede -o <pasta>")
        n = valor("-n", "30")
        import ambiente
        exe = ambiente.programa_python("pinterest-dl")
        if not exe:
            sys.exit("pinterest-dl não encontrado: python instalar.py")
        for k, q in enumerate(qs):
            pasta = os.path.join(destino, f"{f['nome']}_{k + 1:02d}")
            ruim |= subprocess.run([exe, "search", q, "-n", n, "-o", pasta, "-r", f.get("lamina", "1080x1350")]).returncode != 0
    if ruim:
        sys.exit("falhou pelo menos uma etapa: ver as mensagens acima")


if __name__ == "__main__":
    main()
