# Widescreen sem distorcer — desenho (14/12/2026)

- O jogo é 400×240 lógicos. `NativeInit` chama
  `initPlatformSize(400, 240, 400, 240)` com constantes no código;
  `glResize(w,h)` já usa viewport/ortho do tamanho real do aparelho.
- Poco F6: 2712×1220 (20:9). Largura lógica proporcional:
  240 × 2712/1220 ≈ 533 → usamos **532×240**.
- Patch no guest antes do `NativeInit`: `movs r0,#0xc8; lsls r0,r0,#1`
  (400) vira `movs r0,#0x85; lsls r0,r0,#2` (532), nos offsets
  0x530aa/0x530b2 do `libzenonia2.so` 1.0.5.
- Validado no host (Unicorn): framebuffer aloca 532×240×8,
  NativeInit/Resize(2712×1220)/Render completam sem crash.
- Falta validar no aparelho: câmera mostrando mais cenário nas
  laterais, HUD ancorado nas bordas, menus/título sem corte estranho
  e toque mapeado de 2712×1220 para 532×240.

## Toque (dex original 1.0.5, conferido 14/12/2026)

- `UIFullTouch`: toque para baixo vira evento **23**, soltar vira **24**,
  com coordenadas lógicas escaladas da tela (original: 400×240; nosso
  widescreen: 532×240). Arrastar é ignorado.
- `setTouchEvent(tipo, x, y)` chama `setInputEvent(tipo, x, y)` na hora e
  guarda o evento; antes de cada `NativeRender`, o renderer envia o mesmo
  trio via `handleCletEvent` e limpa (sentinela 8 = nenhum).
- Botões/teclas usam tipo 2 (apertar) e 3 (soltar), com código da tecla
  no primeiro parâmetro e 0 no segundo.
- Protótipo 0.7 implementa esse protocolo; falta validar no Poco F6 se
  os retângulos de toque do título aceitam a largura lógica 532.
