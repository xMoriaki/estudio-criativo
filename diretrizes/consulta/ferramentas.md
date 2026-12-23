# Ferramentas: como usar cada uma (consulta)

Abrir só quando for usar. O uso exato está em `python tools/<nome>.py --help`. Caminhos de montagem são relativos a `trabalho/`.

| Etapa | Ferramenta | O que faz |
|---|---|---|
| Começar | `aprender.py inicio` | o que este computador já aprendeu e um convite a experimentar |
| Ideia | `conceito.py` | ficha: caso, três direções, texto e ideia de cada lâmina; `linguagens` mostra o repertório |
| | `pesquisa.py` | várias buscas no Pinterest de uma vez + pranchas numeradas. Só referência. Sem o pinterest-dl: navegador ou busca da IA |
| | `referencia.py` | mede paleta, luz, temperatura, respiro e massa das referências |
| Letra | `tipos.py` | baixa do Google Fonts (sem chave), compara candidatas na lâmina real, corta fonte variável (com chave) |
| | `fontes.py` | `instalar`, `info`, `zip` da entrega, `ttf` (converte OTF), `windows` (o Photoshop enxerga?) |
| Imagem | `brief.py` | ficha da imagem que vira pedido ao gerador e buscas |
| | `codex_img.py`, `nano.py` | geram com a conta ChatGPT ou Google da pessoa; `nano.py --ajustar` põe qualquer imagem no tamanho |
| | `fundos.py` | luz, névoa, seda, papel, rasgo e mapas de vidro, em cinza; a cor entra no PhotoCraft (§11) |
| | `pagina.py` | HTML em PNG transparente (tela, card, nota) |
| Recorte | `verde.py`, `contorno.py` | fundo verde no PhotoCraft; contorno medido que vira caminho de caneta |
| | `zoomrecorte.py`, `recorte.py` | zoom 2× das bordas; `--conferir` e `--preso` (fundo preso em alça ou cabo) |
| | `integrar.py` | casa cor, luz e sombra do recorte com a foto (§15) |
| Montagem | `lamina.py` | texto, foto, objeto, degradê, grão, giro, pontos, prova em paralelo e faixa. O normal |
| | `pcserve.py` | o PhotoCraft dirigido por Python, por baixo do `lamina.py` |
| | `formas.py` | gráficos, tabela, celular, selo, chamada, fio, pílulas, contraste e medida de texto (§14) |
| | `presets.py` | estilos e ações prontos (§13); extrusão na cor da marca |
| Conferência | `acabamento.py` | margem, contraste, colisão, viúva, linha pequena; prova no tamanho do celular |
| | `ritmo.py` | mede repetição de molde. Só informa |
| | `photoshop.py` | abre uma cópia no Photoshop e avisa QUEBRA, FONTE e DESENHO |
| Entrega | `entregar.py` | gera os 4 itens e roda tudo acima. Largura que não é 1080: `--lamina <largura>` |
| | `linhas.py`, `checkpsd.py`, `psdseguro.py` | quebra igual no Photoshop; confere o padrão; volta o PSD anterior se o novo quebrar |
| Depois | `aprender.py` | `licao`, `experimento`, `esquecer`, `compartilhar` |
| Instalação | `verificar.py`, `testes.py`, `ambiente.py` | o que falta; erros antigos que não podem voltar; onde fica cada coisa |

**Tamanhos:** `rodar(..., tamanho=(1080, 1920))` story, `(1080, 1080)` quadrado; peça única vale em tudo.

**Presets:** `style.presets.apply {preset, group:"Workflow"}` e `actions.play {action}`. Já entram sozinhos no primeiro documento aberto pelo MCP.

**Ferramenta própria:** o que nascer neste computador vai em `meu/tools/` (importar com `sys.path.insert(0, "tools")`), e a atualização não apaga.
