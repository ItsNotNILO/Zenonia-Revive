# Controles originais do Zenonia 2 1.0.5 — relatório de reimplementação

Fonte: APK original `zenonia2-1-0-5_0_2ni9.apk` (classes.dex via dexdump +
`assets/ui/dpad.pzx`/`button.pzx` decodificados). Números sem marcação foram
lidos diretamente do bytecode/arquivos; o que é dedução está marcado como
**(inferência)**.

## 0. A descoberta principal: quem desenha é o nativo, não o Java

Os controles **não são desenhados pela camada Java**. Todas as classes de
botão têm `onDraw(Canvas)` e `onDraw(GL10)` **vazios** e `setGLTexturPlane`
vazio. O Java só define **áreas de toque invisíveis** (`UIArea`) e avisa o
código nativo, via JNI, o que deve ser desenhado dentro do framebuffer
400×240 do jogo:

- `Natives.SetShowDirectionButton(boolean)` — d-pad
- `Natives.SetShowSelectButton(boolean)` — botão de ação/select
- `Natives.SetShowBackButton(boolean)`
- `Natives.SetShowGameMenuButton(boolean)`
- `Natives.SetShowMapButton(boolean)`
- `Natives.SetShowSaveButton(boolean)`
- `Natives.SetShowSkipButton(boolean)`
- `Natives.SetShowResetButton(boolean)`
- `Natives.SetDpadPosition(int x400, int y240, int sizeNumber)`
- `Natives.SetButtonPosition(int x400, int y240, int sizeNumber)`
- `Natives.SetDpadDrawingBlock(boolean)` (usado em outro ponto do
  `NexusGLActivity`, não no fluxo de status)

Todos esses símbolos existem na `libzenonia2.so` original
(`Java_com_gamevil_nexus2_Natives_SetShow*` etc.). Os sprites vêm de
`ui/dpad.pzx` e `ui/button.pzx`, cujos caminhos aparecem como strings na lib
(que também referencia `ui/dpad_size.pzx`, arquivo que **não existe** neste
APK — provavelmente tolerado/legado).

**Consequência para o nosso wrapper:** não precisamos desenhar botão nenhum
por cima. Basta (1) interceptar o callback nativo `OnUIStatusChange(int)`
que o jogo já chama, (2) replicar a máquina de estados abaixo chamando de
volta os `SetShow*`/`SetDpadPosition`/`SetButtonPosition` do guest, e
(3) implementar as áreas de toque invisíveis com a geometria original,
enviando os mesmos eventos. O jogo desenha os controles originais, no lugar
original, com os sprites originais — inclusive BACK/SKIP/RESET em inglês
(texto embutido no sprite; traduzir isso é parte da tradução de imagens).

Hoje o nosso bridge **não** trata `OnUIStatusChange` nem chama nenhum
`SetShow*` — é por isso que nenhum controle aparece.

## 1. Fluxo de status (UI_STATUS_*)

### Como o status chega

1. O nativo chama o método Java privado
   `Natives.OnUIStatusChange(int)`, que repassa para o `UIListener`
   registrado (o `Zenonia2UIControllerView`).
2. `Zenonia2UIControllerView.OnUIStatusChange` chama `changeUIStatus(status)`:
   - `31` (TEST_DEBUG_HIDE): restaura `uiStatus = beforeStatus`,
     `isStatusChanging = true`, `hideAllUI()`.
   - `30` (TEST_DEBUG_SHOW): `uiStatus = 30`, `isStatusChanging = true`,
     `hideAllUI()`.
   - `17` (NET_ERROR): restaura `uiStatus = beforeStatus`,
     `isStatusChanging = true`, `hideAllUI()`.
   - `14` (NET_CONNECTING): `uiStatus = 14`, `isStatusChanging = true`,
     `hideAllUI()` (sem atualizar `beforeStatus`).
   - demais: `uiStatus = status; beforeStatus = status;
     isStatusChanging = true; hideAllUI()`.
   - `hideAllUI()` percorre todas as áreas e chama `setIsHidden(true)` nas
     visíveis (o que dispara `SetShow*(false)` no nativo) e zera `mStatus`.
3. No próximo `onDraw(GL10)` do controller, se `isStatusChanging`,
   chama `setUIState()`, que mostra o conjunto do status atual
   (`setIsHidden(false)` → `SetShow*(true)`), e ao final **sempre** envia
   `setTouchEvent(2, 0, 0)` seguido de `setTouchEvent(3, 0, 0)`
   (press+release da tecla HAL 0) e `postInvalidate()`.

Também existem os callbacks nativos `Natives.changeUIStatus(int)` (chama
`changeUIStatus` direto no controller), `Natives.OnOpenMiniMap(boolean)`
(**invertido**: `true` → `showMapIcon(false)`, `false` →
`showMapIcon(true)`) e `Natives.OnShowSaveButton(boolean)` (só guarda a
flag `isSaveIconShow`; o botão só aparece no próximo `setUIState` de
GAME/PVP). `showMapIcon(boolean)` guarda `isMapIconShow` e mostra/esconde
o `mapButton` imediatamente.

### Valores e o que cada status mostra

`setIsHidden(false)` = visível. Tudo que não está listado fica escondido
(foi escondido pelo `hideAllUI`). `fullTouch` aparece em quase todos: é a
área de tela inteira que manda toque 23/24 (ver §2.9).

| Valor | Nome | Mostra |
|---|---|---|
| 0 | UI_STATUS_LOGO | nada de controle; `showLogView()` (ImageView de logo) |
| 1 | UI_STATUS_TITLE | `fullTouch`; `showTitleView()` + timer de 100 ms/1000 ms para a animação "touch" |
| 2 | UI_STATUS_MENU | `fullTouch`; `NewsViewTask.showNewsView()`; `isMapIconShow=false` |
| 3 | UI_STATUS_GAME | `quickButton`, `fullTouch`, `selectButton`, `dPad` (com `setIsUsingTouchMove(true)`), `menuButton`; `mapButton` se `isMapIconShow`; `saveButton` se `isSaveIconShow` |
| 4 | UI_STATUS_DIALOG | `fullTouch` |
| 5 | UI_STATUS_INTRO | `fullTouch` |
| 6 | UI_STATUS_SUB_MENU | `fullTouch`, `selectButton`, `dPad` (`setIsUsingTouchMove(false)`), `backButton`; esconde a NewsView |
| 7 | UI_STATUS_DIALOG_SKIPABLE | `fullTouch`, `skipButton` |
| 8 | UI_STATUS_GAME_MENU | `fullTouch`, `selectButton` (`setIsCustomizeMode(false)`), `dPad` (`setIsUsingTouchMove(false)`, `setIsCustomizeMode(false)`), `backButton` |
| 9 | UI_STATUS_LOADMAP | `fullTouch` |
| 10 | UI_STATUS_SEND_MAIL | `quickButton`, `fullTouch`, `selectButton`, `dPad` (touchMove off), `backButton` + campos de texto (handler `$3`, `setTextInputIDVisible()`) |
| 11 | UI_STATUS_GROUPNAME_INPUT | `backButton`, `fullTouch`, `selectButton`, `dPad` (touchMove off) + texto (handler `$6`) |
| 12 | UI_STATUS_CREATE_ID | `fullTouch`, `selectButton`, `dPad` (touchMove off), `backButton` + texto (handler `$4`) |
| 13 | UI_STATUS_SEARCH_PLAYER | `quickButton`, `fullTouch`, `selectButton`, `dPad` (touchMove off), `backButton` + texto (handler `$5`) |
| 14 | UI_STATUS_NET_CONNECTING | `fullTouch` |
| 15 | UI_STATUS_PVP | igual ao SUB_MENU: `fullTouch`, `selectButton`, `dPad` (touchMove off), `backButton`; esconde NewsView |
| 16 | UI_STATUS_DPAD_CUSTOMIZE | `fullTouch`, `selectButton` (`setIsCustomizeMode(true)`), `dPad` (`setIsCustomizeMode(true)`), `backButton`, `resetButton` |
| 17 | UI_STATUS_NET_ERROR | não tem case próprio: volta ao `beforeStatus` (ver acima) |
| 18 | UI_STATUS_REPLY_MAIL | `quickButton`, `fullTouch`, `selectButton`, `dPad` (touchMove off), `backButton` + texto (handler `$3`) |
| 30 | UI_STATUS_TEST_DEBUG_SHOW | `fullTouch`, `testDebugNumBtn`, `selectButton` (customize off), `dPad` (touchMove off, customize off) |
| 31 | UI_STATUS_TEST_DEBUG_HIDE | volta ao `beforeStatus` e só esconde tudo |
| 32 | UI_STATUS_FULLTOUCH | `fullTouch` |
| 104 | UI_STATUS_EXIT | `finishApp()` |

Antes do switch, `setUIState()` chama `initUIState()`: se o status não é
18, esconde os campos de texto e as ImageViews (logo/título/touch) e cancela
o timer do título.

Observações importantes:

- **Não há botão "voltar" no GAME (3)** nem no título/menu: voltar nesses
  estados é só a tecla física/gesto (HAL -16, §3). O `backButton` desenhado
  aparece em SUB_MENU, GAME_MENU, DPAD_CUSTOMIZE e nas telas de texto.
- No GAME, quem abre o menu é o `menuButton` (canto superior direito), que
  envia a mesma tecla HAL -16 do back (ver §2.4).
- `dPad.setIsUsingTouchMove(true)` só no GAME: é o que permite deslizar o
  dedo no d-pad para mudar de direção sem soltar (ver §2.1).

### Ordem das áreas e dispatch de toque

`Zenonia2UIControllerView.initialize()` cria e registra, nesta ordem:
`fullTouch`, `dPad`, `selectButton`, `mapButton`, `backButton`,
`menuButton`, `skipButton`, `saveButton`, `quickButton`, `resetButton`,
`testDebugNumBtn` — todos começam escondidos. Depois cria os campos de
texto e as ImageViews.

`UIControllerView.sendTouchEvent(MotionEvent)` entrega o evento a **todas**
as áreas visíveis, na ordem acima, sem consumir: um toque no d-pad gera
**também** o evento 23/24 do `fullTouch` com as coordenadas convertidas.
Isso é o comportamento original e deve ser replicado (o jogo espera os dois).

`UIArea.onTouchEvent` (base de todas): multitouch de verdade — cada área
guarda seu `mActivePointerId`; só aceita um novo ponteiro se estiver livre
(`-1`) e o ponto estiver dentro do retângulo (`pointInArea`, bordas
inclusivas, coordenadas em pixels reais da tela); MOVE/UP só são entregues
ao ponteiro dono da área. Ações internas: `UIAREA_ACTION_DOWN=101`,
`UP=100`, `MOVE=102`, `NONE=-99`, `OUT_OF_AREA=-1`. `setIsHidden` também
reseta `mActivePointerId=-1`.

`Zenonia2UIControllerView.onTouchEvent` chama `sendTouchEvent` e depois
`Thread.sleep(35)` — um throttle de ~28 eventos/s no caminho de toque
original (provavelmente para não inundar o nativo; **inferência**).

### Como o evento chega ao nativo

`NexusGLRenderer.setTouchEvent(type, p1, p2)` faz duas coisas:
1. chama `Natives.setInputEvent(type, p1, p2)` imediatamente;
2. guarda o trio num **slot único** (`currentMotionEvent`/`handleCletParam1/2`,
   inicializado com type=8 = nenhum), que é enviado como
   `Natives.handleCletEvent(type, p1, p2)` no início do próximo
   `onDrawFrame`, antes do `NativeRender`, e resetado para 8.

Ou seja: eventos rápidos demais **sobrescrevem** o slot do `handleCletEvent`
(só o último antes do frame é entregue por esse caminho), mas todos passam
pelo `setInputEvent` imediato. Nosso bridge já replica esse desenho
(pending único + setInputEvent imediato).

## 2. Cada controle

### Escala / resolução base

Tudo é definido numa base lógica de **400×240** (`UIArea.ScreenWidth=400`,
`ScreenHeight=240`) e escalado para os pixels reais da tela:

- `ratioGetX(v) = telaW * v / 400`, `ratioGetWidth` igual;
- `ratioGetY(v) = telaH * v / 240`, `ratioGetHeight` igual
  (divisão inteira, truncando).

Ou seja, X e Y escalam **independentemente** (esticando junto com o jogo).
As áreas de toque ficam em pixels reais; o desenho nativo fica no
framebuffer 400×240. Para o Poco F6 (2712×1220), o fator é 6,78× em X e
5,083× em Y.

Conversão inversa (tela → lógica), usada pelo `fullTouch` e para avisar o
nativo da posição do d-pad/botão: `convertScreenX(px) = px * 400 / telaW`,
`convertScreenY(py) = py * 240 / telaH` (com guardas para 0). Detalhe: no
`UIDirectionPad.setPosition`, o Y é convertido com `convertScreenX` mesmo
(bug original, replicar se formos fiéis ao pixel); no `UISelectButton` é
`convertScreenY` corretamente.

### 2.1 UIDirectionPad (d-pad)

- Desenho: nativo, via `SetShowDirectionButton` + `SetDpadPosition(x, y,
  sizeNumber)` chamado a cada `setPosition`. `sizeNumber`: SS=0, S=1, M=2,
  L=3, XL=4.
- Tamanhos (`DPAD_SIZE`, retângulos padrão na base 400×240, formato
  left/top/right/bottom):
  - SS: (5, 132, 108, 235) → 103×103
  - S: (4, 123, 117, 236) → 113×113 (**padrão**)
  - M: (6, 110, 131, 235) → 125×125
  - L: (6, 95, 145, 234) → 139×139
  - XL: (6, 89, 153, 236) → 147×147
  Os retângulos são escalados por `ratioGetX/Y/Width/Height` antes de virar
  área de toque. Os tamanhos batem com os frames do `dpad.pzx` (§4).
- Direção: o quadrado é dividido pelas duas diagonais.
  `setPosition` guarda `baseX=largura`, `heightY=altura`,
  `yIntercept1=0`, `yIntercept2=altura`. Para um toque em (dx, dy) relativo
  ao canto da área:
  - `isAboveThanIntercept1`: `dy < heightY*dx/baseX` (acima da diagonal ↘)
  - `isAboveThanIntercept2`: `dy < -heightY*dx/baseX + altura` (acima da
    diagonal ↗)
  - `getDemension(dx,dy)`: acima das duas → **1 (cima)**; acima só da 1ª →
    **4 (direita)**; acima só da 2ª → **3 (esquerda)**; abaixo das duas →
    **2 (baixo)**. Não há diagonal nem zona morta: o centro exato cai em
    alguma direção pelas desigualdades estritas.
  - `getDirection(status)`: 1→HAL **-1**, 2→**-2**, 3→**-3**, 4→**-4**,
    outro→0.
- Eventos (`onAction`, fora do modo customize):
  - DOWN (101): `mStatus = direção`; envia `setTouchEvent(2, HAL, 0)`.
  - UP (100): envia `setTouchEvent(3, getDirection(0)=0, 0)` — ou seja,
    **soltar manda release da tecla 0**, não da direção que estava
    pressionada (o `mStatus` é zerado antes de converter). Bug/comportamento
    original: replicar.
  - MOVE (102): só age se `isUsingTouchMove` (só no status GAME). Se a
    direção mudou: envia `setTouchEvent(3, HAL_da_direção_antiga, 0)` e
    atualiza `mStatus` — **sem enviar o press da nova direção nesse evento**;
    o press só sai num MOVE seguinte com a mesma direção
    (`setTouchEvent(2, HAL, 0)`). Na prática, deslizar gera release da
    antiga e, no próximo move, press da nova.
  - Ação desconhecida (default do switch): se não estiver em customize,
    zera `mStatus` e envia `setTouchEvent(3, 0, 0)`.
- Customização (status 16): DOWN guarda o ponto e zera `moveCount`; MOVE
  incrementa `moveCount` e, depois de >2 moves, arrasta o retângulo
  (`changeDpadMove`, sem limites de tela); UP com `moveCount<=2` é um toque
  curto e cicla o tamanho SS→S→M→L→XL→SS (`changeNextSize`); UP após
  arrastar fixa a posição. Ao sair do customize
  (`setIsCustomizeMode(false)`), salva em SharedPreferences
  (`getPreferences(0)`): `DpadPosX`, `DpadPosY` (posição **em pixels reais
  da tela**, não na base 400×240 — em outra resolução a posição salva fica
  errada; comportamento original) e `DpadPosS` (sizeNumber).
  `loadData()` na inicialização: se as três chaves existem, usa posição e
  tamanho salvos; senão, padrão S no retângulo da tabela.
  `resetPosition()` (botão RESET) volta para o padrão S.

### 2.2 UISelectButton (botão de ação)

- Desenho: nativo, `SetShowSelectButton` + `SetButtonPosition(x, y,
  sizeNumber)` (SS=0, S=1, M=2, L=3, XL=4).
- Tamanhos (`BTN_SIZE`, retângulos padrão 400×240; todos encostam em
  right=397, bottom=236):
  - SS: (336, 176, 397, 236) → 61×60
  - S: (333, 172, 397, 236) → 64×64 (**padrão**)
  - M: (325, 163, 397, 236) → 72×73 (`Rect_M`, criado no construtor)
  - L: (317, 156, 397, 236) → 80×80
  - XL: (312, 151, 397, 236) → 85×85
- Eventos: DOWN → `setTouchEvent(2, -5, 0)`, `mStatus=1`; UP →
  `setTouchEvent(3, -5, 0)`, `mStatus=0`; MOVE fora do customize: nada.
- Customização igual à do d-pad (arrastar com >2 moves, toque curto cicla
  tamanho), salvando `BtnPosX`/`BtnPosY`/`BtnPosS`. Diferença: usa a flag
  extra `isCustomizeModeDown` para só ciclar tamanho se o DOWN foi dentro
  dele em modo customize. `resetPosition()` volta ao S padrão.

### 2.3 UIBackButton

- Área: `ratioGetX(320), ratioGetY(0), ratioGetWidth(80),
  ratioGetHeight(40)` → na base: **(320, 0) 80×40**, canto superior direito.
- Desenho: nativo, `SetShowBackButton`.
- DOWN → `setTouchEvent(2, -16, 0)`, `mStatus=1`; UP →
  `setTouchEvent(3, -16, 0)`, `mStatus=0`.

### 2.4 UIMenuButton

- Área: base **(360, 0) 40×40** (canto superior direito, metade direita da
  faixa do back).
- Desenho: nativo, `SetShowGameMenuButton`.
- DOWN/UP → `setTouchEvent(2/3, -16, 0)` — a mesma tecla do back. É ele que
  aparece no GAME para abrir o menu.

### 2.5 UIMapButton

- Área: base **(0, 0) 40×40** (canto superior esquerdo).
- Desenho: nativo, `SetShowMapButton`.
- `onAction` **vazio**: tocar nele não envia tecla nenhuma. O toque só
  chega ao jogo pelo `fullTouch` (23/24 nas coordenadas lógicas ~0–40,0–40),
  e é o nativo que interpreta o toque naquele canto como abrir o mapa
  (**inferência**, consistente com o `OnOpenMiniMap`).

### 2.6 UISaveButton

- Área: base **(180, 0) 40×40** (topo, meio-direita).
- Desenho: nativo, `SetShowSaveButton`.
- DOWN → `setTouchEvent(2, -10, 0)`; UP → `setTouchEvent(3, -10, 0)`
  (não mexe em `mStatus`).

### 2.7 UIQuickSlotButton

- Área: base **(274, 204) 30×30** (acima/à esquerda do select button).
- **Sem `setIsHidden` próprio**: não avisa o nativo; o desenho do quick slot
  é sempre do nativo quando ele quer (**inferência**: o nativo desenha o
  slot no GAME independentemente; o Java só fornece a área).
- DOWN → `setTouchEvent(2, 35, 0)`, `mStatus=1`; UP →
  `setTouchEvent(3, 35, 0)`, `mStatus=0`. (35 = '#' no mapa de teclas, §3.)

### 2.8 UISkipButton

- Área: base **(320, 0) 80×40** — mesma do backButton (nunca aparecem
  juntos: skip só no status 7).
- Desenho: nativo, `SetShowSkipButton`.
- DOWN/UP → `setTouchEvent(2/3, 35, 0)`.

### 2.9 UIFullTouch

- Área: tela inteira (0, 0, telaW, telaH), sem escala.
- Sobrescreve `onTouchEvent` (não usa o `onAction` da base; o `onAction`
  dele só trata o alerta de licença): converte o ponto para a base lógica
  (`x*400/telaW`, `y*240/telaH`) e:
  - ACTION_DOWN (0) → `setTouchEvent(23, x400, y240)`, `mStatus=1`;
  - ACTION_UP (1) ou ACTION_OUTSIDE (4) → `setTouchEvent(24, x400, y240)`,
    `mStatus=0`;
  - MOVE e demais ações: **ignorados** (não há arrastar na tela do jogo).
- Se a licença não passou e o alerta está visível, qualquer toque fecha o
  app (`finishApp()`) — parte do DRM antigo, não replicar.

### 2.10 UIResetButton

- Área: base **(0, 0) 80×40** (canto superior esquerdo; só no status 16).
- Desenho: nativo, `SetShowResetButton`.
- DOWN → chama `ResetPosition()` no controller (d-pad e select voltam ao
  padrão S) **e** envia `setTouchEvent(2, -8, 0)`; UP →
  `setTouchEvent(3, -8, 0)`.

### 2.11 UITestDebugNumButton (só status 30)

- Área: (0, 0) 113×117 em pixels reais, **sem escala** (único assim).
- É o único controle desenhado pelo Java: carrega `ui/Number.png` via
  `UIGraphics.createImage` e desenha com Canvas/GL. `getKeyCode(x, y)`
  divide a área numa grade de dígitos e envia `setTouchEvent(2/3, dígito, 0)`.
  Ferramenta de debug; não precisa replicar.

## 3. Teclas físicas (getHalKeyCode)

`onKeyDown`/`onKeyUp` do controller enviam `setTouchEvent(2/3, HAL, 0)`
para qualquer tecla (mapeada ou 0). Mapa Android keycode → HAL, decodificado
do sparse-switch:

| Android | Tecla | HAL |
|---|---|---|
| 4 | BACK | -16 |
| 19/20/21/22 | DPAD_UP/DOWN/LEFT/RIGHT | -1/-2/-3/-4 |
| 23 | DPAD_CENTER | -5 |
| 51/47/29/32 | W/S/A/D | -1/-2/-3/-4 |
| 66 | ENTER | -5 |
| 67 | DEL | -16 |
| 82 | MENU | -16 |
| 102 | BUTTON_L1 | -6 |
| 103 | BUTTON_R1 | -16 |
| 99 | BUTTON_X | 35 |
| 72 | RIGHT_BRACKET | 35 |
| 37 | I | 51 ('3') |
| 40 | L | 42 ('*') |
| 43 | O | 55 ('7') |
| 44 | P | 57 ('9') |
| 49 | U | 49 ('1') |
| 54 | Z | -2 |

(Constantes `KEYCODE_BUTTON_X=99`, `Y=100`, `L1=102`, `R1=103` estão
declaradas na classe; Y não tem mapeamento.) Tecla não mapeada → HAL 0.

Resumo dos códigos HAL usados pelos controles: direções -1..-4, ação -5,
L1 -6, reset -8, save -10, back/menu -16, quick/skip 35.

## 4. Sprites: formato .pzx (decodificado) e frames

### Estrutura do arquivo (tipo sprite, ex.: dpad/button)

- `0`: magic `PZX\x01`
- `4`: u32 — offset da seção de pixels menos 12 (dpad: 662, seção em 674;
  button: 245, seção em 257). **(inferência do significado; os valores
  batem nos dois arquivos)**
- `8`: u32 — 19 nos dois arquivos (significado não identificado; talvez
  contagem de animações)
- `12`: u32 — 16
- `16`: u8 tipo = 1; `17`: u16 = 0; `19`: u8 = 0x31 ('1');
  `20`: u16 = **número de frames** (dpad 35, button 16)
- `22`: tabela de `frames+1` u32 com offsets dos frames dentro da seção de
  frames descomprimida (último = tamanho da seção)
- depois: stream zlib da **seção de frames** (dpad: 504 bytes → 1369;
  button: 163 → 401)
- depois: stream zlib da **seção de módulos** (dpad: → 341417;
  button: → 63772), até o fim do arquivo.

Seção de módulos: tabela de u32 offsets (primeiro valor = tamanho da
tabela; dpad 240/4 = **60 módulos**, button 92/4 = **23 módulos**), seguida
dos módulos. Cada módulo:

- u8 `palCount`; paleta de `palCount` cores **RGB565** little-endian
  (índice 0 = 0xF81F, magenta, não usado nos dados);
- cabeçalho de 16 bytes: u16 largura, u16 altura, u8 2, bytes `CD CD CD`,
  u32 tamanho do RLE, u32 0;
- RLE por linha: segmentos de 2 bytes `[len u8][kind u8]`; kind `0x00` =
  pular `len` pixels transparentes; kind `0x80` = `len` índices de paleta
  literais em seguida; `FE FF` = fim da linha; `FF FF` = fim do módulo.
  Todas as linhas somam exatamente a largura do módulo (validado nos 83
  módulos dos dois arquivos).

Seção de frames: cada frame começa com u8 = número de módulos compostos,
seguido das entradas (módulo + deslocamento x/y). A codificação exata das
entradas tem variantes (marcadores `01 66 0A`, `01 72`, `01 6A` aparecem);
o mapeamento frame→módulos abaixo foi lido dos ids/deslocamentos e
conferido visualmente — tratar os deslocamentos como **(inferência)** onde
indicado.

### PNGs extraídos

Em `build/ui-sprites/` (uso local de teste, não publicar):
`dpad-00.png` … `dpad-59.png`, `button-00.png` … `button-22.png` (módulos
individuais com transparência) e `dpad-contact.png`/`button-contact.png`
(folhas de contato). Extração validada: parse completo de todos os módulos,
larguras consistentes, índice máximo = palCount-1 em todos.

### button.pzx — módulos e frames

Módulos: 0 = pergaminho (mapa), 1 = bolsa, 2 = texto "BACK" sem placa,
3 = placa "BACK", 4 = select neutro (87×90), 5 = select cima+baixo acesos,
6 = select esquerda acesa, 7 = select baixo aceso, 8 = select direita
acesa, 9 = centro escuro (47×49), 10 = centro ciano, 11 = texto "SKIP",
12 = placa "SKIP", 13 = fada, 14 = placa preta vazia (45×13),
15 = disquete (save), 16/17/18/19 = arcos ciano topo/esquerda/direita/baixo,
20 = anel ciano, 21 = texto "RESET", 22 = placa "RESET".

Frames (16): 0 = módulo 0 (ícone mapa), 1 = módulo 1 (bolsa),
2 = BACK normal (placa 14 + texto 2 + fada 13), 3 = BACK pressionado
(14 + 3 + 13), 4 = select neutro (4), 5–8 = select direcional
(5+arco16, 6+arco19, 7+arco17, 8+arco18 — direção exata de cada um é
**(inferência)** a partir do arco), 9 = centro (9), 10 = centro ativo
(10 + anel 20), 11 = SKIP normal (14 + 13 + 11), 12 = SKIP pressionado
(14 + 13 + 12), 13 = save (15), 14 = RESET normal (14 + 13 + 21),
15 = RESET pressionado (14 + 13 + 22).

### dpad.pzx — módulos e frames

60 módulos: cruzes de d-pad em 5 tamanhos × estados (neutro e 4 direções
acesas), centros (botão redondo escuro/ciano e anel) por tamanho e arcos
ciano por tamanho/direção. Ex.: tamanho L (frame 139×139): cruz neutra
módulo 0 (139×139), direcionais 1–4, centro 5/6, anel 7; os arcos dos
tamanhos maiores são os módulos 40–59.

Frames (35): grupos por tamanho SS/S/M/L/XL, cada um com o d-pad neutro +
4 direcionais (cruz + arco) e o select daquele tamanho (neutro/ativo).
Os tamanhos de frame batem com os retângulos Java: d-pad 103/113/125/139/147
e select 60/64/73/80/85 (aprox., **inferência** na correspondência exata
frame↔tamanho, mas os valores de bbox estão nos dados: ex. frame 0 =
103×103 com a cruz módulo 32 (94×94) em (4,4)).

Ou seja: o nativo já tem todos os tamanhos/estados; `SetDpadPosition(x, y,
sizeNumber)` + `SetShowDirectionButton` bastam para ele desenhar o frame
certo, inclusive o destaque da direção pressionada (ele sabe a direção
pelas teclas HAL -1..-4 que recebe).

## 5. Texturas no Java (UITexturePlane/UIGraphics)

- `UIGraphics.createImage(String path)`: tira a barra inicial se houver
  (`deletSlash`), abre `assets/<path>` via `AssetManager` e decodifica com
  `BitmapFactory.decodeStream`. Só é usado de verdade pelo botão de debug
  (`ui/Number.png`).
- `UITexturePlane`: quad GL com textura 128×128 (`TEXTURE_SIZE`), blend
  `GL_ONE, GL_ONE_MINUS_SRC_ALPHA` (771), filtro LINEAR, upload via
  `GLUtils.texImage2D/texSubImage2D`, desenho com `glDrawArrays`
  (TRIANGLE_FAN, 6 vértices). **Nenhuma classe do jogo instancia
  `UITexturePlane`** neste APK (só referências internas) e todos os
  `setGLTexturPlane` dos controles são vazios: é código morto da engine
  Nexus para este jogo. Os controles reais são 100% desenho nativo a partir
  dos `.pzx`, carregados pelo nativo via os callbacks de asset
  (`isAssetExist`/`readAssete`) que o nosso bridge já implementa.

## 6. Resumo do que implementar no wrapper

1. No bridge JNI, tratar a chamada do guest a `OnUIStatusChange(int)` (e
   `changeUIStatus`, `OnOpenMiniMap`, `OnShowSaveButton`) e repassar o
   status para a camada Java do nosso APK.
2. Replicar `changeUIStatus` + `hideAllUI` + `setUIState` (tabela do §1),
   chamando de volta no guest `SetShow*(boolean)` para cada controle,
   `SetDpadPosition`/`SetButtonPosition` com posição convertida para
   400×240 e sizeNumber, e o press/release HAL 0 ao final do `setUIState`.
   Atenção ao timing original: mostrar/esconder acontece no frame seguinte
   ao aviso (flag `isStatusChanging` consumida no `onDraw`), não na hora.
3. Áreas de toque invisíveis com a geometria do §2 (base 400×240 escalada
   para a tela real), multitouch por área (um ponteiro dono por área),
   dispatch para todas as áreas visíveis na ordem original (fullTouch
   primeiro, gerando 23/24 junto com a tecla do botão).
4. Eventos exatamente como o original, incluindo os quirks: release do
   d-pad manda HAL 0; deslizar no d-pad (só no GAME) manda release da
   direção antiga e o press da nova só no move seguinte; mapa não manda
   tecla (só o 23/24 do fullTouch no canto); menu e back mandam -16.
5. Customização: status 16 com arrastar/toque-curto-para-tamanho nos dois
   botões, RESET voltando ao padrão S, persistência em SharedPreferences
   com as mesmas chaves (`DpadPosX/Y/S`, `BtnPosX/Y/S`) — posição salva em
   pixels reais, como o original.
6. Teclas físicas pelo mapa do §3 (BACK/gesto → -16 já é o comportamento
   que o Danilo espera para sair dos menus).
7. Não desenhar nada por cima: se os `SetShow*` forem chamados, o próprio
   jogo desenha d-pad, select, back, menu, mapa, save, skip e reset com os
   sprites originais. Os PNGs em `build/ui-sprites/` servem só de
   referência visual/conferência.
