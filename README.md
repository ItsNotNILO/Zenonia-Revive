# Zenonia Revive

Projeto de preservação e portabilidade da trilogia clássica **Zenonia** (Gamevil)
para rodar em celulares Android atuais, com tradução completa para português
brasileiro.

Os jogos originais foram feitos para o Android antigo (processadores ARM de
32 bits, telas 400x240) e não abrem mais nos aparelhos de hoje, que são
64 bits. O Zenonia Revive resolve isso sem reescrever o jogo: um wrapper
moderno de 64 bits executa o código original de 32 bits por emulação
(Unicorn Engine) e traduz as chamadas dele — gráficos OpenGL ES 1.1, som,
toque, arquivos — para o Android atual.

> Este repositório contém apenas o código do wrapper, as ferramentas e a
> tradução. **Nenhum arquivo original dos jogos é distribuído aqui.** Para
> montar um APK você precisa fornecer o APK original do jogo, que você deve
> possuir legalmente.

## Nomes

Os jogos são publicados como **Zenonia 1 - Rebuild**, **Zenonia 2 - Rebuild**
e **Zenonia 3 - Rebuild**: é uma rebuild de jogos antigos que não rodavam
mais nos Android atuais. Sem sufixos como "Tela Total" ou "Remastered".

## Estado de cada jogo

| Jogo | Estado |
|---|---|
| Zenonia 1 | **Versão final funcionando** no Poco F6, em PT-BR com acentos, controles originais e som. Análise em `zenonia1-analise.md`. |
| Zenonia 2 | **Funcionando** no Poco F6 (Android 16): controles originais na tela, som, tradução PT-BR completa. Protótipo 0.31. |
| Zenonia 3 | **Funcionando**, tradução PT-BR completa aplicada nos assets (diálogos, nomes, menu, sprites, termos); APK final ainda não montado/testado. Detalhes em `zenonia3-analise.md`. |

## O que foi feito no Zenonia 2

Base: APK original Zenonia 2 v1.0.5 (`com.gamevil.zenonia2`, somente
`lib/armeabi/libzenonia2.so`, OpenGL ES 1.1).

- **Wrapper arm64 próprio**: carrega o ELF ARM32 original, aplica relocações
  e executa o código do jogo com Unicorn Engine dentro de um app Android
  moderno, sem root e sem máquina virtual.
- **Ponte JNI**: implementa os callbacks que o jogo espera do Java
  (assets, arquivos de save, modelo do aparelho, idioma, vibração).
- **Gráficos**: o jogo é um renderizador por software que desenha num
  framebuffer 400x240 RGB565 e sobe como textura; a ponte repassa as
  chamadas GLES 1.1 para a GPU real.
- **Controles originais**: quem desenha o d-pad e os botões é o próprio jogo
  (`ui/dpad.pzx`/`ui/button.pzx`). O wrapper replica a camada Java original:
  áreas de toque invisíveis, máquina de estados `OnUIStatusChange` e os
  avisos `SetShow*`/`SetDpadPosition` de volta ao jogo. Inclui tamanhos de
  d-pad/botão, deslizar para mudar de direção, multitouch e a tela de
  customização de posição.
- **Som**: protocolo original decodificado (`OnSoundPlay` com ID, volume e
  loop; 74 arquivos `.ogg`), reproduzido com MediaPlayer.
- **Tradução PT-BR completa**: diálogos da história (3.293 textos), menus,
  popups, ajuda, habilidades, missões, itens, mapas, NPCs, classes
  (1.780 campos), textos fixos no código (377) e os botões desenhados
  (VOLTAR/PULAR/ZERAR). Acentos estão traduzidos nos catálogos, mas a
  versão atual roda sem acentos porque a fonte acentuada ainda não ativa
  de forma confiável no aparelho.
- **Ajustes de tela**: imagem levemente menor e deslocada para cima para a
  fileira de itens não ficar atrás da barra de gestos. Widescreen sem
  distorção (expandir a área visível em vez de esticar) é o próximo passo.

Armadilhas encontradas no caminho, documentadas em `zenonia2/docs/`:
textos que na verdade são nomes de arquivo (`Title`, `Number`, `Shadow`,
`Fairy`, `Frog`, `Cloud` precisam ficar em inglês), o formato `.pzx` dos
sprites, o formato `.zt1` das tabelas de texto e a fonte ISO-8859-1 nativa
do jogo.

## Como instalar (uso)

1. Instale o APK do protótipo no celular (Android atual, 64 bits).
   Pode ser necessário permitir "instalar apps de fontes desconhecidas".
2. Abra o jogo. Ele roda em tela cheia, na horizontal, sem root.
3. Controles: d-pad à esquerda, botão de ação à direita, menu no canto
   superior direito durante o jogo e botão VOLTAR nos menus. O gesto/botão
   voltar do Android também funciona.

## Como montar a partir do código

Requisitos: JDK 17, Android SDK (platform 35, build-tools 35) e NDK r27,
e o APK original do Zenonia 2 v1.0.5.

```bash
cd zenonia2
tools/prepare-assets.sh        # extrai os dados do APK original (local)
python3 tools/apply_translation.py
python3 tools/make_iso_font.py
python3 tools/translate_button_sprites.py
VERSION_CODE=31 VERSION_NAME=0.31-prototipo tools/build-apk.sh
```

O APK gerado fica em `build/zenonia2-pocof6-debug.apk`. Os dados do jogo
extraídos e os APKs gerados são apenas para uso local e não devem ser
redistribuídos.

## Estrutura

```
zenonia2/
  android/      código do wrapper (Java + C++/JNI)
  tools/        build, extração de assets, tradução, fonte, sprites
  translation/  catálogos PT-BR (GST, diálogos, tabelas Xls) e glossário
  docs/         relatórios técnicos (controles, fonte, textos, tradução)
```

## Aviso

Projeto de fã, sem afiliação com a Gamevil/Com2uS. Zenonia é marca de seus
respectivos donos. Este projeto existe para preservar e permitir jogar um
clássico em aparelhos atuais, usando cópias dos jogos que o usuário já possui.
