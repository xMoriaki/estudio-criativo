"""Ficha de conceito: a ideia da peça ANTES de gerar imagem ou abrir o PhotoCraft. Trabalho interno, nunca é entregue.

Uso:
  python tools/conceito.py linguagens                                           repertório de linguagens visuais e como fazer cada uma aqui
  python tools/conceito.py modelo <nº de lâminas> > <projeto>/conceito.json     ficha em branco (1 = peça única)
  python tools/conceito.py <projeto>/conceito.json                              confere (saída 2 = não começar ainda)

Barra só o que faz falta: a leitura do caso, três direções em linguagens DIFERENTES, uma escolhida, o texto e a ideia de cada lâmina, e a regra
de saúde. Não cobra estilo, número de elementos, metáfora nem variação de layout: isso é decisão de cada caso.
Avisa quando a linguagem é a mesma das últimas peças (meu/historico.json; o entregar.py anota cada entrega). Cliente com identidade fixa pode repetir.
"""
import json, os, re, sys, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, saida

# nome: (quando rende, como fazer com o que temos). Não é limite: linguagem fora da lista entra com o nome dela.
LINGUAGENS = {
    "foto": ("pessoa, lugar, produto ou gesto real; o documento vale mais que a encenação", "foto do cliente; cena sem pessoa real pelo codex_img.py"),
    "foto_manipulada": ("cena impossível, escala surreal, drama", "codex_img.py + máscara, luz e gradação (técnicas 5, 6, 18)"),
    "objeto": ("um produto ou símbolo forte sozinho", "codex_img.py em fundo verde + verde.py/contorno.py"),
    "tipografia": ("a frase já é forte; manifesto, citação, aviso", "tipos.py + type.*; sem imagem nenhuma"),
    "ilustracao": ("tema abstrato, delicado, infantil, histórico; humor leve", "codex_img.py nomeando técnica e traço (guache, nanquim, lápis, gravura); --ref mantém o conjunto"),
    "vetor": ("sistema simples, marca jovem, sinalização, padrão geométrico", "shape.create e formas.py, tudo editável"),
    "colagem": ("mistura de tempos e assuntos, cultura, crítica", "recortes + papel rasgado, Xerox, fita (técnicas 7, 13)"),
    "impresso": ("popular, festa, show, feira, artesanal", "cartaz tipográfico; Risografia, Xerox, meio-tom, duas tintas"),
    "infografico": ("processo, comparação, número, mapa, anatomia", "formas.py (gráficos, tabela, chamada, conexão); dado sempre do briefing"),
    "quadrinho": ("diálogo, situação do dia a dia, passo a passo com humor", "codex_img.py com --ref do personagem; balão e fala editáveis"),
    "3d": ("produto, brinquedo, tecnologia, mundo inventado", "codex_img.py (massinha, papel dobrado, inflável, render)"),
    "interface": ("app, conversa, busca, tutorial de ferramenta", "pagina.py (HTML para PNG), formas.py celular; sem copiar app de terceiro"),
    "documento": ("bilhete, etiqueta, nota, ficha, manual, embalagem", "forma + papel + letra do próprio objeto"),
    "abstrato": ("clima, som, sensação, evento", "fundos.py + mapa de gradiente; formas e textura"),
}
HIST = os.path.join(ambiente.MEU, "historico.json")


CASO = {"quem_fala": "", "quem_le_e_como_esta": "", "sentir_no_fim": "", "humor": "nenhum | leve | aberto, e por quê",
        "area": "saude | outra regulada (qual) | livre", "proibido_aqui": "", "identificacao_obrigatoria": "",
        "vem_do_cliente": "fotos, registro, números reais a pedir", "observacoes": ""}
OPCIONAIS = ("observacoes",)
# Saúde: palavra que costuma virar promessa, superioridade ou medo (CFM 2.336/2023 art. 11; CFO 196/2019 art. 2º §1º)
RISCO = ("garant", "100%", "milagr", "definitiv", "melhor médic", "melhor dentista", "o melhor", "a melhor", "únic", "revolucion", "sem dor", "sem risco",
         "cura", "curar", "resultado", "antes e depois", "rejuvenesc", "perfeit", "imperdível", "grátis", "gratuit")
INTEIRAS = ("cura", "sem dor", "sem risco", "o melhor", "a melhor")      # palavra inteira: "procurar" e "sem dormir" não são promessa


TEXTO = "texto COMPLETO da lâmina, título / corpo, copiado do briefing (o entregar.py compara com o PSD)"

PECA = "<Cliente>_<tema>"


def modelo(n):
    return {"peca": PECA, "caso": dict(CASO),
            "direcoes": [{"linguagem": "", "ideia": "", "por_que_sim_ou_nao": ""} for _ in range(3)],
            "escolhida": 0,
            "ideia_mae": "A ideia é ___, expressa visualmente por ___",
            "laminas": [{"n": k + 1, "texto": TEXTO, "ideia": "", "letra": "", "nota": ""} for k in range(n)]}


def chave(x): return re.sub(r"[^a-z0-9]+", "_", "".join(c for c in unicodedata.normalize("NFD", str(x or "").lower()) if not unicodedata.combining(c))).strip("_")


def formato(f):
    """campos no formato errado (texto onde vai lista, null...): dizer qual, em vez de derrubar o script."""
    if not isinstance(f, dict):
        return ["a ficha não é um objeto {...}: começar pelo 'modelo'"]
    r = [] if isinstance(f.get("caso", {}), dict) else ["caso: tem de ser {campo: valor}"]
    return r + [f"{c}: tem de ser uma lista de {{campo: valor}}, como no 'modelo'" for c in ("direcoes", "laminas") if c in f and not (isinstance(f[c], list) and all(isinstance(x, dict) for x in f[c]))]


def linguagem(f):
    """linguagem da direção escolhida, ou "" (ficha antiga ou por decidir)."""
    D = f.get("direcoes") or []; e = f.get("escolhida"); e = int(e) if isinstance(e, str) and e.strip().isdigit() else e
    return chave(D[e - 1].get("linguagem")) if type(e) is int and 1 <= e <= len(D) else ""


def historico():
    """[{peca, data, linguagem}]. Só serve para avisar: arquivo ausente ou estragado conta como vazio e não trava nada."""
    try:
        h = saida.ler_json(HIST) if os.path.exists(HIST) else []
    except SystemExit as e:
        print("AVISO historico.json ilegível, ignorado:", e); h = []
    return [x for x in h if isinstance(x, dict) and x.get("peca") and x.get("linguagem")] if isinstance(h, list) else []


def anotar(peca, f):
    """entrega feita: a linguagem usada entra no histórico (uma linha por peça; repetir a entrega atualiza)."""
    l = linguagem(f)
    if l:
        if os.path.exists(HIST) and not historico():      # não reconheço o que está lá: guardar antes de escrever
            os.replace(HIST, HIST + ".ilegivel")
        h = [x for x in historico() if x.get("peca") != peca] + [{"peca": peca, "data": time.strftime("%Y-%m-%d"), "linguagem": l}]
        with open(saida.pasta(HIST), "w", encoding="utf-8", newline="\n") as a:
            a.write("[\n" + ",\n".join(" " + json.dumps(x, ensure_ascii=False) for x in h) + "\n]\n")


def conferir(f):
    falta, aviso = formato(f), []
    if falta:
        return falta, aviso
    caso = f.get("caso") or {}
    for k, padrao in CASO.items():
        v = str(caso.get(k, "")).strip()
        if k not in OPCIONAIS and (not v or v == padrao):
            falta.append(f"caso.{k}: em branco (diretrizes/cada-caso-um-caso.md)")
    saude = caso.get("area") != CASO["area"] and str(caso.get("area", "")).strip().lower().startswith(("saude", "saúde"))
    if saude:
        i = str(caso.get("identificacao_obrigatoria", "")).upper()
        if not re.search(r"\b(CRM|CRO|CRP|CRN|CREFITO|COREN|CRF|CRFA|CREFONO)\b", i):
            falta.append("caso.identificacao_obrigatoria: na saúde vai o nome e o registro no conselho (CRM/CRO...; RQE se citar especialidade)")
        elif re.search(r"\bCRM\b", i) and not re.search(r"M[ÉE]DIC[OA]", i):
            falta.append("caso.identificacao_obrigatoria: o CFM pede também a palavra MÉDICO(A)")
        for x in f.get("laminas", []):
            t = str(x.get("texto", "")).lower(); r = [p for p in RISCO if re.search(r"(?<!\w)" + re.escape(p) + (r"(?!\w)" if p in INTEIRAS else ""), t)]
            if r:
                aviso.append(f"lâmina {x.get('n')}: rever no texto {', '.join(r)} (promessa, superioridade ou medo são proibidos na saúde)")
    if "direcoes" in f and str(f.get("peca", "")).strip() in ("", PECA):
        falta.append("peca: o nome da entrega, <Cliente>_<tema> (é por ele que o histórico reconhece a peça)")
    v = str(f.get("ideia_mae", "")).strip()
    if not v or "___" in v:
        falta.append("ideia_mae: em branco")
    if "direcoes" not in f:
        aviso.append("ficha antiga, sem as três direções: em peça nova, começar pelo 'modelo'")
    else:
        D = f["direcoes"] or []; l = [chave(d.get("linguagem")) for d in D]
        vazias = [str(k + 1) for k, d in enumerate(D) if not all(str(d.get(c, "")).strip() for c in ("linguagem", "ideia", "por_que_sim_ou_nao"))]
        if vazias:
            falta.append(f"direção {', '.join(vazias)}: falta linguagem, ideia ou por_que_sim_ou_nao")
        if len(D) < 3 or not vazias and len(set(filter(None, l))) < 3:
            falta.append("direcoes: são três linguagens DIFERENTES (python tools/conceito.py linguagens). Identidade fixa ou referência que manda também se comparam")
        if not linguagem(f):
            falta.append(f"escolhida: o número da direção que venceu (1 a {len(D)})")
        ult = [x.get("linguagem") for x in historico() if x.get("peca") != f.get("peca")][-3:]
        if linguagem(f) and ult.count(linguagem(f)) >= 2:
            aviso.append(f"'{linguagem(f)}' já foi a linguagem de {ult.count(linguagem(f))} das 3 últimas peças: é o caso que pede, ou é hábito?")
    L = f.get("laminas", []); n = len(L)
    if not n:
        falta.append("laminas: nenhuma")
    if [str(x.get("n")) for x in L] != [str(k + 1) for k in range(n)]:
        falta.append(f"laminas: o campo n precisa ir de 1 a {n}, em ordem (o entregar.py compara o texto por ele); está {[x.get('n') for x in L]}")
    for x in L:
        if str(x.get("texto", "")).strip() in ("", TEXTO):
            falta.append(f"lâmina {x.get('n')}: falta texto")
        if not str(x.get("ideia") or x.get("escolhida") or "").strip():      # "escolhida" = nome do campo nas fichas antigas
            falta.append(f"lâmina {x.get('n')}: falta ideia (o que se vê)")
    return falta, aviso


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); return
    if sys.argv[1] == "linguagens":
        for k, (q, c) in LINGUAGENS.items():
            print(f"{k:16} {q}\n{'':16} como: {c}")
        h = historico()[-5:]
        print("\nLinguagem fora da lista também vale. Últimas peças: " + (", ".join(f"{x['peca']} ({x['linguagem']})" for x in h) or "nenhuma")); return
    if sys.argv[1] == "modelo":
        n = sys.argv[2] if len(sys.argv) > 2 else "7"
        if not n.isdigit() or not 1 <= int(n) <= 20:
            sys.exit("modelo pede o número de lâminas, de 1 a 20 (1 = peça única)")
        print(json.dumps(modelo(int(n)), ensure_ascii=False, indent=1)); return
    falta, aviso = conferir(saida.ler_json(sys.argv[1]))
    for x in falta:
        print("FALTA", x)
    for x in aviso:
        print("AVISO", x)
    print("ok: pode testar" if not falta else f"{len(falta)} ponto(s) a decidir antes de montar")
    sys.exit(2 if falta else 0)


if __name__ == "__main__":
    main()
