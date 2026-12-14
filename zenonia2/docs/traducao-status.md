# Tradução PT-BR — status dos formatos (14/12/2026)

Catálogos extraídos e validados com ida-e-volta byte-idêntica do payload:

| Fonte | Arquivo | Strings | Observação |
|---|---|---:|---|
| GST (`data/eng/Str*.zt1`, 31 arquivos) | `translation/catalog-gst.json` | 879 não vazias / 3.860 slots | menus, ajuda, quests, skills, dicas |
| Diálogos (`script/eng/output.zt1`) | `translation/catalog-script.json` | 3.293 não vazias / 3.394 | história completa |
| Xls (`data/eng/Xls*.zt1`, 9 com texto) | `translation/catalog-xls.json` | 1.780 campos | itens, mapas, NPCs, skills, quests, classes |

## Progresso da tradução (catálogos, ainda não aplicado aos assets)

- GST: StrPopup 154/154, StrHelp 14/17 (entradas legais coreanas
  pendentes), StrTip 74/74, StrSkill 79/79, StrQuestSum 98/98,
  StrQuestComplete 98/98 e StrQuestDetail 98/98 (14/12/2026).
- GST diálogos de quest `StrQuest1–6_C/M/N/Y`: 237/237 strings em
  inglês traduzidas (14/12/2026), com códigos de controle
  (`!cRRGGBB`, `!N`, `!C`, `!L`) e placeholders (`%d`/`%s`/`%%`)
  validados por regex contra o original. Restam só 27 entradas em
  coreano sem tradução: StrHelp #13/#14/#17 (texto legal/classificação)
  e o marcador `미사용` ("não usado") no índice 0 dos 24 arquivos
  StrQuest — lixo de desenvolvimento, não exibido ao jogador.
  Com isso o catálogo GST está completo exceto essas entradas coreanas.
- Xls: **1.780/1.780 campos traduzidos** (14/12/2026; 1.650 strings
  únicas, 1.554 campos alterados e 226 mantidos por serem nomes
  próprios/materiais inventados). Todos validados por script:
  `len(pt.encode('utf-8')) <= max_bytes`, sem exceção, e números/%
  preservados. 34 strings precisaram encurtar para caber no limite
  (ex.: "Cold Protection Tunic"→"Túnica Antifrio",
  "Basement Prison of Deva Castle"→"Prisão Subterrânea Deva",
  "Adventurer"→"Explorador" porque "Aventureiro" tem 11 bytes e o
  campo do conjunto só aceita 10). Terminologia normalizada entre
  lotes: Gage=Braçadeira, Gauntlet=Manopla, Cuffs=Punhos, Glove=Luvas,
  Overshoe=Sapatilha, Galosh=Galochas, Cap=Gorro, Kepi=Quepe,
  Helmet=Elmo, Hood=Capuz. Coreano traduzido pelo sentido
  (미지정="Não Definido", 미사용="Não Usado").
- Script (diálogos): **3.293/3.293 strings traduzidas** (14/12/2026,
  em 12 lotes por faixa de índice, consolidados de
  `translation/script-batches/batch-00..11.json`). Códigos de controle
  (`!cRRGGBB`, `!N`, `!C`, `!L`) e placeholders (`%d`/`%s`/`%%`)
  validados por regex contra o original em todas as entradas, sem
  divergência; `\r` finais preservados. Nenhuma entrada em coreano.
  270 entradas ficaram idênticas ao EN por serem nomes próprios,
  interjeições, símbolos ou encantamentos (ex.: índice 953, latim
  macarrônico do templo). Terminologia normalizada entre lotes e com
  GST/Xls: Tribo dos Dragões, Tribo Demoníaca (Devil/Demon Tribe),
  Masmorra Gelada, Floresta das Fadas, Ruína de Laka, Castelo de
  Deva, Cidade de Iris, Templo Dourado, Terras Altas. Gênero do
  protagonista neutralizado onde o EN é neutro; variantes por classe
  sem falante identificado podem precisar de conferência em jogo.
  Typos do original preservados onde são piada ou código
  (ex.: 2754 `!CcFF9900` sem `!` antes do `c`).
- Nada aplicado aos assets: a fonte ainda não tem glifos acentuados
  (ver abaixo), então `tools/apply_translation.py` não deve rodar.

## Xls (GXL) — formato fechado

`GXL\x01` + u16 tamanho do registro + u16 colunas + u16 linhas +
1 byte de tipo por coluna, depois registros fixos. Texto em campo de
largura fixa com padding NUL: a tradução precisa caber em bytes
(`max_bytes` no catálogo). Ex.: nome de item ≤ 28 bytes, mapa ≤ 30,
NPC ≤ 20, skill ≤ 27, quest ≤ 30. Ferramenta: `tools/xls.py`
(valida os 17 arquivos e o round-trip).

## Fonte (.ft2) — formato fechado

Cabeçalho de 2 bytes (largura, altura) + glifos 1bpp empacotados
linha a linha, MSB primeiro. `tahoma_5_11.ft2`: 94 glifos de 7 bytes
para códigos 33–126 (`!` até `~`); espaço é tratado à parte.
**Não há glifos acentuados** — PT-BR com acento exige estender a fonte
e ajustar o caminho de desenho (BFont) para mapear os códigos
acentuados, ou reaproveitar glifos não usados. Letras minúsculas
ocupam as linhas 2–8 de 11, então o acento cabe nas linhas 0–1;
maiúsculas ocupam 0–8 e precisarão de composição própria.

## Ainda falta mapear

- Texto hardcoded no binário/Java (menus de sistema, popups).
- Texto em imagens/UI (`.pzx` e afins).
- Códigos de controle/placeholders nos diálogos (preservar na tradução).
