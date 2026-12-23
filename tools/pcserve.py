"""PhotoCraft à parte, dirigido por Python: monta lâminas por roteiro, sem reiniciar a IA quando entra fonte nova.

Uso num roteiro .py:
  import sys; sys.path.insert(0, "tools"); from pcserve import PC
  pc = PC()                                   # abre um photocraft-cli serve novo (relê as fontes instaladas)
  pc.abrir("out/x.pcraft") ou pc.novo(2160, 1350, "#ffffff")
  r = pc("type.create", text="Oi", x=10, y=80, font="Jost-ExtraBold", size=60, color="#111111")   # → r["layer"]
  pc.colocar("in/x/objeto.png", centro=(540, 675), escala=100)      pc.salvar("out/x.pcraft"); pc.fechar()
Caminhos relativos à pasta de trabalho (trabalho/). Erro de comando levanta exceção com o id (pc.tenta(...) ignora).
Fonte que não está instalada PARA o roteiro (o PhotoCraft só avisaria e trocaria a letra); outros avisos vão para a tela e pc.avisos.
salvar() não grava por cima de .psd/.pcraft que não saiu deste mesmo roteiro: pode ter edição do usuário. Para trocar de
propósito: pc.salvar(caminho, trocar=True). Se o arquivo não é exatamente o que um roteiro gravou (alguém editou), guarda antes uma cópia
<nome>.anterior.<ext>, e a cópia nunca é sobrescrita: a próxima leva data e hora.
PSD da faixa inteira pede ~1,1 GB de memória ao abrir: fazer sozinho, nunca em paralelo com outros PhotoCraft.
O processo termina com o roteiro: salvar sempre em .pcraft no fim (sem perda). Documentos do MCP não são tocados.
"""
import hashlib, json, os, shutil, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saida  # noqa: F401  (saída em UTF-8)
import ambiente, linhas

CLI, TRAB = ambiente.photocraft(), ambiente.TRAB


def _marca(alvo): return os.path.join(TRAB, "out", "_rascunho", "_gravados", hashlib.md5(os.path.normcase(os.path.abspath(alvo)).encode()).hexdigest() + ".json")
def _estado(alvo): s = os.stat(alvo); return [s.st_size, s.st_mtime_ns]


def nosso(alvo):
    """True se o arquivo está exatamente como um roteiro o gravou (ninguém editou depois)."""
    try:
        with open(_marca(alvo), encoding="utf-8") as f:
            return json.load(f)["estado"] == _estado(alvo)
    except (OSError, ValueError, KeyError):
        return False


def material(origem, destino):
    """copia o material de um roteiro para a pasta de trabalho. Pode rodar em várias lâminas ao mesmo tempo:
    só copia o que falta ou mudou, e o arquivo só aparece no destino quando está inteiro."""
    for raiz, _, nomes in os.walk(origem):
        para = os.path.normpath(os.path.join(destino, os.path.relpath(raiz, origem))); os.makedirs(para, exist_ok=True)
        for n in nomes:
            a, b = os.path.join(raiz, n), os.path.join(para, n); igual = lambda: os.path.exists(b) and os.path.getsize(b) == os.path.getsize(a) and int(os.path.getmtime(b)) == int(os.path.getmtime(a))
            if igual():
                continue
            tmp = f"{b}.{os.getpid()}.tmp"; shutil.copy2(a, tmp)
            try:
                os.replace(tmp, b)
            except PermissionError:      # outra lâmina já trocou e está lendo
                os.remove(tmp)
                if not igual():
                    raise


class PC:
    def __init__(self, espera=300):
        if not CLI:
            raise SystemExit("PhotoCraft não encontrado: python instalar.py")
        os.makedirs(os.path.join(TRAB, "in"), exist_ok=True); os.makedirs(os.path.join(TRAB, "out"), exist_ok=True)
        self.espera, self.avisos, self.meus = espera, [], set()
        self.p = subprocess.Popen([CLI, "serve", "--automation-read-root", TRAB, "--automation-write-root", TRAB], cwd=TRAB,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.n = 0

    def pede(self, metodo, **params):
        relogio = threading.Timer(self.espera, self.p.kill); relogio.start()   # travou: encerra só este processo, nunca o do MCP
        try:
            return self._pede(metodo, params)
        finally:
            relogio.cancel()

    def _pede(self, metodo, params):
        self.n += 1
        try:
            self.p.stdin.write(json.dumps({"id": self.n, "method": metodo, "params": params}) + "\n"); self.p.stdin.flush()
        except (OSError, ValueError):
            try:
                self.p.stdin.close()      # fechar aqui, senão o Python reclama no fim do roteiro
            except (OSError, ValueError):
                pass
            raise RuntimeError(f"PhotoCraft já tinha fechado antes de {metodo}") from None
        while True:
            l = self.p.stdout.readline()
            if not l:
                raise RuntimeError(f"PhotoCraft fechou (ou passou de {self.espera} s) em {metodo}")
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get("id") == self.n:
                if r.get("error") or r.get("ok") is False:
                    raise RuntimeError(f"{metodo} {json.dumps(params, ensure_ascii=False)[:300]}: {r.get('error') or r}")
                res = r.get("result", r)
                for a in (res.get("warnings") or []) if isinstance(res, dict) else []:
                    if "is not installed" in str(a):
                        raise RuntimeError(f"fonte faltando: {a} -> python tools/fontes.py instalar <pasta> e abrir um PC() novo")
                    self.avisos.append(str(a))
                    if "flattened" not in str(a) or str(params.get("path", "")).lower().endswith((".psd", ".pcraft")):   # PNG/JPG sempre achata
                        print("AVISO PhotoCraft:", a)
                return res

    def __call__(self, id_, **params):
        return self.pede("engine.execute", command=id_, params=params)

    def tenta(self, id_, **params):
        try:
            return self(id_, **params)
        except RuntimeError:
            return None

    def novo(self, w, h, fundo="white", nome="sem nome"): return self.pede("doc.new", width=w, height=h, background=fundo, name=nome)
    def abrir(self, c): return self.pede("doc.open", path=c)
    def salvar(self, c, trocar=False, **k):
        alvo = os.path.join(TRAB, c); os.makedirs(os.path.dirname(alvo), exist_ok=True); r, e = os.path.splitext(alvo)
        if e.lower() in (".psd", ".psb", ".pcraft") and os.path.exists(alvo) and alvo not in self.meus:
            if not trocar:
                raise RuntimeError(f"{c} já existe e pode ter edição do usuário; use outro nome ou salvar(..., trocar=True)")
            if not nosso(alvo):
                copia = f"{r}.anterior{e}"
                if os.path.exists(copia):
                    copia = f"{r}.anterior_{time.strftime('%Y%m%d_%H%M%S')}{e}"
                shutil.copy2(alvo, copia); print("havia edição (ou origem desconhecida): cópia em", copia)
        res = self.pede("doc.save", path=c, **k); self.meus.add(alvo)
        if e.lower() == ".psd" and os.path.exists(alvo):
            linhas.gravar(alvo)      # diz ao Photoshop para quebrar linha a linha, como o PhotoCraft
        if e.lower() in (".psd", ".psb", ".pcraft") and os.path.exists(alvo):
            with open(saida.pasta(_marca(alvo)), "w", encoding="utf-8") as f:
                json.dump({"arquivo": c, "estado": _estado(alvo)}, f)
        return res

    def colocar(self, c, centro, escala=100): return self.pede("doc.place", path=c, center=list(centro), scale=escala)

    def fechar(self):
        try:
            self.p.stdin.close()
        except OSError:      # o processo já tinha morrido
            pass
        try:
            self.p.wait(30)
        except subprocess.TimeoutExpired:
            self.p.kill()
