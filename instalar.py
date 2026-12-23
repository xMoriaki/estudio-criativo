"""Instala o estúdio neste computador: bibliotecas do Python, PhotoCraft, servidor MCP com os presets e as pastas de trabalho.

  python instalar.py               instala o que falta e confere (rodar de novo não estraga nada)
  python instalar.py --atualizar   traz a versão nova do estúdio e instala o que mudou; a pasta meu/ não é tocada

Tudo fica DENTRO desta pasta: não pede administrador, não mexe em configuração global e se desinstala apagando a pasta.
"""
import hashlib, json, os, platform, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

RAIZ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(RAIZ, "tools"))
if sys.version_info < (3, 9): sys.exit("precisa do Python 3.9 ou mais novo: https://www.python.org/downloads/")
import saida  # noqa: E402,F401
import ambiente  # noqa: E402

VERSAO = "0.24.6"; ORIGEM = f"https://github.com/storytold/photocraft/releases/download/v{VERSAO}/"
PACOTES = {      # arquivo oficial e a impressão digital publicada junto com ele: se não bater, não instala
    ("Windows", "x64"): ("photocraft-{}-windows-x64-portable.zip", "1ea07afe59fc0e750f3d6bc529fce1834fe36f7985e214e160e84cbe6300b5eb"),
    ("Windows", "arm64"): ("photocraft-{}-windows-arm64-portable.zip", "4097142edec8c9ac410a45528dcce4f19daaa99efde74b0f4d66ce4d2c6618cd"),
    ("Darwin", "x64"): ("photocraft-cli-{}-macos-universal.zip", "5550efeeae6c8998746de67816a5ad5d350a0ac9db20456f6da773810fbf530a"),
    ("Darwin", "arm64"): ("photocraft-cli-{}-macos-universal.zip", "5550efeeae6c8998746de67816a5ad5d350a0ac9db20456f6da773810fbf530a"),
    ("Linux", "x64"): ("photocraft-{}-linux-x86_64.tar.gz", "b4fe2594df1481a3c24348ecfaab2611e8594f757373b70975f5802635a27859"),
    ("Linux", "arm64"): ("photocraft-{}-linux-aarch64.tar.gz", "329099cdee20a8bb7938d80e80cf1d19c0b70be1ba359d653aaeb598bad44e7f"),
}
BIBLIOTECAS = {"PIL": "pillow", "numpy": "numpy", "fontTools": "fonttools"}; EXTRAS = ["pinterest-dl"]


def diz(t): print(t, flush=True)
def roda(*c, **k):
    try: return subprocess.run([str(x) for x in c], capture_output=True, text=True, encoding="utf-8", errors="replace", **k)
    except OSError as e: return subprocess.CompletedProcess(c, 1, "", str(e))      # programa que não abre vira aviso, não um erro do Python
def tem(py, mod): return roda(py, "-c", f"import {mod}").returncode == 0


def python_do_estudio():
    """instala as bibliotecas e devolve o Python que as tem: este mesmo ou, se o sistema proíbe o pip, um ambiente em .venv."""
    venv = os.path.join(RAIZ, ".venv", "Scripts" if ambiente.WIN else "bin", "python" + (".exe" if ambiente.WIN else ""))
    py = venv if os.path.exists(venv) else sys.executable
    for vez in range(2):
        falta = [p for m, p in BIBLIOTECAS.items() if not tem(py, m)]
        if falta:
            diz("instalando " + ", ".join(falta)); usuario = [] if py == venv or sys.prefix != sys.base_prefix else ["--user"]
            r = roda(py, "-m", "pip", "install", "--disable-pip-version-check", *usuario, *falta)
            if r.returncode or any(not tem(py, m) for m in BIBLIOTECAS):
                if py != venv and vez == 0:
                    diz("o pip deste sistema recusou; criando um ambiente só do estúdio (.venv)"); c = roda(sys.executable, "-m", "venv", os.path.join(RAIZ, ".venv"))
                    if c.returncode: sys.exit("não consegui criar o .venv (no Ubuntu/Debian: sudo apt install python3-venv)\n" + (c.stderr or c.stdout)[-400:])
                    py = venv; continue
                sys.exit("não consegui instalar as bibliotecas:\n" + (r.stderr or r.stdout)[-800:])
        break
    if not any(os.path.exists(p) for p in [ambiente.programa_python("pinterest-dl") or "-", os.path.join(os.path.dirname(py), "pinterest-dl")]):
        r = roda(py, "-m", "pip", "install", "--disable-pip-version-check", *([] if py == venv or sys.prefix != sys.base_prefix else ["--user"]), *EXTRAS)
        diz("pinterest-dl (referências) instalado" if r.returncode == 0 else "AVISO pinterest-dl não instalou; a pesquisa de referências fica para o navegador ou a busca da IA")
    return py


def interessa(n):
    """só o programa de linha de comando e as licenças. O pacote de Linux tem outro "photocraft-cli", de texto, na pasta completions."""
    return "completions" not in n.split("/") and os.path.basename(n) in ("photocraft-cli", "photocraft-cli.exe", "portable.txt", "NOTICE", "LICENSE-MIT", "LICENSE-APACHE", "ATTRIBUTION.md")


def instala_photocraft():
    achado = ambiente.photocraft()
    if achado:
        v = roda(achado, "--version").stdout.strip()
        if v: diz(f"PhotoCraft já existe: {v}"); return
    so = platform.system(); m = platform.machine().lower(); cpu = "arm64" if m in ("arm64", "aarch64") else "x64" if m in ("amd64", "x86_64") else m
    if (so, cpu) not in PACOTES: sys.exit(f"não há PhotoCraft pronto para {so} {m}: ver https://github.com/storytold/photocraft/releases")
    nome, digital = PACOTES[so, cpu]; nome = nome.format(VERSAO); alvo = os.path.join(ambiente.PROGRAMAS, "photocraft", VERSAO); diz(f"baixando {nome} do site oficial (cerca de 200 MB)")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as t:
        arq = os.path.join(t, nome); h = hashlib.sha256()
        try:
            with urllib.request.urlopen(ORIGEM + nome, timeout=60) as r, open(arq, "wb") as f:
                for b in iter(lambda: r.read(1 << 20), b""): f.write(b); h.update(b)
        except OSError as e: sys.exit(f"o download do PhotoCraft parou ({type(e).__name__}): rodar de novo")
        if h.hexdigest() != digital: sys.exit("o arquivo baixado não é o oficial (impressão digital diferente). Nada foi instalado; rodar de novo.")
        prov = alvo + ".tmp"; shutil.rmtree(prov, ignore_errors=True); os.makedirs(prov)
        z = zipfile.ZipFile(arq) if nome.endswith(".zip") else tarfile.open(arq)
        with z:
            for n in z.namelist() if nome.endswith(".zip") else z.getnames():
                if interessa(n):
                    with (z.open(n) if nome.endswith(".zip") else z.extractfile(n)) as de, open(os.path.join(prov, os.path.basename(n)), "wb") as para: shutil.copyfileobj(de, para)
        if not ambiente.WIN: os.chmod(os.path.join(prov, "photocraft-cli"), 0o755)
        shutil.rmtree(alvo, ignore_errors=True); os.replace(prov, alvo)
    v = roda(ambiente.photocraft() or "-", "--version") if ambiente.photocraft() else None
    if not v or v.returncode: sys.exit("o PhotoCraft foi baixado mas não abriu: " + (v.stderr[-300:] if v else "arquivo ausente"))
    diz("PhotoCraft instalado: " + v.stdout.strip())


def junta(arq, *chaves, valor):
    """põe a nossa entrada no arquivo de configuração sem apagar o que a pessoa já tem lá."""
    d = {}
    if os.path.exists(arq):
        try: d = json.load(open(arq, encoding="utf-8-sig"))
        except ValueError: shutil.copy2(arq, arq + ".anterior")
    x = d if isinstance(d, dict) else {}; d = x
    for c in chaves[:-1]: x = x.setdefault(c, {})
    x[chaves[-1]] = valor; os.makedirs(os.path.dirname(arq), exist_ok=True)
    with open(arq, "w", encoding="utf-8", newline="\n") as f: json.dump(d, f, ensure_ascii=False, indent=2)


def registra_mcp(py):
    """um arquivo por programa, todos nesta pasta: qualquer IA aberta aqui encontra o seu."""
    script = os.path.join(RAIZ, "tools", "mcp_photocraft.py"); s = {"command": py, "args": [script]}; j = lambda *p: os.path.join(RAIZ, *p)
    junta(j(".mcp.json"), "mcpServers", "photocraft", valor={"type": "stdio", **s})                          # Claude Code
    junta(j(".cursor", "mcp.json"), "mcpServers", "photocraft", valor=s)                                      # Cursor
    junta(j(".gemini", "settings.json"), "mcpServers", "photocraft", valor=s)                                 # Gemini CLI
    junta(j(".gemini", "settings.json"), "context", "fileName", valor=["AGENTS.md"])
    junta(j(".vscode", "mcp.json"), "servers", "photocraft", valor={"type": "stdio", **s})                   # VS Code / Copilot
    junta(j("opencode.json"), "mcp", "photocraft", valor={"type": "local", "command": [py, script], "enabled": True})
    c = j(".codex", "config.toml"); velho = open(c, encoding="utf-8").read() if os.path.exists(c) else ""      # Codex
    ini, fim = "# estudio: inicio\n", "# estudio: fim\n"
    if ini in velho and fim in velho: velho = velho[:velho.index(ini)] + velho[velho.index(fim) + len(fim):]
    os.makedirs(os.path.dirname(c), exist_ok=True)
    with open(c, "w", encoding="utf-8", newline="\n") as f: f.write((velho.rstrip() + "\n\n" if velho.strip() else "") + ini + "[mcp_servers.photocraft]\ncommand = " + json.dumps(py) + "\nargs = [" + json.dumps(script) + "]\n" + fim)
    diz("MCP do PhotoCraft registrado nesta pasta para Claude Code, Codex, Cursor, Gemini CLI, VS Code e opencode")


def pastas(py):
    for d in (os.path.join(ambiente.TRAB, "in"), os.path.join(ambiente.TRAB, "out"), ambiente.MEU): os.makedirs(d, exist_ok=True)
    p = os.path.join(ambiente.MEU, "preferencias.md")
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write("# Preferências\n\n<!-- A IA preenche conversando, e a pessoa pode editar. Só entra o que vale sempre: quem ela é, para quem cria, padrão de entrega, o que nunca quer. Gosto de uma peça fica na peça. -->\n")
    with open(os.path.join(ambiente.MEU, "ambiente.json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"python": py, "photocraft": ambiente.photocraft(), "sistema": platform.platform()}, f, ensure_ascii=False, indent=1)


def atualizar():
    if not os.path.isdir(os.path.join(RAIZ, ".git")) or not shutil.which("git"): sys.exit("esta cópia não veio pelo git: baixar o estúdio de novo e copiar para lá as pastas meu/ e trabalho/")
    antes = roda("git", "-C", RAIZ, "rev-parse", "HEAD").stdout.strip(); r = roda("git", "-C", RAIZ, "pull", "--ff-only")
    if r.returncode: sys.exit("não atualizei para não perder mudança feita aqui nos arquivos do estúdio:\n" + r.stderr[-500:])
    if antes != roda("git", "-C", RAIZ, "rev-parse", "HEAD").stdout.strip(): diz("novidades:\n" + roda("git", "-C", RAIZ, "log", "--format=- %s", antes + "..HEAD").stdout)
    else: diz("já é a versão mais nova")


def main():
    if set(sys.argv[1:]) - {"--atualizar"}: print(__doc__); return 0
    if "--atualizar" in sys.argv:
        atualizar(); return subprocess.run([sys.executable, os.path.abspath(__file__)]).returncode      # o instalador novo, não este que já está na memória
    py = python_do_estudio(); instala_photocraft(); registra_mcp(py); pastas(py); diz("")
    r = subprocess.run([py, os.path.join(RAIZ, "tools", "verificar.py")]).returncode
    if r == 0:
        diz(f"\nPRONTO. Python do estúdio: {py}" + ("" if py == sys.executable else "   (usar este, e não o do sistema)"))
        diz("Falta só reabrir a IA NESTA pasta e aceitar o servidor 'photocraft' quando ela perguntar. Até lá, tools/lamina.py já monta peças sem o MCP.")
    return r


if __name__ == "__main__":
    sys.exit(main())
