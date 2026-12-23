"""Salvamento seguro do PSD: guarda a versão anterior antes de regravar e confere a nova depois.

O PhotoCraft pode reiniciar no meio do trabalho e um doc_save interrompido deixa o PSD truncado.
Uso, em volta de todo doc_save que REGRAVA um PSD que já existe:

  python tools/psdseguro.py guardar <arquivo.psd>
      copia o PSD atual para <arquivo.psd>.anterior (só se ele abrir bem; um PSD já quebrado não vira "anterior")
  (doc_save no PhotoCraft)
  python tools/psdseguro.py conferir <arquivo.psd> [--laminas N] [--lamina 1080] [--altura 1350]
      lê o PSD novo fora do editor: tamanho, grupos, camadas de texto e imagem composta.
      OK  -> apaga o .anterior.
      FALHA -> devolve o .anterior para o lugar (o novo fica em <arquivo.psd>.falhou, para examinar).

Saída: 0 = OK · 2 = falhou (e o anterior foi restaurado, se havia) · 1 = uso.
"""
import argparse, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psdlib, saida


def checar(psd, laminas=None, lw=1080, altura=None):
    """Lista de problemas (vazia = OK)."""
    if not os.path.isfile(psd):
        return ["o arquivo não existe"]
    if os.path.getsize(psd) < 1024:
        return ["arquivo vazio ou truncado"]
    try:
        P = psdlib.ler(psd)
    except Exception as e:  # truncado, corrompido, formato inesperado
        import struct
        if isinstance(e, (struct.error, IndexError, ValueError)):
            return ["não abre: arquivo truncado ou corrompido"]
        return ["não abre: %s" % (str(e) or e.__class__.__name__)]
    prob = []
    if P["composta"] is None:
        prob.append("sem imagem composta")
    if altura and P["H"] != altura:
        prob.append("altura %d (esperado %d)" % (P["H"], altura))
    if laminas:
        if P["W"] != lw * laminas:
            prob.append("largura %d (esperado %d = %d × %d)" % (P["W"], lw * laminas, lw, laminas))
        if len(P["grupos"]) < laminas:
            prob.append("%d grupo(s) para %d lâminas" % (len(P["grupos"]), laminas))
    if not any(c["texto"] for c in P["camadas"]):
        prob.append("nenhuma camada de texto editável")
    return prob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("acao", choices=["guardar", "conferir"]); ap.add_argument("psd")
    ap.add_argument("--laminas", type=int); ap.add_argument("--lamina", type=int, default=1080)
    ap.add_argument("--altura", type=int)
    a = ap.parse_args()
    ant = a.psd + ".anterior"
    if a.acao == "guardar":
        if not os.path.isfile(a.psd):
            print("nada a guardar: %s ainda não existe (primeiro salvamento)" % a.psd); return 0
        p = checar(a.psd)
        if p:
            print("AVISO: o PSD atual já está com problema (%s); não vira anterior" % "; ".join(p)); return 0
        shutil.copy2(a.psd, ant)
        print("guardado: %s" % ant); return 0
    p = checar(a.psd, a.laminas, a.lamina, a.altura)
    if not p:
        tinha = os.path.isfile(ant)
        if tinha:
            os.remove(ant)
        print("OK: %s abre e confere%s" % (os.path.basename(a.psd), " (anterior apagado)" if tinha else ""))
        return 0
    print("FALHA: %s · %s" % (os.path.basename(a.psd), "; ".join(p)))
    if os.path.isfile(ant):
        if os.path.isfile(a.psd):
            os.replace(a.psd, a.psd + ".falhou")
        os.replace(ant, a.psd)
        print("PSD ANTERIOR RESTAURADO. O que falhou ficou em %s.falhou. Refaça a última edição." % os.path.basename(a.psd))
    else:
        print("não havia anterior guardado: nada a restaurar")
    return 2


if __name__ == "__main__":
    sys.exit(main())
