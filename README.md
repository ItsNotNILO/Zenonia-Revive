# Zenonia Revive

Projeto de preservação e portabilidade da trilogia clássica **Zenonia**
(Gamevil) para rodar em celulares Android atuais, com tradução completa
para português brasileiro.

Os jogos originais foram feitos para o Android antigo (processadores ARM de
32 bits, telas 400x240) e não abrem mais nos aparelhos de hoje, que são
64 bits: o Android atual nem instala código ARM32 em muitos modelos, e o
código antigo depende de APIs e comportamentos que não existem mais.

O Zenonia Revive resolve isso **sem reescrever o jogo**: um wrapper moderno
de 64 bits (arm64) carrega o código original de 32 bits (ARM32) e o executa
por emulação com o [Unicorn Engine](https://www.unicorn-engine.org/),
traduzindo as chamadas dele — gráficos OpenGL ES 1.1, som, toque, arquivos,
save, vibração — para o Android atual. É uma *rebuild* do jogo antigo para
os celulares de hoje, daí os nomes:

- **Zenonia 1 - Rebuild**
- **Zenonia 2 - Rebuild**
- **Zenonia 3 - Rebuild**



## Download

APKs prontos para instalar na [release v1.0](https://github.com/ItsNotNILO/Zenonia-Revive/releases/tag/v1.0):
Zenonia1-Rebuild.apk, Zenonia2-Rebuild.apk e Zenonia3-Rebuild.apk.

## Estado de cada jogo

| Jogo | Estado | Tradução PT-BR |
|---|---|---|
| **Zenonia 1 - Rebuild** | Versão final funcionando em aparelho atual (Poco F6, Android 16), controles originais e som. | Completa, com acentos. |
| **Zenonia 2 - Rebuild** | Funcionando no Poco F6 (Android 16): controles originais na tela, som, save. Build atual 0.32. | Completa (diálogos, menus, itens, botões desenhados); a versão atual roda sem acentos — ver "Limitações conhecidas". |
| **Zenonia 3 - Rebuild** | Funcionando; tradução completa aplicada e APK montado e testado. | Completa, com acentos (UTF-8): diálogos, cutscene de abertura, nomes, menu em imagem, sprites e termos. |

Análises técnicas de cada port: [`zenonia1/docs/analise.md`](zenonia1/docs/analise.md)
e [`zenonia3/docs/analise.md`](zenonia3/docs/analise.md). Documentação do Zenonia 2 em
[`zenonia2/docs/`](zenonia2/docs/).

## Compatibilidade

- **Android 8.0 (API 26) ou mais novo** e **processador 64 bits (arm64)** —
  ou seja, praticamente qualquer celular de 2017 para cá.
  (O Zenonia 1 - Rebuild aceita Android 4.4+, mas também é só 64 bits.)
- Sem root, sem máquina virtual, sem emulador de Android: é um app comum,
  instalável como qualquer APK.
- O jogo em si é leve; o trabalho extra é a emulação do código ARM32
  original. Em aparelhos atuais roda liso; em modelos muito fracos pode
  haver alguma queda de desempenho.
- Roda em tela cheia na horizontal. A imagem original 400x240 é ampliada
  para a tela inteira (esticada): em telas mais largas que 16:9 ela distorce
  um pouco na horizontal. Widescreen sem distorção — expandir a área
  visível do jogo em vez de esticar — é o próximo passo planejado.
- Recorte de câmera (notch/furo) e barra de gestos podem cobrir as bordas
  em alguns aparelhos; no Zenonia 2 a imagem é levemente reduzida e
  deslocada para cima para a fileira de itens não ficar atrás da barra.

## Como funciona cada port

A receita é a mesma nos três jogos, com variações de implementação:

1. **Wrapper arm64** — um app Android moderno, 64 bits, que o Android atual
   aceita instalar e executar.
2. **Loader ELF próprio** — carrega a biblioteca ARM32 original do jogo na
   memória, aplica as relocações e prepara o ambiente que ela espera
   (heap, importações, tabelas de funções).
3. **Emulação com Unicorn Engine** — o código ARM32 original roda
   instrução a instrução dentro do processo, sem precisar de suporte a
   32 bits no aparelho.
4. **HLE (emulação de alto nível)** — quando o jogo chama algo de fora
   (libc, OpenGL ES 1.1, JNI/Java, arquivos, som, toque), a chamada é
   interceptada e atendida pelo wrapper usando as APIs reais do Android
   atual. O jogo "acha" que está no Android antigo; quem conversa com o
   aparelho de verdade é o wrapper.
5. **Controles originais** — quem desenha o d-pad e os botões na tela é o
   próprio jogo, com os sprites originais. O wrapper só replica a camada
   de toque: áreas invisíveis sobre os botões desenhados, conversão do
   toque para as teclas que o jogo espera, multitouch.
6. **Som original** — os efeitos e músicas originais são reproduzidos pelo
   wrapper a partir dos eventos de som que o jogo emite.

### Zenonia 1 - Rebuild

Wrapper arm64 com Unicorn executando o código ARM32 embutido, camada Java
original do jogo, controles originais completos (d-pad, selecionar,
cancelar, menu, mapa, slot rápido, pular), som e save. Tradução PT-BR com
acentos usando codificação substituta + fonte editada. Detalhes na
[análise](zenonia1/docs/analise.md).

### Zenonia 2 - Rebuild

Base: APK original Zenonia 2 v1.0.5 (`com.gamevil.zenonia2`, somente
`lib/armeabi/libzenonia2.so`, OpenGL ES 1.1, minSdk 3). Wrapper próprio
escrito do zero neste projeto:

- **Wrapper arm64 + Unicorn**: carrega o ELF ARM32 original, reloca e
  executa dentro de um app Android moderno (minSdk 26, targetSdk 35).
- **Ponte JNI**: implementa os callbacks que o jogo espera do Java
  (`isAssetExist`, `readAssete`, `OnUIStatusChange`, `OnSoundPlay`, modelo
  do aparelho, idioma, vibração etc.).
- **Gráficos**: o jogo é um renderizador por software que desenha num
  framebuffer 400x240 RGB565 e sobe como textura; a ponte repassa as
  chamadas GLES 1.1 para a GPU real.
- **Controles originais**: o jogo desenha d-pad e botões
  (`ui/dpad.pzx`/`ui/button.pzx`); o wrapper replica a camada Java original
  — áreas de toque invisíveis, máquina de estados de UI (23 estados) e os
  avisos `SetShow*`/`SetDpadPosition`/`SetButtonPosition` de volta ao jogo.
  Inclui tamanhos de d-pad/botão (SS a XL), deslizar para mudar de direção,
  multitouch, tela de customização de posição e o botão voltar do Android.
- **Som**: protocolo original decodificado (`OnSoundPlay` com ID, volume e
  loop; 74 arquivos `.ogg`), reproduzido via MediaPlayer.
- **Tradução PT-BR completa**: diálogos da história (3.293 textos), menus,
  popups, ajuda, habilidades, missões, itens, mapas, NPCs e classes
  (1.780 campos), textos fixos no código (377) e botões desenhados
  redesenhados em português (VOLTAR/PULAR/ZERAR).
- **Ajustes de tela**: imagem levemente menor e deslocada para cima para a
  fileira de itens não ficar atrás da barra de gestos.

Armadilhas encontradas no caminho, documentadas em
[`zenonia2/docs/`](zenonia2/docs/): textos que na verdade são **nomes de
arquivo** (`Title`, `Number`, `Shadow`, `Fairy`, `Frog`, `Cloud` precisam
ficar em inglês — traduzir `Title` faz o jogo procurar `menu/Título.pzx` e
travar na abertura), o formato `.pzx` dos sprites (paleta RGB565 + RLE por
linha), o formato `.zt1` das tabelas de texto (cabeçalho + zlib) e a fonte
ISO-8859-1 nativa do jogo, desativada no original.

### Zenonia 3 - Rebuild

Wrapper arm64 sem camada Java (`NativeActivity`), executando a biblioteca
ARM32 legada original via Unicorn, com loader ELF próprio e HLE de
libc/GLES/JNI; rede é stub (offline). Controles desenhados pelo próprio
jogo, som `.ogg` via AAudio, fonte TTF moderna do host — o que permite
PT-BR em UTF-8 com acentos de verdade.

A tradução foi auditada e completada neste projeto: os diálogos do índice
1137 em diante (2.426 falas, incluindo a **narração da cutscene de abertura
e os títulos de capítulo**, que ficavam em inglês), nomes de itens (1.005),
skills (207), mapas (256), classes, conjuntos, loja e NPCs (2.028 campos),
menu principal em imagem (CONTINUAR/NOVO JOGO/OPÇÕES/AJUDA/COMUNIDADE/
SOBRE), botões e abas dos sprites `.pzx`, textos fixos da biblioteca e os
termos de uso que estavam em coreano. Catálogos e ferramentas em
[`zenonia3/`](zenonia3/).

## Tradução PT-BR

- Feita a partir dos textos originais, com glossário consistente entre os
  jogos (ex.: Paladin → Paladino, Shooter → Atirador, Magician → Mago,
  Warrior → Guerreiro, Network Gal → Moça da Rede, gold → ouro,
  quest → missão; nomes próprios mantidos).
- Códigos de controle do jogo (`!N` quebra de linha, `!C` centralizar,
  `!cRRGGBB` cor) e placeholders são preservados e validados por regex
  contra o original.
- Limites físicos são respeitados: campos de largura fixa das tabelas
  (em bytes UTF-8) e textos fixos que precisam caber no espaço original.
- Nomes de arquivo/recurso nunca são traduzidos.

## Como instalar (uso)

1. Baixe o APK do jogo desejado (Zenonia 1/2/3 - Rebuild) e instale no
   celular. Pode ser necessário permitir "instalar apps de fontes
   desconhecidas" nas configurações.
   - Em alguns celulares o Google Play Protect mostra a tela "A verificação
     do app é recomendada". Isso acontece porque o jogo é instalado fora da
     Play Store e ainda não foi analisado pelo Google — é normal em APK
     baixado da internet. Para instalar, toque em **"Instalar sem análise"**
     (o texto pequeno no meio da tela), não em "Não instalar app".
2. Se já houver uma versão anterior instalada com assinatura diferente, o
   Android pode pedir para desinstalar antes — **isso apaga o save**.
   Faça backup se o progresso importa.
3. Abra o jogo: tela cheia, horizontal, sem root.
4. Controles: d-pad à esquerda, botão de ação à direita, menu durante o
   jogo e VOLTAR nos menus. O gesto/botão voltar do Android também funciona.

## Como compilar o Zenonia 2 - Rebuild a partir do código

Requisitos: JDK 17, Android SDK (platform 35, build-tools 35), NDK r27,
Unicorn Engine compilado como biblioteca estática arm64 e o **APK original
do Zenonia 2 v1.0.5** fornecido por você.

```bash
cd zenonia2
tools/prepare-assets.sh /caminho/para/zenonia2-original.apk
python3 tools/apply_translation.py
python3 tools/make_iso_font.py
python3 tools/translate_button_sprites.py
VERSION_CODE=32 VERSION_NAME=0.32 tools/build-apk.sh
```

A ordem importa: `prepare-assets.sh` extrai os dados do jogo (localmente,
para `build/assets/game`) e sobrescreve tudo; tradução, fonte e sprites são
aplicados depois, sobre os dados extraídos. O APK gerado fica em
`build/zenonia2-pocof6-debug.apk`, já com o nome **Zenonia 2 - Rebuild**.

Para o Zenonia 3, as ferramentas de tradução ficam em `zenonia3/tools/`
(aplicam os catálogos de `zenonia3/translation/` sobre os assets extraídos
do APK original e geram os assets traduzidos para remontar o APK).

## Estrutura do repositório

```
README.md               este arquivo
zenonia1/docs/analise.md     análise técnica do Zenonia 1 - Rebuild
zenonia3/docs/analise.md     análise + auditoria de tradução do Zenonia 3
zenonia2/
  android/              código do wrapper (Java + C++/JNI)
  tools/                build, extração de assets, tradução, fonte, sprites
  translation/          catálogos PT-BR (GST, diálogos, tabelas Xls) e glossário
  docs/                 relatórios técnicos (controles, fonte, textos, widescreen)
zenonia3/
  tools/                aplicação da tradução, menu em PNG, sprites .pzx
  translation/          catálogos PT-BR (diálogos, Xls, textos fixos, termos)
```

O `.gitignore` bloqueia APKs, pastas `build/`, bibliotecas e assets do jogo
(`*.apk`, `*.so`, `*.pzx`, `*.zt1`, `*.ogg`, `*.wav`, `*.dlg`, `*.vpk`):
só código nosso, ferramentas, catálogos de tradução e documentação entram
no repositório.

## Limitações conhecidas

- **Tela esticada** nos três jogos (sem widescreen sem distorção ainda).
- **Zenonia 2 sem acentos na versão atual**: a tradução completa com
  acentos existe nos catálogos, mas a fonte acentuada (ISO-8859-1 nativa do
  jogo) ainda não ativa de forma confiável no aparelho, então a build atual
  remove acentos/cedilha para não mostrar caracteres errados. Correção
  planejada (ex.: codificação substituta como a do Zenonia 1).
- **Sem rede**: recursos online dos jogos originais (comunidade, loja,
  ranking) não funcionam; o foco é a campanha offline.
- Saves ficam no armazenamento interno de cada app e não são compatíveis
  entre versões com assinatura/pacote diferentes.

## Aviso

Projeto de fã, sem afiliação com a Gamevil/Com2uS. Zenonia é marca de seus
respectivos donos. Este projeto existe para preservar e permitir jogar um
clássico em aparelhos atuais, usando cópias dos jogos que o usuário já
possui. Nenhum arquivo original dos jogos é distribuído neste repositório.
