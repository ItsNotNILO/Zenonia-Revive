# Zenonia 2 Android — Poco F6, widescreen, PT-BR

Protótipo local. Nada publicado sem o Danilo mandar.

## Meta

Rodar o Zenonia 2 original **1.0.5** (`com.gamevil.zenonia2`) no Android atual do **Poco F6** (2712×1220, Snapdragon 8s Gen 3, arm64-only), em **widescreen sem distorcer** e **totalmente em PT-BR**, incluindo diálogos de história, menus, itens, habilidades, missões, popups, textos em imagem e fonte com acentos.

## Base escolhida

- APK enviado pelo Danilo: `zenonia2-1-0-5_0_2ni9.apk`
- SHA-256: `6e81c7fb09a326d5c6b7c93a97c59958b3c5c42d18a6c421b26569ea524790fa`
- Nativo: `lib/armeabi/libzenonia2.so` (ARM32, OpenGL ES 1.1)
- Java: `com.gamevil.nexus2`
- Textos: `assets/data/eng/*.zt1` e `assets/script/eng/**/*.zt1`

O APK original não instala/roda direto no Poco F6: é ARM32, `minSdk 3`, sem `targetSdk` moderno e com permissões/licença antigas. A rota é um APK arm64 próprio executando o código ARM32 por emulação/tradução, com pontes de JNI, arquivos, áudio, toque e GLES 1.1.

## Marcos

1. Inventário técnico e extração de textos com ida-e-volta validada.
2. Toolchain Android/NDK e APK arm64 mínimo instalável no Poco F6.
3. Loader ARM32 + ponte JNI/GLES até título/menu.
4. Gameplay, áudio, saves, pausa/retomada.
5. Widescreen sem distorcer, com câmera/UI ampliadas e toque alinhado.
6. Tradução PT-BR completa e revisão visual.
7. Teste final no Poco F6: instalação limpa, sem root, sem VM e sem bypass por ADB.

## Referências

- Plano geral: `../Zenonia2-Android-PTBR-Plano.md`
- MetalSyntax/Zenonia2-psvita-port: loader Vita jogável para esta mesma base 1.0.5; referência de imports/patches e da tradução parcial PT.
- withLogic/zenonia2-remaster-vita: loader Vita do Remaster ARMv7; referência secundária.
- Heroes Lore 5 ARM64 Runner e Armbat: referências arquiteturais para ARM32 em Android arm64. Conferir licença antes de reaproveitar código.

## Regras

- Não incluir dados originais do jogo em futuro repositório público sem separar código/patches/tradução dos arquivos não redistribuíveis.
- Não publicar nada sem o Danilo julgar bom e mandar subir.
