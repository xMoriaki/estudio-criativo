"""Presets do workflow no PhotoCraft: ESTILOS (style.presets, grupo "Workflow") e AÇÕES (actions, set "Workflow").

Uma chamada aplica a receita inteira, sem reescrever o JSON de cada efeito (economiza tempo e tokens):
  estilo:  command_run style.presets.apply {"preset": "Cromo", "group": "Workflow"}      (na camada ativa ou "layer": id)
  ação:    layer.select na camada certa → command_run actions.play {"action": "Risografia"}

Esta lista é a FONTE, somada aos presets deste computador (meu/presets.json, formato em meus()). O MCP do estúdio (mcp_photocraft.py) já os instala
sozinho quando o primeiro documento abre. Só é preciso instalar à mão se mudar a lista no meio da sessão:
  python tools/presets.py instalar   → passos para command_batch {"steps": ..., "stop_on_error": false} (recria sem duplicar; o passo de apagar
                                        o que não existe falha, e tudo bem)
  python tools/presets.py instalar --so "Grão,Sombra de silhueta"   → só alguns
  python tools/presets.py lista                             → o que existe e quando usar
  python tools/presets.py extrusao --cor "#E4002B" [--profundidade 18 --angulo 135 --camada id]  → estilo de extrusão na cor do texto
  python tools/presets.py exportar                          → grava presets/Workflow_estilos.asl (abre no Photoshop também)
Receitas e o porquê de cada valor: diretrizes/consulta/tecnicas-photocraft.md §11 e §13.
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, saida  # noqa: F401

G = "Workflow"

def extrusao_fx(cor="#1b1b1b", prof=18, ang=135, sombra=True):
    """Letreiro com volume: até 9 sombras duras (spread 100, tamanho 0) de 2 em 2 px, escurecendo com a profundidade,
    + 1 sombra macia no chão. Texto continua editável. Degrau de 2 px só aparece com zoom de 200%."""
    h = cor.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h): sys.exit("cor inválida: " + cor + " (use #RRGGBB)")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]; n = max(1, min(9, round(prof / 2))); passo = prof / n; fx = []
    for i in range(n):
        k = 0.30 + 0.25 * i / max(1, n - 1)  # 30% → 55% mais escuro
        c = "#%02x%02x%02x" % tuple(round(v * (1 - k)) for v in rgb)
        fx.append(["dropShadow", {"color": c, "opacity": 100, "blend": "normal", "distance": round(passo * (i + 1)), "spread": 100, "size": 0,
                                  "angle": ang, "useGlobalLight": False}])
    if sombra:
        fx.append(["dropShadow", {"color": "#1b1b1b", "opacity": 28, "blend": "multiply", "distance": round(prof * 1.9), "spread": 0,
                                  "size": round(prof * 2), "angle": ang, "useGlobalLight": False}])
    return fx


# ---------------- ESTILOS (efeitos de camada; cores padrão neutras: troque pela paleta depois de aplicar) ----------------
ESTILOS = {
    "Vidro volume": ("cartão de vidro sobre campo escuro (forma branca)", {"fillOpacity": 6}, [
        ["innerGlow", {"color": "#ffffff", "opacity": 22, "size": 60, "blend": "screen"}],
        ["bevelEmboss", {"style": "inner", "technique": "smooth", "size": 4, "depth": 100, "angle": 120, "altitude": 40, "useGlobalLight": False,
                         "highlightColor": "#ffffff", "highlightOpacity": 70, "shadowColor": "#061233", "shadowOpacity": 30}],
        ["stroke", {"size": 1, "position": "inside", "color": "#ffffff", "opacity": 35}],
        ["dropShadow", {"color": "#020617", "opacity": 45, "angle": 120, "useGlobalLight": False, "distance": 24, "size": 50}]]),
    "Vidro aresta": ("tampa do vidro sobre foto desfocada (forma por cima, preenchimento 0)", {"fillOpacity": 0}, [
        ["innerGlow", {"color": "#ffffff", "opacity": 14, "size": 40}],
        ["stroke", {"size": 1, "position": "inside", "color": "#ffffff", "opacity": 30}],
        ["bevelEmboss", {"style": "inner", "size": 3, "depth": 100, "angle": 120, "altitude": 45, "useGlobalLight": False,
                         "highlightColor": "#ffffff", "highlightOpacity": 55, "shadowOpacity": 0}]]),
    "Cromo": ("texto ou forma em metal líquido; pede campo escuro", {}, [
        ["gradientOverlay", {"stops": [[0, "#2b3340"], [0.48, "#f4f7fb"], [0.52, "#56606e"], [1, "#d9e1ea"]], "angle": 90}],
        ["bevelEmboss", {"style": "inner", "technique": "smooth", "size": 10, "depth": 300, "angle": 120, "altitude": 30, "useGlobalLight": False,
                         "glossContour": "Ring - Double", "glossAntiAlias": True, "highlightColor": "#ffffff", "highlightOpacity": 80,
                         "shadowColor": "#000000", "shadowOpacity": 70}],
        ["dropShadow", {"color": "#000000", "opacity": 55, "distance": 10, "size": 18, "angle": 120, "useGlobalLight": False}]]),
    "Adesivo": ("selo, palavra ou recorte como adesivo colado (borda branca + sombra curta)", {}, [
        ["stroke", {"size": 14, "position": "outside", "color": "#ffffff", "opacity": 100}],
        ["dropShadow", {"color": "#1b1b1b", "opacity": 28, "distance": 6, "size": 14, "angle": 120, "useGlobalLight": False}]]),
    "Sombra dura": ("título com sombra chapada deslocada (pôster, retrô, pop); troque a cor da sombra", {}, [
        ["dropShadow", {"color": "#1b1b1b", "opacity": 100, "blend": "normal", "distance": 12, "spread": 100, "size": 0, "angle": 135,
                        "useGlobalLight": False}]]),
    "Neon": ("letreiro de neon em fundo escuro; troque a cor do brilho externo", {}, [
        ["innerGlow", {"color": "#ffffff", "opacity": 70, "size": 6, "source": "center", "blend": "screen"}],
        ["outerGlow", {"color": "#2af5ff", "opacity": 85, "size": 36, "spread": 8, "blend": "screen"}],
        ["colorOverlay", {"color": "#bffcff"}]]),
    "Baixo-relevo papel": ("texto/forma prensado no papel (texto na MESMA cor do fundo)", {}, [
        ["innerShadow", {"color": "#3b2f22", "opacity": 55, "distance": 3, "size": 4, "angle": 120, "blend": "multiply"}],
        ["dropShadow", {"color": "#ffffff", "opacity": 70, "blend": "screen", "distance": 2, "size": 0, "angle": 120, "useGlobalLight": False}]]),
    "Alto-relevo papel": ("texto/forma saltado do papel (mesma cor do fundo ou tom vizinho)", {}, [
        ["bevelEmboss", {"style": "inner", "technique": "smooth", "size": 6, "soften": 2, "depth": 120, "angle": 120, "altitude": 35,
                         "useGlobalLight": False, "highlightColor": "#ffffff", "highlightOpacity": 65, "shadowColor": "#3b2f22", "shadowOpacity": 35}],
        ["dropShadow", {"color": "#3b2f22", "opacity": 18, "distance": 3, "size": 6, "angle": 120, "useGlobalLight": False}]]),
    "Sombra pousada": ("papel, foto ou cartão pousado em superfície clara", {}, [
        ["dropShadow", {"color": "#2a2118", "opacity": 30, "distance": 18, "size": 40, "angle": 110, "useGlobalLight": False}]]),
    "Extrusão": ("letreiro com volume 3D (texto segue editável); para a cor da marca: python tools/presets.py extrusao --cor #hex", {},
                 extrusao_fx("#8a8a8a")),
    "Silhueta": ("cópia chapada para virar sombra (usada pela ação Sombra de silhueta)", {}, [
        ["colorOverlay", {"color": "#000000"}]]),
}

# ---------------- AÇÕES (agem na camada ATIVA; antes: layer.select) ----------------
CURVA_RISO_1 = [[0, 40], [90, 170], [255, 255]]
CURVA_RISO_2 = [[0, 90], [120, 220], [255, 255]]
ACOES = {
    "Grão": ("grão analógico sobre tudo (cria a camada no topo)", [
        ["layer.selectTop", {}],
        ["layer.newFillLayer.solidColor", {"color": "#808080"}],
        ["layer.smartObjects.convertToSmartObject", {}],
        ["filter.noise.addNoise", {"amount": 10, "distribution": "gaussian", "monochromatic": True}],
        ["layer.setProps", {"blend": "Overlay", "opacity": 0.55, "name": "GRÃO (ruído 10, Sobrepor)"}]]),
    "Vinheta": ("escurece as bordas da faixa toda (camada no topo; para uma lâmina só, recorte ou mascare)", [
        ["layer.selectTop", {}],
        ["layer.newFillLayer.gradient", {"style": "radial", "stops": [[0, "#000000"], [1, "#000000"]],
                                         "transparency": [[0, 0], [0.55, 0], [1, 85]], "scale": 130}],
        ["layer.setProps", {"name": "VINHETA"}]]),
    "Risografia": ("ATIVA = foto (objeto inteligente) sobre papel. Duas tintas em meio-tom, desregistradas (azul + rosa); "
                   "troque as cores nos dois mapas 'RISO'", [
        ["layer.duplicate", {"name": "RISO tinta 2"}],
        ["image.adjustments.curves", {"points": CURVA_RISO_2}],
        ["filter.pixelate.colorHalftone", {"maxRadius": 6, "channel1": 15, "channel2": 15, "channel3": 15, "channel4": 15}],
        ["layer.setProps", {"blend": "Multiply"}],
        ["edit.transform", {"dx": 9, "dy": 6}],
        ["layer.newAdjustmentLayer.gradientMap", {"stops": [[0, "#ff4f6d"], [1, "#ffffff"]], "clipToPrevious": True, "name": "RISO tinta 2 (cor)"}],
        ["layer.selectBelow", {}],
        ["layer.selectBelow", {}],
        ["image.adjustments.curves", {"points": CURVA_RISO_1}],
        ["filter.pixelate.colorHalftone", {"maxRadius": 6, "channel1": 45, "channel2": 45, "channel3": 45, "channel4": 45}],
        ["layer.setProps", {"blend": "Multiply"}],
        ["layer.newAdjustmentLayer.gradientMap", {"stops": [[0, "#2340b8"], [1, "#ffffff"]], "clipToPrevious": True, "name": "RISO tinta 1 (cor)"}]]),
    "Xerox": ("ATIVA = foto (objeto inteligente) sobre papel ou forma clara: fotocópia dura em Multiplicar. Ajuste o "
              "'XEROX limiar' (layer.setAdjustment level) olhando a prévia: foto escura pede nível baixo", [
        ["image.adjustments.curves", {"points": [[0, 0], [50, 170], [255, 255]]}],
        ["filter.noise.addNoise", {"amount": 14, "distribution": "gaussian", "monochromatic": True}],
        ["filter.blur.gaussianBlur", {"radius": 1.2}],
        ["layer.setProps", {"blend": "Multiply"}],
        ["layer.newAdjustmentLayer.threshold", {"level": 80, "clipToPrevious": True, "name": "XEROX limiar"}]]),
    "Brilho local": ("ATIVA = foto: as altas luzes viram halo (cópia desfocada em Tela + limiar)", [
        ["layer.duplicate", {"name": "BRILHO LOCAL"}],
        ["filter.blur.gaussianBlur", {"radius": 22}],
        ["layer.setProps", {"blend": "Screen", "opacity": 0.75}],
        ["layer.newAdjustmentLayer.curves", {"points": [[0, 0], [140, 0], [255, 255]], "clipToPrevious": True, "name": "BRILHO LOCAL limiar"}]]),
    "Sombra de silhueta": ("ATIVA = objeto: cópia escura desfocada atrás dele. Depois: edit.transform quad (deitar no chão) "
                           "ou dx/dy (parede) e trocar a cor da sobreposição pela sombra da paleta. Se o objeto tinha ajuste recortado "
                           "(P&B), a ação o solta: layer.select <ajuste> + layer.createClippingMask", [
        ["layer.duplicate", {"name": "SOMBRA (silhueta)"}],
        ["style.presets.apply", {"preset": "Silhueta", "group": G}],
        ["layer.smartObjects.convertToSmartObject", {}],
        ["filter.blur.gaussianBlur", {"radius": 12}],
        ["layer.setProps", {"blend": "Multiply", "opacity": 0.45}],
        ["layer.arrange.sendBackward", {}]]),
    "Rastro de movimento": ("ATIVA = objeto/recorte: cópia com desfoque de movimento atrás (velocidade). Ajuste o ângulo no filtro", [
        ["layer.duplicate", {"name": "RASTRO"}],
        ["layer.smartObjects.convertToSmartObject", {}],
        ["filter.blur.motionBlur", {"angle": 0, "distance": 120}],
        ["edit.transform", {"dx": -45}],
        ["layer.setProps", {"opacity": 0.6}],
        ["layer.arrange.sendBackward", {}]]),
}


def meus():
    """presets criados neste computador: meu/presets.json = {"estilos": {nome: [uso, {ajustes}, [[efeito, {...}]]]}, "acoes": {nome: [uso, [[comando, {...}]]]}}"""
    arq = os.path.join(ambiente.MEU, "presets.json")
    if not os.path.exists(arq): return
    try:
        d = json.load(open(arq, encoding="utf-8-sig"))
        e = {n: (str(v[0]), dict(v[1]), [[k, dict(p)] for k, p in v[2]]) for n, v in d.get("estilos", {}).items()}; a = {n: (str(v[0]), [[c, dict(p)] for c, p in v[1]]) for n, v in d.get("acoes", {}).items()}
        ESTILOS.update(e); ACOES.update(a)
    except (ValueError, TypeError, IndexError, KeyError, AttributeError) as x: print(f"AVISO meu/presets.json fora do formato, ignorado: {x}", file=sys.stderr)


def gravar_acao(nome, etapas):
    # actions.record cria o set se faltar; actions.newSet recusaria um set que já existe. Apagar antes evita ação duplicada
    # (se ela não existir o delete falha: por isso stop_on_error false).
    return ([{"id": "actions.delete", "params": {"action": nome}}, {"id": "actions.record", "params": {"name": nome, "set": G}},
             {"id": "actions.stop", "params": {}}] +
            [{"id": "actions.insert", "params": {"action": nome, "id": cid, "params": p, "at": i}} for i, (cid, p) in enumerate(etapas)])


def instalar():
    passos = [{"id": "style.presets.edit", "params": {"action": "deleteGroup", "group": G}},
              {"id": "style.presets.edit", "params": {"action": "newGroup", "name": G}}]
    for nome, (_, blend, fx) in ESTILOS.items():
        passos.append({"id": "style.presets.new", "params": {"name": nome, "group": G, "effects": fx, **blend}})
    for nome, (_, etapas) in ACOES.items():
        passos += gravar_acao(nome, etapas)
    return passos


meus()
ASL = os.path.join(ambiente.RAIZ, "presets", "Workflow_estilos.asl")


def exportar():
    """Grava presets/Workflow_estilos.asl pela linha de comando do PhotoCraft (o MCP não grava arquivo; a linha de comando
    tem biblioteca própria, então cria os estilos na mesma execução antes de gravar). Ações não: o .atn do Photoshop não
    guarda o preenchimento em degradê nem a aplicação de estilo (Vinheta e Sombra de silhueta sairiam quebradas)."""
    os.makedirs(os.path.dirname(ASL), exist_ok=True)
    cli = ambiente.photocraft() or sys.exit("PhotoCraft não encontrado: python instalar.py")
    args = [cli, "run", "--new", '{"width":10,"height":10}']
    for st in instalar():
        if st["id"] == "style.presets.new" or st["params"].get("action") == "newGroup":
            args += ["--cmd", st["id"], "--params", json.dumps(st["params"], ensure_ascii=False)]
    args += ["--cmd", "style.presets.exportAsl", "--params", json.dumps({"group": G, "path": ASL})]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit("exportar falhou: " + (r.stderr or r.stdout)[-600:])
    return [l for l in r.stdout.splitlines() if "exportAsl" in l]


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "lista"
    if modo == "instalar" and "--so" in sys.argv:  # só o que a peça vai usar: o conjunto inteiro são ~13 mil caracteres por sessão
        nomes = [x.strip() for x in sys.argv[sys.argv.index("--so") + 1].split(",")]
        if "Sombra de silhueta" in nomes and "Silhueta" not in nomes: nomes.insert(0, "Silhueta")  # a ação usa esse estilo
        ruins = [x for x in nomes if x not in ESTILOS and x not in ACOES]
        if ruins: sys.exit("não existe: " + ", ".join(ruins) + " (veja: presets.py lista)")
        passos = [{"id": "style.presets.edit", "params": {"action": "newGroup", "name": G}}] if any(x in ESTILOS for x in nomes) else []
        for x in nomes:
            if x in ESTILOS: passos.append({"id": "style.presets.new", "params": {"name": x, "group": G, "effects": ESTILOS[x][2], **ESTILOS[x][1]}})
            if x in ACOES: passos += gravar_acao(x, ACOES[x][1])
        print(json.dumps(passos, ensure_ascii=False))
    elif modo == "instalar":
        print(json.dumps(instalar(), ensure_ascii=False))
    elif modo == "extrusao":  # python tools/presets.py extrusao --cor "#E4002B" [--profundidade 18 --angulo 135 --camada id]
        import argparse
        ap = argparse.ArgumentParser(); ap.add_argument("modo"); ap.add_argument("--cor", required=True)
        ap.add_argument("--profundidade", type=float, default=18); ap.add_argument("--angulo", type=float, default=135); ap.add_argument("--camada", type=int)
        a = ap.parse_args()
        p = {"effects": [{"kind": k, "params": v} for k, v in extrusao_fx(a.cor, a.profundidade, a.angulo)]}
        if a.camada: p["layer"] = a.camada
        print(json.dumps([{"id": "layer.layerStyle.replace", "params": p}], ensure_ascii=False))
    elif modo == "exportar":  # grava presets/Workflow_estilos.asl (abre no Photoshop também)
        for l in exportar(): print(l)
    elif modo == "acoes":  # só as ações (quando os estilos já existem)
        print(json.dumps([p for p in instalar() if p["id"].startswith("actions.")], ensure_ascii=False))
    elif modo in ("-h", "--help", "ajuda"):
        print(__doc__)
    elif modo != "lista":
        sys.exit("modo desconhecido: %s (use lista, instalar, acoes, extrusao, exportar)" % modo)
    else:
        print("ESTILOS  (style.presets.apply {\"preset\": nome, \"group\": \"Workflow\"})")
        for n, (uso, _, _) in ESTILOS.items(): print("  %-20s %s" % (n, uso))
        print("AÇÕES  (layer.select na camada; actions.play {\"action\": nome})")
        for n, (uso, _) in ACOES.items(): print("  %-20s %s" % (n, uso))


if __name__ == "__main__":
    main()
