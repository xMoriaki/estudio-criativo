"""Gera imagens pelo Codex CLI (conta ChatGPT da pessoa, sem API), já no tamanho da lâmina. Reserva: nano.py (agy).

Uso:
  python codex_img.py "descrição da imagem" -o <pasta> [--nome arquivo] [--lamina 1080x1350] [--foco centro|topo|base] [--ref imagem.png]

Como funciona:
- Chama o `codex exec` (do PATH ou de dentro do app Codex da Microsoft Store),
  em sandbox só-leitura e sem stdin, pedindo UMA imagem com a ferramenta de imagem embutida
  (nunca o script/API do skill imagegen).
- A imagem fica em ~/.codex/generated_images/<thread_id>/. Em 4:5 a ferramenta entrega
  ~1122x1402 (já maior que 1080x1350), então o ajuste só reduz e recorta. ~40 s por imagem.
- Guarda a original como <nome>_original.png e gera <nome>.png no tamanho da lâmina
  (mesmo ajuste do nano.py).
"""
import argparse, glob, json, math, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nano import ajustar, guardar_anterior  # noqa: E402

GERADAS = os.path.join(os.path.expanduser("~"), ".codex", "generated_images")


def achar_codex():
    if os.environ.get("CODEX_EXE"):
        return os.environ["CODEX_EXE"]
    if shutil.which("codex"):
        return shutil.which("codex")
    if os.name == "nt":      # dentro do app Codex da Microsoft Store, fora do PATH
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-AppxPackage OpenAI.Codex).InstallLocation"], capture_output=True, text=True)
        exe = os.path.join(r.stdout.strip() or "-", "app", "resources", "codex.exe")
        if os.path.exists(exe):
            return exe
    raise SystemExit("Codex não encontrado (app OpenAI.Codex ou `codex` no PATH).")


def gerar(descricao, pasta, nome, w, h, espera, refs=()):
    g = math.gcd(w, h)
    prop = f"{w // g}:{h // g}"
    orient = "vertical" if h > w else ("horizontal" if w > h else "quadrada")
    pedido = (
        "Use só a ferramenta de geração de imagem embutida (não use scripts, terminal nem a API). "
        f"Gere UMA imagem, proporção {prop} ({orient}), o maior tamanho possível, qualidade alta, "
        f"e não faça mais nada. Descrição: {descricao}"
    )
    try:
        r = subprocess.run([achar_codex(), "exec", "--skip-git-repo-check", "-s", "read-only", "--json", pedido, *[x for f in refs for x in ("-i", os.path.abspath(f))]],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=espera)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"Codex passou de {espera} s sem entregar a imagem: repetir, ou --espera 600; se insistir, usar nano.py")
    thread, msgs = None, []
    for linha in r.stdout.splitlines():
        try:
            ev = json.loads(linha)
        except ValueError:
            continue
        if ev.get("type") == "thread.started":
            thread = ev.get("thread_id")
        it = ev.get("item") or {}
        if it.get("type") == "agent_message" and it.get("text"):
            msgs.append(it["text"])
        if ev.get("type") in ("error", "turn.failed"):
            msgs.append(json.dumps(ev, ensure_ascii=False)[:400])
    imgs = sorted(glob.glob(os.path.join(GERADAS, thread or "-", "*")), key=os.path.getmtime) if thread else []
    if not imgs:
        print("Codex não gerou imagem.", *msgs[-3:], r.stderr.strip()[-600:], sep="\n", file=sys.stderr)
        raise SystemExit(1)
    os.makedirs(pasta, exist_ok=True)
    ext = os.path.splitext(imgs[-1])[1]
    orig = os.path.join(pasta, f"{nome}_original{ext}")
    guardar_anterior(pasta, nome); shutil.copy2(imgs[-1], orig)
    return orig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("descricao")
    ap.add_argument("-o", required=True, help="pasta de saída")
    ap.add_argument("--nome", default="codex", help="nome base do arquivo")
    ap.add_argument("--lamina", default="1080x1350", help="tamanho final LxA")
    ap.add_argument("--foco", default="centro", choices=["centro", "topo", "base"])
    ap.add_argument("--espera", type=int, default=300, help="segundos de limite")
    ap.add_argument("--ref", action="append", default=[], help="imagem de referência (repetir para várias): mesma persona fictícia ou mesmo objeto em outra cena; nunca pessoa real")
    a = ap.parse_args()
    for f in a.ref:
        if not os.path.exists(f):
            raise SystemExit(f"referência não encontrada: {f}")
    w, h = map(int, a.lamina.lower().split("x"))
    orig = gerar(a.descricao, a.o, a.nome, w, h, a.espera, a.ref)
    from PIL import Image
    ow, oh = Image.open(orig).size
    dest = os.path.join(a.o, f"{a.nome}.png")
    esc = ajustar(orig, dest, w, h, a.foco)
    print(f"original {ow}x{oh} → {dest} ({w}x{h}, escala {esc:.2f}×)")


if __name__ == "__main__":
    main()
