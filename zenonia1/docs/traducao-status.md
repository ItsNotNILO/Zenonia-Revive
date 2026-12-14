# Zenonia 1 - Rebuild — status da tradução PT-BR

Textos extraídos do APK final (`Zenonia1_0_p0k1.apk`) para os catálogos em
`../translation/`, com as ferramentas em `../tools/`. Só os textos
traduzidos estão no repositório — nenhum asset do jogo.

## Codificação substituta de acentos

A fonte editada do jogo desenha o glifo acentuado no código ASCII
correspondente. Nos catálogos o texto fica legível em UTF-8; ao reaplicar,
`tools/zt1.py` (`decode_text`/`encode_text`) converte de volta:

| Código no jogo | Letra | Exemplo |
|---|---|---|
| `<` | ã | `N<o` = Não |
| `&` | á | `est&` = está |
| `>` | ê | `voc>` = você |
| `=` | é | `tamb=m` = também |
| `\|` | ç | `mo\|o` = moço |
| `^` | ó | `hist^ria` = história |
| `\` | í | `dif\cil` = difícil |
| `+` | à | `+ noite` = à noite |
| `{` | ú | `m{sica` = música |
| `_` | ô | `dem_nio` = demônio |
| `` ` `` | õ | `miss`es` = missões |

Códigos de controle (`!N`, `!C`, `!cRRGGBB`) e placeholders (`%d`) são
preservados como estão. Sobras em coreano ficam em EUC-KR no jogo e
decodificadas nos catálogos.

## Setas do seletor virando ã/ê (correção preparada, não aplicada)

Efeito colateral da codificação substituta: as setas hardcoded do
seletor usam `<` e `>`, que na fonte editada desenham ã e ê ("ã Paladino
ê", "Sound ã 4 ê" — prints do Danilo em 2026-12-14). Correção preparada
em `tools/patch_setas.py`, validada byte a byte contra a lib do APK
final e contra a do APK de teste de 25 fps, ainda **não** aplicada em
nenhum APK publicado/teste:

- Lib: `<`/`>` → `[`/`]` só nas 6 strings de seletor/seta do guest
  (10 bytes no total); os `<`/`>` que são ã/ê nos textos ficam intactos.
- Fontes: glifos de `[` e `]` redesenhados como setas (chevrons) nas
  duas fontes 5x11. Sem isso, o seletor fica com colchetes.
- Efeito colateral: os 14 textos dos catálogos com colchetes
  ("[lv16] Desafiante", "[bip...]", "[%s] Obtido") passam a mostrar
  <lv16>, <bip...>, <%s>.

## Contagens

### GST — `assets/data/Str*.zt1` (`catalog-gst.json`)

16 arquivos, 847 slots, 835 preenchidos, nenhum em coreano:

| Arquivo | Slots | Preenchidos |
|---|---|---|
| StrAllFinishText.zt1 | 108 | 103 |
| StrChild_E.zt1 / StrChild_G.zt1 | 19 / 19 | 19 / 19 |
| StrGuard_E.zt1 / StrGuard_G.zt1 | 19 / 26 | 19 / 26 |
| StrHelp.zt1 | 12 | 11 |
| StrNomal_E.zt1 / StrNomal_G.zt1 | 46 / 41 | 46 / 41 |
| StrPoet_E.zt1 / StrPoet_G.zt1 | 20 / 20 | 20 / 20 |
| StrPopup.zt1 | 117 | 117 |
| StrQuestComplete.zt1 | 96 | 92 |
| StrQuestDetail.zt1 / StrQuestSum.zt1 | 96 / 96 | 95 / 95 |
| StrSkill.zt1 | 50 | 50 |
| StrTip.zt1 | 62 | 62 |

### Diálogos — `assets/script/output.dlg` (`catalog-script.json`)

1.907 strings, 1.893 preenchidas, nenhuma em coreano.

### Xls — `assets/data/Xls*.zt1` (`catalog-xls.json`)

1.158 campos de texto preenchidos em 8 tabelas (`XlsBalance.zt1` e
`XlsPCAction.zt1` não têm texto):

| Tabela | Campos | Em coreano |
|---|---|---|
| XlsChar.zt1 (monstros/personagens) | 98 | 0 |
| XlsItem.zt1 (itens) | 587 | 0 |
| XlsMap.zt1 (mapas) | 132 | 0 |
| XlsNPC.zt1 (NPCs) | 108 | 0 |
| XlsQUEST.zt1 (missões) | 97 | 2 (marcadores "não usado/não definido") |
| XlsSkill.zt1 (habilidades) | 72 | 0 |
| XlsSetItem.zt1 (conjuntos) | 20 | 0 |
| XlsChargeItem.zt1 (loja paga) | 44 | 0 |

As descrições da loja paga (44) e dos conjuntos (10), que estavam em
coreano no APK final, foram traduzidas e aplicadas nos catálogos em
2026-12-14. O único coreano restante são os dois marcadores internos de
missão ("não usado/não definido"), que não aparecem no jogo.

> Nota (2026-12-14): uma primeira montagem com as tabelas reconstruídas
> não instalou no Poco F6 porque o `resources.arsc` foi comprimido, e o
> Android atual exige esse arquivo sem compressão. A montagem correta
> (Stored) foi publicada na release v1.0 junto com o patch de 27 fps e a
> correção das setas do seletor: o coreano restante no APK publicado são
> só os dois marcadores internos de missão.

## Round-trip

`python3 tools/apply_translation.py validate <apk>` reaplica os três
catálogos e confere contra o APK. Contra o APK final original, tudo volta
idêntico exceto `XlsChargeItem.zt1` e `XlsSetItem.zt1`, que carregam as
54 descrições traduzidas. Para gerar as tabelas reconstruídas:
`python3 tools/apply_translation.py apply <apk> --out <dir>`.
