"""Confere a instalação. Não altera nada, não gera imagem e não mostra chave.  python tools/verificar.py   (saída 1 = falta algo obrigatório)"""
import glob, importlib.util, json, os, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import ambiente, saida  # noqa: E402,F401
ruim = 0


def diz(ok, nome, dica="", obrig=True):
    global ruim; ruim += (not ok and obrig)
    print(f"  {'ok   ' if ok else 'FALTA' if obrig else 'opc. '} {nome}" + ("" if ok or not dica else f" -> {dica}"), flush=True)


def mcp():
    """conversa de verdade com o servidor: abre documento, confere que os presets entraram. "" = tudo certo."""
    p = subprocess.Popen([sys.executable, os.path.join(AQUI, "mcp_photocraft.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    import threading
    fim = threading.Timer(50, p.kill); fim.start(); n = 0

    def pede(metodo, **k):
        nonlocal n; n += 1; p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": metodo, "params": k}).encode() + b"\n"); p.stdin.flush()
        for l in p.stdout:
            r = json.loads(l)
            if r.get("id") == n: return json.dumps(r.get("result", r.get("error")), ensure_ascii=False)
        raise RuntimeError("o servidor fechou: " + p.stderr.read().decode("utf-8", "replace")[-200:])
    try:
        import presets
        pede("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "verificar", "version": "1"}); p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        pede("tools/call", name="doc_new", arguments={"width": 40, "height": 40}); a = pede("tools/call", name="command_run", arguments={"id": "actions.list", "params": {}}); s = pede("tools/call", name="command_run", arguments={"id": "style.presets.list", "params": {}})
        falta = [x for x in presets.ACOES if x not in a] + [x for x in presets.ESTILOS if x not in s]; return "presets que não entraram: " + ", ".join(falta) if falta else ""
    except (OSError, ValueError, RuntimeError) as e: return str(e)[-200:]
    finally:
        fim.cancel(); p.stdin.close(); p.stdout.close(); p.stderr.close()
        try: p.wait(15)
        except subprocess.TimeoutExpired: p.kill()


def main():
    print("Obrigatório")
    diz(sys.version_info >= (3, 9), f"Python {sys.version_info[0]}.{sys.version_info[1]}", "python.org, 3.9 ou mais novo")
    for m in ("PIL", "numpy", "fontTools"): diz(importlib.util.find_spec(m) is not None, m, "python instalar.py")
    ruins = []
    for p in glob.glob(os.path.join(AQUI, "*.py")):
        try: compile(open(p, encoding="utf-8").read(), p, "exec")
        except SyntaxError as e: ruins.append(f"{os.path.basename(p)}: {e}")
    diz(not ruins, "scripts de tools/", "; ".join(ruins)); pc = ambiente.photocraft(); diz(bool(pc), "PhotoCraft", "python instalar.py")
    if pc:
        try:
            from pcserve import PC
            p = PC(espera=40); p.novo(40, 40); p.fechar(); erro = ""
        except (SystemExit, Exception) as e: erro = str(e)[-160:]
        diz(not erro, "montagem por roteiro", erro); erro = mcp(); diz(not erro, "servidor MCP com os presets", erro)
    c = os.path.join(ambiente.RAIZ, ".mcp.json"); diz(os.path.exists(c) and "mcp_photocraft" in open(c, encoding="utf-8").read(), "MCP registrado nesta pasta", "python instalar.py")
    print("Opcional (o estúdio funciona sem, com menos recursos)")
    try: import codex_img; codex_img.achar_codex(); ok = True
    except (SystemExit, Exception): ok = False
    diz(ok, "Codex (gera imagens com a conta do ChatGPT)", "instalar o Codex e entrar com a conta", False)
    diz(bool(ambiente.agy()), "agy (gera imagens com a conta do Google)", "Antigravity CLI", False)
    diz(bool(ambiente.programa_python("pinterest-dl")), "pinterest-dl (referências)", "python instalar.py", False)
    diz(bool(ambiente.navegador()), "navegador para HTML em PNG", "Chrome ou Edge", False)
    with_key = bool(os.environ.get("GOOGLE_FONTS_API_KEY")); diz(with_key, "chave do Google Fonts", "só acrescenta a lista de pesos e o corte de fonte variável; a própria pessoa põe na variável GOOGLE_FONTS_API_KEY", False)
    ps = glob.glob(os.path.join(os.environ.get("ProgramFiles", "-"), "Adobe", "Adobe Photoshop*")) if ambiente.WIN else []
    diz(bool(ps), "Photoshop no Windows (prova final do PSD)", "sem ele a entrega avisa que não foi provada lá", False)
    print("\nTudo pronto." if not ruim else f"\n{ruim} item(ns) obrigatório(s) faltando."); sys.exit(1 if ruim else 0)


if __name__ == "__main__":
    main()
