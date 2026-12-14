/* Textos fixos EN -> PT-BR da lib guest do Zenonia 3
 * (build/original/assets/z3/libgameDSO.arm32, .rodata 0x122278+0xb264;
 *  vaddr do ELF = offset no arquivo).
 *
 * Patch no lugar: escrever os bytes UTF-8 de "pt" + NUL no vaddr.
 * max_bytes (catalog-hardcoded.json) = bytes da string EN + zeros de
 * padding ate o proximo dado, SEM contar o NUL final; toda traducao
 * abaixo cabe (validado: pt_utf8_len <= max_bytes, placeholders %d/%s
 * e codigos !C/!L/!N/!cRRGGBB identicos ao EN).
 * Bytes nao-ASCII escapados como \xNN (UTF-8).
 *
 * 32 ocorrencias de UI em ingles; 21 com patch abaixo;
 * 11 ja iguais em PT e fora do array (OK x2, ON/OFF x5,
 * [SP %d], %d ZEN, (%d ZEN), EXP:+%d) - ver catalog-hardcoded.json.
 * Nomes de arquivo/recurso/caminho/simbolo NAO entram (Title, Number,
 * Shadow, Fairy, Cloud, tabelas Str/Xls, MAIN_MENU, OPEN_.._MODE etc.).
 * Ramos coreano/japones da lib (rede, menu, OK/YES/NO) nao incluidos:
 * so o ramo EN foi patchado, como no Zenonia 2.
 */
static const struct { unsigned vaddr; const char *pt; }
zenonia3_hardcoded_patches[] = {
    {0x125e98, "!c00FFFFMeu celular. %s"},  /* !c00FFFFMy Mobile. %s | max 23 B */
    {0x126500, "!C!cFFFFFFNV%d"},  /* !C!cFFFFFFLV%d | max 15 B */
    {0x126570, "NV.%02d"},  /* LV.%02d | max 7 B */
    {0x1267d8, "-VAZIO-"},  /* -EMPTY- | max 7 B */
    {0x1268bc, "Pr\xc3\xb3x. \xc3\xa1rea:%s"},  /* Next Area:%s | max 15 B */
    {0x126ea8, "!cFFFFFF%s(NV%d)"},  /* !cFFFFFF%s(LV%d) | max 19 B */
    {0x1272f4, "!C!cFFFFFFPenalidade: reviver.!N!N!cFF0000(-EXP %d%s,ouro %d%s,Durab. %d%s)"},  /* !C!cFFFFFFPenalty revival.!N!N!cFF0000(-EXP %d%s,Gold %d%s,Durability %d%s) | max 75 B */
    {0x1276b8, "!C!cFFFFFFSIM"},  /* !C!cFFFFFFYES | max 15 B */
    {0x1276f0, "!C!cFFFFFFN\xc3\x83O"},  /* !C!cFFFFFFNO | max 15 B */
    {0x1277a4, "INICIAR"},  /* START | max 7 B */
    {0x1278f8, "AGUARDE"},  /* LOADING | max 7 B */
    {0x127900, "!C!cFFFFFFDica %d"},  /* !C!cFFFFFFTip %d | max 19 B */
    {0x1279b8, "!cFFFF00Ir ao mapa inicial!"},  /* !cFFFF00Jump to first map! | max 27 B */
    {0x127cf0, "!N!cFFFF00%d PONTOS ZEN"},  /* !N!cFFFF00%d ZENPOINTS | max 23 B */
    {0x127d08, "!N!cFFFF00%d ouro"},  /* !N!cFFFF00%d Gold | max 19 B */
    {0x127db8, "%d PONTOS ZEN"},  /* %d ZENPOINTS | max 15 B */
    {0x127dd0, "%s(Nv %d)"},  /* %s(Lv %d) | max 11 B */
    {0x127e00, "!L!cFFFFFFNV%d"},  /* !L!cFFFFFFLV%d | max 15 B */
    {0x1284a8, "!CTUDO LIMPO!!"},  /* !CALL CLEAR!! | max 15 B */
    {0x1284d8, "!C%d FASE LIMPA!!"},  /* !C%d STAGE CLEAR!! | max 19 B */
    {0x1284ec, "EXP:+%d / NV:+%d"},  /* EXP:+%d / LV:+%d | max 19 B */
};
