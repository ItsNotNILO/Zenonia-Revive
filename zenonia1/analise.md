# Zenonia 1 — análise da versão final funcional

Análise estática (sem executar o APK) de `Zenonia1_0_p0k1.apk`, comparado com
`Zenonia1_PocoF6_v1_0_5b03.apk`. Segundo o Danilo, **esta é a versão final e
funciona normal no Poco F6** — o fechamento ao entrar no menu era de uma
versão anterior. Este relatório documenta o que ela tem de funcional e como
foi construída, como referência do processo do Zenonia Revive.
Inferências estão marcadas.

## 1. Identidade

| Item | Valor |
|---|---|
| Arquivo | `Zenonia1_0_p0k1.apk`, 13 MB, SHA-256 `47becc38…94af` |
| Pacote | `com.gamevil.zenonia` |
| Versão | 1.6.6 (versionCode 166), label "Zenonia 1 Remastered" |
| SDK | minSdk 19, targetSdk 30 |
| ABI | somente `arm64-v8a` |
| Lib nativa | `lib/arm64-v8a/libgameDSO.so`, 2,7 MB, ELF64 AArch64, stripped (sem symtab local; 2.197 símbolos dinâmicos) |
| Dependências da lib | `libc`, `liblog`, `libGLESv1_CM`, `libandroid` (106 imports, 22 funções GLES 1.1) |
| Activity | `com.gamevil.zenonia.ZenoniaLouncher` (sic), landscape, `launchMode=singleInstance`, `configChanges=0xa0` (keyboardHidden|orientation) |
| Permissões | Internet, rede/Wi-Fi, telefone, localização fina/grossa, armazenamento externo leitura/escrita, vibrar, licença LVL — herança do APK antigo, não enxutadas |
| Metadados | `xperiaplayoptimized_content` (Xperia Play), como no Zenonia 2 1.0.5 |
| Dex | `classes.dex` (82 KB, 69 classes) + `classes2.dex` (6,4 KB, só `zeno/FastSound`) |
| Arquivos | 1.493 no APK; assets 9,0 MB, res 8,5 MB |

Pacotes do dex: `com.gamevil.nexus2` (engine: `NexusGLActivity`, `Natives`,
`EglHelper`, `NexusHal`, UI), `com.gamevil.zenonia` + `com.gamevil.zenonia.ui`
(controles), e restos de operadoras coreanas (`com.lguplus`, `com.kt.olleh`,
`com.lgt.arm`) e LVL (`com.android.vending`).

## 2. Como esse port funciona

**É o mesmo desenho do nosso Zenonia 2, feito antes**: um wrapper arm64
executando o código ARM32 original por emulação.

- A lib arm64 embute **Unicorn/QEMU**: símbolos `uc_*` (`uc_open`, `uc_close`,
  `uc_context_*`…) e ~2.000 símbolos com sufixo `_arm` típicos do QEMU
  (`address_space_*_arm`, `aarch64_sync_32_to_64_arm`…).
- Dentro dela, no offset `0x427d0`, está embutido um **ELF32 ARM completo**
  (1.305.348 bytes, EABI5 soft-float): é a lib original do jogo, com
  NEEDED `libdl/libGLESv1_CM/liblog/libc/libm/libstdc++` — o mesmo conjunto
  do Zenonia 2 1.0.5 —, 5.811 símbolos dinâmicos (nomes C++ legíveis) e
  85 imports (22 GLES 1.1, as mesmas 22 do Zenonia 2, que tem 23).
- Strings de build revelam a origem: 72 caminhos
  `/Users/mcsbuild/Desktop/z1_remake/app/src/main/jni/...` (`Game/MvApp.cpp`,
  `Game/MvGameState.cpp`, `GVUI/GVUIMainSystem.cpp`, `skaf_src/GS|GX`…).
  Ou seja, o ELF ARM32 embutido **não é a lib original intocada**: é uma
  recompilação a partir de um projeto "z1_remake" (**inferência**: fonte do
  jogo recompilado para ARM32 com ajustes, depois emulado no arm64 — o
  caminho de build no Mac e os nomes de arquivo batem com isso).
- A camada Java é a original da engine Nexus (`NexusGLActivity`,
  `ZenoniaUIControllerView` e os botões), não uma reescrita: o port manteve
  o Java do jogo e trocou só a lib nativa por arm64+emulador.
- Assets são os do jogo: 564 `.zt1`, 375 `.mls`, 196 `.pzx`, 132 `.map`,
  43 `.png`, fontes `.ft2`, e 51 sons `.wav` em `res/` (8,5 MB; nomes
  ofuscados pela build, ex. `res/bc7.wav`).

### O que a versão final tem de funcional

- **Idioma: PT-BR.** As tabelas `Str*.zt1` estão traduzidas ("Conectando...",
  "Falha na conexão com a rede", "Paladino", "Mostra a vida"), com codificação
  própria de acentos por caracteres substitutos (`<` = ã, `&` = á, `=` = é,
  `^` = ó nos exemplos lidos; **inferência**: fonte editada para desenhar o
  acento nesses códigos, já que `tahoma_5_11.ft2` e `synGulimAsc5_11.ft2`
  diferem da versão anterior). GST: 16 arquivos, 847 slots, 835 não vazios.
  Diálogos em `script/output.dlg`: 1.907 strings (formato de offsets u32,
  irmão do `output.zt1` do Zenonia 2). Tabelas `Xls*.zt1` presentes
  (Char/Item/Map/NPC/QUEST/SetItem/Skill/Balance/ChargeItem/PCAction).
- **Controles originais**: classes `UIDirectionPad`, `UISelectButton`,
  `UICancelButton`, `UIGameMenuButton`, `UIMapButton`, `UIQuickSlot`,
  `UIQuickSlotSwapButton`, `UISkipButton`, `UIMenuLeft/Right`, `UIAnyTouch`
  e os `SetShow*` nativos correspondentes (Direction/Select/Cancel/GameMenu/
  Map/Skip/SlotSwap + `SetDpadDrawingBlock`). Sprites em `assets/ui/`
  (PNGs de botão + `dpad.pzx`).
- **Som**: 51 `.wav` em `res/raw` (ofuscado) e um `classes2.dex` novo com
  `zeno/FastSound` — **inferência**: camada de som refeita (SoundPool) por
  cima do protocolo original `OnSoundPlay/OnStopSound`, provavelmente porque
  o caminho original tinha problema de latência/compatibilidade. É a única
  classe nova e não existe na versão anterior.
- **Save**: `Save%d.dat` em `/storage/emulated/0/Android/data/com.gamevil.zenonia`
  (também string `/sdcard/...`), com log `zenonia1_log.txt` no mesmo lugar.
  Funciona no aparelho segundo o Danilo, apesar de targetSdk 30 e das
  permissões antigas de armazenamento.
- **Tela**: `initPlatformSize`/`platformGetFramebufferWidth` etc. existem como
  no Zenonia 2 (framebuffer lógico + upscale GLES). Não há evidência de
  widescreen sem distorção; pelo processo da época, é **esticado** para a
  tela cheia (**inferência** — confirmar visualmente no aparelho).

### Diferença para a versão anterior (`Zenonia1_PocoF6_v1_0_5b03.apk`)

Mesma identidade (pacote/versão/SDK/activity). Mudou: lib nativa (hash
diferente), `classes.dex` (bytes diferentes), e 26 arquivos de assets —
exatamente as tabelas de texto `Str*`/`Xls*`, `script/output.dlg` e as duas
fontes — além do `classes2.dex` novo. Na versão anterior os textos estavam
em coreano/inglês misturados; na final, PT-BR. Ou seja, a versão final =
mesmo port + tradução + fonte acentuada + camada de som nova + ajustes na lib.

## 3. Comparação com o Zenonia 2 1.0.5 original

| Aspecto | Zenonia 1 (este port) | Zenonia 2 1.0.5 |
|---|---|---|
| Engine/JNI | Nexus, `com.gamevil.nexus2.Natives`, mesmos nomes de entrada (`NativeInit/Resize/Render/PauseClet/ResumeClet/DestroyClet`, `setInputEvent`, `handleCletEvent`, `InitializeJNIGlobalRef`) | Idêntico |
| Callbacks Java | `OnUIStatusChange`, `changeUIStatus`, `OnSoundPlay`, `OnStopSound`, `OnVibrate`, `isAssetExist`, `readAssete`, `getPhoneModel` | Os mesmos, mais `OnOpenMiniMap`/`OnShowSaveButton` no 2 |
| SetShow* | Direction, Select, Cancel, GameMenu, Map, Skip, SlotSwap | Direction, Select, Back, GameMenu, Map, Save, Skip, Reset |
| GLES | 22 imports GLES 1.1 | 23 imports GLES 1.1 |
| Texto | GST `.zt1` (16 arquivos, 847 slots) + `output.dlg` (1.907) + Xls | GST (31 arquivos, 3.860 slots) + `output.zt1` (3.394) + Xls (17) |
| Fonte | Mesmos 4 `.ft2` (`tahoma_5_11`, `synGak9_11`, `synGulimAsc5_11`, `exB9_11`) | Idênticos em nome/formato |
| Som | 51 `.wav` em res + FastSound | 74 `.ogg` em res/raw |
| Save | `Save%d.dat` em Android/data externo | Arquivos via callbacks Java |
| Lib original | ELF32 embutido recompilado ("z1_remake"), 1,3 MB, 85 imports | `libzenonia2.so` ARM32 original, 1,49 MB, 70 imports, symtab completa |

## 4. O que isso ensina para o processo (em vez de diagnóstico de crash)

- O desenho wrapper arm64 + Unicorn + Java original é o mesmo que adotamos
  no Zenonia 2 e está **provado funcionando** nos dois jogos.
- A tradução PT-BR com acentos foi resolvida aqui por **codificação
  substituta + fonte editada**, caminho diferente do nosso (latin1 nativo
  não ativou no aparelho; rodamos sem acento). Vale estudar essa fonte:
  pode ser a solução dos acentos no Zenonia 2 (**inferência**: mapear
  ã/á/é/ó/ç etc. para códigos ASCII pouco usados e desenhar os glifos
  acentuados neles, como foi feito aqui).
- A camada de som refeita (`FastSound`) sugere que o som original via
  MediaPlayer pode dar problema em algum cenário; no Zenonia 2 o nosso
  caminho funcionou, mas fica o registro.
- Permissões antigas e targetSdk 30 não impediram o funcionamento no
  Android 16 neste caso, mas nosso wrapper do 2 já nasce moderno e enxuto —
  manter assim.

## 5. Plano de reaproveitamento no Zenonia Revive

- **Já está pronto**: este APK é a versão final funcional do Zenonia 1.
  Para o repositório, ele entra como referência de processo (este relatório),
  não como código nosso: a lib embutida é recompilação de fonte do jogo e os
  assets são do jogo — nada disso deve ser redistribuído no repo.
- **Se um dia quisermos um Zenonia 1 "nosso"** (wrapper próprio, como o 2):
  reaproveita direto quase tudo do wrapper do Zenonia 2 — loader ELF32,
  ponte JNI, GLES, máquina de estados de UI — adaptando: conjunto de
  `SetShow*` (Cancel/SlotSwap em vez de Back/Save/Reset), áreas de toque dos
  botões do 1, som `.wav`, save em Android/data, e os textos (as tabelas
  PT-BR deste APK servem de referência de tradução, com a codificação de
  acentos a converter). Falta o APK ARM32 original do Zenonia 1 como base
  limpa; o ELF embutido aqui poderia servir de guest (**inferência**:
  tecnicamente viável, mas é binário de terceiro recompilado — preferir o
  original).
- **Próximo passo prático**: analisar o Zenonia 3 quando o Danilo mandar e
  verificar se é a mesma engine Nexus; se for, o wrapper do 2 é o ponto de
  partida.
