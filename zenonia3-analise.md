# Zenonia 3 — análise da versão funcional e auditoria de tradução

Análise estática (sem executar o APK) de `Zenonia3_1_mfl5.apk`. Segundo o
Danilo, **está 100% funcional**; o que precisa de ajuste é a tradução, que ele
viu incompleta. Este relatório confirma: **a tradução está parcial** — menus
completos, mas diálogos param no índice 1136 de 3563 e nomes de
itens/skills/mapas/classes continuam em inglês. Inferências marcadas.

## 1. Identidade

| Item | Valor |
|---|---|
| Pacote | `com.zenonia3.ptbrnative.stretchmod` |
| Versão | 0.6 (versionCode 6), label "Zenonia 3 - Tela Total" |
| SDK | minSdk 26, targetSdk 28 |
| ABI | somente `arm64-v8a` |
| Activity | `android.app.NativeActivity` — **sem nenhum classes.dex** |
| Lib host | `lib/arm64-v8a/libz3app.so`, 8,9 MB, ELF64 AArch64, não stripped, com debug_info |
| Lib guest | `assets/z3/libgameDSO.arm32`, 1,3 MB, ELF32 ARM (lib legada original, build GCC de 2012) |
| Arquivos | 1.641; assets com script/map/char/snd/data/japanese/korean/ui/html/font |

## 2. Como esse port funciona

Mesmo desenho geral do Zenonia 1 final e do nosso Zenonia 2 — wrapper arm64
executando o código ARM32 original por emulação — mas sem camada Java:

- **Unicorn/QEMU embutido** no host (`uc_open`, `cpu_exec_arm`, símbolos
  `_arm`), loader ELF próprio, HLE de libc/GLES1/JNI. O guest é a
  `libgameDSO.so` legada original (não recompilação, diferente do Zenonia 1),
  guardada nos assets e copiada para o armazenamento interno na abertura.
- **JNI 100% falso**: o host implementa os callbacks que o guest chama do
  "Java" (`readAssets`, `isAssetExist`, `OnUIStatusChange`, `OnSoundPlay`,
  `getPhoneModel` etc.). Rede é stub que falha: o jogo roda offline.
- **Boot**: `JNI_OnLoad` → `NativeInitWithBufferSize(0, 400, 240)` →
  `NativeResize(960, 544)` → `NativeResumeClet`. 960×544 é a resolução do
  PS Vita e há a string `ux0:data/zenonia3/` no host — **inferência**:
  adaptação de um loader de Vita.
- **Tela total/esticada**: framebuffer guest 400×240 RGB565 (stride 512),
  capturado como textura e apresentado via GLES2 num quad do tamanho da
  janela inteira, sem preservar proporção. Distorce em tela larga, de
  propósito (é o "stretchmod" do pacote). Não há widescreen sem distorção.
- **Controles internos ao guest**: diferente do Z1/Z2, não há `SetShow*` —
  o próprio jogo desenha e trata d-pad/botões (`GVUIDirectionPad`,
  `Dpad.pzx`) dentro do framebuffer. O host só desenha o overlay de
  título/menu com os 17 PNGs de `assets/ui/` e converte toque/teclas
  (voltar do Android vira HAL -16, mesmo protocolo do Z2).
- **Som**: 77 `.ogg` em `assets/snd/`, decodificados com stb_vorbis e
  mixados em AAudio (6 vozes), sem Java/MediaPlayer. Risco prático: o ID de
  som do guest é índice na lista ordenada de arquivos; lacunas nos nomes
  (`s116xx.ogg`) podem deslocar a correspondência e trocar sons
  (**inferência** a partir do código).
- **Save**: `Save<N>.dat` e `option.sav` no armazenamento interno privado
  do app, com tradução de prefixos de caminho (`/data/z3/`, `ux0:`).
- Extras do wrapper: watchdog anti-travamento, crash handler próprio, HUD
  de fps opcional, 4 rotinas quentes de desenho do guest substituídas por
  código nativo do host (performance da emulação), telas próprias de
  carregamento/erro em PT sem acento.
- **Fonte**: além das `.ft2` originais, o host carrega `assets/z3/font.ttf`
  (DejaVu Sans) e implementa a NexusFont com stb_truetype. É isso que
  permite **PT-BR em UTF-8 com acentos de verdade** — contorna o problema
  que no Zenonia 2 nos fez rodar sem acento.

## 3. Comparação com Zenonia 1 final e Zenonia 2

| Aspecto | Zenonia 1 final | Zenonia 2 (nosso) | Zenonia 3 (este) |
|---|---|---|---|
| Arquitetura | Wrapper arm64 + Unicorn + ELF32 recompilado ("z1_remake") | Wrapper arm64 + Unicorn + guest 1.0.5 original | Wrapper arm64 + Unicorn + guest legado nos assets |
| Camada Java | Original Nexus mantida | Reescrita moderna | Nenhuma — NativeActivity, JNI falso |
| Tela | Esticada (inferência) | 400×240 esticado/deslocado | 400×240 esticado pra tela inteira |
| Controles | SetShow* + áreas invisíveis Java | Idem, replicado | Internos ao guest; host só menu/título |
| Som | 51 .wav + FastSound | .ogg via MediaPlayer | 77 .ogg via AAudio + stb_vorbis |
| Save | Android/data externo | Interno do app | Interno do app |
| Texto/fonte | PT-BR com codificação substituta de acentos | PT-BR sem acentos (0.31) | PT-BR UTF-8 com acentos + TTF do host |
| Engine/formatos | Nexus, .zt1 GST/Xls, .pzx, .ft2 | Idem | Idem, mesmos formatos |

## 4. Auditoria de tradução

### O que está traduzido e completo

- **Todas as tabelas Str** (25 arquivos, 2.489 strings): menus, popups,
  ajuda interna, dicas, missões (resumo/detalhe/conclusão/falas), descrições
  de skill e de item. Só 5 textos reais em inglês: `DEATH NOTE` ×4
  (StrCODE 224/226/231/233, nome do modo PVP) e a sigla em `Concluir
  NPC:%s`.
- **Nomes de monstros** (XlsChar) e **nomes de missão** (XlsQUEST).
- **Ajuda HTML** (`html/help_eng.html`, sobrescrita em PT) e sobre/créditos.
- **Diálogos até o índice 1136** (1.137 de 3.563 falas).
- Acentuação UTF-8 correta em tudo isso, fonte cobre todos os glifos.
  Nenhum mojibake; só NULs embutidos em 5 strings StrCODE/StrHelp
  (possível truncamento na exibição).

### O que falta traduzir (o que o jogador vai ver)

1. **Diálogos da história a partir do índice 1137**: 2.426 de 3.563 falas
   em inglês (66,6% do volume de texto). O corte é limpo: índice 1136 em
   PT, 1137 em diante em inglês até o fim, com só ~58 frases curtas em PT
   espalhadas. O original EN completo ficou dentro do APK
   (`script/output_dlg.dlg` sem compressão) — ótimo como fonte para
   traduzir o restante índice a índice.
2. **Nomes nas tabelas Xls em inglês**: itens (1.005, ex. `Wooden Sword`),
   skills (207, ex. `Napalm Flame` — descrição em PT, nome em EN), mapas
   (256, ex. `Town of Delfoy`), classes (4: `Sword Knight`, `Shadow
   Hunter`, `Mechanic Launcher`, `Nature Shaman` — na ajuda PT já são
   Cavaleiro da Espada etc., inconsistência na criação de personagem),
   conjuntos (8) e **todas as descrições da loja paga** (XlsChargeItem,
   44). NPCs/objetos descritivos também: `Network Gal`, `Blacksmith`,
   `Dark Merchant`, `Temple Manager` e mais ~35 (lista completa na
   auditoria; nomes próprios ficam).
3. **Menu principal em imagem, em inglês**: PNGs `ui_menu_continue/
   newgame/options/help/community/about.png` (CONTINUE/NEWGAME/OPTIONS/
   HELP/COMMUNITY/ABOUT), `button_later` (LATER), `button_write`
   (WRITE REVIEW) e a tela de avaliação "THANK YOU FOR PLAYING ZENONIA3…".
4. **Botões/abas dentro do jogo em inglês** nos sprites .pzx (conjuntos
   EN/JP/ZH lado a lado; no modo atual cai no EN): `menu/Title.pzx`
   (NEW GAME, CONTINUE, OPTION, HELP, YES, NO, OK, CANCEL…),
   `com/MainUI.pzx` (MOVE, EQUIP ON/OFF, USE, DESTROY, QUICK ON/OFF,
   IDENTIFY, REPAIR; abas STATUS/EQUIP/INVEN/SKILL/FAIRY/QUEST/SYS),
   `com/GameUI.pzx` (SKILL, STATS, FAIRY, SKIP), `dynamic/PvpUI.pzx`
   (VS, WIN, LOSE, FIGHT, START), `dynamic/TrainingUI.pzx` (STAGE CLEAR,
   KILL, CLEAR TIME…). Há botões de idioma 한국어/ENG/日本語 nos sprites —
   dá pra trocar pra JP/KO no jogo (localizações completas e intactas nos
   assets), mas não há opção PT nesses sprites.
5. **Termos de uso em coreano**: `auth_terms.html` e `live_auth_terms.html`
   (EUC-KR, sem tradução). A fonte TTF do host não tem glifos coreanos, então
   tendem a renderizar como caixa/tofu (**inferência** do cmap).
6. **Textos fixos na lib guest em inglês**: popup de reviver com penalidade
   (`Penalty revival…`), `Next Area:`, `Tip %d`, `ALL CLEAR!!`,
   `STAGE CLEAR!!`, `START`, `LOADING`, `-EMPTY-`, `OFF`, `YES/NO`,
   `%d Gold`, `%d ZENPOINTS`. Blocos coreanos/japoneses de rede e menu
   existem na lib; **inferência**: são os ramos de idioma do original e não
   aparecem no modo atual, mas mensagens coreanas de rede não têm
   equivalente PT e podem vazar se algum fluxo de rede disparar.
7. **Sobras no APK**: diálogos EN (`output_dlg.dlg`), `XlsQUEST_backup.zt1`
   EN, pastas `japanese/` e `korean/` completas. Não atrapalham o jogador,
   mas incham e expõem o trabalho pela metade.

## 5. Plano de ajustes de tradução (antes de postar)

Ordem sugerida, do maior impacto para o menor:

1. **Diálogos 1137–3562** (2.426 falas): traduzir a partir do
   `output_dlg.dlg` EN que já está no APK, mantendo índices, códigos de
   controle (`!cRRGGBB`, `!N`, `!C`) e placeholders. UTF-8 com acentos,
   como o trecho já traduzido. Depois remover o `.dlg` EN do APK.
2. **Nomes Xls**: itens, skills, mapas, classes, conjuntos, loja paga e
   NPCs descritivos. Respeitar a largura fixa de cada campo (bytes UTF-8 —
   acento conta 2 bytes; encurtar/abreviar onde não couber, como fizemos
   no Zenonia 2). Classes alinhadas com os nomes já usados na ajuda PT.
3. **Menu principal em PNG**: redesenhar os 6 botões + LATER/WRITE REVIEW
   em PT (CONTINUAR, NOVO JOGO, OPÇÕES, AJUDA, COMUNIDADE, SOBRE, DEPOIS,
   AVALIAR) no mesmo estilo, ou gerar os PNGs com a fonte do wrapper.
4. **Sprites .pzx de UI**: editar os módulos EN de Title/MainUI/GameUI/
   PvpUI/TrainingUI para PT (mesmo processo dos botões VOLTAR/PULAR/ZERAR
   do Zenonia 2), sem tocar nos conjuntos JP/ZH.
5. **Termos de uso**: traduzir os dois HTML coreanos ou substituir por
   texto PT curto; hoje nem renderizam direito sem glifo coreano.
6. **Textos fixos da lib guest**: patch no lugar onde couber
   (`YES/NO` → `SIM/NAO` ou com acento se o caminho de desenho aceitar
   UTF-8 — confirmar; `LOADING` → `CARREGANDO` não cabe, avaliar
   ponteiro). Cuidado com a lição do Zenonia 2: **não traduzir nomes de
   arquivo/recurso** (Title, Number, Shadow, Fairy, Frog, Cloud e
   equivalentes do Z3) — foi isso que travou a abertura do Z2.
7. **Limpeza**: remover sobras EN/backup e decidir se mantém as pastas
   japanese/korean (são localizações oficiais completas; manter permite
   trocar de idioma no jogo, remover enxuga o APK).
8. Revisar os NULs embutidos nas 5 strings Str e o `DEATH NOTE` ×4
   (traduzir ou manter como nome do modo, decisão consciente).

Nada disso exige mexer no wrapper: é troca de assets e patch de strings,
no mesmo processo já provado no Zenonia 1 e 2. A parte maior é o item 1
(diálogos), que é trabalho de tradução em lote com validação de códigos e
placeholders, igual ao que fizemos nos 3.293 diálogos do Zenonia 2.

## 6. Prólogo/abertura (verificação específica, 2026-12-14)

O texto do prólogo fica na tabela de diálogos `assets/script/output_dlg.zt1`
(a mesma dos diálogos da história; o original EN correspondente é
`assets/script/output_dlg.dlg`). São os primeiros índices da tabela:
a guerra entre Tribo Divina e Tribo Demoníaca (índices 0–42) e a narração
da infância do protagonista (índices 43–57, textos centralizados `!C`),
58 falas no total. **Está em PT-BR**, dentro do trecho já traduzido
(índices 0–1136), com acentos UTF-8. Evidência, primeiras linhas:

- Índice 0: "Tribo Demoníaca impiedosa!!NComo ousam invadir!"
- Índice 2: "Guardiões da sagrada Tribo Divina!!NLevantem-se e mostrem
  seus poderes majestosos!"
- Índice 3: "Ha ha! Está chegando a hora de voltarmos ao Reino Celestial."
- Índice 50: "!CNos meus tempos de criança...!NEu era fraco e solitário."
- Índice 51: "!CUm órfão que havia perdido a mãe."

O arquivo `assets/menu/opening.pzx` é imagem de fundo da abertura (tiles),
sem texto de prólogo embutido identificável, e não há texto de prólogo em
HTML nem nas libs (busca por "prologue/Heavenly Realm/Divine Tribe" só
achou símbolos internos do QEMU). Portanto o prólogo **não** entra na lista
do que falta traduzir; o plano da seção 5 permanece como está, com os
diálogos em inglês começando só no índice 1137.
