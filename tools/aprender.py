"""A memória do estúdio neste computador (pasta meu/): o que deu errado, o que funcionou, o gosto da pessoa e o que já foi experimentado.
Vale para qualquer IA que abrir a pasta. Nunca vai para o repositório sozinha, e atualizar o estúdio não a apaga.

  python tools/aprender.py inicio                       ler ANTES de cada peça: preferências, lições, últimas linguagens e um convite a experimentar
  python tools/aprender.py licao --tipo tecnica|processo --chave recorte-vidro --peca Cliente_tema "o que houve -> por quê -> o que fazer"
  python tools/aprender.py licao --tipo gosto --chave cor-escura --peca Cliente_tema --linguagem foto "não gostou do fundo preto"
                                                        gosto fica preso à peça; só vira preferência se voltar em 2 peças de linguagens diferentes, ou com --sempre
                                                        (a pessoa disse que vale sempre)
  python tools/aprender.py experimento --peca Cliente_tema --linguagem colagem "o que foi tentado pela primeira vez" --deu sim|nao|parte
  python tools/aprender.py esquecer <chave>             lição errada ou vencida sai (fica guardada em meu/esquecidas.jsonl)
  python tools/aprender.py compartilhar [-o arquivo.md] junta as lições técnicas, sem nome de peça, para a pessoa LER e, se quiser, mandar ao projeto original
A mesma --chave atualiza a lição em vez de criar outra: assim a memória melhora sem inchar.
"""
import argparse, json, os, random, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, conceito, saida

ARQ = os.path.join(ambiente.MEU, "licoes.json"); FORA = os.path.join(ambiente.MEU, "esquecidas.jsonl"); TETO = 40      # lições que valem para tudo; acima disso, fundir
PREF = os.path.join(ambiente.MEU, "preferencias.md")


def ler():
    vazio = {"licoes": [], "experimentos": []}
    if not os.path.exists(ARQ): return vazio
    try:
        with open(ARQ, encoding="utf-8-sig") as f: d = json.load(f)
        return {k: [x for x in d.get(k, []) if isinstance(x, dict)] for k in vazio}
    except (ValueError, AttributeError):      # estragado: guardar e recomeçar, sem travar a peça
        os.replace(ARQ, ARQ + ".ilegivel"); print(f"AVISO {ARQ} estava ilegível; guardado como .ilegivel"); return vazio


def gravar(d):
    t = saida.pasta(ARQ) + ".tmp"
    with open(t, "w", encoding="utf-8", newline="\n") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(t, ARQ)


def geral(x): return x["tipo"] != "gosto" or x.get("sempre") or len({c["linguagem"] for c in x.get("casos", []) if c.get("linguagem")}) > 1 and len({c["peca"] for c in x["casos"]}) > 1


def licao(a):
    d = ler(); ch = conceito.chave(a.chave).replace("_", "-"); hoje = time.strftime("%Y-%m-%d")
    if not ch: sys.exit("--chave vazia: um nome curto do assunto, ex.: recorte-vidro")
    if a.tipo == "gosto" and not a.sempre and not a.linguagem: sys.exit("gosto pede --linguagem (é ela que diz se o gosto é do caso ou da pessoa)")
    x = next((x for x in d["licoes"] if x["chave"] == ch), None); nova = x is None
    if nova: x = {"chave": ch, "tipo": a.tipo, "casos": []}; d["licoes"].append(x)
    antes = not nova and geral(x); x.update(tipo=a.tipo, texto=" ".join(a.texto.split()), data=hoje, sempre=bool(x.get("sempre") or a.sempre))
    caso = {"peca": a.peca, "linguagem": conceito.chave(a.linguagem)}; x["casos"] = [c for c in x["casos"] if c["peca"] != a.peca] + [caso]; gravar(d)
    print(("lição nova: " if nova else "lição atualizada: ") + ch)
    if a.tipo == "gosto": print("vale para tudo (voltou em linguagens diferentes, ou a pessoa disse que é sempre)" if geral(x) else "fica só nesta peça" + ("" if antes else ": não aplicar nas próximas"))
    n = sum(map(bool, map(geral, d["licoes"])))
    if n > TETO: print(f"AVISO {n} lições gerais (teto {TETO}): fundir as parecidas numa chave só e 'esquecer' as outras. Memória longa prende a criação.")


def experimento(a):
    d = ler(); d["experimentos"].append({"peca": a.peca, "linguagem": conceito.chave(a.linguagem), "texto": " ".join(a.texto.split()), "deu": a.deu, "data": time.strftime("%Y-%m-%d")}); gravar(d); print("anotado")


def inicio(a):
    d = ler(); h = conceito.historico(); usadas = [x["linguagem"] for x in h]
    if os.path.exists(PREF):
        t = re.sub(r"<!--.*?-->", "", open(PREF, encoding="utf-8-sig").read(), flags=re.S).strip()
        if [l for l in t.splitlines() if l.strip() and not l.startswith("#")]: print("PREFERÊNCIAS DA PESSOA (meu/preferencias.md)\n" + t + "\n")
    g = [x for x in d["licoes"] if geral(x)]
    if g: print("LIÇÕES DESTE COMPUTADOR"); [print(f"- [{x['chave']}] {x['texto']}") for x in g]; print()
    if usadas: print("ÚLTIMAS PEÇAS: " + ", ".join(f"{x['peca']} ({x['linguagem']})" for x in h[-5:]) + "\n")
    e = d["experimentos"][-5:]
    if e: print("EXPERIMENTOS RECENTES"); [print(f"- {x['texto']} ({x['linguagem']}, deu certo: {x['deu']})") for x in e]; print()
    novas = [l for l in conceito.LINGUAGENS if l not in usadas] or sorted(conceito.LINGUAGENS, key=lambda l: len(usadas) - 1 - usadas[::-1].index(l), reverse=True)[:5]
    s = random.sample(novas, min(3, len(novas))); print("PARA ABRIR A CABEÇA (não é ordem; o caso decide)")
    print(f"- linguagens que este computador ainda não usou, ou usou há mais tempo: {', '.join(s)}. Vale imaginar uma das três direções numa delas.")
    print("- tentar ao menos uma coisa que ainda não está nos experimentos: técnica, material, enquadramento, letra ou ritmo. Anotar no fim com 'experimento'.")
    if not (g or usadas): print("- primeira peça neste computador: conhecer a pessoa antes (o que ela faz, para quem, três peças de que gosta) e anotar em meu/preferencias.md.")


def esquecer(a):
    d = ler(); fica = [x for x in d["licoes"] if x["chave"] != a.chave]; sai = [x for x in d["licoes"] if x["chave"] == a.chave]
    if not sai: sys.exit(f"não há lição '{a.chave}': " + ", ".join(x["chave"] for x in d["licoes"]))
    with open(FORA, "a", encoding="utf-8") as f: f.write(json.dumps(sai[0], ensure_ascii=False) + "\n")
    d["licoes"] = fica; gravar(d); print("esquecida:", a.chave)


def compartilhar(a):
    t = [x for x in ler()["licoes"] if x["tipo"] != "gosto"]
    if not t: sys.exit("ainda não há lição técnica ou de processo para compartilhar")
    pecas = {p for x in ler()["licoes"] for c in x["casos"] for p in [c["peca"], *c["peca"].split("_")] if len(p) > 3}
    def limpa(s):      # peças e contas saem; o resto a pessoa confere lendo
        for p in sorted(pecas, key=len, reverse=True): s = re.sub(re.escape(p), "(peça)", s, flags=re.I)
        s = re.sub(r"[\w.+-]+@[\w.-]+\.\w+|@\w[\w.]+|https?://\S+", "(conta)", s); return re.sub(r"[A-Za-z]:\\\S+|/(?:Users|home)/\S+", "(pasta)", s)
    s = "# Lições para o estúdio\n\nLer antes de mandar: conferir que não há nome de cliente, conta ou dado pessoal.\n\n" + "\n".join(f"- **{x['chave']}** ({x['tipo']}): {limpa(x['texto'])}" for x in t) + "\n"
    with open(saida.pasta(a.o), "w", encoding="utf-8", newline="\n") as f: f.write(s)
    print(f"{a.o}: {len(t)} lição(ões). Só mandar para fora com o sim da pessoa, depois de ela ler.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="modo", required=True); s.add_parser("inicio")
    l = s.add_parser("licao"); l.add_argument("texto"); l.add_argument("--tipo", choices=("tecnica", "processo", "gosto"), required=True); l.add_argument("--chave", required=True); l.add_argument("--peca", required=True); l.add_argument("--linguagem", default=""); l.add_argument("--sempre", action="store_true")
    e = s.add_parser("experimento"); e.add_argument("texto"); e.add_argument("--peca", required=True); e.add_argument("--linguagem", required=True); e.add_argument("--deu", choices=("sim", "nao", "parte"), required=True)
    q = s.add_parser("esquecer"); q.add_argument("chave"); c = s.add_parser("compartilhar"); c.add_argument("-o", default=os.path.join(ambiente.MEU, "para-compartilhar.md"))
    a = p.parse_args(); globals()[a.modo](a)


if __name__ == "__main__":
    main()
