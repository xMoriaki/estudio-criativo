"""Fontes: informação de arquivos TTF/OTF, localização pelo nome PostScript e o fontes.zip da entrega.

Uso:
  python tools/fontes.py info <arquivo.ttf ou pasta> [...]     família, estilo, PostScript, peso, licença, incorporação
  python tools/fontes.py psd <arquivo.psd>                     fontes usadas no PSD e onde está o TTF de cada uma
  python tools/fontes.py zip <arquivo.psd> <fontes.zip> [--extra <pasta>]...
                                                               monta o fontes.zip só com os TTF usados no PSD (falha se faltar algum ou se só houver OTF)
  python tools/fontes.py ttf <fonte.otf> <pasta>               converte OTF (CFF) em TTF (curvas quadráticas, fontTools) na pasta;
                                                               depois: zip ... --extra <pasta>. Só se a licença permitir (fsType 0 ou 8, fonte livre)
  python tools/fontes.py instalar <pasta>                      instala para o usuário atual (Windows, Mac ou Linux) e confere. No Windows, se a IA roda
                                                               dentro de um app da loja (Claude, por exemplo), pode ser que só o app veja a fonte:
                                                               o comando avisa, e aí a pessoa roda a mesma linha num terminal dela
  python tools/fontes.py windows <arquivo.psd ou pasta>        só confere: quais o Windows (e o Photoshop) enxerga de verdade
Procura nas pastas de fontes do sistema e do usuário e nas pastas --extra (ex.: os TTF baixados do projeto).
A licença lida do arquivo é um indício, não parecer jurídico: fonte comercial exige a licença do cliente.
"""
import glob, os, shutil, struct, subprocess, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, saida  # noqa: F401
EMB = {0: "instalável (livre)", 2: "restrita (não incorporar)", 4: "só visualização/impressão", 8: "editável"}


def ler_nomes(caminho, indice=0):
    d = open(caminho, "rb").read(); base = 0
    if d[:4] == b"ttcf":
        base = struct.unpack_from(">I", d, 12 + 4 * indice)[0]
    n = struct.unpack_from(">H", d, base + 4)[0]; tabs = {}
    for k in range(n):
        tag, _, off, ln = struct.unpack_from(">4sIII", d, base + 12 + 16 * k); tabs[tag] = (off, ln)
    nomes = {}
    if b"name" in tabs:
        off = tabs[b"name"][0]; _, cnt, sto = struct.unpack_from(">HHH", d, off)
        for k in range(cnt):
            pid, eid, lid, nid, ln, o = struct.unpack_from(">HHHHHH", d, off + 6 + 12 * k)
            raw = d[off + sto + o: off + sto + o + ln]
            if pid == 3 and lid in (0x409, 0x416, 0x816) or (pid == 0):
                v = raw.decode("utf-16-be", "replace")
            elif pid == 1:
                v = raw.decode("mac_roman", "replace")
            else:
                continue
            if nid not in nomes or pid == 3:
                nomes[nid] = v
    peso, fstype = None, None
    if b"OS/2" in tabs:
        off = tabs[b"OS/2"][0]; peso = struct.unpack_from(">H", d, off + 4)[0]; fstype = struct.unpack_from(">H", d, off + 8)[0]
    return {"arquivo": caminho, "familia": nomes.get(16) or nomes.get(1), "estilo": nomes.get(17) or nomes.get(2),
            "postscript": nomes.get(6), "versao": nomes.get(5), "fabricante": nomes.get(8), "licenca": nomes.get(13),
            "licenca_url": nomes.get(14), "copyright": nomes.get(0), "peso": peso,
            "incorporacao": None if fstype is None else EMB.get(fstype & 0xE, f"fsType {fstype}")}


def pastas(extra=()):
    return [p for p in [*extra, *ambiente.fontes_do_sistema(), ambiente.fontes_do_usuario()] if os.path.isdir(p)]


def indice(extra=()):
    idx = {}
    for p in pastas(extra):
        for f in glob.glob(os.path.join(p, "**", "*.*"), recursive=True):
            if f.lower().endswith((".ttf", ".otf")):
                try:
                    ps = ler_nomes(f)["postscript"]
                except Exception:
                    continue
                # na mesma pasta com OTF e TTF, vale o TTF: a entrega é em TTF
                if ps and (ps not in idx or (idx[ps].lower().endswith(".otf") and f.lower().endswith(".ttf") and idx[ps].startswith(p))):
                    idx[ps] = f
    return idx


CHAVE = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"


def registro_real():
    """caminhos (minúsculos) das fontes registradas no Windows de verdade, lidos pelo WMI, que fica fora do app em que a IA roda. None = não deu para ler (ou não é Windows)."""
    if os.name != "nt": return None
    ps = ("$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
          "$s=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value;"
          "foreach($r in @(@(2147483650,'%s'),@(2147483651,($s+'\\%s')))){$a=@{hDefKey=[uint32]$r[0];sSubKeyName=$r[1]};"
          "$n=(Invoke-CimMethod -Namespace root/default -ClassName StdRegProv -MethodName EnumValues -Arguments $a).sNames;"
          "foreach($v in $n){$b=$a.Clone();$b.sValueName=$v;(Invoke-CimMethod -Namespace root/default -ClassName StdRegProv -MethodName GetStringValue -Arguments $b).sValue}}") % (CHAVE, CHAVE)
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode:
        return None
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    return {(v if os.path.isabs(v) else os.path.join(win, v)).lower() for v in r.stdout.splitlines() if v.strip()}


def fora_do_windows(nomes):
    """nomes PostScript que o Windows não enxerga (o Photoshop vai pedir). None = não deu para conferir."""
    real = registro_real()
    if real is None:
        return None
    vistas = set()
    for f in real:
        try:
            vistas.add(ler_nomes(f)["postscript"])
        except Exception:
            continue
    return [n for n in nomes if n not in vistas]


def instalar(origem):
    """copia para a pasta de fontes do usuário, registra e avisa o Windows. Não troca arquivo de mesmo nome com conteúdo diferente."""
    dest = ambiente.fontes_do_usuario(); os.makedirs(dest, exist_ok=True); nomes = []
    arqs = sorted(f for f in glob.glob(os.path.join(glob.escape(origem), "*.*")) if f.lower().endswith((".ttf", ".otf")))
    if not arqs:
        sys.exit(f"nenhum .ttf ou .otf em {origem}")
    if os.name != "nt":      # Mac e Linux: basta o arquivo estar na pasta
        for f in arqs:
            shutil.copy2(f, os.path.join(dest, os.path.basename(f))); nomes.append(ler_nomes(f)["postscript"]); print("instalada:", nomes[-1])
        if shutil.which("fc-cache"): subprocess.run(["fc-cache", "-f", dest], capture_output=True)
        return nomes
    import ctypes, winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CHAVE) as k:
        for f in arqs:
            try:
                ps = ler_nomes(f)["postscript"]
            except Exception:
                print("fora (arquivo de fonte quebrado):", f); continue
            alvo = os.path.join(dest, os.path.basename(f)); nomes.append(ps)
            if not os.path.exists(alvo):
                shutil.copy2(f, alvo)
            elif open(alvo, "rb").read() != open(f, "rb").read():
                print(f"AVISO {os.path.basename(f)}: já existe com outro conteúdo; mantida a que está instalada")
            winreg.SetValueEx(k, f"{os.path.splitext(os.path.basename(f))[0]} ({'OpenType' if f.lower().endswith('.otf') else 'TrueType'})", 0, winreg.REG_SZ, alvo)
            ctypes.windll.gdi32.AddFontResourceW(ctypes.c_wchar_p(alvo)); print("instalada:", ps)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001D, 0, 0, 2, 1000, None)      # avisa os programas abertos (WM_FONTCHANGE)
    return nomes


def diz_windows(nomes):
    if os.name != "nt": return 0
    fora = fora_do_windows(nomes)
    if fora is None:
        print("AVISO não consegui ler o registro do Windows: conferir no Photoshop"); return 0
    for n in nomes:
        print(f"  {'FALTA no Windows' if n in fora else 'ok              '}  {n}")
    if fora:
        print("O Photoshop vai pedir as que faltam. Num terminal aberto pela pessoa (não pela IA): python tools/fontes.py instalar <pasta das fontes>")
    return 2 if fora else 0


def fontes_do_psd(psd):
    import psdlib
    P = psdlib.ler(psd, pixels=False); usadas = []
    for c in P["camadas"]:
        for f in c["fontes"]:
            if f not in usadas:
                usadas.append(f)
    return usadas


def otf_para_ttf(otf, pasta, erro=1.0):
    """OTF com contornos CFF -> TTF (glyf), como o otf2ttf do fontTools. Requer: pip install fonttools."""
    from fontTools.ttLib import TTFont, newTable
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    f = TTFont(otf)
    if "CFF " not in f:
        sys.exit(f"{otf}: não tem contornos CFF (já é TrueType?)")
    gs = f.getGlyphSet(); glyf = newTable("glyf"); glyf.glyphOrder = f.getGlyphOrder(); glyf.glyphs = {}
    for nome in f.getGlyphOrder():
        caneta = TTGlyphPen(gs); gs[nome].draw(Cu2QuPen(caneta, erro, reverse_direction=True)); glyf[nome] = caneta.glyph()
    f["loca"] = newTable("loca"); f["glyf"] = glyf; del f["CFF "]
    if "VORG" in f: del f["VORG"]
    f["maxp"] = newTable("maxp"); f["maxp"].tableVersion = 0x00010000
    for k in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
              "maxStackElements", "maxSizeOfInstructions", "maxComponentElements"):
        setattr(f["maxp"], k, 0)
    f["maxp"].maxZones = 1
    post = f["post"]; post.formatType = 2.0; post.extraNames = []; post.mapping = {}; post.glyphOrder = f.getGlyphOrder()
    f["head"].indexToLocFormat = 0; f["head"].glyphDataFormat = 0
    f.sfntVersion = "\x00\x01\x00\x00"
    os.makedirs(pasta, exist_ok=True)
    saida = os.path.join(pasta, os.path.splitext(os.path.basename(otf))[0] + ".ttf"); f.save(saida)
    return saida


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    extra = []
    while "--extra" in args:  # pode repetir: --extra <pasta1> --extra <pasta2>
        i = args.index("--extra")
        if i + 1 >= len(args) or not os.path.isdir(args[i + 1]):
            sys.exit("--extra pede uma pasta que exista: " + " ".join(args[i + 1:i + 2]))
        extra.append(args[i + 1]); args = args[:i] + args[i + 2:]
    if cmd == "info":
        arqs = []
        for a in args:
            arqs += sorted(glob.glob(os.path.join(a, "*.[to]tf"))) if os.path.isdir(a) else [a]
        for f in arqs:
            if not os.path.isfile(f):
                sys.exit(f"não achei {f}")
            i = ler_nomes(f)
            print(f"{os.path.basename(f)}\n  {i['familia']} · {i['estilo']} · PostScript {i['postscript']} · peso {i['peso']}"
                  f"\n  incorporação: {i['incorporacao']} · licença: {(i['licenca'] or '-')[:90]} {i['licenca_url'] or ''}")
    elif cmd == "instalar":
        sys.exit(diz_windows(instalar(args[0])))
    elif cmd == "windows":
        sys.exit(diz_windows(fontes_do_psd(args[0]) if os.path.isfile(args[0]) else [ler_nomes(f)["postscript"] for f in sorted(glob.glob(os.path.join(args[0], "*.[to]tf")))]))
    elif cmd == "ttf":
        print(otf_para_ttf(args[0], args[1]))
    elif cmd in ("psd", "zip"):
        usadas = fontes_do_psd(args[0]); idx = indice(extra); faltam = [f for f in usadas if f not in idx]
        for f in usadas:
            print(f"  {f:34} {idx.get(f, 'NÃO ENCONTRADA')}")
        if cmd == "zip":
            if faltam:
                sys.exit(f"faltam TTF de: {', '.join(faltam)} — baixe pelo Google Fonts e passe --extra <pasta>")
            otf = [f for f in usadas if idx[f].lower().endswith(".otf")]
            if otf:
                sys.exit(f"o fontes.zip pede TTF e estas estão em OTF: {', '.join(otf)} — converta para TTF "
                         "(ou baixe o TTF) e passe a pasta em --extra")
            with zipfile.ZipFile(args[1], "w", zipfile.ZIP_DEFLATED) as z:
                for f in usadas:
                    z.write(idx[f], os.path.basename(idx[f]))
            print(f"{args[1]}: {len(usadas)} fonte(s)")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
