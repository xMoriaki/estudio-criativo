"""Entrega em um comando: gera os 4 itens do padrão de saída, roda todas as conferências e só então põe na pasta de entrega.

Uso:  python tools/entregar.py <faixa.psd> <Cliente>_<tema> --ficha <conceito.json> [--png faixa.png] [--fontes <pasta>]... [-o <pasta de entrega>] [--trocar] [--lamina 1080] [--sem-photoshop]

  <faixa.psd>  o PSD montado (ou o editado pelo usuário: é lido, nunca alterado). --png = prova da faixa salva na montagem.
  -o           padrão: trabalho/out/<Cliente>_<tema>
  --lamina     largura de cada lâmina, quando não for 1080 (banner 1200×628: --lamina 1200)
Gera: _TODAS.psd (cópia), _laminas.zip, fontes.zip, _preview.jpg. Tudo nasce em out/_rascunho/entrega_<nome>/ e só vai para a entrega sem FALHA.
Confere: conceito.py, texto das lâminas × ficha, registro profissional (saúde), acabamento.py, ritmo.py, checkpsd.py e o PSD REABERTO no
PhotoCraft contra os PNGs. Com Photoshop instalado e sem documento aberto, abre lá uma cópia e redesenha os textos (photoshop.py). Deixa no rascunho, para olhar antes de entregar: prancha.jpg, feed.jpg (tamanho do celular) e grade.jpg (capa no perfil).
Já existe PSD na entrega: para (pode ter edição do usuário). --trocar guarda o conjunto antigo no rascunho antes.
Os números não substituem o olho: abrir as provas e dar zoom de 2× em rosto, recorte e texto pequeno.
"""
import argparse, collections, concurrent.futures, io, json, os, re, shutil, subprocess, sys, time, zipfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import numpy as np
from PIL import Image
import conceito, fontes, linhas, pcserve, photoshop, psdlib, saida

LW = 1080


def presos(arqs):
    """arquivos que outro programa segura (PSD aberto): descobrir antes de mover, para nunca deixar a entrega pela metade."""
    ruim = []
    for f in arqs:
        if os.path.exists(f):
            try:
                os.rename(f, f)
            except OSError:
                ruim.append(os.path.basename(f))
    return ruim


def palavras(t): return collections.Counter(re.findall(r"\w+", (t or "").lower()))


def texto(P, ficha):
    """(falhas, avisos): cada palavra da ficha tem de estar na lâmina dela; o que sobra vira aviso (menos assinatura, que se repete)."""
    n = P["W"] // LW; por = [[] for _ in range(n)]; falha, aviso = [], []
    for c in P["camadas"]:
        if c["texto"] and c["visivel"] and c["bounds"][2] > c["bounds"][0]:
            por[min(n - 1, max(0, (c["bounds"][0] + c["bounds"][2]) // 2 // LW))].append((c["conteudo"] or "").strip())
    rep = collections.Counter(t for l in por for t in set(l)); L = ficha.get("laminas", [])
    if len(L) != n:
        falha.append(f"a ficha tem {len(L)} lâmina(s) e o PSD {n}")
    for x in L:
        k = int(x.get("n") or 0) - 1
        if not 0 <= k < n:
            continue
        tem = sum((palavras(t) for t in por[k]), collections.Counter()); quer = palavras(x.get("texto"))
        fixo = sum((palavras(t) for t in por[k] if rep[t] > max(1, n / 2)), collections.Counter())
        falta, sobra = quer - tem, tem - quer - fixo; letras = lambda c: sorted("".join(c.elements()))
        if falta and letras(falta) == letras(sobra) and sum(falta.values()) != sum(sobra.values()):      # palavra partida em camadas (letra que atua)
            aviso.append(f"lâmina {k + 1}: palavra dividida em camadas, conferir no olho: {' '.join(falta.elements())}"); continue
        if falta:
            falha.append(f"lâmina {k + 1}: falta ou está escrito diferente: {' '.join(falta.elements())}")
        if sobra:
            aviso.append(f"lâmina {k + 1}: não está na ficha: {' '.join((tem - quer - fixo).elements())}")
    caso = ficha.get("caso") or {}; tudo = " ".join(t for l in por for t in l)
    if str(caso.get("area", "")).lower().startswith(("saude", "saúde")):
        reg = re.findall(r"\b(?:CRM|CRO|CRP|CRN|CREFITO|COREN|CRF|CRFA|CREFONO)\b[^\d]{0,8}(\d*)", tudo)
        if not reg:
            falha.append("saúde sem registro no conselho em nenhuma lâmina")
        elif any(not r.strip("0") for r in reg):
            aviso.append("registro zerado ou vazio: peça fictícia, não publicar")
        if re.search(r"\bCRM\b", tudo) and not re.search(r"M[ÉE]DIC[OA]", tudo.upper()):
            falha.append("CRM sem a palavra MÉDICO(A)")
    return falha, aviso


def roda(nome, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(AQUI, nome), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return nome, r


def grade(capa, saida):
    """a capa como aparece no perfil: corte 3:4 e ~130 px de largura (tamanho real à esquerda, 3× à direita)."""
    e = max(3 / capa.width, 4 / capa.height); w, h = round(3 / e), round(4 / e); x, y = (capa.width - w) // 2, (capa.height - h) // 2      # o maior 3:4 que cabe
    m = capa.crop((x, y, x + w, y + h)).resize((130, 173), Image.LANCZOS)
    t = Image.new("RGB", (130 + 390 + 60, 559), "white"); t.paste(m, (20, 20)); t.paste(m.resize((390, 519), Image.BICUBIC), (170, 20)); t.save(saida, quality=92)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("psd"); ap.add_argument("nome"); ap.add_argument("--ficha", required=True); ap.add_argument("--png"); ap.add_argument("--fontes", action="append", default=[])
    ap.add_argument("-o"); ap.add_argument("--trocar", action="store_true"); ap.add_argument("--lamina", type=int, default=1080); ap.add_argument("--sem-photoshop", action="store_true"); a = ap.parse_args(); t0 = time.time()
    global LW; LW = a.lamina
    fim = os.path.abspath(a.o or os.path.join(pcserve.TRAB, "out", a.nome)); ras = os.path.join(pcserve.TRAB, "out", "_rascunho", "entrega_" + a.nome); pronto = os.path.join(ras, "pronto")
    itens = [a.nome + "_TODAS.psd", a.nome + "_laminas.zip", "fontes.zip", a.nome + "_preview.jpg"]; ficha = saida.ler_json(a.ficha)
    if os.path.abspath(a.psd).startswith(ras + os.sep):
        sys.exit("o PSD de origem não pode estar dentro de " + ras)
    ruins = [x for x in [a.psd, *([a.png] if a.png else []), *a.fontes] if not os.path.exists(x)]
    if ruins:
        sys.exit("não achei: " + ", ".join(ruins))
    antigo = os.path.join(fim, itens[0]); mesmo = os.path.exists(antigo) and os.path.samefile(antigo, a.psd)
    if os.path.exists(antigo) and not a.trocar:
        sys.exit(f"{antigo} já existe e pode ter edição do usuário. Perguntar antes; com o sim, repetir com --trocar")
    shutil.rmtree(pronto, ignore_errors=True); os.makedirs(pronto); alvo = lambda i: os.path.join(pronto, itens[i]); falhas, avisos = [], []

    P = psdlib.ler(a.psd); n = P["W"] // LW
    if LW < 1 or P["W"] % LW:
        sys.exit(f"o PSD tem {P['W']} px de largura, que não é múltiplo de {LW}: passar --lamina <largura de uma lâmina>")
    if P["composta"] is None:
        sys.exit("PSD sem imagem composta: salvar de novo")
    im = Image.open(a.png).convert("RGB") if a.png else Image.fromarray(P["composta"])
    if im.size != (P["W"], P["H"]):
        sys.exit(f"--png tem {im.size}, o PSD {(P['W'], P['H'])}")
    shutil.copy2(a.psd, alvo(0)); linhas.gravar(alvo(0)); L = [im.crop((k * LW, 0, k * LW + LW, P["H"])) for k in range(n)]
    with zipfile.ZipFile(alvo(1), "w", zipfile.ZIP_STORED) as z:
        for k, x in enumerate(L):
            b = io.BytesIO(); x.save(b, "PNG"); z.writestr(f"{a.nome}_{k + 1:02d}.png", b.getvalue())
    im.save(alvo(3), quality=88); grade(L[0], os.path.join(ras, "grade.jpg"))

    f, av = texto(P, ficha); falhas += f; avisos += av; del P
    if ficha.get("peca") not in (None, a.nome):
        avisos.append(f"a ficha diz peca '{ficha['peca']}' e a entrega '{a.nome}': é a ficha certa?")
    provas = (("conceito.py", [a.ficha], True), ("fontes.py", ["zip", alvo(0), alvo(2), *[y for x in a.fontes for y in ("--extra", x)]], True),
                                 ("acabamento.py", [alvo(0), "--prancha", os.path.join(ras, "prancha.jpg"), "--feed", os.path.join(ras, "feed.jpg"), "--lamina", LW], True),
                                 ("ritmo.py", [alvo(0), "--lamina", LW], False), ("checkpsd.py", [alvo(0), alvo(1), a.nome, "--lamina", LW], True))
    with concurrent.futures.ThreadPoolExecutor(3) as ex:          # só leitura: uma não depende da outra
        feitas = list(ex.map(lambda q: (*roda(q[0], *q[1]), q[2]), provas))
    for nome, r, bloqueia in feitas:
        print(f"--- {nome} (saída {r.returncode})\n{(r.stdout + r.stderr).strip()}", flush=True)
        if r.returncode and (bloqueia or r.returncode != 2):
            falhas.append(f"{nome} não passou")
        if nome == "acabamento.py" and re.search(r"AVISO (QUEBRA|LINHAS)", r.stdout):
            falhas.append("acabamento.py: QUEBRA ou LINHAS a resolver")
        avisos += [f"{nome}: {l.strip()}" for l in r.stdout.splitlines() if l.strip().startswith("AVISO") and nome in ("ritmo.py", "conceito.py", "acabamento.py")]
        if nome == "checkpsd.py":
            avisos += [l.strip() for l in r.stdout.splitlines() if "fora de grupo" in l]
    fora = fontes.fora_do_windows(fontes.fontes_do_psd(a.psd))
    if fora:
        avisos.append(f"o sistema não enxerga {', '.join(fora)}: o Photoshop do usuário vai pedir. Rodar: python tools/fontes.py instalar <pasta>")
    # o PSD aberto de novo tem de desenhar o mesmo que os PNGs (a imagem composta gravada nele não prova isso)
    rel = os.path.relpath(ras, pcserve.TRAB).replace(os.sep, "/")
    try:
        pc = pcserve.PC(600); pc.abrir(f"{rel}/pronto/{itens[0]}"); pc.salvar(f"{rel}/reaberto.png"); pc.fechar()
        d = np.abs(np.asarray(Image.open(os.path.join(ras, "reaberto.png")).convert("RGB"), np.int16) - np.asarray(im, np.int16)); print(f"--- PSD reaberto no PhotoCraft × PNGs: diferença máxima {d.max()}")
        if d.max() > 3:
            falhas.append(f"PSD reaberto difere dos PNGs (máx. {d.max()}, {(d.max(2) > 3).mean():.2%} dos pixels)")
    except RuntimeError as e:
        falhas.append(f"o PSD não reabriu no PhotoCraft: {str(e)[:160]}")

    if not a.sem_photoshop and not falhas:
        s, av = photoshop.conferir(alvo(0), ras); avisos += [("Photoshop não conferido: " if s != "ok" else "Photoshop: ") + x for x in av]
        print("--- Photoshop:", {"ok": f"abriu e redesenhou os textos, {len(av)} aviso(s)", "sem": "não conferido", "falha": "não respondeu"}[s])

    print("\n=== RESUMO"); [print("AVISO", x) for x in avisos]; [print("FALHA", x) for x in falhas]
    seg = presos([os.path.join(fim, i) for i in itens if not (mesmo and i == itens[0])])
    if seg:
        falhas.append(f"aberto em outro programa: {', '.join(seg)}. Fechar e repetir"); print("FALHA", falhas[-1])
    if falhas:
        print(f"Nada foi para a entrega. Os arquivos estão em {pronto}"); sys.exit(1)
    if os.path.isdir(fim) and any(os.path.exists(os.path.join(fim, i)) for i in itens):
        g = os.path.join(ras, "anterior_" + time.strftime("%Y%m%d_%H%M%S")); os.makedirs(g)
        for i in itens:
            if os.path.exists(os.path.join(fim, i)):
                (shutil.copy2 if mesmo and i == itens[0] else shutil.move)(os.path.join(fim, i), os.path.join(g, i))
        print("conjunto anterior guardado em", g)
    os.makedirs(fim, exist_ok=True)
    for i in itens:
        if mesmo and i == itens[0]:
            os.remove(os.path.join(pronto, i)); continue        # a entrega já é o próprio PSD de origem: não tocar
        shutil.move(os.path.join(pronto, i), os.path.join(fim, i))
    if "_rascunho" not in fim:      # ensaio não conta como peça feita
        conceito.anotar(a.nome, ficha)
    sobra = sorted(set(os.listdir(fim)) - set(itens)); print(f"OK em {time.time() - t0:.0f} s: {fim}")
    for i in itens:
        print(f"  {i}  {os.path.getsize(os.path.join(fim, i)) / 2**20:.1f} MB")
    if sobra:
        print("AVISO há mais coisa na pasta de entrega (o padrão são 4 itens):", ", ".join(sobra))
    print(f"Olhar agora: {ras} (prancha.jpg, feed.jpg, grade.jpg)")


if __name__ == "__main__":
    main()
