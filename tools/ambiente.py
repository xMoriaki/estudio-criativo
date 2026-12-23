"""Onde fica cada coisa neste computador. Todo script pergunta aqui; nenhum caminho de máquina é escrito em outro lugar.

  python tools/ambiente.py          mostra o que foi encontrado
Trocar de lugar: variáveis PHOTOCRAFT_WORK (pasta de trabalho), PHOTOCRAFT_CLI, NAVEGADOR, CODEX_EXE, AGY_EXE.
"""
import glob, os, shutil, sys, sysconfig

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEU = os.environ.get("ESTUDIO_MEU") or os.path.join(RAIZ, "meu")               # o que este computador aprendeu (nunca vai para o repositório)
TRAB = os.environ.get("PHOTOCRAFT_WORK") or os.path.join(RAIZ, "trabalho")     # in/ e out/ dos projetos
PROGRAMAS = os.path.join(RAIZ, "programas")
WIN, MAC = os.name == "nt", sys.platform == "darwin"
CASA = os.path.expanduser("~")


def _primeiro(*caminhos):
    return next((c for c in caminhos if c and os.path.isfile(c)), None)


def photocraft():
    """o photocraft-cli: a cópia da pasta programas/ (instalar.py), o instalado no sistema ou o do PATH. None = falta."""
    n = "photocraft-cli" + (".exe" if WIN else "")
    aqui = sorted(glob.glob(os.path.join(glob.escape(PROGRAMAS), "photocraft", "**", n), recursive=True))
    return _primeiro(os.environ.get("PHOTOCRAFT_CLI"), *aqui[::-1],
                     os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "ArtCraft", "PhotoCraft", n) if WIN else None,
                     "/Applications/PhotoCraft.app/Contents/MacOS/photocraft-cli" if MAC else None, shutil.which("photocraft-cli"))


def programa_python(nome):
    """programa instalado pelo pip (pinterest-dl...), que muitas vezes não está no PATH."""
    n = nome + (".exe" if WIN else ""); esquema = "nt_user" if WIN else "posix_user"
    pastas = [os.path.dirname(sys.executable), sysconfig.get_path("scripts"), sysconfig.get_path("scripts", esquema)]
    return _primeiro(*[os.path.join(p, n) for p in pastas if p], shutil.which(nome))


def navegador():
    """Edge, Chrome ou Chromium, para virar HTML em imagem."""
    pf = [os.environ.get(v, "") for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")] if WIN else []
    c = [os.path.join(p, *r.split("/")) for r in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe") for p in pf if p]
    if MAC:
        c = [f"/Applications/{a}.app/Contents/MacOS/{a}" for a in ("Google Chrome", "Microsoft Edge", "Chromium")]
    return _primeiro(os.environ.get("NAVEGADOR"), *c, *[shutil.which(n) for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")])


def agy():
    return _primeiro(os.environ.get("AGY_EXE"), shutil.which("agy"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", "agy.exe") if WIN else os.path.join(CASA, ".local", "bin", "agy"))


def fontes_do_usuario():
    """pasta onde este usuário instala fonte sem ser administrador."""
    if WIN:
        return os.path.join(os.environ.get("LOCALAPPDATA", CASA), "Microsoft", "Windows", "Fonts")
    return os.path.join(CASA, "Library", "Fonts") if MAC else os.path.join(CASA, ".local", "share", "fonts")


def fontes_do_sistema():
    if WIN:
        return [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")]
    return ["/System/Library/Fonts", "/Library/Fonts"] if MAC else ["/usr/share/fonts", "/usr/local/share/fonts"]


if __name__ == "__main__":
    import saida  # noqa: F401
    for k, v in (("pasta do estúdio", RAIZ), ("aprendizado", MEU), ("trabalho", TRAB), ("PhotoCraft", photocraft()), ("navegador", navegador()),
                 ("agy", agy()), ("pinterest-dl", programa_python("pinterest-dl")), ("fontes do usuário", fontes_do_usuario())):
        print(f"{k:18} {v or 'não encontrado'}")
