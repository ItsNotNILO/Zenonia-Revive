# Zenonia 1 - Rebuild — desempenho / fps

Análise estática (sem executar o APK) de por que o jogo roda lento no Poco F6
e o que dá pra ajustar. Ferramenta de patch: `tools/patch_desempenho.py`.

Testes no Poco F6 em 2026-12-14 (todos `--sem-sleep-host`, Speed 4):

- **25 fps** (`--fps-base 10`): "não tá ruim, mas ainda tá um pouco lento".
- **27 fps** (`--fps-base 12`, já com as setas do seletor corrigidas):
  virou o teto prático.
- **30 fps** (`--fps-base 15`, build completo com setas + as 54 traduções
  das sobras em coreano): bugou o áudio e não deu diferença perceptível
  pro de 27 — subir mais não muda nada.

**Publicado em 2026-12-14**: a versão completa a 27 fps (Speed 4, setas do
seletor corrigidas, 54 traduções das sobras em coreano, `resources.arsc` sem
compressão) é o `Zenonia1-Rebuild.apk` da release v1.0. Os 30 fps foram
descartados pelo bug de áudio sem ganho perceptível.

## Resumo

O teto atual é do próprio jogo: na opção **Speed 4** (máxima) ele pede
**23 fps**. Por cima disso há **dois limitadores de ritmo em série** (wrapper
arm64 e thread GL do Java), então o fps efetivo fica abaixo dos 23. Não é
falta de força do aparelho: o frame emulado é leve para o Poco F6. Dá pra
chegar perto de 25 fps com dois patches binários pequenos e seguros.

## Como o ritmo é limitado (três camadas)

### 1. O jogo (guest ARM32 embutido)

- `COptionSaveData::ReturnFPS()` (guest `0x11adc8`): `fps = speed*5 + 8`,
  com `speed` interno 0..3 (exibido como Speed 1..4). Ou seja:
  Speed 1/2/3/4 = **8/13/18/23 fps**. Speed 4 já é o máximo da opção.
- `CGsApp::SetFPS(fps)` guarda o intervalo `1000/fps` ms (43 ms a 23 fps) e
  o loop de lógica (`CGsApp::RunnableCB`) reagenda o próximo tick com
  `delay = max(10, intervalo - decorrido)` via timer (`CGxTimer`/
  `MC_knlSetTimer`, interceptado pelo wrapper).
- `setFrameSpeed(fps)` avisa o Java (`Natives.SetSpeed` ->
  `NexusGLThread.SetFPS`).
- Detalhe: o relógio do guest (`MC_knlCurrentTime`) usa `time()` em
  **segundos** × 1000 — resolução de 1 s. Quem mede de verdade é o host;
  o guest só usa isso para timers grosseiros e para o `GsSleep` (busy-wait,
  só usado em tela de loading, `GsSleep(100)`).

### 2. O wrapper arm64 (host, `NativeRender` em `0x1bfb28`)

- Mede o tempo de render com `clock_gettime(CLOCK_MONOTONIC)` e dorme com
  `clock_nanosleep(TIMER_ABSTIME)` até o deadline do frame (período =
  `1000/fps_alvo`, acordando 1,5 ms antes). O alvo vem do jogo
  (`[speed] game asks for %d fps` no log; aceita 1..240, padrão 60).
- Tem instrumentação própria: a cada 300 frames loga
  `[perf] 300 frames: render avg %.2f ms, max %.1f ms; wall %.1f fps (target %d)`.
  Esse log (logcat / `zenonia1_log.txt`) diz exatamente quanto custa o frame
  emulado e qual fps real está saindo — vale coletar antes/depois de patch.
- Emulação: `uc_emu_start` sem timeout e sem limite de instruções; hooks só
  em memória inválida, na faixa de trampolines HLE e num endereço único —
  **não há hook por instrução**, então o custo é o do Unicorn (JIT do QEMU)
  traduzindo o código ARM32 + callbacks HLE (GLES, JNI, arquivos).

### 3. O Java (`NexusGLThread.guardedRun`)

- Depois de `drawFrame` + `eglSwapBuffers`, dorme
  `Thread.sleep(periodo - decorrido)`, com `periodo = 1000/fps` em ms
  inteiros (43 ms a 23 fps; padrão inicial `SetFPS(25)` = 40 ms).
- É o **segundo** sleep do mesmo frame: o host já dormiu até quase o
  deadline, aí o Java dorme o resto e o swap ainda espera o vsync da tela
  (120 Hz no Poco F6 = grades de 8,3 ms). Resultado: frame de ~45-50 ms
  mesmo com render rápido, ou seja, ~20-22 fps em vez de 23.

## Gargalos prováveis (além do teto de 23 fps)

1. **Pacing duplo** (acima): perda fixa de alguns ms por frame.
2. **Custo de emulação por frame**: renderização por software 400×240 do
   guest + upload de textura GLES a cada frame. Num Snapdragon 8s Gen 3 isso
   deve ficar bem abaixo de 43 ms; o log `[perf]` confirma. Se o render
   médio passar de ~35 ms, aí o gargalo é emulação/HLE e patch de pacing
   não resolve.
3. **Quality High**: mais efeitos/partículas desenhados pelo guest
   (software). Baixar para Low/Medium reduz o custo do frame emulado.
4. Som (`FastSound`/SoundPool) roda fora da thread GL; improvável ser o
   gargalo, mas sons muito frequentes geram callbacks JNI.

## O que dá pra ajustar sem o código-fonte do wrapper

Patches binários na lib (ferramenta pronta, validada byte a byte):

| Patch | O que faz | Risco |
|---|---|---|
| `--sem-sleep-host` | Desliga o sleep do wrapper; fica só o pacing do Java | Baixo: um branch; o Java continua limitando |
| `--fps-base 10` | Speed 4 passa a pedir 25 fps (10/15/20/25) | Baixo-médio: lógica do jogo anda ~9% mais rápido, pois o tick é o frame |
| `--fps-base 12` | Speed 4 = 27 fps | Médio: jogo ~17% mais rápido que o original |

Combinação recomendada para testar: `--sem-sleep-host --fps-base 10`
(alvo 25 fps, um limitador só). Se o log `[perf]` mostrar render médio
acima de ~35 ms, o problema é custo de frame, não pacing — aí as opções
são Quality menor no jogo ou refazer o wrapper (código nosso, como o do
Zenonia 2, onde pacing e hooks são controlados).

## O que exigiria código-fonte (não temos deste wrapper)

- Remover o pacing do Java em vez do host (daria pra editar o dex, mas é
  mais invasivo que o patch na lib).
- Otimizar HLE (batch de GLES, cache de textura), trocar Unicorn por JIT
  mais rápido, ou rodar a lógica em taxa fixa separada do render.
- Frame pacing adaptativo (pular sleep quando atrasado já existe no host;
  o Java não tem essa lógica).

## Como validar no aparelho

1. Coletar o log `[perf]` atual (logcat filtrando `perf`/`speed` ou
   `zenonia1_log.txt`): render avg/max e wall fps com target 23.
2. Montar APK de teste com a lib patchada (mesmo processo de assinatura/
   alinhamento dos outros builds; `resources.arsc` sem compressão).
3. Comparar o `[perf]` novo: esperado wall fps perto de 25 e render avg
   parecido com o de antes.
