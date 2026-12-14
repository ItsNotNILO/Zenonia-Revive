# Fonte e acentos PT-BR — como o BFont desenha e como habilitar ISO-8859-1

Pesquisa feita em 2026-12-14 sobre `lib/armeabi/libzenonia2.so` do APK 1.0.5
(symtab completa, Thumb-1), extraída de
`~/workspace/user/files/zenonia2-1-0-5_0_2ni9.apk`. Endereços abaixo são
vaddrs do arquivo (guest = BASE + vaddr, como no patch de largura em
`guest.cpp`). Itens marcados **[inferência]** não foram executados no jogo.

## Resumo

**O jogo já tem suporte nativo a ISO-8859-1 (latin1), só não está ativado
nesta build.** A classe `CGxBFont` aceita quatro fontes — coreana (Han),
inglesa (Eng), extra e ISO-8859-1 — e, se a fonte ISO estiver carregada,
`DrawText` e `CalcDrawSize` desviam para variantes
`DrawText_ISO8859_1_Only` / `CalcDrawSize_ISO8859_1_Only` que tratam a
string como bytes simples latin1: ASCII 0x21–0x7E pela fonte Eng, bytes
0xA1–0xFF pela fonte ISO. Nesta build o 4º argumento (fonte ISO) é passado
como NULL, então bytes ≥ 0x80 caem no caminho coreano de 2 bytes (EUC-KR).

Portanto a solução não exige estender o `.ft2` do tahoma nem remapear
caracteres: basta **criar um arquivo de fonte ISO 5×11 com 95 glifos
(0xA1–0xFF), fazer o jogo carregá-lo** (patch de 4 bytes + stub no guest,
ou patch de 2 bytes reaproveitando o caminho da fonte extra) e **codificar
as strings traduzidas em latin1** (1 byte por caractere acentuado).

Todos os caracteres acentuados presentes hoje nos catálogos traduzidos
(ã á ê é ç í ó É ú õ à ô Á â Ó º ª Í Ã Ê À) existem em latin1; nenhum
caractere fora de latin1 foi encontrado nos catálogos.

## 1. Como o BFont desenha texto

### Funções envolvidas (símbolos e endereços)

| Função | Endereço | Papel |
|---|---|---|
| `CGxBFont::Create(han, eng, extra, iso)` | `0x5c9b8` | Carrega as 4 fontes via `SetFont` |
| `CGxBFont::SetHanFont(uchar*, int)` | `0x5b824` | Fonte coreana (9×11, tabelas de composição) |
| `CGxBFont::SetEngFont(uchar*, int)` | `0x5b6d8` | Fonte ASCII |
| `CGxBFont::SetExtraFont(uchar*, int)` | `0x5b78c` | Fonte extra (19 glifos) |
| `CGxBFont::SetISO8859_1_Font(uchar*, int)` | `0x5b720` | Fonte latin1 0xA1–0xFF |
| `CGxBFont::SkipDrawISO8859_1(bool)` | `0x5b678` | Liga/desliga o desvio ISO (sem chamadores nesta build) |
| `CGxBFont::DrawText(...)` | `0x5c4d4` | Desenho geral (ASCII + coreano 2 bytes) |
| `CGxBFont::DrawText_ISO8859_1_Only(...)` | `0x5bcbc` | Desenho latin1 byte simples |
| `CGxBFont::CalcDrawSize(...)` | `0x5bfc8` | Medida/quebra de linha geral |
| `CGxBFont::CalcDrawSize_ISO8859_1_Only(...)` | `0x5bb38` | Medida latin1 |
| `CGxBFont::DrawFont(x, y, w, h, glyph)` | `0x5b958` | Blit 1bpp de um glifo no framebuffer |
| `CGxBFont::DrawHan(...)` | `0x5c1e4` | Composição de sílaba coreana |
| `CGxBFont::CombineHan(...)` / `KS2TG(int)` | `0x5b6ac` / `0x5a460` | Conversão EUC-KR → índices jamo |
| `GxCreateBFont(han, eng, extra, &out, iso)` | `0x5cadc` | Aloca + `Create` |
| `CGsGraphics::CreateBFont(han, eng, extra)` | `0x7717c` | Wrapper usado pelo jogo; passa ISO = NULL |
| `CMvApp::EvAppStart()` | `0x88ed4` | Cria a fonte principal do jogo |

### Quais fontes `.ft2` são usadas onde

Em `CMvApp::EvAppStart` (`0x88f58`–`0x88f6a`), a fonte principal é criada com:

- Han: `font/synGak9_11.ft2` (9×11, 6.348 B — tabelas + glifos jamo)
- Eng: `font/tahoma_5_11.ft2` (5×11, 660 B = 2 + 94×7)
- Extra: `font/exB9_11.ft2` (9×11, 249 B = 2 + 19×13)
- ISO-8859-1: **NULL** — `CGsGraphics::CreateBFont` grava 0 no 4º argumento
  (`0x7718c: movs r5,#0` / `0x7718e: str r5,[sp]`) antes de chamar
  `GxCreateBFont`.

`font/synGulimAsc5_11.ft2` (5×11, 660 B, mesmo formato do tahoma) só é
referenciada em `CMvTitleState::InitCertification` — fonte da tela de
certificação, não do texto do jogo. `CGsPhoneInfo::InitPhoneInfo` também
cria um BFont pelo mesmo wrapper (ISO = NULL).

Formato `.ft2`: byte 0 = largura, byte 1 = altura, depois glifos 1bpp
row-major MSB-first, `ceil(w*h/8)` bytes por glifo (5×11 → 7 B; 9×11 → 13 B).

### Mapeamento byte → glifo e largura

Campos relevantes do objeto `CGxBFont` (offsets confirmados no disassembly):

- `+0x00` dados Han, `+0x04` dados Eng, `+0x08` dados Extra,
  `+0x0c` dados ISO (ponteiros para o arquivo carregado; os dados de glifo
  ficam em `+0x18` Han, `+0x28` Eng, `+0x2c` Extra, `+0x30` ISO, já
  pulando o cabeçalho de 2 bytes)
- `+0x34` flag "skip ISO" (zerado pelo construtor via `reset()`, que limpa
  0x7c bytes; `SkipDrawISO8859_1` não tem chamadores)
- `+0x62/+0x63/+0x6e` largura/altura/bytes-por-glifo Eng;
  `+0x64/+0x65/+0x6f` idem Extra; `+0x68/+0x69/+0x6a` idem ISO;
  `+0x6b` deslocamento Y (signed) da fonte ISO;
  `+0x60/+0x61/+0x6d` idem Han
- `+0x66` espaçamento horizontal (HSpace, =1 via `CreateBFont`),
  `+0x67` espaçamento vertical (VSpace, =3), `+0x6c` altura máxima entre
  as fontes (altura da linha)
- `+0x78` parser opcional (`CGxBFontParser`) que consome códigos de
  controle (ex.: `!cRRGGBB`, `!N`) antes do desenho

**Caminho ASCII (fonte Eng)** — em `DrawText` (`0x5c67a`) e na variante ISO
(`0x5bd7a`): byte `c` com `c-0x21 <= 0x5d` (0x21–0x7E, ou seja 33–126)
desenha o glifo de índice **`c-33`** em `dadosEng + (c-33)*bytesPorGlifo`
(`0x5c732`–`0x5c73e`; idem `0x5be56`–`0x5be62`). Confirma a hipótese
índice = código−33; são 94 glifos. `SetEngFont` valida o tamanho do
arquivo como `94*bytesPorGlifo + 2` (tahoma: 94×7+2 = 660 ✓).

**Avanço horizontal**: largura fixa por fonte + HSpace. ASCII avança
`engW + hspace` = 5+1 = **6 px** (`0x5c74a`–`0x5c754`); latin1 avança
`isoW + hspace` (`0x5bf74`–`0x5bf7e`); coreano avança `hanW + hspace`
(9+1 = 10 px). Espaço e demais bytes sem glifo (≤0x20, 0x7F–0xA0 no
caminho ISO) só avançam `engW + hspace` sem desenhar (`0x5bf9a`).
Não há largura variável por caractere — fonte monoespaçada de célula fixa.

**Caminho ISO-8859-1** — `DrawText_ISO8859_1_Only` (`0x5bcbc`):

- Byte 0x21–0x7E: glifo Eng índice `c-33`, como acima.
- Byte **> 0xA0** (0xA1–0xFF): glifo ISO de índice **`c-0xA1`** em
  `dadosISO + (c-0xA1)*bytesPorGlifoISO` (`0x5bf56`–`0x5bf68`), desenhado
  em `y + (signed char)this[0x6b]` (deslocamento Y opcional), avanço
  `isoW + hspace`.
- Byte 0x0A: quebra de linha (y += alturaDaLinha + vspace).
- Demais bytes: só avanço, sem desenho.

`SetISO8859_1_Font` (`0x5b720`) lê largura/altura do cabeçalho, calcula
bytes por glifo e espera **95 glifos** (`95*bytesPorGlifo`, em
`0x5b744`–`0x5b74c`): se o arquivo for maior que `95*bpg + 1` (além do
cabeçalho), o byte logo após os glifos é lido como deslocamento Y
(`0x5b760`–`0x5b766`), ajustado pela diferença de altura entre Eng e ISO.
Ou seja, o arquivo ISO esperado é: `[w][h][95 glifos 0xA1..0xFF][yoff?]`.
Para 5×11: 2 + 95×7 = **667 bytes** (668 com o byte de yoff).

**Desvio automático**: no início de `DrawText` (`0x5c4fe`–`0x5c50c`), se
`this[0x0c] != NULL` (fonte ISO carregada) e a flag skip (`+0x34`) for 0,
toda a string vai para `DrawText_ISO8859_1_Only`. `CalcDrawSize` faz o
mesmo desvio (`0x5bff0`–`0x5bff6` → `CalcDrawSize_ISO8859_1_Only` em
`0x5c16e`), então medida de largura, centralização e quebra de linha
ficam consistentes com o desenho — importante para os popups/diálogos.

## 2. Bytes simples ou multibyte? Suporte a EUC-KR

As strings são `char*` C comuns, percorridas byte a byte. Há **dois**
modos mutuamente exclusivos, decididos pela presença da fonte ISO:

1. **Sem fonte ISO (build atual)**: byte ≤ 0x7F é ASCII; byte > 0x7F
   inicia um par de 2 bytes coreano (`0x5c5dc`: `cmp r7,#0x7f; ble ASCII`).
   O par é combinado como `(b0<<8)|b1` (`0x5c5e0`–`0x5c5e8`), validado
   contra faixas EUC-KR (`0x5c5ec`–`0x5c5f6`), convertido por `KS2TG`
   (`0x5c7a0`) e decomposto em cho/jung/jong (bits 10–14, 5–9, 0–4 em
   `0x5c600`–`0x5c612`) para `DrawHan` compor a sílaba com a fonte
   `synGak9_11`. Pares fora da faixa viram `:`/`.` ou são pulados
   (`0x5c786`–`0x5c792`). A fonte Extra entra como fallback de certos
   jong (`0x5c7a6`, `0x5c7d4`). É o caminho da versão coreana.
2. **Com fonte ISO carregada**: nenhum tratamento multibyte; cada byte é
   um caractere latin1 (seção 1). Texto coreano residual (ex.: entradas
   coreanas que sobraram em alguns GST) passaria a desenhar como glifos
   latin1 sem sentido, em vez de sílabas — aceitável, pois essas entradas
   não são exibidas na versão PT-BR **[inferência: confirmar que nenhuma
   tela visível usa texto coreano]**.

Consequência prática: **UTF-8 não funciona em nenhum dos dois modos.**
Hoje, um `ã` em UTF-8 (`0xC3 0xA3`) seria lido como um par EUC-KR e
desenharia uma sílaba coreana ou nada; com a fonte ISO, desenharia dois
glifos latin1 (`Ã£`). A codificação correta das strings traduzidas é
**latin1 puro, 1 byte por caractere**.

## 3. Opções viáveis no wrapper

### (a) Ativar a fonte ISO nativa — recomendada

Criar `font/iso8859_1_5_11.ft2` (nome livre) nos assets do APK de teste:
cabeçalho `[5][11]`, 95 glifos para 0xA1–0xFF no mesmo formato 1bpp do
tahoma. Os glifos acentuados podem ser compostos a partir das letras-base
do próprio tahoma + marcas de acento: minúsculas ocupam as linhas 2–8 de
11, deixando as linhas 0–1 livres para agudo/circunflexo/til/grave;
cedilha vai nas linhas 9–10. Maiúsculas ocupam as linhas 0–8, sem espaço
acima: desenhar a letra deslocada 2 linhas para baixo (linhas 2–10) com o
acento nas linhas 0–1, ou redesenhar a maiúscula mais baixa
**[inferência: deslocar 2 linhas é legível, mas a linha de base destoa
das maiúsculas sem acento; validar visualmente no aparelho]**.
Glifos latin1 sem uso em PT-BR (Ð, Þ, ×, ÷ etc.) podem ficar em branco ou
receber desenho simples; ª (0xAA), º (0xBA), ¡, ¿, «, » vale desenhar.

Fazer o jogo carregar esse arquivo como 4ª fonte. Duas formas de patch em
memória do guest (mesmo mecanismo do patch de largura em `guest.cpp`,
`uc_mem_write` após carregar o ELF, antes de `NativeInit`):

**a1. Patch de 4 bytes + stub (limpo).** Em `CGsGraphics::CreateBFont`,
substituir `0x7718c: movs r5,#0` + `0x7718e: str r5,[sp]` (4 bytes:
`00 25 00 95`) por um `BL` para um stub Thumb escrito pelo wrapper numa
área livre do guest dentro do alcance do BL (±16 MB do endereço do patch;
ex.: BASE+0x1F0000, entre o fim da imagem da lib ~0x18649c e o heap do
guest em +0x02000000 **[inferência: confirmar que essa faixa está livre no
layout atual do guest]**). O stub grava o ponteiro da string
`"font/iso8859_1_5_11.ft2"` (também escrita pelo wrapper na mesma área)
em `[sp]` e retorna:

```asm
; stub (Thumb), chamado no lugar de movs+str; sp já ajustado pelo chamador
    ldr  r5, [pc, #0]     ; ponteiro da string do caminho
    str  r5, [sp, #0]     ; 4º argumento de GxCreateBFont (fonte ISO)
    bx   lr
    .word <BASE + offset da string>
```

Isso ativa a fonte ISO em **todas** as instâncias criadas pelo wrapper
(fonte principal e a de `InitPhoneInfo`), sem tocar nos outros arquivos.

**a2. Patch de 2 bytes reaproveitando a fonte extra (simples, com custo).**
Trocar `0x7718e: str r5,[sp]` (`00 95`) por `str r2,[sp]` (`02 95`): nesse
ponto `r2` ainda guarda o caminho da fonte extra
(`font/exB9_11.ft2`), que passa a ser carregado também como fonte ISO.
Substituir então o asset `font/exB9_11.ft2` pelo arquivo ISO 5×11 de 95
glifos. Custos: `SetExtraFont` interpretará o mesmo arquivo como fonte
extra de 19 glifos 5×11 (lê w/h do cabeçalho e só valida tamanho mínimo),
o que só afeta o fallback coreano de `DrawHan` — caminho que deixa de
existir com a fonte ISO ativa. Risco baixo, mas mistura dois papéis num
arquivo só e perde a fonte extra original se algum dia o modo coreano for
necessário. Serve como teste rápido; para o protótipo final, preferir a1.

Riscos da opção (a): mínimos. O caminho ISO é código de produção do
próprio jogo (presumivelmente usado nas versões ES/PT oficiais
**[inferência]**), incluindo medida de texto. Pontos de atenção:

- Strings com bytes 0x80–0xA0 não desenham (só avançam): em latin1 isso
  cobre controles e o NBSP (0xA0) — não usar NBSP nas traduções; usar
  espaço comum.
- Caracteres fora de latin1 (—, –, “ ”, ‘ ’, …, €) não existem: substituir
  na tradução (`-`, `"`, `'`, `...`). Nos catálogos atuais não há nenhum.
- Largura: cada caractere acentuado ocupa os mesmos 6 px de um ASCII, e
  em latin1 ocupa 1 byte — limites de bytes dos campos Xls e contagens de
  `strlen` continuam valendo como contagem de caracteres.

### (b) Remapear caracteres não usados do tahoma

Trocar glifos ASCII pouco usados (ex.: `` ` ``, `~`, `^`, `|`, `\`, `{`,
`}`) por letras acentuadas e codificar as traduções com esses códigos.
Não exige patch nenhum, só editar o `tahoma_5_11.ft2` e uma tabela de
substituição no apply. Problemas: são ~7–10 códigos sacrificáveis para
~30 letras acentuadas necessárias (maiúsculas + minúsculas) — não cabe;
quebra qualquer texto legítimo que use esses símbolos; e strings
hardcoded do jogo que usem os símbolos passariam a desenhar acentos.
**Inviável como solução completa.**

### (c) Estender o tahoma e patchar o mapeamento

Estender `tahoma_5_11.ft2` com glifos após os 94 e patchar as comparações
de faixa em `DrawText`/`CalcDrawSize` (ex.: `0x5c682`–`0x5c686`,
`subs r7,#0x21; cmp r7,#0x5d`) para aceitar códigos ≥ 0x80 como índice
estendido, desviando do caminho coreano. Exige patchar pelo menos quatro
pontos (desenho e medida, nos dois modos) e reimplementar à mão o que a
opção (a) já faz nativamente, com risco de dessincronizar medida e
desenho. **Sem vantagem sobre (a).**

### (d) Desenhar texto no wrapper (overlay Java/GL)

Interceptar as chamadas de desenho e renderizar com fonte do Android.
Exigiria replicar layout, quebra de linha, cores e códigos de controle
fora do guest. **Desproporcional; descartada.**

## 4. Recomendação e plano de implementação

Adotar a **opção (a1)**: fonte ISO nativa + patch com stub, strings em
latin1. Passo a passo:

1. **Gerar a fonte** `font/iso8859_1_5_11.ft2` com uma ferramenta em
   `tools/` (ex.: `tools/make_iso_font.py`): ler os glifos-base do
   `tahoma_5_11.ft2`, compor os 95 glifos 0xA1–0xFF (letra-base + acento
   nas linhas 0–1; cedilha nas linhas 9–10; maiúsculas acentuadas com a
   letra deslocada 2 linhas para baixo), gravar `[5][11]` + glifos
   (667 bytes; opcionalmente +1 byte de yoff = 0). Incluir nos assets do
   APK de teste via `prepare-assets.sh` (arquivo nosso, não do jogo
   original — pode ir para o repo no futuro).
2. **Patch no guest** em `guest.cpp`, junto ao patch de largura: escrever
   stub + string do caminho numa área livre do guest e substituir os
   4 bytes em `BASE+0x7718c` por `BL stub`. Verificar os bytes originais
   (`00 25 00 95`) antes de patchar, como trava de segurança.
3. **Codificar as traduções em latin1**: em `tools/apply_translation.py`
   (e nos futuros apply de script/Xls), trocar `.encode("utf-8")` por
   `.encode("latin-1")`, com erro explícito se algum caractere não couber
   (para forçar a substituição na tradução, não silenciar). Os catálogos
   JSON continuam em UTF-8; só a saída para os `.zt1` muda.
4. **Validar no host** antes do aparelho: rodar `tools/host_loader.py`
   com uma string de teste acentuada (ex.: via catálogo aplicado) e
   conferir no framebuffer capturado que os glifos aparecem com avanço de
   6 px e sem consumir o byte seguinte **[o host loader atual não chama
   DrawText diretamente; pode ser mais rápido validar direto no APK]**.
5. **Validar no Poco F6**: menu de opções, popup e diálogo com acentos
   maiúsculos e minúsculos, cedilha, ª/º; conferir alinhamento de linha
   (maiúsculas acentuadas deslocadas), centralização e quebra de linha
   (devem seguir `CalcDrawSize_ISO8859_1_Only` automaticamente).
6. **Ajustes finos** conforme o visual: redesenhar maiúsculas acentuadas
   se o deslocamento incomodar; usar o byte de yoff do arquivo ISO se a
   linha inteira dos acentuados precisar subir/descer 1 px em relação ao
   ASCII.

Com isso o bloqueio do apply cai: os catálogos já traduzidos podem ser
aplicados em latin1 e os acentos renderizam pelo caminho oficial do jogo,
sem tocar no mapeamento de glifos nem no formato das strings.
