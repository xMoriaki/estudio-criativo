# Técnicas de Photoshop no PhotoCraft — guia de ofício

Receitas de COMO fazer, para consultar pela seção. **Nenhuma diz qual estilo usar**: isso sai do caso. Marcas: ✔ testada no PhotoCraft, ◇ veio de pesquisa (testar antes).

Regra-mãe: toda imagem é tratada dentro do PhotoCraft, de forma não destrutiva (objeto inteligente + máscara + ajuste). Python mede e confere; não compõe.

| Quero | Seção |
|---|---|
| Recortar | 1 |
| Vidro e luz em fundo escuro; estender fundo | 2, 3 |
| Letra que interage com a imagem; extrusão; letra feito material | 4, 15, 20 |
| Integrar objeto à foto; textura de IA e grão | 5, 15, 17 |
| Gradação, colagem, papel rasgado, risografia, xerox, duotone | 6, 7, 13 |
| Campo, vidro, cromo, sombras, luz, vinheta | 11 |
| Formas, gráficos, tabelas, celular, selo, grade | 11, 14 |
| Medidas do Instagram | 8 |
| Destravar ideia | 9 |
| Montar por roteiro | 16 |
| Foto manipulada, repertório surreal | 18, 19 |

---

## 1. Recorte (máscara de camada, nunca pixel apagado)

✔ **Select Subject + Refine Edge → máscara**
```
doc_place  <foto>                      → objeto inteligente (foto inteira)
select.subject {}
select.refineEdge {smartRadius:true, radius:6, smooth:4, contrast:10, shiftEdge:-10,
                   decontaminate:true, amount:70, output:"layerMask"}
```
- Com `decontaminate:true` o PhotoCraft gera **nova camada com máscara** (como o Photoshop). Sem ele, a máscara vai na própria camada. Em objeto inteligente, `output:"layerMask"` cria cópia em pixels e esconde o original: ali usar `output:"selection"` + `layer.layerMask.revealSelection`.
- Corrigir sobras sem refazer tudo: carregar a máscara e refinar com edições:
```
select.loadSelection {channel:"mask", layer:<id>}
select.refineEdge {edits:[{tool:"quick", points:[...], size:40, mode:"subtract"}], output:"layerMask"}
select.refineEdge {edits:[{tool:"lasso", points:[[x,y],...], mode:"subtract"}], output:"layerMask"}
```
  Ferramentas de edição: `quick`, `brush` (hardness), `lasso`, `object` (rect ou point), `subject`, `invert`. `refineStrokes` = pincel de refinar borda (cabelo, vidro).
- Outras seleções: `select.object` (retângulo/ponto), `select.colorRange`, `select.magicWand`, `select.focusArea`, `select.sky`, `select.loadLuminosity`.
- **Caneta**: `path.set {path:{subpaths:[{closed:true, knots:[[x,y] | {anchor,in,out,smooth}]}]}}` → `path.toSelection {feather}` ou `layer.vectorMask.fromPath`. Para objetos de borda dura (produto, vidro, metal) a caneta é melhor que o Select Subject.
- Valores de Refine Edge (Adobe): Smart Radius 2 px cabelo liso, 3 curto, 4 afro, 5 ondulado; Shift Edge −10 a −20% tira franja do fundo antigo; Decontaminate 50–75%. Objeto liso: Smooth alto, Contrast ~20.
- **Vidro/fumaça/água em fundo claro — máscara por canal** (◇): `channel.duplicate` do canal R/G/B de maior contraste → `image.applyImage` (a própria cópia, Multiply 50%, depois Overlay 100% ×2) ou Curves no canal → pintar branco no que é opaco (tampa, rótulo) → `select.loadSelection {channel:<cópia>}` → máscara. O cinza da máscara É a transparência do vidro. Sobra de cinza: camada em Lighten.
✔ **Objeto em fundo verde chapado — o caminho mais limpo**
Pedir ao gerador "perfectly flat uniform chroma green (#00B140), no floor line, no cast shadow, whole object inside the frame" (outra cor se o objeto for verde). Depois:
```
select.deselect                        (seleção esquecida RESTRINGE o Color Range: a máscara sai quase vazia)
layer.select <objeto>
select.colorRange {points:[6 pontos do fundo, inclusive DENTRO dos vãos], fuzziness:70, invert:true, sampleAllLayers:false}
select.refineEdge {radius:2, smooth:4, contrast:15, shiftEdge:-30, output:"layerMask"}
layer.newAdjustmentLayer.hueSaturation {greens:{hue:0,saturation:-100,lightness:-30,range:[50,75,165,195]}, clipToPrevious:true}
```
O último passo tira o reflexo verde do metal e do plástico sem tocar nos pixels. Metal com reflexo amarelado: outro ajuste igual em `yellows`, com máscara só naquela peça. Nos dois objetos venceu o contorno medido, que deixou verde no vão do mosquetão e do cabo.

**Dois métodos, fica o melhor:** todo recorte é feito pelos DOIS caminhos:
(a) ferramentas do PhotoCraft (`select.subject` / `select.object` / `select.quick` + `select.refineEdge {output:"selection"}`);
(b) contorno medido (`tools/contorno.py` → caneta, ou `--png-mascara` quando o caminho é grande).
Compare os dois na prova com `tools/zoomrecorte.py` (mesmos 8 zooms 2×, lado a lado). Fique com o melhor, ou combine: (b) nas bordas duras e (a) em cabelo, pelo, vidro e fumaça.
Diga ao usuário qual venceu e por quê. Se o (b) usar máscara em PNG gerada pelo Python, avise.

✔ **Produto em fundo de estúdio — contorno medido → caneta**
Quando usar: objeto de borda dura em fundo liso cinza/branco com sombra de estúdio. Ali o `select.subject` falhou (selecionou a imagem inteira, sem erro) e a varinha + retângulos deixou borda serrilhada, pés cortados em linha reta, sombra do chão colada e "degrau" no canto.
```
python tools/contorno.py <original.png> --camada <X> <Y> <escala> --chave quente --de-y <topo do corpo> \
       --furo-claro 120 --recuo 1 --suave 25 --eps 1.8 --previa prev.jpg -o cont.json
   (X,Y = canto da camada no doc; escala = scale/100 do doc_place; olhar a prévia: 8 zooms nos extremos)
layer.select <SO>
select.magicWand (fundo) [+ add]  → select.inverse  → select.rect subtract onde está o corpo   (só p/ antenas, fios, pontas finas)
cont.json "passos": path.set {nós Bézier} + path.toSelection {mode:"add"}  → layer.layerMask.revealSelection {layer:<SO>}
shape.edit {layer:<cor da tela>, path:<cont.json "furo">}       (cor só no vidro, nunca retângulo)
actions.play "Sombra de silhueta" → layer.createClippingMask no que está atrás → translate dx/dy → opacidade ~0.6
```
- Chave: `quente` (R−B) para bege, madeira, pele, dourado, laranja; `croma` para qualquer objeto colorido em fundo cinza; `fundo` para objeto neutro em fundo colorido. A sombra de estúdio é neutra, por isso fica de fora sozinha.
- `--suave` alto (20–40) quando a borda tem poeira ou textura (a lateral balançava 1–2 px com 8). As quinas continuam fiéis.
- **Opções do contorno.py:**
  - `--ilhas N`: peças soltas (moedas caindo) viram subcaminhos extras.
  - `--furos N`: o fundo cercado pelo objeto (alça, anel, vazado) é subtraído. Só conta como furo o que tem a cor do fundo; o interior escuro de um furo do balde não conta.
  - `--zona X0 Y0 X1 Y1 LIMIAR`: limiar próprio numa caixa.
  - `--fora X0 Y0 X1 Y1`: caixa que nunca é objeto.
  - `--soma X0 Y0 X1 Y1 CHAVE LIMIAR`: soma outra chave dentro de uma caixa.
  - `--elipse CX CY RX RY` e `--poligono "x,y x,y ..."`: peças geométricas medidas à mão, para cromo, que reflete o fundo e nenhuma chave pega (pés do relógio, ponta do plugue).
  - `--png-mascara M.png`: grava o caminho final (corpo + ilhas − furos) como PNG de alfa no tamanho da imagem.
  - Objeto encostado na borda da imagem (mão segurando a bússola): o fundo vira a mediana da borda + 3. A ferramenta avisa.
- **Caminho grande (mais de ~100 KB) é lento demais inline no `path.set`.** Use a máscara em PNG:
  1. `doc_place` do PNG no mesmo centro e escala do objeto;
  2. `select.loadSelection {channel:"transparency", layer:<png>}`;
  3. `layer.layerMask.revealSelection {layer:<SO>}`;
  4. `layer.delete {layer:<png>}`.
  O reveal consome a seleção, então um `select.deselect` depois falha com "no selection", o que é normal.
- **Pés de cromo:** meça linha a linha pela luminância e desenhe com `--poligono`/`--elipse`. Nenhuma das três chaves separa o cromo da sombra do chão.
- **Conferir o caminho:** a prévia tem de desenhar as curvas Bézier avaliadas, não retas entre âncoras. Retas mentem: parece que o caminho corta o objeto quando não corta.
- **Conferência final do recorte, na prova do documento e não na prévia do contorno:** `python tools/zoomrecorte.py <prova.png> <mascara.png> X Y ESCALA <saida.jpg>` monta 8 zooms 2× (meio dos 4 lados e 4 quinas).
- **"Sombra de silhueta" num objeto com ajuste recortado (P&B por Mapa de Gradiente) solta o ajuste.** A cópia entra no grupo de recorte e o `sendBackward` o desfaz: o P&B passa a tingir a lâmina inteira (o limão virou cinza). Depois da ação, rode `layer.select <ajuste>` → `layer.createClippingMask`.
- **Objeto ATRÁS da palavra (bússola atrás de "DIREÇÃO."):**
  1. duplique a camada de texto;
  2. `style.presets.apply Silhueta` → `convertToSmartObject` → `gaussianBlur 12` → Multiplicar 0.6 → `edit.transform dx 20 dy 16`;
  3. `sendBackward` → `createClippingMask`, para a sombra da palavra cair só sobre o objeto.
- Manias: `refineEdge {output:"layerMask"}` cria **cópia em pixels** e esconde o objeto inteligente (use `output:"selection"` + `revealSelection`). `hideSelection` numa camada que já tem máscara **troca a máscara inteira**: para tirar um pedaço, `loadSelection mask` → subtract → `layerMask.delete` → `revealSelection`.
- **Conferir sempre em 100–300%**: halo claro/escuro, dedo comido, borda dura demais num objeto que está fora de foco (a nitidez da borda tem que bater com a profundidade de campo).

## 2. Objeto de vidro / luz em fundo escuro

✔ Foto **inteira** em `layer.layerStyle.blendingOptions {layer, blend:"screen"}`. O preto some, o vidro fica transparente e o título aparece por dentro.
✔ Limpar pretos: `layer.newAdjustmentLayer.curves {points:[[0,0],[22,0],[255,255]]}` acima de tudo (ou com clipping na foto).
✔ Borda da foto menor que a lâmina: máscara de borda suave
```
select.rect {x,y,width,height, feather:70}  →  layer.layerMask.revealSelection {layer}
```
- Blend If (◇): `blendingOptions {blendIf:{channel:"gray", thisLayer:[0,40,255,255]}}` também tira os pretos com transição suave, sem mudar o modo.

## 3. Estender fundo / foto menor que a lâmina

✔ **Content-Aware Fill** numa cópia rasterizada:
```
layer.duplicate {layer, name:"extensao"} → layer.rasterize.smartObject
select.loadSelection {channel:"transparency", invert:true}
edit.contentAwareFill {sampling:"custom", samplingStrokes:[{mode:"add", size:120, points:[...só fundo...]}],
                       colorAdaptation:"high", output:"current"}
```
- Com `sampling:"auto"` ele copiou parte do objeto para a borda → **sempre amostragem custom só no fundo**.
- Em fundo liso quase preto, o CAF deixa emenda de tom. Ali é melhor fundo sólido + máscara de borda suave (seção 2) ou Tela.
- Textura (papel, concreto, céu, tecido) → CAF funciona bem.
- `edit.contentAwareScale` para alongar fundo sem deformar o objeto (◇ proteger o objeto com seleção).
- Nunca: esticar a borda e desfocar (vira cortina), espelhar, carimbo repetido.

## 4. Tipografia que atua com a imagem

✔ **Título atrás do objeto, com camada de texto editável**: máscara no próprio texto
```
type.create ...                              (texto acima do objeto)
select.loadSelection {channel:"mask", layer:<objeto>}
layer.layerMask.hideSelection {}             → texto some onde está o objeto
path.set {...região onde o texto deve passar NA FRENTE...} → path.toSelection
edit.fill {contents:"white", target:"mask"}  → devolve o texto ali (entrelaçado)
```
✔ **Palavra atrás da cabeça numa foto inteira, sem recortar a pessoa:** a foto fica intacta embaixo e só o TEXTO ganha máscara, então não existe halo e o fio de cabelo iluminado se mantém:
```
layer.select <foto> → select.object {rect:[caixa em volta da cabeça]} → select.refineEdge {radius:3, smooth:3, contrast:15, shiftEdge:-10, output:"selection"}
select.inverse → layer.layerMask.revealSelection {layer:<texto>}       (pontas fora de foco: select.rect {feather:26, mode:"intersect"} antes do reveal)
```
  Folhas, cachos e pontas: 2 a 4 caixas menores com `mode:"add"` e refino leve (`radius:2, smooth:1, contrast:10, shiftEdge:0`); uma caixa só serrilhou a coroa de louros. Degradê colorido por cima da foto também leva essa máscara, senão tinge cabelo e objeto.
  Cena nova com mais respiro para o título: `codex_img.py "...recompose the framing..." --ref <a cena de IA aprovada>` mantém personagem, material e luz.
  `select.subject` na mesma foto pegou meio cenário; o `contorno.py` não separa mármore de parede da mesma cor. Com a caixa certa, `select.object` acertou de primeira.
- Alternativa "atrás E na frente": texto entre duas cópias do objeto; a cópia de cima mascarada só no dedo/borda que deve sobrepor.
- Texto vazado: `layer.layerStyle.stroke {size:2–4, position:"outside", color}` + `blendingOptions {fillOpacity:0}`. Para furar até a camada de baixo: `knockout:"shallow"`.
- **Script sobre bold**: bold gigante em caixa alta como base; script em cor de contraste, inclinada −5 a −10°, cruzando a bold; separar com dropShadow suave (Multiply, dist 0–4, size 10–20, 25–40%) ou stroke na cor do fundo 3–6 px que "recorta" a bold.
- Gradiente na letra: `layer.layerStyle.gradientOverlay`.
- **Neon realista** (nunca um outerGlow só): letra quase branca → `innerGlow` saturado (source center) → cópia com outerGlow apertado (10–15) → cópia com outerGlow largo (40–80, fraco) → luz no ambiente: camada abaixo em Screen/Color Dodge com pincel macio enorme na cor do neon → escurecer o fundo. Glow exagerado = amador.
- Texto rasgado: grupo do texto com máscara de rasgo (ver seção 7); duplicar o grupo e deslocar/girar a metade de baixo; borda de papel branca por baixo.
- Textura na letra: imagem com `layer.createClippingMask` sobre o texto.
- Displace (◇): `filter.distort.displace {mapPath:<psd/png em cinza>}` para letra seguir dobras de papel/tecido.
- `edit.transform.warp`, `edit.perspectiveWarp`, `type.warpText` para dobrar letra junto a superfície.

## 5. Integração (o objeto "senta" na cena)

✔ **Dodge & burn não destrutivo**: `layer.new.layer {mode:"Overlay", fillNeutral:true, clipToPrevious:true}` + `paint.dodge`/`paint.burn {points, size, hardness:0, exposure:30, range:"midtones"}`.
- **Camadas de checagem** (◇, ligar/desligar): `blackWhite` no topo para casar LUZ; `solidColor` vermelho em modo Saturation no topo para enxergar diferenças de COR.
- Casar luz: Levels/Curves clipados no objeto até o preto mais escuro e o branco mais claro baterem com a cena.
- Casar cor: Curves por canal (`red/green/blue`), `colorBalance` (sombras/meios/luzes), `matchColor` (só pixel, usar cópia), `gradientMap` clipado em Soft Light/Color 10–30%. Sempre `clipToPrevious:true`.
- **Sombra de contato**: camada Multiply, pincel macio com a cor da sombra da cena, colada no ponto de apoio — a mais escura e mais nítida.
- **Sombra projetada**: `dropShadow` com a cor da cena → `layer.layerStyle.createLayer` → `edit.transform` distort deitando na direção da luz → cópia com `fieldBlur`/`gaussianBlur` + máscara com gradiente; borrada em Multiply 50–75%, nítida ~30%. Escura e nítida no contato, clara e difusa longe.
- **Light wrap**: seleção do objeto → anel fino (expand − contract) → cópia do fundo só no anel, Gaussian 5–15 px, em Tela/Linear Dodge clipada no objeto, 30–70%.
- **Rim light**: `innerGlow` em Color Dodge com cor da fonte de luz, ou camada clipada em Color Dodge pintando só a borda do lado da luz.
- Uma fonte de luz só: sombra, rim, dodge/burn e reflexos apontam para ela.
- **Três planos**: primeiro plano desfocado (15–40 px), objeto nítido, fundo/título atrás com névoa (`filter.render.clouds` em Tela + Gaussian ~80 + máscara em gradiente, ~50%).
- Profundidade: elemento desfocado em primeiro plano (`filter.blurGallery.fieldBlur`, `filter.blur.lensBlur`), névoa (`filter.render.clouds` em Tela com máscara).

## 6. Gradação final (unifica o carrossel)

✔ `layer.newAdjustmentLayer.gradientMap {stops:[[0,"#000"],[0.25,"#04112e"],[0.6,"#1f6bff"],[0.85,"#7ff0ff"],[1,"#fff"]], mode:"color", opacity:0.45}`
✔ Grão: `layer.new.layer {mode:"Overlay", fillNeutral:true, opacity:0.6}` + `filter.noise.addNoise {amount:6, distribution:"gaussian", monochromatic:true}` (valores antigos, quase invisíveis: usar os da §17) — o mesmo grão em todas as lâminas une foto e grafismo. É acabamento de filme/impresso: não usar por hábito em vetor, interface ou peça limpa.
- **Pilha de gradação no topo**, quando a peça é fotográfica (de baixo para cima): Curves de contraste em modo Luminosity (S suave, preto levemente erguido) → Color Balance/Curves por canal (split-toning: sombras frias, luzes na cor da marca) → `selectiveColor` relativo → `colorLookup` a 20–50% → `gradientMap` em Soft Light 5–15% → vinheta (Curves escuro com máscara radial) → grão por último.

## 7. Mixed media e efeitos gráficos

- **Papel rasgado revelando outra imagem** ◇: foto B embaixo, foto A em cima com máscara → `select.lasso` à mão, irregular → `select.editInQuickMaskMode` → `filter.pixelate.crystallize` (3–8) e/ou `filter.distort.ripple` → sair, preencher a máscara de preto. Borda de papel: mesma seleção expandida 4–10 px com novo Crystallize (para não ficar paralela), preenchida de branco/creme numa camada entre A e B. Profundidade: dropShadow em A (Multiply 30–50%, dist 2–6, size 8–15) e innerShadow leve em B. Textura de papel em Multiply clipada. Melhor ainda: rasgo fotografado/gerado de verdade; PNG de rasgo de pacote denuncia.
- Colagem: recorte com borda branca grossa (stroke outside 6–12), sombra curta e dura, leve rotação, fita (retângulo semitransparente em Multiply), papel em Multiply sobre tudo.
- Monocromia com acento: `blackWhite` ou `gradientMap` P&B sobre tudo, máscara preta onde a cor volta; ou camada em modo Color só no acento.
- Halftone/risografia: `filter.pixelate.colorHalftone` (vai para o PSD). Os da Galeria (`filter.gallery.halftonePattern`, `photocopy`) NÃO vão para o PSD: use as ações Risografia e Xerox (§13).
- Duotone/monocromia com acento: `blackWhite` + `gradientMap` de 2 cores; o acento fica só no objeto-herói (máscara).
- Vidro fosco (glassmorphism): cópia do fundo, `gaussianBlur`, clipada num `shape.create` roundedRect, stroke 1px branco 30%.

## 8. Especificações do Instagram (pesquisa 12/2026)

- Lâmina 1080×1350. O grid do perfil mostra a capa em **3:4** → somem ~34 px de cada lateral. Título/rosto da capa dentro de x 80–1000, y 135–1215.
- Margem de texto: **72 px** (mínimo 60) em todas as bordas. Cantos: contador "1/10" no alto à direita, ícone de marcação embaixo à esquerda — nada pequeno ali.
- Story 1080×1920, sem texto nem logo nas bordas. **Anúncio** (guia de anúncios da Meta): 14% no topo (270 px), 35% na base (670 px), 6% de cada lado (65 px). **Story comum:** a Meta não dá número nessa página; usar ~250 px em cima e embaixo, e mais embaixo se houver link ou figurinha.
- Divisas: o app mostra vão entre lâminas; o que atravessa a divisa é elemento contínuo (linha, horizonte, corpo de objeto), nunca o ponto focal.
- O feed reexibe o carrossel a partir da lâmina 2 → **a lâmina 2 também é gancho**.
- Corpo com fonte 28 ou mais (32–34 lê melhor); títulos internos 60–72; capa 140–300.

## 9. Destravar a ideia (ferramentas para pensar, nenhuma obrigatória)

- **Método:** uma frase → 2 ou 3 palavras-chave → 20 associações concretas por palavra → cruzar → rabiscar em linguagens diferentes → escolher a que se lê sem legenda.
- **Movimentos:** substituir uma parte, fundir dois objetos, exagerar a escala, inverter o sentido, usar sombra ou vazio, transformar letra em objeto, mostrar o processo, comparar, contar em quadros, desenhar o dado, dizer só com texto, mostrar a coisa como ela é.
- **Metáfora visual** (Phillips & McQuarrie), quando couber: justaposição (a mais legível), fusão (os dois precisam ser reconhecíveis), substituição (a de maior efeito).
- **Perguntas:** a palavra tem outro sentido em português? Sujeito e predicado cabem num objeto só? Que coisa do dia a dia já diz a frase inteira? O que falta na cena para o leitor completar? E se não houvesse imagem nenhuma? E se fosse um cartaz, uma embalagem, um mapa, uma tirinha, um manual?
- **O texto pode morar na imagem** (`edit.transform {matrix}` segue a perspectiva e continua editável) ou agir como a palavra. Pode também só estar bem composto.
- **Fio da série:** o que tem o mesmo papel em todas as lâminas: uma cor, um rosto, uma linha, uma grade, um personagem, um jeito de falar, o silêncio.
- **Clichê é o uso automático**, não a técnica: guepardo = velocidade, cérebro = IA, engrenagem = automação. Tendência "saturada" serve quando o caso pede.
- `python tools/ritmo.py <psd ou preview>` mede quanto as lâminas repetem o molde (0 = todas diferentes, 1 = iguais). Ele informa; repetir pode ser a ideia.

## 11. Receitas de construção testadas no PhotoCraft

Testadas uma a uma no PhotoCraft 0.24.6, salvas em PSD e relidas. Tudo continua editável: forma é forma, ajuste é ajuste, filtro em objeto inteligente vira **filtro inteligente** (gravado no PSD).

**Manias que valem para todas**
- Camada nova nasce **acima da camada ativa**, não no topo. Antes de criar: `layer.select {"layer": id}` na camada de baixo, ou depois `layer.moveTo {"layer": id, "target": id, "position": "above|below"}`.
- **Mover uma camada recortada solta o recorte.** Depois de `layer.arrange.*`/`layer.moveTo`, reaplicar `layer.setProps {"layers": [...], "clipped": true}` e conferir na prévia.
- Gradiente de preenchimento (`layer.newFillLayer.gradient`) centra no **documento**. `offset` é % do documento a partir do centro: numa faixa de 2 lâminas, a 2ª lâmina está em +25 (x). Ajuste com `gradient.fill.set {"layer": id, "offset": [x%, y%]}`.
- Filtro em camada de forma ou texto: antes `layer.smartObjects.convertToSmartObject` (o texto continua editável dentro do objeto inteligente).
- `layer.list` lista a pilha (id, nome, tipo) sem o peso do `doc_inspect`.

**Campo procedural (fundo de luz, névoa, seda, leque, brilho, textura)**
1. `python tools/fundos.py clarao -o trabalho/in/<job>/campo.png --ponto 0.7,0.25,0.7,1 --ponto 0.2,0.85,0.5,0.5` (ou `nevoa`, `seda`, `faixas`, `leque`, `aura`, `papel`, `grao`). Sai em cinza.
2. `doc_place` o PNG na lâmina → `layer.newAdjustmentLayer.gradientMap {"stops": [[0,"#escuro"],[0.55,"#meio"],[0.85,"#marca"],[1,"#luz"]], "clipToPrevious": true, "name": "F-CAMPO mapa"}`. A paleta fica editável no PSD.
3. Textura (grão/papel): sem mapa; modo Sobrepor ou Luz Suave, opacidade 30–60%.

**Harmonizar foto com a paleta**: o mesmo Mapa de Gradiente recortado na foto (sombra → luz, 3–5 cores). A luz e a estrutura ficam; a cor original sai. Opacidade < 100% devolve um pouco da cor original.

**Vidro canelado / ondulado / fosco (refração de verdade)**
1. `python tools/fundos.py relevo -o trabalho/in/<job>/mapa.png --tipo canaleta --passo 32` (cinza 128 = parado).
2. `doc_open` o mapa (fica como documento aberto; anote o índice) → volte à lâmina com `doc_select`.
3. Na cópia da foto (objeto inteligente): `filter.distort.displace {"horizontal": 40, "vertical": 0, "fit": "stretch", "undefinedAreas": "repeat", "mapDocument": <índice>}`. **`mapPath` é recusado**; use `mapDocument`. O mapa vai embutido no PSD.
4. Recorte a foto distorcida numa forma (painel) para o vidro ficar só ali.

**Vidro sobre foto (painel que desfoca a cena atrás)**: forma-base do painel → cópia da foto logo acima, `layer.smartFilter.clearSmartFilters`, `filter.blur.gaussianBlur {"radius": 22–30}`, recortada na base → `layer.newFillLayer.solidColor` escuro recortado, opacidade 30–45% (leitura) → mesma forma por cima com `fillOpacity` 0 e estilo: brilho interno branco 12–20% tam 40, contorno interno 1 px branco 30%, bisel interno 3 px (realce 55%, sombra 0).

**Vidro com volume (cartão sobre campo)**: forma branca com `layer.layerStyle.replace`: `blendingOptions.fillOpacity` 6, brilho interno branco 22% tam 60, bisel interno 4 px altitude 40 (realce 70%, sombra na cor escura da paleta 30%), contorno interno 1 px 35%, sombra projetada escura 45% dist 24 tam 50.

**Cromo / metal líquido em texto**: `layer.layerStyle.replace` no texto: sobreposição de gradiente vertical `[[0,"#2b3340"],[0.48,"#f4f7fb"],[0.52,"#56606e"],[1,"#d9e1ea"]]` + bisel interno tam 10, profundidade 300, `glossContour: "Ring - Double"` (os vários picos do brilho), realce branco 80%, sombra preta 70% + sombra projetada. Pede campo escuro.

**Sombra de contato**: elipse preta achatada (altura ≈ 0,2 × largura do objeto) com o centro **na base do objeto** → objeto inteligente → desfoque gaussiano 10–16 → Multiplicar 60–75%. Colocar logo abaixo do objeto.

**Sombra projetada (no chão)**: `layer.duplicate` do objeto → `layer.layerStyle.colorOverlay` na cor escura da paleta (nunca preto puro em fundo claro) → objeto inteligente → `edit.transform {"quad": [[x,y]×4]}` deitando a silhueta no chão, para o lado oposto à luz → desfoque 10–14 → Multiplicar 40–55% → `layer.arrange.sendBackward` para ficar atrás do objeto.

**Brilho local (as altas luzes viram halo)**: cópia da foto → desfoque 20–25 → Tela 60–80% → `layer.newAdjustmentLayer.curves {"points": [[0,0],[120–170,0],[255,255]], "clipToPrevious": true}` (só o que passa do limiar brilha).

**Banho de luz (uma fonte acesa ilumina a foto)**: `layer.select` na foto → `layer.newFillLayer.gradient {"style": "radial", "stops": [[0,"#cor"],[1,"#cor"]], "transparency": [[0,100],[1,0]], "scale": 60, "offset": [...]}` → `layer.setProps {"clipped": true, "blend": "Color Dodge", "opacity": 0.6–0.7}` (acende). Para só tingir: segunda camada igual em modo Cor. Centro do radial = onde está a fonte.

**Vinheta**: `layer.newFillLayer.gradient` radial preto com `transparency [[0,0],[0.55,0],[1,85]]`, `scale` 130.

**Texto em arco / bandeira / onda**: `type.warpText {"style": "arc", "bend": 20–35}` (continua texto editável). Texto envolvendo o objeto: duas cópias com curvas opostas, a de trás abaixo do recorte.

**Palavra que atravessa a superfície (água, vidro, névoa)**: texto → `layer.duplicate` → cópia em objeto inteligente → `filter.distort.wave` ou `ripple` (**ripple acima de ~100 serrilha**: use 40–90 ou wave) + desfoque 1–3 → desloca 8–20 px → opacidade 60%. Máscaras: `select.rect` na metade de cada uma → `layer.layerMask.hideSelection` (o comando consome a seleção: refaça o `select.rect` antes da 2ª).

**Peças vetoriais medidas (rosca, arco de progresso, gráfico, barras, botão, chevron)**: `python tools/formas.py <tipo> ...` imprime os passos de `shape.create`; cole no `command_batch`. Uma camada de forma por fatia/barra; o rótulo entra por `type.create` por cima. Dado vem do briefing, nunca inventado.

**Elemento de interface (painel de app, card de dado, print fictício)**: escrever em HTML e `python tools/pagina.py peca.html trabalho/in/<job>/peca.png` (fundo transparente, fontes do cliente pelo nome) → `doc_place` → sombra e integração no PhotoCraft. Nunca simular print de app real de terceiro.

**Ficou de fora (o PhotoCraft não faz por comando ou não vale)**: perspectiva livre em texto vivo (use `quad` no objeto inteligente), mapa de deslocamento por arquivo (`mapPath`). Tudo o mais do repertório tem receita acima.

## 12. Ferramentas de conferência novas

- `python tools/psdseguro.py guardar <psd>` antes de regravar um PSD; depois `python tools/psdseguro.py conferir <psd> --laminas N`: se o arquivo novo sair truncado ou sem grupos/texto, ele volta o anterior sozinho (o quebrado fica como `.falhou`).
- `python tools/acabamento.py <psd> --feed feed.jpg` gera a prova de feed (lâminas a 390 px, o tamanho do celular). Novos avisos:
  - **QUEBRA**: texto com Enter num parágrafo só (o PhotoCraft grava assim e o Photoshop dobra a quebra). Corrigir: caixa de texto sem Enter.
  - **LINHAS**: linhas do mesmo bloco se tocando (entrelinha apertada demais).

## 13. Presets: receita em uma chamada

Fonte única: `tools/presets.py` (`python tools/presets.py lista` mostra tudo; `instalar` gera o batch que recria tudo, sem duplicar). Grupo de estilos **Workflow** e set de ações **Workflow**. O MCP do estúdio (`tools/mcp_photocraft.py`) os instala sozinho no primeiro documento de cada sessão, junto com os de `meu/presets.json`; à mão, só se um preset der "no action"/"no preset". Usar o preset em vez de reescrever o JSON de efeitos e filtros: economiza tempo e tokens.

**Estilos** (`style.presets.apply {"preset": nome, "group": "Workflow", "layer": id}`; as cores padrão são neutras, troque pela paleta depois):
- Vidro volume, Vidro aresta, Cromo (receitas da §11).
- **Adesivo**: borda branca de 14 px + sombra curta. Selo, palavra ou recorte "colado".
- **Sombra dura**: sombra chapada deslocada (spread 100, tamanho 0). Título de pôster, retrô, pop.
- **Neon**: núcleo claro + brilho externo. Só em fundo escuro.
- **Baixo-relevo papel / Alto-relevo papel**: texto na MESMA cor do papel, prensado ou saltado. Discreto, tátil, editorial.
- **Sombra pousada**: papel, foto ou cartão sobre superfície clara.
- Silhueta (usada pela ação de sombra).

**Ações** (`layer.select` na camada certa → `actions.play {"action": nome}`):
- **Risografia** (foto sobre papel): duas tintas em meio-tom, desregistradas 9×6 px. Curvas como filtro inteligente ANTES do meio-tom (o PhotoCraft aceita `image.adjustments.curves` em objeto inteligente e `layer.smartFilter.move` reordena). Troque as cores nos mapas "RISO".
- **Xerox** (foto sobre papel ou forma clara): ruído + desfoque leve + limiar recortado, em Multiplicar. Ajuste o "XEROX limiar" (`layer.setAdjustment {"layer": id, "level": n}`) pela foto.
- **Grão**: camada cinza com ruído no topo, Sobrepor 55%.
- **Vinheta**, **Brilho local**, **Sombra de silhueta** (depois `edit.transform` quad ou dx/dy), **Rastro de movimento** (cópia com desfoque de movimento deslocada para trás).
- A ação deixa ativa a ÚLTIMA camada que criou: a próxima camada nasce acima dela. Faça `layer.select`/`layer.selectTop` antes de seguir.

**Receitas novas que dependem de geometria (sem ação)**
- **Colagem com papel rasgado**: retângulo claro → objeto inteligente → `filter.distort.displace` com mapa de ruído (`python tools/fundos.py relevo --tipo fosco --passo 10 -o mapa.png`; ou a máscara pronta de `fundos.py rasgo`, `doc_open` o mapa, `mapDocument`, força 10–16) → estilo Sombra pousada → girar 2–4°. Janela: forma clara menor por cima, foto recortada nela com Xerox. Ondulação (`ripple`) NÃO serve: dá picote regular de selo.
- **Selo/estrela**: `shape.create {"kind": "star", "sides": 14–18, "starRatio": 0.82–0.86}` + Adesivo + texto curto por cima.
- **Duotone**: Mapa de Gradiente recortado com 2 paradas (sombra = cor escura da marca, luz = papel).

**Antes de entregar: o que NÃO vai para o PSD**
- Filtros da **Galeria de Filtros** (fotocópia, papel rasgado da galeria, etc.) não são gravados no PSD (o `doc_save` avisa). Use as versões acima (ruído, limiar, deslocamento), que o PSD guarda. Se precisar mesmo de um da galeria, rasterize o objeto inteligente (`layer.rasterize.smartObject`) antes de salvar.
- Sempre ler os `warnings` do `doc_save` do PSD: lista vazia = tudo gravado.

## 14. Peças de composição medidas (`tools/formas.py`)

Tudo sai como camada de forma ou de texto EDITÁVEL; o script só faz a conta. Antes do batch, `layer.select` na camada sob a qual as peças devem nascer. Testadas na prancha `out/_rascunho/teste_pecas.psd` (PSD salvo sem aviso).

| Peça | Comando | Quando usar |
|---|---|---|
| Celular | `formas.py celular --caixa x,y,altura --tela "#fff"` | mostrar app, post, resultado; o print/foto entra recortado na camada "tela" |
| Fio contínuo | `formas.py fio --alturas 760,560,1240 --tracejado 0.01,3` | uma linha que atravessa o carrossel e puxa o swipe; n+1 alturas (uma por divisa); cruza a divisa na horizontal |
| Chamada técnica | `formas.py chamada --ponto x,y --ate x,y --titulo T --sub S --fonte PS` | apontar um detalhe da foto (ponto + aro + linha com cotovelo + texto) |
| Cantos de visor | `formas.py cantos --caixa x,y,w,h [--todos]` | enquadramento "de câmera", foco num pedaço da imagem |
| Plano curvo | `formas.py plano --x0 <início da lâmina> --lado baixo --entra 420` | campo de cor que invade a lâmina em curva, recortado nela (não vaza) |
| Grade | `formas.py grade --caixa ... --colunas 6 --linhas 8` | fundo técnico/editorial; opacidade 15–40% |
| Pontos | `formas.py pontos --caixa ... --passo 24 --raio 2.5` | textura de pontos numa camada só (traço tracejado de comprimento ~0 com ponta redonda) |
| Tabela de números | `formas.py tabela --x --y --linhas "38%\|legenda;12 mil\|legenda" --fonte PS --fonte-leg PS` | dado herói + legenda; a coluna da legenda se afasta sozinha do número mais largo |
| Conexão | `formas.py conexao --de l,t,r,b --para x,y [--destaque]` | ligar um módulo a um ponto (curva em S + ponta) |
| Selo | `formas.py selo --centro x,y --raio 120 --textos "NOVO\|2027" --fonte PS` | explosão/estrela com texto; combine com o estilo Adesivo |
| Pílulas | `formas.py pilulas --x --y --itens "12 DEZ\|19H\|SP" --fonte PS [--cheia]` | data, hora, local, tags; medidas pela fonte real, quebram de linha sozinhas |
| Horizonte | `formas.py horizonte --caixa 0,0,1080,1350 --linha 760 --fuga 620 [--chao "#e2d9ca"]` | linha do horizonte + chão em perspectiva (raios ao ponto de fuga, faixas que apertam perto do horizonte), cortado na lâmina; opacidade 25–40%; pouse objetos na grade |
| Medir | `formas.py medir --texto "FESTA" --fonte PS --largura 900` | o corpo exato para uma palavra ocupar uma largura |
| Contraste | `formas.py contraste --texto-cor "#fff" --png prova.png --caixa x,y,w,h [--cor "#marca"]` | "visibilidade efetiva": mede o fundo REAL sob o texto (pior 10%); passa com 4,5 (corpo) / 3 (título); sugere o tom da marca que passa |

Notas: `--fonte` é o nome PostScript (`python tools/fontes.py info <ttf>`); a medida usa o TTF instalado (sem tracking: com tracking, some a largura extra). Para o contraste, o melhor é uma prova com o texto oculto; o script descarta os pixels da cor do texto e avisa quando são muitos.

## 15. Letreiro com extrusão e recorte integrado à cena

**Extrusão (texto continua editável).** Estilo de camada com até 9 sombras duras (spread 100, tamanho 0) de 2 em 2 px, escurecendo de 30% a 55%, mais uma sombra macia no chão. O PhotoCraft aceita várias sombras projetadas no mesmo estilo e o PSD grava todas.
- Na cor da marca: `python tools/presets.py extrusao --cor "#E4002B" --profundidade 18 --angulo 135 --camada <id>` → `command_batch`.
- Neutro: `style.presets.apply {"preset": "Extrusão", "group": "Workflow"}`.
- O degrau de 2 px só aparece com zoom de 200%. Profundidade acima de 18 px abre os degraus: para mais volume, aumente o corpo do texto, não a profundidade.

**Recorte integrado (`tools/integrar.py`).** Para pessoa, mão ou objeto colado numa foto. Mede o recorte e a cena em volta e gera ajustes NÃO destrutivos presos ao recorte:
1. Exporte uma prova SEM o recorte (`doc_save ... .png`) ANTES de colocá-lo; coloque com `doc_place` (anote `center` e `scale`).
2. `python tools/integrar.py --fundo prova.png --objeto recorte.png --centro x,y --escala N --camada <id> --luz <graus> [--contato]` → `command_batch`.
   - Curvas: o preto e o branco (luminância, igual nos 3 canais) vão 60% em direção aos da cena; a inclinação fica entre 0,6 e 1,1. O meio de cada canal recebe só a dominante de cor da luz da cena. A cor própria do objeto fica (casar o meio-tom com o da cena estragou o funil azul no teste).
   - Saturação: baixa a diferença quando o recorte está mais saturado que a cena (o vício de imagem de IA).
   - Contraluz: Sombra interna em Tela, na cor das altas luzes da cena, vindo do lado da luz. A estimativa automática da luz é fraca (superfície clara não é fonte de luz): olhe a foto e passe `--luz` (0 = da direita, 90 = de cima, 180 = da esquerda).
   - `--contato`: elipse desfocada em Multiplicar logo abaixo do recorte, só quando ele encosta numa superfície.
3. Ajuste fino pela opacidade das camadas "INTEGRAR". Prova de antes/depois: `out/_rascunho/integrar_antes_depois.jpg`.

**Manias de recorte (máscara de corte) no PhotoCraft**
- O que é colocado ACIMA de um ajuste recortado entra no grupo de recorte dele e some fora da base. Solte com `layer.setProps {"layers":[id], "clipped": false}`.
- Soltar uma base depois SOLTA os ajustes presos nela (eles passam a valer para tudo abaixo). Solte a base primeiro e só depois crie os ajustes (o `integrar.py` já faz assim), ou volte `clipped: true` nos ajustes.

## 16. Montagem por roteiro (7 lâminas montadas em ~13 s; gravar pcraft, PNG e PSD da faixa pode levar mais 2 min)
- `tools/pcserve.py`: um roteiro Python dirige um PhotoCraft à parte. `tools/lamina.py` (usar este) traz as funções prontas: no projeto fica só a cena de cada lâmina; `monta.py` faz as provas em paralelo e `monta.py faixa` a faixa. Modelos: `exemplos/DraFicticia_melasma/monta.py` (com a biblioteca) (carrossel) e `exemplos/quatro_linguagens/monta.py` (peças únicas em vários tamanhos).
- **Girar antes de recortar.** A seleção só alcança a tela: máscara feita antes do giro termina na borda e aparece cortada (fita, tesoura e cartão).
- Limitar a máscara à caixa da imagem com 5 px de folga nos lados que o objeto não toca (`verde.recortar(dentro=...)`), senão a beirada vira filete fantasma com a sombra.
- Texto no objeto: Multiplicar no papel; LED = fonte de pixel + malha preta em máscara de recorte + brilho externo; carimbo = Special Elite com contorno de 1,5 px e giros diferentes.
- `pcserve` para o roteiro se a fonte não estiver instalada e não grava por cima de PSD que não fez. Com `trocar=True`, se alguém editou o arquivo depois da montagem, guarda uma cópia `.anterior` que nunca é sobrescrita. `tipos.py` descarta fonte sem ç, ã ou qualquer letra do título.
- Objeto com verde (planta, jaleco, embalagem): gerar em fundo magenta e `recortar(..., tirar_verde=False)`; a limpeza do reflexo apaga o verde do próprio objeto.
- Palavra que segue outra em tamanho diferente: posicionar pelo `boundsLTRB` devolvido, nunca por conta de cabeça.

## 17. Textura falsa da imagem de IA e grão que aparece
- **O defeito:** o Codex desenha linhas em espiral, como impressão digital, na pele, na parede e no papel. Só se vê a 100–200%. Já foi entregue assim: o zoom era só no recorte, não na textura.
- **A receita (`foto(..., limpa=True)` do `tools/lamina.py`):** cópia da foto → `filter.blur.surfaceBlur {radius:4, threshold:16}` (filtro inteligente) → `blendingOptions {blendIf:{channel:"gray", thisLayer:[70,130,255,255]}}`. Aparece só nas áreas claras; cabelo e madeira escuros ficam nítidos. Aplicar na foto inteira, sem o Mesclar Se, apagou o cabelo e a madeira. O PSD guarda tudo (reaberto: diferença 1).
- Não usar em foto real de pessoa (retoque de paciente é proibido) nem onde a textura é o assunto (tecido, concreto).
- **Grão:** 6% a 30% mexe menos de 1 nível em 255, ninguém vê. 14% a 55% (Sobrepor) mexe 2 a 4: lê como filme e cobre o plástico. Medir: desvio da diferença entre a prova com e sem grão.
- **Peso do PSD:** a camada de grão nasce de uma FORMA do tamanho da lâmina (`shape.create`), nunca de `newFillLayer.solidColor` sem seleção, que cobre a faixa inteira. Eram 29 MB por lâmina: 200 dos 295 MB da entrega. O mesmo vale para qualquer preenchimento que vire objeto inteligente numa faixa.

## 18. Receita de um caso: "manipulação de foto" (medida numa referência)
Só quando a direção escolhida for foto manipulada. As cores e os efeitos são daquele carrossel. Medir antes: a referência tinha brilho médio 139 e saturação 54; a minha versão "simples", 94 e 40.
1. **Mesma foto duas vezes:** FUNDO (revelação quente) e ESTATUA com máscara (`select.object` → `refineEdge`) e revelação própria. Palavra, anel e luz nascem ENTRE as duas: ficam atrás sem máscara no texto e sem halo, porque o pixel de baixo é o mesmo.
2. **Revelação:** `filter.cameraRaw` em objeto inteligente. Assunto: exposure 0.5, contrast 30, shadows 22, whites 25, texture 30, clarity 42, sharpenAmount 50. **Texture/clarity realça o desenho de "minhoca" da IA em tecido liso:** no tecido, texture −40, clarity 22, noiseLuminance 48 (com −15 e 22 o desenho ainda aparecia a 2×); o detalhe vai numa 3ª cópia só com rosto e mãos.
3. **Coluna ou parede com mancha verde depois da revelação:** retângulo na cor da luz em modo Color, 60–95%, só sobre o fundo.
4. **Letra prata:** Sobreposição de Gradiente #FFFFFF → #F1F1EE → #A3ADB0 → #6F7F86 + traçado interno branco 2 px a 75%; frio sobre fundo quente é o que descola a palavra. `verticalScale` 120–128 e `type.warpText bulge −9` (continua texto).
5. **Pontas fora de foco:** o texto vivo só no trecho nítido e duas cópias em objeto inteligente (desfoque 5 e 15) nas pontas, máscaras com feather 22. **`blendingOptions {layerMaskHidesEffects:true}`**, senão o traçado desenha a emenda.
6. **Primeiro plano:** 2 a 4 formas claras giradas, desfoque 20–24, nos cantos. **Poeira:** ~45 bolinhas numa forma só, desfoque 0,8, Tela, e ~12 maiores com desfoque 5.
7. **Texto em curva:** `path.set` (arco aberto) → `type.create` → `type.attachToPath`. **Contraste do texto pequeno:** radial marrom em Multiplicar ANTES da palavra grande, senão a apaga.
8. **Destaque sem caixa, naquele visual** (o usuário riscou a caixa dourada e o balão colados na cena com volume: "muito estranhos"; em pop, impresso ou adesivo a caixa é linguagem legítima): a palavra de apoio usa o mesmo prateado, menor, na largura exata da linha de cima (`cabe`), com base mais clara (#AEB9BD → #CDD4D5; a base #6F7F86 dá só 2:1 no marrom). No texto corrido, só o peso (Light → SemiBold).
9. PSD com tudo isso (filtro RAW, texto deformado e em curva) reaberto no PhotoCraft: diferença máxima 1. Falta confirmar no Photoshop do usuário.

## 19. Repertório de cena surreal visto no Pinterest (480 imagens)
Pesquisar ANTES de fechar a ideia: `python tools/pesquisa.py -o <pasta> "apelido=termo em inglês" ...`, olhar as pranchas numeradas, 2ª rodada puxando o que surpreendeu, medir as ~16 melhores com `referencia.py`. Buscar por mecanismo e por linguagem (ilustração, cartaz, diagrama, impresso), não só pelo tema. Esta lista saiu de UM tema fotográfico: outro caso pede outra pesquisa. São caminhos para escolher por caso, não uma lista para usar toda.
1. **Escala surreal:** objeto colossal e pessoa de 5 a 8% da altura. Dá história a uma imagem com um objeto só. É mais forte que o close do mesmo objeto.
2. **A luz nasce do assunto:** rachadura acesa ilumina chão e pó; o resto fica escuro. Serve para "valor escondido".
3. **Um tecido é a única cor forte** e atravessa o quadro na diagonal; carrega o fio de cor sem caixa nem grafismo.
4. **Rosto coberto por pano:** o corpo conta a emoção (vergonha, segredo) sem expressão.
5. **Foco no que está na mão, rosto desfocado atrás:** bom para convite e chamada final.
6. **Metade nítida, metade atrás de vidro fosco:** antes e depois, o que se vê e o que não se vê.
7. **Mãos ou objetos desfocados em primeiro plano** emolduram e dão profundidade.
8. **Gravação em pedra com ouro e luz rasante de cima:** pedra de frente, para o texto ficar reto; pedir a pedra vazia e gravar no PhotoCraft.
9. **Letra que joga luz ou sombra no chão;** palavra partida em blocos por trás e pela frente da figura.
10. **Área calma medida:** metade das melhores tem 60 a 78% da imagem sem detalhe. Pedir no prompt onde fica o vazio e quanto ("upper 45% calm").
Prompt que deu textura limpa de primeira: "real natural marble with fine irregular veins and pores (no repeated swirl or fingerprint pattern)".

## 20. Receita de um caso: lettering que nasce da cena
Vale para letra com material dentro de cena realista. Em peça gráfica, a letra segue a lógica da peça.
O que as boas têm em comum: (a) **dupla**: uma palavra pesada e outra caligráfica ou serifada itálica cruzando a base dela; (b) **a letra é do material da cena** (ouro, pedra, veludo, luz); (c) a letra **toca** a cena: apoia no objeto, passa atrás dele, segue o feixe de luz.
1. **Escolher com o material já aplicado, na cena.** Em cor chapada a Playball ganhava; em ouro virou letreiro de lanchonete, e a Playfair preta itálica (serifa clássica, pesada) ganhou. Prancha chapada só elimina.
2. **Ouro liso, não metal:** textura de ouro recortada na letra, chanfro e brilho pareceram âmbar ou efeito pronto, e a palavra sumia em cinza. Venceu a cor: degradê suave #FFF3CB → #FBCD69 → #E9A640 (claro do lado de onde vem a luz), sombra curta e uma luz radial em camada de recorte. Funções `lisa()` e `clareia()` em `in/cliente_escreveu/monta.py`. O prateado frio funciona em fundo claro; no escuro parece adesivo: usar marfim (#FFFDF8 → #F3E7D3 → #CDB79A), sem borda.
3. **Uma expressão em ouro por lâmina, inteira e no sentido certo:** o ouro vai na palavra que a cor significa ("público"), não na que soa bonita ("pouco"). Não partir a expressão ("mina de" prata + "ouro").
4. **Espaços (o usuário avisou: "cuidado com espaços exagerados"):** linha de apoio colada na palavra (15 a 25 px entre as tintas), encaixada no vão das letras baixas quando a palavra tem haste alta mais à frente; frase inteira num bloco só. Vazio grande só com função na cena, e nunca no meio de uma frase.
5. **Poeira de luz longe do texto:** bolinha ao lado de letra lê como ponto ou acento. Passar `caixa` para `po()`.
6. "not enough working memory" no filtro RAW: pouca memória livre no computador (1,8 GB); montar uma lâmina por vez (`python monta.py 2`, depois `7`).
7. **Crítica:** ver ao lado da referência em cor, em cinza e a 400 px. Ali a palavra-chave sumia em cinza, o ouro estava na palavra errada e o efeito chamava mais atenção que o texto.
8. **`--ref` pode devolver a textura de "digital"** mesmo quando a original era limpa: zoom de novo em toda regeração. Na pedra resolveu `texture −60, clarity 4, noiseLuminance 70` no filtro RAW.
