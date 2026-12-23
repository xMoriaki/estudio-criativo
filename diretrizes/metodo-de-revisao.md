# Revisão antes de mostrar

Duas partes. A primeira é técnica e vale sempre. A segunda se responde **pela direção escolhida neste caso**: uma peça popular, uma suíça e uma infantil passam por critérios diferentes. O briefing aprovado vence.

## 1. Técnica (sim ou não)
**Texto**
- Igual ao briefing. O destaque não muda o sentido.
- Legível no celular: corpo com fonte ~28 ou mais (tinta da linha com 22 px), rótulo ~22 em caixa alta (16 px). Contraste de 4,5:1 no corpo e 3:1 no título. Margem de 72 px, mínimo 60; sangrar letra de propósito pode.
- Sem linha encostando, viúva por acidente, artigo pendurado ou Enter dentro de parágrafo.
- Texto pousado em objeto inclinado segue a perspectiva dele.

**Recorte e imagem**
- Zoom 2× no meio dos 4 lados e nas 4 quinas (`tools/zoomrecorte.py`): sem halo, serrilhado, pedaço de fundo ou base cortada reta. Vãos internos limpos (`tools/recorte.py --preso <original> <mascara>`).
- Recorte feito pelos dois métodos, fica o melhor.
- Em cena realista, o objeto está assentado: sombra e luz coerentes. Em colagem, vetor ou peça gráfica, a lógica é a da linguagem.
- Imagem de IA a 200% em pele, parede, papel e pedra: sem desenho de impressão digital; mãos, letras e detalhes certos.

**Regra e conteúdo**
- Saúde: nome, registro e MÉDICO(A) legíveis, sem promessa, foto de resultado sem edição (`cada-caso-um-caso.md`).
- Nada inventado; IA nunca como pessoa, caso ou lugar real.

**Arquivo:** `python tools/entregar.py` roda conceito, texto, acabamento, ritmo, fontes, PSD reaberto e, com Photoshop na máquina, a prova nele (`tools/photoshop.py`). ERRO, QUEBRA e LINHAS se resolvem; AVISO se avalia. O `ritmo.py` só mede repetição: se repetir é a ideia, está certo.

## 2. Criação (responder por escrito, vendo a peça)
1. Foi feita para este caso, ou é a anterior com outro assunto? Pôr ao lado das últimas entregas.
2. A ideia se percebe sem explicação?
3. A linguagem escolhida foi levada até o fim, ou ficou no meio do caminho?
4. O olho começa e termina onde deve? A hierarquia se segura no desfoque e em cinza (ou, se depende da cor, ela ainda se lê no celular)?
5. O que está ali por hábito, moda ou medo de vazio?
6. Vendo a sequência reduzida, ela avança?
7. Com referência: chegou à densidade e ao acabamento dela?
8. **Eu aprovaria, recebendo de outro designer?** Se não, corrigir antes de mostrar.

A pessoa mexeu no PSD depois da entrega? O PSD dela manda: zip e preview antigos venceram. Perguntar antes de regerar.
