# Estudo: carrossel de profissional de saúde e estética

Lido em 46 peças do gênero (18 carrosséis e 26 posts soltos). É estudo de gênero, **não molde**: a leitura do caso (`cada-caso-um-caso.md`) vem antes. Referência é só para aprender, nunca entra na peça.

## O que faz funcionar
- **Capa:** a pessoa ocupa o quadro (retrato dela, olhar e luz com intenção). Uma linha pequena puxa, uma palavra grande fecha. Título no terço de baixo ou passando atrás da cabeça.
- **Letra:** serifa de título condensada e de alto contraste, tracking e entrelinha bem fechados, romana com a palavra-chave em ITÁLICO, às vezes num segundo tom. Corpo em sem serifa limpa, com a frase importante em negrito. Aqui a serifa é a voz do gênero; nem por isso é automática: há peças boas em sem serifa leve e em capitulares.
- **Cor:** paleta curta por carrossel (um claro, um escuro, um tom de assinatura): vinho e rosado, caramelo e creme, terracota, sálvia e lavanda.
- **Composição:** muita margem, blocos pequenos e desencontrados (título à esquerda, resposta à direita), fios finos ligando uma frase à outra, cartão sobre foto, foto em janela estreita, elemento que atravessa a divisa.
- **Ritmo:** lâmina de foto, clara e escura se alternam. O miolo é calmo.
- **Texto:** gancho que contradiz ou confidencia, uma ideia por lâmina em frase curta, fechamento com convite gentil ou pergunta.

## O que não copiar
- Texto minúsculo e apagado (ilegível no celular), justificado com buracos, erro de digitação, bege por hábito.
- Promessa de resultado, depoimento, medo, foto clínica, cena de filme ou série, corpo sensualizado.
- Falta de identificação: poucas mostram registro. Na peça, nome + MÉDICO(A) + CRM + RQE legíveis, sem objeto atrás.

## Receita técnica que saiu daqui
- Título: `python tools/tipos.py cortar "<família variável>" --eixos wdth=..,wght=.. [--italico]` cria o corte condensado que o Google Fonts não entrega pronto; `tipos.py comparar` com `romana.ttf+italica.ttf` e `*palavra*` mostra o par na foto real.
- Negrito no meio da frase: uma camada só, `type.setStyle` com `range`.
- Escurecer a foto para o texto: `layer.newFillLayer.gradient` com `transparency`, em Multiply; nunca pintar na foto.
- Mesmo lugar para a assinatura em todas as lâminas: conferir contra o fundo de CADA uma (no teste, o RQE caiu em cima da cadeira na 1ª prova).
- Mesma persona fictícia ou mesma parede em outra lâmina: `python tools/codex_img.py "..." --ref <imagem_original.png>` (rosto, cabelo e roupa se mantiveram da capa ao fechamento). Nunca com foto de pessoa real.
- Pedir no prompt a faixa vazia da assinatura (18% de baixo) e a do título, em porcentagem: a 1ª foto do filtro ocupava o rodapé e teve de ser refeita.
- Quebra de linha do corpo: largura da caixa, nunca Enter (no Photoshop dobra). Quebra obrigatória = duas camadas.
