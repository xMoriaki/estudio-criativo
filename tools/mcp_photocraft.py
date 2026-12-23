"""Servidor MCP do estúdio: o PhotoCraft, já aberto com os presets dentro. É o que o instalar.py registra na IA; não se roda à mão.

Fica no meio da conversa entre a IA e o `photocraft-cli mcp` e só faz três coisas:
  1. quando o primeiro documento abre (antes disso o PhotoCraft recusa), instala os estilos e ações "Workflow" (ele os esquece toda vez que fecha), mais os de meu/presets.json;
  2. depois de salvar um PSD, grava nele a quebra linha a linha (linhas.py), para o texto não mudar de linha no Photoshop;
  3. acha o PhotoCraft e a pasta de trabalho deste computador. O resto passa sem mudança.
"""
import json, os, subprocess, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente

MEU_ID = "estudio-presets"


def diz(t): print("[estudio]", t, file=sys.stderr, flush=True)


def main():
    cli = ambiente.photocraft()
    if not cli: diz("PhotoCraft não encontrado: rodar python instalar.py"); return 1
    for d in ("in", "out"): os.makedirs(os.path.join(ambiente.TRAB, d), exist_ok=True)
    p = subprocess.Popen([cli, "mcp", "--headless", "--automation-read-root", ambiente.TRAB, "--automation-write-root", ambiente.TRAB], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    trava, salvando, abrindo, segura = threading.Lock(), {}, set(), []
    def instala():
        import presets
        manda(json.dumps({"jsonrpc": "2.0", "id": MEU_ID, "method": "tools/call", "params": {"name": "command_batch", "arguments": {"steps": presets.instalar(), "stop_on_error": False}}}).encode())

    def manda(b):
        with trava: p.stdin.write(b if b.endswith(b"\n") else b + b"\n"); p.stdin.flush()

    def sai(b): sys.stdout.buffer.write(b); sys.stdout.buffer.flush()

    def volta():
        for l in p.stdout:
            try: m = json.loads(l)
            except ValueError: m = {}
            if isinstance(m, dict) and m.get("id") == MEU_ID:
                r = m.get("result") or {}; diz("presets instalados" if "result" in m and not r.get("isError") else f"presets: {str(m)[:300]}")
                sai(b"".join(segura)); segura.clear(); continue
            chave = json.dumps(m.get("id")) if isinstance(m, dict) and "id" in m and "method" not in m else None
            if chave in abrindo and "result" in m and not m["result"].get("isError"):      # a resposta espera os presets entrarem (~0,2 s)
                abrindo.clear(); abrindo.add(None)
                try: instala(); segura.append(l); continue
                except (Exception, SystemExit) as e: diz(f"sem presets nesta sessão: {e}")
            alvo = salvando.pop(chave, None) if chave else None
            if alvo and os.path.isfile(alvo):
                try: import linhas; linhas.gravar(alvo)
                except (Exception, SystemExit) as e: diz(f"linhas.py em {alvo}: {e}")
            if segura: segura.append(l)
            else: sai(l)
        os._exit(p.wait())      # o PhotoCraft fechou: a IA precisa ver a conexão cair

    threading.Thread(target=volta, daemon=True).start()
    try:
        for l in sys.stdin.buffer:
            try: m = json.loads(l)
            except ValueError: m = {}
            if isinstance(m, dict) and m.get("method") == "tools/call":
                q = m.get("params") or {}; c = (q.get("arguments") or {}).get("path")
                if q.get("name") in ("doc_new", "doc_open") and None not in abrindo: abrindo.add(json.dumps(m.get("id")))
                if q.get("name") in ("doc_save", "doc_export") and str(c).lower().endswith(".psd"): salvando[json.dumps(m.get("id"))] = os.path.join(ambiente.TRAB, c)
            manda(l)
    except (OSError, ValueError): pass
    try: p.stdin.close(); p.wait(20)
    except (OSError, subprocess.TimeoutExpired): p.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
