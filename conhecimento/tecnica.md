# O que foi aprendido apanhando: PhotoCraft, Photoshop, geradores

Testado com o PhotoCraft 0.24.6 em dezembro de 2026. Programa novo muda: se algo aqui não bater, vale o que o programa faz; anotar com `tools/aprender.py`.

## PhotoCraft
- **Fontes só entram quando ele abre.** Um processo novo (`tools/pcserve.py`, `tools/lamina.py`) já lê a fonte nova; o do MCP exige reabrir a IA. Decidir as fontes cedo e instalar de uma vez.
- **Presets somem quando ele fecha.** O `tools/mcp_photocraft.py` os reinstala no primeiro documento da sessão. Estilo só se cria com documento aberto; caminho de `.asl`/`.atn` é recusado pelo MCP.
- `doc_save` falha se a subpasta não existe. Ler sempre os `warnings`: filtros da Galeria de Filtros não são gravados no PSD.
- **Camada nova nasce acima da ativa**, não no topo: `layer.select` antes, ou `layer.moveTo` depois. Mover camada recortada solta o recorte: reaplicar `layer.setProps {layers, clipped:true}`.
- Tudo o que é colocado acima de um ajuste recortado entra no recorte dele. Soltar a base antes de criar ajustes.
- Faixa de lâminas: grupo em Pass Through deixa ajuste vazar ~60 px para a vizinha. Pôr cada grupo em modo Normal (`layer.layerStyle.blendingOptions {layer, blend:"normal"}`).
- Gradiente de preenchimento centra no documento; `offset` é % a partir do centro. `filter.distort.displace` quer o mapa aberto e `mapDocument: <índice>`.
- `select.refineEdge {output:"layerMask"}` em objeto inteligente cria cópia em pixels: usar `output:"selection"` + `layer.layerMask.revealSelection`. `hideSelection` troca a máscara inteira.
- `select.subject` em fundo cinza liso pode selecionar tudo, sem erro: conferir a máscara.
- Caminho passa de 4096 nós e ele recusa ou trava: `s.bolas(...)` divide pontos e confete em camadas.
- Fechar documento muda o ativo: `doc_select` antes do próximo lote.
- PSD de faixa grande pede ~1,1 GB de memória ao abrir. Um por vez.
- Reabrir PSD antigo pode desenhar errado aqui e certo no Photoshop. Não regravar por cima: guardar em `.pcraft`.

## O que o Photoshop entende diferente
- **Quebra de linha:** o PhotoCraft quebra linha a linha e não grava isso; o Photoshop refaz o parágrafo ao editar. `tools/linhas.py` grava a informação (já roda no `pcserve.py`, no MCP do estúdio e no `entregar.py`).
- **Título de várias linhas:** caixa de texto com largura certa, sem Enter dentro do parágrafo (o Enter volta dobrado).
- **Forma com vários traços abertos** vira triângulo; o `linhas.py` também corrige.
- **Sobreposição de cor no traço de uma forma:** o PhotoCraft ignora, o Photoshop aplica. Não deixar efeito esquecido.
- PSD já salvo pelo Photoshop guarda o texto em outro lugar: mudar por ele, em cópia.
- Prova no Photoshop: `python tools/photoshop.py <psd>` (Windows, sem documento aberto).

## Recorte
- Fundo verde chapado, pedido já ao gerador, é o caminho mais limpo (Color Range + Refine Edge). Cinza de estúdio com metal dá trabalho: o metal reflete.
- Produto em fundo de estúdio: contorno medido (`tools/contorno.py`) deu borda melhor que a varinha. Cabelo, pelo e fumaça: ferramentas do PhotoCraft. Dá para combinar.
- Vidro ou luz em fundo escuro: a foto inteira em modo Tela, sem recortar.
- Vãos (alça, argola, cabo) enganam: `tools/recorte.py --preso`.
- Objeto na frente do título: zoom em cada ponto em que ele cruza a letra. Pino, orelha e dedo somem primeiro.
- Estender fundo é `edit.contentAwareFill` com amostragem custom só no fundo. Esticar pixel da borda gera cortina borrada.
- Dizer à pessoa quando a máscara veio de código.

## Imagem de IA
- O Codex entrega ~1122×1402 em 4:5, em ~40 s, e às vezes desenha linhas de impressão digital em pele, parede e papel: olhar a 200%; `limpa=True` no `lamina.py` (nunca em foto de pessoa real).
- O agy entrega ~1 MP, sem 4:5, e a cota é curta: planejar o conjunto e gerar uma por vez.
- Nomear a técnica no pedido. "Fotografia editorial" por padrão deixava tudo igual.
- Grão fraco (6% a 30%) não aparece e pesa. Se a linguagem pede, 14 / 0,55, por lâmina.

## Windows
- IA que roda dentro de app da loja pode instalar fonte num registro que só o app vê. `python tools/fontes.py windows <pasta>` confere; a pessoa roda o `instalar` num terminal dela.
- Com o Smart App Control ligado, programa sem assinatura não abre. Preferir Python e instaladores assinados; não sugerir desligar.
- pinterest-dl: sem o extra `[image]`; pedir `-r 1080x1350` e mais imagens do que precisa.
