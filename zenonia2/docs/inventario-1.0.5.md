# Inventário técnico — Zenonia 2 1.0.5

Inspeção estática em 14/12/2026. Nenhum código do APK foi executado.

## APK

- Arquivo: `zenonia2-1-0-5_0_2ni9.apk`
- Tamanho: 11.455.490 bytes
- SHA-256: `6e81c7fb09a326d5c6b7c93a97c59958b3c5c42d18a6c421b26569ea524790fa`
- Pacote: `com.gamevil.zenonia2`
- Versão: 1.0.5 (`versionCode 105`)
- `minSdkVersion 3`, sem `targetSdkVersion` declarado
- Activity: `Zenonia2Launcher`, paisagem, `configChanges=160`
- Metadados de Xperia Play
- Permissões antigas: vibrar, estado do telefone, rede, internet, reiniciar pacotes, escrita em armazenamento externo e licença da loja antiga
- Arquivos: 1.772 no total; 1.677 em `assets/`, 88 em `res/`

## Nativo

- Único `.so`: `lib/armeabi/libzenonia2.so`
- ELF32 ARM, 1.489.472 bytes
- Bibliotecas necessárias: `libc.so`, `libstdc++.so`, `libm.so`, `libGLESv1_CM.so`, `libdl.so`, `liblog.so`
- **70 imports** no total. Isso é pouco e torna a ponte viável:
  - 23 funções OpenGL ES 1.1 (`glViewport`, `glOrthof`, `glDrawArrays`, texturas e ponteiros de vértice/cor/textura)
  - arquivos: `fopen`, `fread`, `fwrite`, `fclose`, `access`, `stat`, `rename`, `unlink`
  - memória/string: `malloc`, `free`, `memcpy`, `memmove`, `memset`, `str*`
  - tempo: `time`, `gmtime`, `localtime`
  - rede antiga: `socket`, `connect`, `send`, `recv`, `shutdown`, `inet_addr` — candidata a stub offline
  - log/abort/stack guard e helpers C++ (`__cxa_*`, unwind)
  - sem `pthread_*` e sem EGL no nativo; EGL fica na camada Java (`EglHelper`)
- **4.821 símbolos globais exportados**, incluindo nomes C++ legíveis. Entradas JNI confirmadas: `JNI_OnLoad`, `NativeInit`, `NativeResize`, `NativeRender`, pausa/retomada/destruição, eventos de entrada e botões touch.
- Símbolos úteis para tela/UI: `CMvApp`, `CMvGraphics`, `CGsGraphics`, `DrawScreenEnlarge`, `SetEnlargeScreenBuffer`, retângulos touch e desenho de texto BFont.

## Java

- `classes.dex` de 193.004 bytes
- Pacote principal `com.gamevil.nexus2`: `NexusGLActivity`, `Natives`, `EglHelper`, controle touch/UI, som e verificador de licença antigo
- A camada Java moderna será reescrita no APK arm64; não é para reaproveitar o verificador de licença nem permissões antigas.

## Textos e tradução

Formato externo `.zt1` confirmado: `u32 tamanho comprimido`, `u32 tamanho raw`, payload zlib.

### Tabelas GST

- 31 arquivos `assets/data/eng/Str*.zt1`
- Payload `GST\x01`, `u16 count`, `u16 offsets[count+1]`, strings NUL-terminadas
- **3.860 slots**, 879 não vazios, cerca de 39 mil caracteres
- Extração e ida-e-volta validadas por `tools/zt1.py`; catálogo local em `translation/catalog-gst.json`

### Tabelas Xls

- 17 arquivos `assets/data/eng/Xls*.zt1`, payload `GXL\x01`
- Cerca de 1.800 trechos de texto detectados (itens, habilidades, NPCs, mapas, missões etc.), 23,5 mil caracteres
- Ainda falta mapear os registros fixos para traduzir sem quebrar limites de campo.

### Diálogos/scripts

- 289 arquivos em `assets/script/eng/`
- A tabela-mestra é `assets/script/eng/output.zt1`: `u32 count`, `u32 offsets[count]`, strings NUL-terminadas
- **3.394 strings** de script/diálogo, 3.293 não vazias, 154.734 bytes, incluindo abertura e diálogos de história
- Extração e ida-e-volta validadas por `tools/zt1.py`; catálogo local em `translation/catalog-script.json`
- Este é o pedaço que o port de Vita ainda deixa em inglês; aqui ele entra no escopo PT-BR total.
- Os demais arquivos de script parecem comandos que referenciam índices dessa tabela; ainda falta confirmar se algum guarda texto fora dela.

### Fonte

- 4 arquivos `assets/font/*.ft2`
- Precisa confirmar glifos e codificação para á, à, â, ã, é, ê, í, ó, ô, õ, ú, ç e maiúsculas. Se a fonte só tiver ASCII/coreano, será preciso estender a fonte ou trocar o caminho de desenho de texto.

## Tela

- Referência: Poco F6, 2712×1220 em paisagem, 20:9, até 120 Hz.
- Decisão: widescreen **sem distorcer**. Não basta esticar o quadro; é preciso ampliar câmera/área lógica e ancorar HUD/menus, mantendo toque alinhado e ritmo do jogo controlado na tela de 120 Hz.
- O port de Vita da mesma base usa quadro lógico 5:3 e opção FULL/ORIGINAL; isso ajuda como referência, mas FULL no Vita não é automaticamente o widescreen expandido que queremos no Poco F6.

## Rota de implementação

1. APK arm64 moderno próprio, instalável normalmente no Poco F6.
2. Loader ELF32 + emulação/tradução ARM32 para o `libzenonia2.so`.
3. Ponte dos 70 imports, com GLES 1.1 real do aparelho, arquivos/saves em armazenamento próprio, áudio moderno, toque e rede antiga desligada/stub.
4. Ponte JNI mínima para `NativeInit`/`NativeResize`/`NativeRender` e eventos.
5. Patches de widescreen, ritmo, pausa/retomada e cutout.
6. Tradução PT-BR completa com validação de formato, fonte e estouro de caixa.
