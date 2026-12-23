"""Gera imagens com o Nano Banana pelo Antigravity CLI (agy), sem API, já no tamanho da lâmina.

Uso:
  python nano.py "descrição da imagem" -o <pasta> [--nome arquivo] [--lamina 1080x1350] [--foco centro|topo|base]
  python nano.py --ajustar <imagem> -o <pasta> [--nome arquivo] [--lamina 1080x1350] [--foco ...]

Como funciona:
- Chama `agy -p` (modo accept-edits, sem liberar comandos de terminal) pedindo a imagem ao
  subagente image-generator. A ferramenta do Nano Banana no agy só escolhe a proporção
  (sem 4:5) e entrega ~1 MP (3:4 → 864x1152).
- O agy responde antes de a imagem ficar pronta e a salva na pasta interna dele
  (~/.gemini/antigravity-cli/brain/<conversa ou subagente>/). Se o agy registrar erro
  (ex.: cota esgotada, HTTP 429), o script para na hora e diz quando a cota volta.
  Senão, espera o arquivo, guarda a
  original como <nome>_original.<ext> e gera <nome>.png no tamanho da lâmina:
  amplia (Lanczos) até cobrir a lâmina, recorta no foco escolhido e aplica uma nitidez leve.
- Com --ajustar, só faz o ajuste de tamanho numa imagem que já existe.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, saida  # noqa: E402

AGY = ambiente.agy()
BRAIN = os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli", "brain")
EXTS = (".png", ".jpg", ".jpeg", ".webp")


def proporcao_para(w, h):
    """Proporção do agy mais próxima da lâmina (ele não tem 4:5)."""
    opcoes = {"1:1": 1, "2:3": 2 / 3, "3:2": 1.5, "3:4": 0.75, "4:3": 4 / 3, "9:16": 9 / 16, "16:9": 16 / 9}
    alvo = w / h
    # prefere a opção um pouco mais alta que a lâmina, para recortar só em cima/embaixo
    altas = {k: v for k, v in opcoes.items() if v <= alvo}
    base = altas or opcoes
    return min(base, key=lambda k: abs(base[k] - alvo))


def guardar_anterior(pasta, nome):
    """gerar de novo com o mesmo nome não apaga a imagem anterior (custou cota, e pode ser a aprovada): vai para _anteriores/."""
    velhos = [f for f in glob.glob(os.path.join(glob.escape(pasta), "*")) if re.fullmatch(re.escape(nome) + r"(_original)?\.\w+", os.path.basename(f)) and f.lower().endswith(EXTS)]
    for f in velhos:
        b, e = os.path.splitext(os.path.basename(f)); d = os.path.join(pasta, "_anteriores"); os.makedirs(d, exist_ok=True)
        shutil.move(f, os.path.join(d, f"{b}_{time.strftime('%Y%m%d_%H%M%S')}{e}"))
    if velhos:
        print(f"a versão anterior de '{nome}' foi para {os.path.join(pasta, '_anteriores')}")


def ajustar(origem, destino, w, h, foco):
    from PIL import Image, ImageFilter
    im = Image.open(origem)
    if "A" in im.getbands() or "transparency" in im.info:      # transparente virava preto
        im = im.convert("RGBA"); b = Image.new("RGBA", im.size, "white"); b.alpha_composite(im); im = b
    im = im.convert("RGB")
    esc = max(w / im.width, h / im.height)
    nw, nh = round(im.width * esc), round(im.height * esc)
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2
    y = {"topo": 0, "base": nh - h}.get(foco, (nh - h) // 2)
    im = im.crop((x, y, x + w, y + h))
    if esc > 1:
        im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    im.save(destino, optimize=True)
    return esc


def _arvore(conv):
    """A conversa do agy e as dos subagentes que ela criou (o image-generator roda num subagente)."""
    pastas, fila = [], [conv]
    while fila:
        c = fila.pop()
        if not c or c in pastas:
            continue
        pastas.append(c)
        for f in glob.glob(os.path.join(BRAIN, c, ".system_generated", "subagents", "*.json")):
            fila.append(os.path.splitext(os.path.basename(f))[0])
    return [os.path.join(BRAIN, c) for c in pastas]


def _erro_do_agy(pastas):
    """Erro registrado nos logs do agy (ex.: cota do Nano Banana esgotada), ou None."""
    for p in pastas:
        log = os.path.join(p, ".system_generated", "logs", "transcript.jsonl")
        if not os.path.exists(log):
            continue
        for linha in open(log, encoding="utf-8", errors="replace"):
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if d.get("status") == "ERROR":
                msg = d.get("error") or d.get("content") or ""
                m = re.search(r"reset after ([0-9hms]+)", msg)
                if "429" in msg or "quota" in msg.lower() or "RESOURCE_EXHAUSTED" in msg:
                    volta = f" A cota volta em {m.group(1)}." if m else ""
                    return f"cota do Nano Banana esgotada (HTTP 429).{volta}"
                return msg[:400]
    return None


def gerar(descricao, pasta, nome, proporcao, espera):
    if not AGY:
        raise SystemExit("agy (Antigravity CLI) não encontrado: usar outro gerador (AGENTS.md, Imagens)")
    prompt = (
        "Use o subagente image-generator (Nano Banana) para gerar UMA imagem. "
        f"Proporção {proporcao}. Sem texto, sem marca d'água, sem logotipos. "
        f"Nome da imagem: {nome}. Descrição: {descricao} "
        "Chame a geração de imagem uma única vez: não refaça, não edite e não gere variações "
        "(cada chamada gasta a cota). "
        "Não rode comandos de terminal; apenas gere a imagem e informe onde ela foi salva."
    )
    inicio = time.time()
    r = subprocess.run([AGY, "-p", prompt, "--mode", "accept-edits", "--output-format", "json",
                        "--print-timeout", f"{espera}s"],
                       cwd=pasta, capture_output=True, text=True, encoding="utf-8", errors="replace")
    conv = None
    for linha in reversed(r.stdout.strip().splitlines()):
        try:
            conv = json.loads(linha)["conversation_id"]; break
        except (ValueError, KeyError, TypeError):
            continue
    # O agy responde antes de a imagem ficar pronta, e ela pode cair na pasta da conversa
    # principal ou na de um subagente. Procuramos na árvore da conversa e, por garantia,
    # em qualquer conversa, uma imagem criada depois do início com o nome pedido.
    # O prazo conta a partir da resposta do agy, para o tempo dele não comer a espera.
    limite = time.time() + espera
    while True:
        pastas = _arvore(conv) if conv else []
        novas = [f for p in (pastas or [os.path.join(BRAIN, "*")]) for f in glob.glob(os.path.join(p, "*"))
                 if f.lower().endswith(EXTS) and os.path.getmtime(f) >= inicio - 2]
        if not novas:
            novas = [f for f in glob.glob(os.path.join(BRAIN, "*", "*"))
                     if f.lower().endswith(EXTS) and os.path.getmtime(f) >= inicio - 2
                     and os.path.basename(f).lower().startswith(nome.lower())]
        if novas:
            time.sleep(1)  # garante que terminou de gravar
            com_nome = [f for f in novas if os.path.basename(f).lower().startswith(nome.lower())]
            achada = max(com_nome or novas, key=os.path.getmtime)
            original = os.path.join(pasta, f"{nome}_original{os.path.splitext(achada)[1].lower()}")
            guardar_anterior(pasta, nome); shutil.copy2(achada, original)
            return original, conv, int(time.time() - inicio)
        erro = _erro_do_agy(pastas)
        if erro:
            sys.exit(f"{nome}: o agy não gerou a imagem: {erro} (conversa {conv})")
        if time.time() > limite:
            if not conv:
                sys.exit("agy não devolveu uma conversa válida:\n" + (r.stdout + r.stderr)[-1500:])
            sys.exit(f"{nome}: nenhuma imagem apareceu em {espera}s depois da resposta do agy (conversa {conv}).")
        time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("descricao", nargs="?")
    ap.add_argument("-o", required=True, help="pasta de saída")
    ap.add_argument("--nome", default="nano", help="nome base do arquivo")
    ap.add_argument("--lamina", default="1080x1350", help="tamanho final LxA")
    ap.add_argument("--foco", default="centro", choices=["centro", "topo", "base"], help="onde manter ao recortar")
    ap.add_argument("--proporcao", help="forçar proporção do agy (padrão: a mais próxima da lâmina)")
    ap.add_argument("--espera", type=int, default=240, help="segundos para esperar a imagem")
    ap.add_argument("--ajustar", help="só ajustar uma imagem existente ao tamanho da lâmina")
    a = ap.parse_args()

    w, h = (int(v) for v in a.lamina.lower().split("x"))
    os.makedirs(a.o, exist_ok=True)
    if a.ajustar:
        original, info = a.ajustar, "ajuste de imagem existente"
        if os.path.abspath(original).lower() == os.path.abspath(os.path.join(a.o, a.nome + ".png")).lower():
            sys.exit("o ajuste gravaria por cima da original: usar outro --nome ou outra pasta")
    else:
        if not a.descricao:
            sys.exit("Informe a descrição da imagem ou use --ajustar <imagem>.")
        prop = a.proporcao or proporcao_para(w, h)
        original, conv, seg = gerar(a.descricao, a.o, a.nome, prop, a.espera)
        info = f"{seg}s | proporção {prop} | conversa {conv}"

    from PIL import Image
    ow, oh = Image.open(original).size
    final = os.path.join(a.o, a.nome + ".png")
    esc = ajustar(original, final, w, h, a.foco)
    print(f"final: {final} | {w}x{h} | original {ow}x{oh} ampliada {esc:.2f}x | {info}")


if __name__ == "__main__":
    main()
