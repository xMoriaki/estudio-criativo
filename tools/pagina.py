"""HTML → PNG com fundo transparente: tela de app, conversa, card de número, nota fiscal. É um elemento da cena; a montagem é no PhotoCraft.

  python tools/pagina.py peca.html peca.png [--janela 1000x1600] [--nitidez 2]
No HTML: body sem margem e sem cor de fundo; fontes pelo nome da família instalada. O PNG sai aparado em volta da peça, com --nitidez vezes o tamanho.
"""
import argparse, os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente, saida
from PIL import Image


def fotografar(html, png, janela=(1000, 1600), nitidez=2, espera=60):
    nav = ambiente.navegador()
    if not nav: sys.exit("nenhum navegador encontrado: instalar o Chrome ou o Edge, ou apontar a variável NAVEGADOR")
    if not os.path.isfile(html): sys.exit(f"não achei {html}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:      # perfil próprio: não mexe no navegador aberto da pessoa
        foto = os.path.join(t, "foto.png")
        ordem = [nav, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--default-background-color=00000000", f"--user-data-dir={os.path.join(t, 'perfil')}",
                 f"--force-device-scale-factor={nitidez}", "--window-size={},{}".format(*janela), "--virtual-time-budget=4000", f"--screenshot={foto}", pathlib.Path(html).resolve().as_uri()]
        if hasattr(os, "geteuid") and (os.geteuid() == 0 or os.environ.get("CI")): ordem.insert(1, "--no-sandbox")      # só em máquina de teste
        try: r = subprocess.run(ordem, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=espera)
        except subprocess.TimeoutExpired: sys.exit(f"o navegador passou de {espera} s")
        if not os.path.exists(foto): sys.exit("o navegador não gravou a imagem: " + r.stderr.strip()[-300:])
        im = Image.open(foto).convert("RGBA"); area = im.getchannel("A").getbbox()
        if not area: sys.exit("a página saiu vazia: conferir se a peça cabe na --janela")
        if area[2] == im.width or area[3] == im.height: print("AVISO a peça encosta na borda: aumentar a --janela para não cortar")
        im.crop(area).save(saida.pasta(png))
    return area[2] - area[0], area[3] - area[1]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("html"); p.add_argument("png"); p.add_argument("--janela", default="1000x1600"); p.add_argument("--nitidez", type=float, default=2); a = p.parse_args()
    try: j = tuple(int(x) for x in a.janela.lower().split("x")); assert len(j) == 2
    except (ValueError, AssertionError): sys.exit("--janela é LARGURAxALTURA (ex.: 1000x1600)")
    print("{}: {}x{} px".format(a.png, *fotografar(a.html, a.png, j, a.nitidez)))


if __name__ == "__main__":
    main()
