"""Provoca as ferramentas com os erros que já aconteceram e confere que nenhum voltou. Rodar depois de mexer em qualquer script de tools/.

Uso:  python tools/testes.py              (~20 s; saída 1 = algum erro voltou)
Trabalha numa pasta temporária e em out/_rascunho/_testes/ (apaga no fim). Não usa internet, não gera imagem, não toca em entrega.
Erro novo achado e corrigido: acrescentar uma linha aqui.
"""
import concurrent.futures as cf, glob, io, json, os, shutil, subprocess, sys, tempfile, time, types
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); sys.path.insert(0, AQUI)
import saida  # noqa: E402,F401
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
ruim = 0
_t = tempfile.mkdtemp(prefix="wf_meu_"); os.environ["ESTUDIO_MEU"] = _t      # o que a pessoa ensinou (meu/) nunca é tocado pelos testes
import ambiente  # noqa: E402


def letra():
    """nome PostScript de uma fonte comum que exista neste sistema"""
    import fontes
    i = fontes.indice(); return next((n for n in ("ArialMT", "Helvetica", "DejaVuSans", "LiberationSans", "Verdana") if n in i), next(iter(i)))


def ok(nome, certo, extra=""):
    global ruim; ruim += not certo; print(f"  {'ok   ' if certo else 'VOLTOU'} {nome}" + ("" if certo else f"  {str(extra)[:300]}"), flush=True)


def roda(nome, *a, **env):
    r = subprocess.run([sys.executable, "-B", os.path.join(AQUI, nome), *map(str, a)], capture_output=True, timeout=60, env={**os.environ, **env})
    return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")


def erro(f):
    try:
        f(); return ""
    except BaseException as e:
        return f"{type(e).__name__}: {e}"


def recorte():
    import contorno, integrar  # noqa: F401
    im = Image.new("L", (80, 60)); d = ImageDraw.Draw(im); d.line((40, 5, 10, 50), fill=255); d.line((40, 5, 70, 50), fill=255)
    c = contorno.traca(np.asarray(im) > 0); ok("contorno não perde metade do objeto num pico fino", (c[:, 0].min(), c[:, 0].max()) == (10, 70), c[:, 0])
    Image.effect_noise((400, 400), 60).convert("RGB").save("prova.png")
    m = Image.new("L", (400, 400)); d = ImageDraw.Draw(m); d.rectangle((60, 60, 170, 340), fill=255); d.rectangle((230, 60, 340, 340), fill=255); m.save("mascara.png")
    r = roda("zoomrecorte.py", "prova.png", "mascara.png", 0, 0, 1, "novo/z.jpg"); ok("zoom com máscara cinza e vão no meio", r[0] == 0, r[2])
    Image.new("RGBA", (120, 120), (200, 60, 40, 120)).save("veu.png")
    for nome, centro, espera in (("recorte translúcido", "200,200", 0), ("recorte fora da prova", "2000,2000", 1)):
        r = roda("integrar.py", "--fundo", "prova.png", "--objeto", "veu.png", "--centro", centro, "--camada", 3); ok(nome, r[0] == espera and "Traceback" not in r[2], r[2])
    ob = Image.new("RGB", (200, 200), "#00ff00"); ImageDraw.Draw(ob).rectangle((60, 60, 140, 140), fill="#c03020"); ob.save("obj.png"); base = ("obj.png", "--camada", 0, 0, 1, "--chave", "fundo", "-o", "c.json")
    r = roda("contorno.py", *base); ok("contorno em caso normal", r[0] == 0, r[2])
    for nome, extra in (("linhas sem objeto (--ate-y)", ("--ate-y", 30)), ("recuo maior que o objeto", ("--recuo", 60))):
        r = roda("contorno.py", *base, *extra); ok(nome, r[0] == 1 and "não sobrou objeto" in r[2] and "Traceback" not in r[2], r[2])
    import verde
    class Falso:
        def __call__(self, *a, **k): return {}
        tenta = __call__
    ok("objeto cobrindo a lâmina toda", "nenhum ponto do fundo" in erro(lambda: verde.recortar(Falso(), 1, [[-5, -5], [2000, 10]], 1080, 1350)))
    so = Image.new("RGBA", (300, 300)); d = ImageDraw.Draw(so); d.rectangle((60, 60, 200, 200), fill="red"); d.rectangle((250, 250, 253, 253), fill="red"); so.save("solto.png")
    r = roda("recorte.py", "--conferir", "solto.png", "-o", "p.jpg"); t = r[1].decode("utf-8"); ok("dica de recorte só cita opção que existe", r[0] == 0 and "pedaços soltos" in t and "--tolerancia" not in t, t + r[2])


def fichas():
    import conceito, entregar
    f = conceito.modelo(3); f["caso"].update(area="saude", identificacao_obrigatoria="MÉDICA CRM-SP 1")
    for k, t in enumerate(("Você procura respostas e quer procurar ajuda", "Uma noite sem dormir bem", "Existe cura.")):
        f["laminas"][k]["texto"] = t
    r = [x for x in conceito.conferir(f)[1] if "rever" in x]; ok("palavra de risco: acusa 'cura.', não 'procurar' nem 'sem dormir'", len(r) == 1 and "lâmina 3" in r[0], r)
    f["laminas"][1]["n"] = 1; ok("lâmina repetida na ficha", any("campo n" in x for x in conceito.conferir(f)[0]))
    with open("ps.json", "w", encoding="utf-16") as h: json.dump(f, h)
    with open("ruim.json", "w") as h: h.write("{ruim")
    for a, espera in (("ps.json", "a decidir"), ("ruim.json", "linha 1")):
        r = roda("conceito.py", a); t = r[1].decode("utf-8") + r[2]; ok("ficha " + a, espera in t and "Traceback" not in t, t)
    c = lambda n, t: {"texto": 1, "visivel": 1, "bounds": (n * 1080 + 10, 0, n * 1080 + 50, 50), "conteudo": t}
    for n in (1, 3):
        ve = lambda *cam: entregar.texto({"W": 1080 * n, "camadas": [c(0, t) for t in cam] + [c(k, "fim") for k in range(1, n)]}, {"laminas": [{"n": k + 1, "texto": "fim" if k else "quebra agora"} for k in range(n)]})
        x, y, z = ve("QUE", "BRA", "agora"), ve("quebar agora"), ve("quebra agora")
        ok(f"texto × briefing em {n} lâmina(s): palavra em camadas avisa, erro de digitação barra", not x[0] and x[1] and y[0] and not z[0] and not z[1], (x, y, z))


def amplitude():
    """22/12/2026: gosto de um caso virou regra geral e todo pedido de imagem saía como 'fotografia editorial'."""
    import brief, conceito, entregar
    q = brief.prompt({"assunto": "a snail postman", "linguagem": "gouache painting"}).lower(); ok("pedido de imagem não presume fotografia", q.startswith("gouache") and "photo" not in q and "editorial" not in q, q)
    m = json.loads(roda("brief.py", "modelo")[1]); ok("ficha de imagem nasce sem estilo", not any(m[k] for k in ("linguagem", "assunto", "luz", "clima", "paleta", "textura")), m)
    f = conceito.modelo(1); f["peca"] = "Z"; f["ideia_mae"] = "x"; f["caso"] = {k: "ok" for k in conceito.CASO}; f["laminas"][0].update(texto="Oi", ideia="só a frase"); f["escolhida"] = 1
    for d, l in zip(f["direcoes"], ("foto", "Foto", "colagem")): d.update(linguagem=l, ideia="i", por_que_sim_ou_nao="p")
    ok("três direções na mesma linguagem barram", any("DIFERENTES" in x for x in conceito.conferir(f)[0])); f["direcoes"][1]["linguagem"] = "Ilustração"; f["escolhida"] = 2
    antes, conceito.HIST = conceito.HIST, os.path.abspath("hist.json"); r = conceito.conferir(f); ok("ficha simples de peça única passa, sem cota de layout", r == ([], []), r)
    [conceito.anotar(x, f) for x in ("A", "B", "B")]; f["peca"] = "C"; r = conceito.conferir(f); ok("mesma linguagem repetida avisa, sem barrar", not r[0] and any("hábito" in x for x in r[1]) and len(conceito.historico()) == 2, r); conceito.HIST = antes
    for nome, m in (("direções em texto", {"direcoes": ["foto", "colagem"]}), ("lâminas nulas", {"laminas": None}), ("caso em texto", {"caso": "x"})):
        r = erro(lambda: conceito.conferir({**f, **m})); ok("ficha com " + nome + " explica em vez de quebrar", not r and "tem de ser" in conceito.conferir({**f, **m})[0][0], r)
    ok("ficha em branco não pede registro de saúde", not any("conselho" in x for x in conceito.conferir(conceito.modelo(1))[0]))
    ok("escolhida entre aspas vale", conceito.linguagem({**f, "escolhida": "2"}) == "ilustracao"); ok("modelo com número inválido", all(b"1 a 20" in roda("conceito.py", "modelo", x)[2].encode() for x in ("abc", "0")))
    with open("hist_ruim.json", "w") as h: h.write("{quebrado")
    conceito.HIST = os.path.abspath("hist_ruim.json"); r = erro(lambda: conceito.anotar("D", f)); ok("histórico estragado não derruba a entrega e fica guardado", not r and len(conceito.historico()) == 1 and os.path.exists("hist_ruim.json.ilegivel"), r); conceito.HIST = antes
    for h in (1920, 1080): Image.new("RGB", (3240, h), "red").save("faixa3.png"); r = roda("ritmo.py", "faixa3.png")[1].decode("utf-8"); ok(f"faixa de 3 lâminas em 1080x{h} conta 3", "3 lâminas" in r, r)
    for w, h in ((1080, 1350), (1080, 1920), (1080, 1080), (1200, 628)): entregar.grade(Image.new("RGB", (w, h), "red"), f"g{h}.jpg"); ok(f"capa no perfil sem barra preta ({w}x{h})", Image.open(f"g{h}.jpg").getpixel((22, 22))[0] > 200)
    Image.new("RGB", (1080, 1920), "red").save("story.png"); Image.new("RGB", (1080, 1350), "red").save("post.png")
    r = [roda("ritmo.py", x)[0] for x in ("story.png", "post.png")]; ok("peça única passa pelo ritmo", r == [0, 0], r)
    n = sum(os.path.getsize(os.path.join(RAIZ, x)) for x in ("AGENTS.md", os.path.join("diretrizes", "direcao-criativa.md"))) / 1024; ok(f"leitura obrigatória até 12 KB (está em {n:.1f}): regra nova substitui ou encurta outra", n <= 12)


def quebra():
    """22/12/2026: palavra que cabia 'por um fio' na caixa mudava de linha ao editar no Photoshop."""
    import lamina, photoshop
    from PIL import ImageDraw as D, ImageFont
    F = ImageFont.truetype(glob.glob(os.path.join(RAIZ, "exemplos", "*", "material", "fontes_usadas", "FamiljenGrotesk-500.ttf"))[0], 200); m = lambda t: F.getlength(t) * 29 / 200
    t = "Os algoritmos analisam sinais de comportamento para identificar pessoas com maior probabilidade de realizar uma compra."; ruins = []
    for w in range(300, 900, 7):
        x, L = lamina.folga(t, w, 29, m)
        for e in (0.995, 1.005):      # outro programa mede 0,5% diferente: as linhas têm de ser as mesmas
            if lamina.folga(t, x, 29, lambda s: m(s) * e, 0)[1] != L: ruins.append((w, x))
    ok("parágrafo quebra igual com 0,5% de diferença na medida, em 86 larguras", not ruins, ruins[:4])
    ok("uma palavra só não trava a folga", lamina.folga("Oi", 300, 29, m)[1] == ["Oi"])
    import linhas as ln
    p = lambda t: b"/Properties\n" + t + b"<<\n" + t + b"\t/AutoHyphenate false\n" + t + b"\t/AutoLeading 1.2\n" + t + b"\t/LeadingType 0\n" + t + b">>\n" + t + b">>\n]"
    r = [ln.trocar(p(b"\t" * k)) for k in (3, 5)]; ok("PSD sai em modo linha a linha, sem mudar de tamanho", all(len(x[0]) == len(p(b"\t" * k)) and x[1:] == (1, 0) and ln.CHAVE in x[0] for x, k in zip(r, (3, 5))), r)
    ok("marcar de novo não repete", ln.trocar(r[0][0])[1] == 0)
    def im(linhas):
        i = Image.new("RGB", (600, 200), "white"); [D.Draw(i).text((20, 20 + 40 * k), l, fill="black", font=ImageFont.truetype(F.path, 29)) for k, l in enumerate(linhas)]; return i
    a, b = im(["sinais de comportamento", "para identificar pessoas"]), im(["sinais de comportamento para", "identificar pessoas"]); c = (20, 20, 380, 95)
    ok("a prova do Photoshop vê quebra que mudou", photoshop.mudou(a, b, c) > photoshop.LIMITE > photoshop.mudou(a, a, c) == 0, photoshop.mudou(a, b, c))


def fontes_():
    import fontes, tipos
    tipos.chave = lambda: "x"; cai = []
    api = {"items": [{"family": "Teste", "variants": ["regular", "italic", "800"], "files": {"regular": "http://a/r", "italic": "http://a/i", "800": "http://a/8"}}]}
    def rede(u, timeout=0):
        if "googleapis" in u: return io.BytesIO(json.dumps(api).encode())
        if cai: raise OSError("rede caiu")
        return io.BytesIO(b"fonte")
    antes, tipos.urllib.request.urlopen = tipos.urllib.request.urlopen, rede; N = types.SimpleNamespace
    tipos.baixar(N(familias=["Teste:400italic, 800"], o="f1")); ok("baixar com '400italic, 800'", len(os.listdir("f1")) == 2)
    cai.append(1); e = erro(lambda: tipos.baixar(N(familias=["Teste:800"], o="f2"))); cai.clear(); tipos.baixar(N(familias=["Teste:800"], o="f2"))
    ok("queda da rede não deixa fonte vazia", "não baixou" in e and os.path.getsize("f2/Teste-800.ttf") == 5, e); tipos.urllib.request.urlopen = antes
    t = glob.glob(os.path.join(RAIZ, "exemplos", "*", "material", "fontes_usadas", "*.ttf"))[0]; os.makedirs("dup"); shutil.copy(t, "dup/a.otf"); shutil.copy(t, "dup/b.ttf")
    ok("TTF ganha do OTF na mesma pasta", fontes.indice(["dup"])[fontes.ler_nomes(t)["postscript"]].endswith(".ttf"))
    with open("photocraft_fontes_indice.json", "w") as h: json.dump({letra(): "C:/nada/arial.ttf"}, h)      # índice guardado aponta para fonte que saiu do lugar
    r = roda("formas.py", "medir", "--texto", "São", "--fonte", letra(), TEMP=os.getcwd(), TMP=os.getcwd(), TMPDIR=os.getcwd()); ok("índice de fontes velho se refaz", r[0] == 0, r[2])


def imagens():
    import nano
    Image.new("RGBA", (400, 500)).save("vazia.png"); nano.ajustar("vazia.png", "branca.png", 1080, 1350, "centro"); ok("transparente vira branco, não preto", Image.open("branca.png").getpixel((5, 5)) == (255, 255, 255))
    os.makedirs("ger"); [open("ger/" + x, "w").close() for x in ("capa.png", "capa_original.png", "capa_b.png")]; nano.guardar_anterior("ger", "capa")
    ok("gerar de novo guarda a imagem anterior", sorted(os.listdir("ger")) == ["_anteriores", "capa_b.png"] and len(os.listdir("ger/_anteriores")) == 2)
    os.makedirs("refs"); Image.effect_noise((300, 375), 60).convert("RGB").save("refs/a.jpg"); open("refs/b.jpg", "w").write("quebrada")
    r = roda("referencia.py", "refs", "-o", "refs_out"); ok("referência quebrada não derruba a prancha", r[0] == 0 and b"fora" in r[1], r[2])
    import fundos
    for n in fundos.TIPOS:
        r = roda("fundos.py", n, "-o", f"nova/{n}.png", "--tam", "120x90", *(("--forma", "solto.png") if n == "aura" else ())); a = np.asarray(Image.open(f"nova/{n}.png"), float) if r[0] == 0 else np.zeros((1, 1))
        ok(f"fundo {n}: cria a pasta, sai no tamanho e tem desenho", a.shape == (90, 120) and a.std() > 1, (r[2], a.std()))
    r = roda("fundos.py", "nevoa", "-o", "x.png", "--tam", "abc"); ok("tamanho errado explica", r[0] == 1 and "LARGURA" in r[2] and "Traceback" not in r[2], r[2])
    if ambiente.navegador():
        with open("p.html", "w", encoding="utf-8") as h: h.write("<body style='margin:0'><div style='margin:20px;width:80px;height:40px;background:#0a7'></div>")
        r = roda("pagina.py", "p.html", "nova/p.png"); ok("HTML vira PNG aparado e transparente em volta", r[0] == 0 and Image.open("nova/p.png").size == (160, 80), r[2])
    r = roda("presets.py", "extrusao", "--cor", "#fff"); ok("cor de 3 dígitos", r[0] == 0, r[2])


def aprendizado():
    """a memória melhora sem inchar, sem virar estilo da casa e sem vazar nome de cliente"""
    import aprender
    def faz(*a): r = roda("aprender.py", *a); return r[0], r[1].decode("utf-8") + r[2]
    g = lambda peca, l, *x: faz("licao", "--tipo", "gosto", "--chave", "fundo escuro", "--peca", peca, "--linguagem", l, "não gostou do fundo preto", *x)
    ok("começo sem nada anotado", faz("inicio")[0] == 0 and "primeira peça" in faz("inicio")[1]); r = g("Ana_a", "foto"); ok("gosto fica na peça", "só nesta peça" in r[1] and "fundo preto" not in faz("inicio")[1], r)
    g("Ana_b", "foto"); ok("voltar na mesma linguagem ainda não vira regra", "fundo preto" not in faz("inicio")[1]); g("Bia_c", "colagem"); ok("voltar em outra linguagem vira preferência", "fundo preto" in faz("inicio")[1])
    ok("gosto sem linguagem explica", "--linguagem" in faz("licao", "--tipo", "gosto", "--chave", "x", "--peca", "p", "t")[1])
    for t in ("versão 1", "versão 2 na peça de Construtora, @construtora.x em C:\\Users\\bia\\a.psd"): faz("licao", "--tipo", "tecnica", "--chave", "sombra", "--peca", "Construtora_obra", t)
    ok("a mesma chave atualiza", sum(x["chave"] == "sombra" for x in aprender.ler()["licoes"]) == 1 and "versão 1" not in faz("inicio")[1]); faz("compartilhar", "-o", "fora.md"); t = open("fora.md", encoding="utf-8").read()
    ok("compartilhar tira cliente, conta e pasta, e não leva gosto", "versão 2" in t and not any(x in t for x in ("onstrutora", "Users", "fundo preto")), t); faz("esquecer", "sombra"); ok("esquecer tira e guarda", "versão 2" not in faz("inicio")[1] and os.path.exists(aprender.FORA))
    with open(aprender.ARQ, "w") as h: h.write("{ruim")
    r = faz("inicio"); ok("memória estragada não trava", r[0] == 0 and os.path.exists(aprender.ARQ + ".ilegivel"), r); arq = os.path.join(ambiente.MEU, "presets.json")
    with open(arq, "w", encoding="utf-8") as h: json.dump({"estilos": {"Meu brilho": ["teste", {}, [["outerGlow", {"color": "#ff0000", "size": 9}]]]}, "acoes": {}}, h)
    import verificar; r = verificar.mcp(); ok("MCP abre com os presets do estúdio", not r, r); r = roda("presets.py", "lista")[1].decode("utf-8"); ok("preset criado neste computador entra junto", "Meu brilho" in r, r)
    with open(arq, "w") as h: h.write("[1, 2]")
    r = roda("presets.py", "lista"); ok("presets.json errado avisa e segue", r[0] == 0 and "ignorado" in r[2], r[2]); os.remove(arq)


def instalador():
    sys.path.insert(0, RAIZ); import instalar
    q = [instalar.interessa("photocraft-0.24.6-linux-x86_64/" + n) for n in ("bin/photocraft-cli", "bin/photocraft", "share/bash-completion/completions/photocraft-cli")]; ok("pacote de Linux: pega o programa, não o auxiliar de mesmo nome", q == [True, False, False], q)
    ok("programa que não abre vira aviso", instalar.roda(os.path.abspath("nao-existe"), "--version").returncode == 1)
    for t in ("{ruim", '{"mcpServers": {"outro": {"command": "x"}}, "tema": 1}'):
        with open("c.json", "w") as h: h.write(t)
        instalar.junta(os.path.abspath("c.json"), "mcpServers", "photocraft", valor={"command": "py"})
    d = json.load(open("c.json")); ok("registrar o MCP não apaga a configuração da pessoa", d["tema"] == 1 and set(d["mcpServers"]) == {"outro", "photocraft"} and os.path.exists("c.json.anterior"), d)
    antes, instalar.RAIZ = instalar.RAIZ, os.path.abspath("raiz"); os.makedirs("raiz/.codex")
    with open("raiz/.codex/config.toml", "w") as h: h.write('model = "x"\n')
    instalar.registra_mcp("C:\\py thon\\python.exe"); instalar.registra_mcp("C:\\py thon\\python.exe"); instalar.RAIZ = antes; t = open("raiz/.codex/config.toml").read()
    ok("Codex: guarda o que havia e não repete", t.count("[mcp_servers.photocraft]") == 1 and 'model = "x"' in t and "C:\\\\py thon" in t, t)


def limpeza():
    """nada pessoal, de cliente ou de um computador só no que vai para o repositório"""
    if not shutil.which("git") or not os.path.isdir(os.path.join(RAIZ, ".git")): return
    r = subprocess.run(["git", "-C", RAIZ, "ls-files"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n"); achados = []
    for a in filter(None, r):
        if a.endswith((".md", ".py", ".json", ".toml", ".yml", ".txt")) and a != "tools/testes.py" and os.path.exists(os.path.join(RAIZ, a)):
            t = open(os.path.join(RAIZ, a), encoding="utf-8").read(); achados += [f"{a}: {m}" for m in __import__("re").findall(r"C:\\Users\\\w+|/Users/\w+/|AIza[\w-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_\w{20,}", t)]
    ok("sem chave e sem pasta de usuário nos arquivos do repositório", not achados and not any(x.startswith(("meu/", "trabalho/", "programas/")) for x in r), achados)


def psd():
    import lamina, pcserve
    from pcserve import PC
    D = "out/_rascunho/_testes/"; P = os.path.join(pcserve.TRAB, D); shutil.rmtree(P, ignore_errors=True)
    def grava(nome):
        pc = PC(); pc.novo(200, 200, "white", "t"); pc("shape.create", name=nome, kind="rect", rect=[10, 10, 50, 50], fill="#ff0000"); pc.salvar(D + "f.psd", trocar=True); return pc
    grava("V1").fechar(); pc = PC(); pc.novo(300, 200, "white", "t"); pc("type.create", text="uma frase que quebra", box=[10, 10, 120, 150], font=letra(), size=20, color="#000000"); pc.salvar(D + "t.psd"); pc.fechar()
    import linhas as ln, struct
    pc = PC(); pc.novo(300, 200, "white", "t"); L = lambda x: {"closed": False, "knots": [{"anchor": [x, 60]}, {"anchor": [x, 20]}, {"anchor": [x + 40, 20]}]}
    pc("shape.create", kind="path", name="CANTOS", path={"subpaths": [L(20), L(120)]}, stroke={"color": "#ff0000", "width": 4}); pc.salvar(D + "c.psd"); pc.fechar(); c = open(P + "c.psd", "rb").read()
    v = [[c[o + 4:o + 6] for o in range(a + 8, a + l - 25, 26) if struct.unpack_from(">H", c, o)[0] == 3] for a, l in ln.blocos(c, b"vmsk")]; ok("cantos abertos não viram triângulo no Photoshop", v == [[b"\0\1", b"\xff\xff"]] and ln.abertos(c)[1] == 0, v)
    b = open(P + "t.psd", "rb").read(); ok("PSD com texto já nasce em linha a linha e abre", b.count(b"/EveryLineComposer false") > 0 and bool(__import__("psdlib").ler(P + "t.psd")["composta"] is not None)); mao = b"EDITADO PELO USUARIO"
    with open(P + "f.psd", "ab") as f: f.write(mao)
    grava("V2").fechar(); pc = grava("V3"); ok("a edição do usuário no PSD sobrevive a várias montagens", any(open(f, "rb").read().endswith(mao) for f in glob.glob(P + "f.anterior*")), os.listdir(P))
    ok("Enter no texto é recusado", "Enter" in erro(lambda: lamina.Lamina(pc, 0).t("a\nb", 10, 50, letra(), 20, "#000000", "T")))
    ok("forma com nós demais avisa em vez de travar", "s.bolas" in erro(lambda: lamina.Lamina(pc, 0).forma("N", kind="path", path={"subpaths": [{"knots": [0] * 4}] * 1100})))
    ok("1.440 pontos num infográfico", len(lamina.Lamina(pc, 0).bolas([(k % 40 * 5, k // 40 * 5, 2) for k in range(1440)], "#000000", "P")) == 2)
    import psdlib, ritmo
    ler, psdlib.ler = psdlib.ler, lambda *a, **k: {"composta": None, "W": 2160, "H": 1350, "camadas": []}
    ok("PSD sem imagem de compatibilidade", "salvar de novo" in erro(lambda: ritmo.faixa("x.psd", 1080))); psdlib.ler = ler
    pc.p.kill(); pc.p.wait(); ok("PhotoCraft morto dá erro claro", erro(lambda: pc.novo(10, 10)).startswith("RuntimeError")); shutil.rmtree(P, ignore_errors=True)
    os.path.exists(pcserve._marca(P + "f.psd")) and os.remove(pcserve._marca(P + "f.psd"))


def windows():
    """saída em UTF-8 mesmo onde o Python usa o texto antigo do Windows (até o 3.14)"""
    cmds = [os.path.basename(f) + " --help" for f in glob.glob(os.path.join(AQUI, "*.py")) if os.path.basename(f) != "testes.py" and "import argparse" in open(f, encoding="utf-8").read()]
    cmds += ["presets.py lista", "presets.py instalar --so Grão", "formas.py celular --caixa -10,10,500", "aprender.py inicio", "conceito.py modelo 2", "brief.py modelo"]
    def um(c):
        n, *a = c.split(); r = roda(n, *a, PYTHONUTF8="0")
        try: r[1].decode("utf-8"); return "" if r[0] == 0 else f"{c}: {r[2][-150:]}"
        except UnicodeDecodeError: return c + ": acento trocado"
    with cf.ThreadPoolExecutor(4) as ex: r = [x for x in ex.map(um, cmds) if x]
    ok(f"acentos em {len(cmds)} comandos no Python antigo", not r, r)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    volta = os.getcwd(); tmp = tempfile.mkdtemp(prefix="wf_testes_"); os.chdir(tmp)
    try:
        for titulo, f in (("Recorte", recorte), ("Fichas e texto", fichas), ("Amplitude criativa", amplitude), ("Quebra de linha", quebra), ("Fontes", fontes_), ("Imagens", imagens), ("PSD", psd), ("Aprendizado", aprendizado), ("Instalador", instalador), ("Repositório", limpeza), ("Acentos", windows)):
            print(titulo); t = time.time(); e = erro(f); print(f"  ({time.time() - t:.0f} s)")
            if e: ok(titulo + " parou no meio", False, e)
    finally:
        os.chdir(volta); shutil.rmtree(tmp, ignore_errors=True); shutil.rmtree(_t, ignore_errors=True)
    print("\nNenhum erro antigo voltou." if not ruim else f"\n{ruim} erro(s) voltaram: corrigir antes de usar."); sys.exit(1 if ruim else 0)
