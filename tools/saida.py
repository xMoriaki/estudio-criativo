"""Miudezas que todo script da pasta usa (importar basta para a saída sair em UTF-8 em qualquer Python, 3.9 em diante).

  import saida
  saida.ler_json(arq)    JSON gravado de qualquer jeito (UTF-8, com BOM ou o UTF-16 do ">" do PowerShell), com erro que diz a linha
  saida.pasta(arq)       cria a pasta do arquivo de saída, se faltar, e devolve o próprio caminho
  saida.negativos(ap)    argparse aceita "--centro -40,600" (Python antigo achava que era opção)
"""
import json, os, re, sys

for _f in (sys.stdout, sys.stderr):      # sem isto, no Windows com Python até 3.14, "ã" sai trocado no JSON e "→" derruba o script
    try:
        _f.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def ler_json(arq):
    if not os.path.isfile(arq):
        sys.exit(f"não achei {arq}")
    b = open(arq, "rb").read(); cod = "utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        return json.loads(b.decode(cod))
    except UnicodeDecodeError:
        sys.exit(f"{arq}: não está em UTF-8; salvar de novo em UTF-8")
    except ValueError as e:
        sys.exit(f"{arq}: JSON com erro na linha {getattr(e, 'lineno', '?')}, coluna {getattr(e, 'colno', '?')}: {getattr(e, 'msg', e)}")


def pasta(arq):
    d = os.path.dirname(os.path.abspath(arq)); os.makedirs(d, exist_ok=True); return arq


def negativos(ap):
    ap._negative_number_matcher = re.compile(r"^-[\d.]"); return ap
