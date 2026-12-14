# Textos hardcoded — Zenonia 2 (mapeamento 14/12/2026)

Strings de UI em inglês embutidas em `lib/armeabi/libzenonia2.so`
(APK `zenonia2-1-0-5_0_2ni9.apk`), fora dos catálogos GST/script/Xls já
traduzidos. Método: extração de strings ASCII/latin1 terminadas em NUL
de `.rodata` (0xe24d8, 0xc4d0 B), `.data.rel.ro` (0xfbaf8; só
ponteiros/vtables, nenhuma string de UI) e `.data` (0x100c50; menu de
título), filtrando símbolos, caminhos, logs, nomes JNI e formatos sem
texto. Endereços são vaddr do ELF; no guest somar `BASE = 0x40000000`
(`guest.cpp`), como os patches de largura/fonte.

**Espaço máximo** = bytes da string EN + zeros de padding até a
próxima string (o NUL final ocupa o último byte). Várias tabelas têm
slot fixo e o padding é o resto do slot: menu do jogo 12 B
(0xea300…), equipamento 11 B (0xea7d0…), tópicos de ajuda 17 B
(0xee5cc…), rótulos de opções 10 B (0xee558…), valores
Low/Med/High 5 B (0xee52c…), título em `.data` 10 B (0x101990…).
Escrever PT latin1 de até esse tamanho + NUL, no lugar, é seguro:
quem lê por ponteiro absoluto relocado (coluna "ptr", tabelas em
`.data.rel.ro`/`.data`) ou por base+stride enxerga o mesmo endereço.
Códigos de controle (`!C`, `!L`, `!N`, `!cRRGGBB`) e placeholders
(`%d`, `%s`) foram preservados e validados por regex em todas as
traduções. Terminologia alinhada ao glossário/catálogos (Fada, Loja,
Habilidade, Combinar, Refinar, missão, ouro, Enxada).

Resumo: **409 ocorrências** de UI em inglês (273 textos únicos, com
duplicatas entre tabelas — cada endereço precisa do seu patch);
**383 cabem no lugar** (plano de patch abaixo), **19 já são iguais**
em PT (Status, Material, Normal, Ranking, OK, ON/OFF, Item…) e
**7 não cabem** (seção de relocação). Quase toda string EN tem um par
coreano (EUC-KR) logo depois, selecionado pelo idioma; o plano
patcha só o lado EN — trocar Language para KOR mostraria coreano
(inferência: seleção por índice de idioma nas tabelas de ponteiros e
por stride nas tabelas fixas). Textos em imagem `.pzx` (BACK/SKIP/
RESET) já estão mapeados em `docs/controles-originais.md` e não
entram aqui: exigem editar sprite, não patch de string.

## Tabela completa (EN → PT-BR)

| vaddr | contexto | EN | máx (B) | PT-BR (latin1) | PT (B) | obs |
|---|---|---|---:|---|---:|---|
| `0xe95e4` | Popup SIM/NÃO | `!C!cFFFFFFYES` | 15 | `!C!cFFFFFFSIM` | 13 |  |
| `0xe95f4` | Popup SIM/NÃO | `!C!cFFFFFFNO` | 15 | `!C!cFFFFFFNÃO` | 13 |  |
| `0xe996c` | Save/mapa | `!c00FFFFMy Mobile. %s` | 23 | `!c00FFFFMeu celular. %s` | 23 |  |
| `0xea084` | Save/mapa | `!cFF2F2FThe saved file cannot be loaded. A new game must be started` | 67 | `!cFF2F2FO arquivo salvo não pôde ser carregado. Inicie um novo jogo` | 67 |  |
| `0xea300` | Menu do jogo/NPC/PvP | `Status` | 11 | `Status` | 6 | igual ao EN, sem patch |
| `0xea30c` | Menu do jogo/NPC/PvP | `Equip` | 11 | `Equipar` | 7 |  |
| `0xea318` | Menu do jogo/NPC/PvP | `Skill` | 11 | `Habilidade` | 10 |  |
| `0xea324` | Menu do jogo/NPC/PvP | `Fairy` | 11 | `Fada` | 4 |  |
| `0xea330` | Menu do jogo/NPC/PvP | `Quest` | 11 | `Missão` | 6 |  |
| `0xea33c` | Menu do jogo/NPC/PvP | `System` | 11 | `Sistema` | 7 |  |
| `0xea348` | Menu do jogo/NPC/PvP | `Shop` | 11 | `Loja` | 4 |  |
| `0xea354` | Menu do jogo/NPC/PvP | `Combine` | 11 | `Combinar` | 8 |  |
| `0xea360` | Menu do jogo/NPC/PvP | `Refine` | 11 | `Refinar` | 7 |  |
| `0xea36c` | Menu do jogo/NPC/PvP | `Network` | 11 | `Rede` | 4 |  |
| `0xea378` | Menu do jogo/NPC/PvP | `Opponent` | 23 | `Oponente` | 8 |  |
| `0xea390` | Menu do jogo/NPC/PvP | `Opponent` | 11 | `Oponente` | 8 |  |
| `0xea48c` | Menu do jogo/NPC/PvP | `Set destination town` | 23 | `Definir cidade destino` | 22 | ptr 0xfbbc8 |
| `0xea4a4` | Menu do jogo/NPC/PvP | `Move between town` | 19 | `Viajar p/ cidades` | 17 | ptr 0xfbbcc |
| `0xea4d8` | Menu do jogo/NPC/PvP | `Repair` | 7 | `Reparar` | 7 | ptr 0xfbbd8 |
| `0xea4e0` | Menu do jogo/NPC/PvP | `Combine` | 7 | `Combinar` | 8 | **não cabe** — relocação/espaço do par coreano; ptr 0xfbbdc |
| `0xea4e8` | Menu do jogo/NPC/PvP | `Refine` | 7 | `Refinar` | 7 | ptr 0xfbbe0 |
| `0xea588` | Menu do jogo/NPC/PvP | `!C!cFFFFFFPvP Info` | 19 | `!C!cFFFFFFInfo PvP` | 18 |  |
| `0xea5b0` | Menu do jogo/NPC/PvP | `!C!cFFFFFFLvl!NAttack!NDefense` | 31 | `!C!cFFFFFFNv.!NAtaque!NDefesa` | 29 |  |
| `0xea5f0` | Menu do jogo/NPC/PvP | `!C!cFFFFFFStart` | 15 | `!C!cFFFFFFJogar` | 15 |  |
| `0xea620` | Menu do jogo/NPC/PvP | `!C!c000000YES` | 15 | `!C!c000000SIM` | 13 |  |
| `0xea640` | Menu do jogo/NPC/PvP | `!C!c000000NO` | 15 | `!C!c000000NÃO` | 13 |  |
| `0xea688` | Menu do jogo/NPC/PvP | `The map cannot be viewed from this area` | 39 | `O mapa não pode ser visto daqui` | 31 | ptr 0xfbbf0 |
| `0xea7d0` | Equipamento/atributos | `Weapon` | 10 | `Arma` | 4 |  |
| `0xea7db` | Equipamento/atributos | `Helmet` | 10 | `Elmo` | 4 |  |
| `0xea7e6` | Equipamento/atributos | `Armor` | 10 | `Armadura` | 8 |  |
| `0xea7f1` | Equipamento/atributos | `Glove` | 10 | `Luvas` | 5 |  |
| `0xea7fc` | Equipamento/atributos | `Shoe` | 10 | `Botas` | 5 |  |
| `0xea807` | Equipamento/atributos | `Sub Weapon` | 10 | `Arma sec.` | 9 |  |
| `0xea812` | Equipamento/atributos | `Necklace` | 10 | `Colar` | 5 |  |
| `0xea81d` | Equipamento/atributos | `Cape` | 10 | `Capa` | 4 |  |
| `0xea828` | Equipamento/atributos | `Ring` | 10 | `Anel` | 4 |  |
| `0xea833` | Equipamento/atributos | `Amulet` | 10 | `Amuleto` | 7 |  |
| `0xea83e` | Equipamento/atributos | `Misc` | 10 | `Diversos` | 8 |  |
| `0xea849` | Equipamento/atributos | `Material` | 10 | `Material` | 8 | igual ao EN, sem patch |
| `0xea854` | Equipamento/atributos | `Gem` | 11 | `Gema` | 4 |  |
| `0xea960` | Equipamento/atributos | `Strength` | 11 | `Força` | 5 | ptr 0xfbcd4 |
| `0xea96c` | Equipamento/atributos | `Agility` | 7 | `Agilidade` | 9 | **não cabe** — relocação/espaço do par coreano; ptr 0xfbcd8 |
| `0xea974` | Equipamento/atributos | `Health` | 7 | `Saúde` | 5 | ptr 0xfbcdc |
| `0xea97c` | Equipamento/atributos | `Stamina` | 7 | `Vigor` | 5 | ptr 0xfbce0 |
| `0xea984` | Equipamento/atributos | `Attack` | 7 | `Ataque` | 6 | ptr 0xfbce4 |
| `0xea98c` | Equipamento/atributos | `Defense` | 7 | `Defesa` | 6 | ptr 0xfbce8 |
| `0xea994` | Equipamento/atributos | `Accuracy` | 11 | `Precisão` | 8 | ptr 0xfbcec |
| `0xea9a0` | Equipamento/atributos | `Evade` | 7 | `Evasão` | 6 | ptr 0xfbcf0 |
| `0xea9a8` | Equipamento/atributos | `Critical` | 11 | `Crítico` | 7 | ptr 0xfbcf4 |
| `0xea9b4` | Equipamento/atributos | `Flame Attack` | 15 | `Ataque de fogo` | 14 | ptr 0xfbcf8 |
| `0xea9c4` | Equipamento/atributos | `Frost Attack` | 15 | `Ataque de gelo` | 14 | ptr 0xfbcfc |
| `0xea9d4` | Equipamento/atributos | `Holy Attack` | 11 | `Atq.sagrado` | 11 | ptr 0xfbd00 |
| `0xea9e0` | Equipamento/atributos | `Aphotic Attack` | 15 | `Ataque sombrio` | 14 | ptr 0xfbd04 |
| `0xea9f0` | Equipamento/atributos | `Flame Resist` | 15 | `Resist. fogo` | 12 | ptr 0xfbd08 |
| `0xeaa00` | Equipamento/atributos | `Frost Resist` | 15 | `Resist. gelo` | 12 | ptr 0xfbd0c |
| `0xeaa10` | Equipamento/atributos | `Holy Resist` | 11 | `Res.sagrada` | 11 | ptr 0xfbd10 |
| `0xeaa1c` | Equipamento/atributos | `Aphotic Resist` | 15 | `Resist. sombria` | 15 | ptr 0xfbd14 |
| `0xeaa2c` | Equipamento/atributos | `Final Damage` | 15 | `Dano final` | 10 | ptr 0xfbd18 |
| `0xeaa3c` | Equipamento/atributos | `Critical Damage` | 15 | `Dano crítico` | 12 | ptr 0xfbd1c |
| `0xeaa4c` | Equipamento/atributos | `SP Usage` | 11 | `Uso de SP` | 9 | ptr 0xfbd20 |
| `0xeaa58` | Equipamento/atributos | `Max HP` | 7 | `HP máx.` | 7 | ptr 0xfbd24 |
| `0xeaa60` | Equipamento/atributos | `Max SP` | 7 | `SP máx.` | 7 | ptr 0xfbd28 |
| `0xeaa68` | Equipamento/atributos | `HP Restore` | 11 | `Recup. HP` | 9 | ptr 0xfbd2c |
| `0xeaa74` | Equipamento/atributos | `SP Restore` | 11 | `Recup. SP` | 9 | ptr 0xfbd30 |
| `0xeaa80` | Equipamento/atributos | `Hunger Restore` | 15 | `Recup. fome` | 11 | ptr 0xfbd34 |
| `0xeaa90` | Equipamento/atributos | `Critical Evade` | 15 | `Evasão crítica` | 14 | ptr 0xfbd38 |
| `0xeaaa0` | Equipamento/atributos | `Cool time` | 11 | `Recarga` | 7 | ptr 0xfbd3c |
| `0xeaaac` | Equipamento/atributos | `HP Absorb` | 11 | `Absorção HP` | 11 | ptr 0xfbd40 |
| `0xeaab8` | Equipamento/atributos | `SP Absorb` | 11 | `Absorção SP` | 11 | ptr 0xfbd44 |
| `0xeaac4` | Equipamento/atributos | `Counter Attack` | 15 | `Contra-ataque` | 13 | ptr 0xfbd48 |
| `0xeaad4` | Equipamento/atributos | `Knock Down` | 11 | `Derrubar` | 8 | ptr 0xfbd4c |
| `0xeaae0` | Equipamento/atributos | `Movement Speed` | 15 | `Vel. movimento` | 14 | ptr 0xfbd50 |
| `0xeaaf0` | Equipamento/atributos | `Item Drop` | 11 | `Mais drops` | 10 | ptr 0xfbd54 |
| `0xeaafc` | Equipamento/atributos | `Increased Gold` | 15 | `Mais ouro` | 9 | ptr 0xfbd58 |
| `0xeac60` | Item/processos | `%s %d active` | 15 | `%s %d ativo` | 11 |  |
| `0xeac70` | Item/processos | `%s %d%s active` | 15 | `%s %d%s ativo` | 13 |  |
| `0xeacc4` | Item/processos | `Required Level %d` | 19 | `Nível necessário %d` | 19 |  |
| `0xeacf0` | Item/processos | `%s Set` | 7 | `Conj.%s` | 7 |  |
| `0xead5c` | Item/processos | `%s!cFFFFFF/Weight %d` | 23 | `%s!cFFFFFF/Peso %d` | 18 |  |
| `0xead88` | Item/processos | `!c31E0C1Return Town:%s` | 23 | `!c31E0C1Retorno:%s` | 18 |  |
| `0xeadb4` | Item/processos | `!cFF6EEDReturn Town:Not Selected` | 35 | `!cFF6EEDRetorno:não definido` | 28 |  |
| `0xeae00` | Item/processos | `Durability %d/%d` | 19 | `Durabilidade %d/%d` | 18 |  |
| `0xeae30` | Item/processos | `Normal` | 7 | `Normal` | 6 | igual ao EN, sem patch; ptr 0xfbde4 |
| `0xeae38` | Item/processos | `Magic` | 7 | `Mágico` | 6 | ptr 0xfbde8 |
| `0xeae40` | Item/processos | `Rare` | 7 | `Raro` | 4 | ptr 0xfbdec |
| `0xeae48` | Item/processos | `Epic` | 7 | `Épico` | 5 | ptr 0xfbdf0 |
| `0xeae50` | Item/processos | `Unique` | 7 | `Único` | 5 | ptr 0xfbdf4 |
| `0xeaf08` | Item/processos | `Weapon` | 10 | `Arma` | 4 |  |
| `0xeaf13` | Item/processos | `Helmet` | 10 | `Elmo` | 4 |  |
| `0xeaf1e` | Item/processos | `Armor` | 10 | `Armadura` | 8 |  |
| `0xeaf29` | Item/processos | `Glove` | 10 | `Luvas` | 5 |  |
| `0xeaf34` | Item/processos | `Shoe` | 10 | `Botas` | 5 |  |
| `0xeaf3f` | Item/processos | `Sub Weapon` | 10 | `Arma sec.` | 9 |  |
| `0xeaf4a` | Item/processos | `Necklace` | 10 | `Colar` | 5 |  |
| `0xeaf55` | Item/processos | `Cape` | 10 | `Capa` | 4 |  |
| `0xeaf60` | Item/processos | `Ring` | 10 | `Anel` | 4 |  |
| `0xeaf6b` | Item/processos | `Amulet` | 10 | `Amuleto` | 7 |  |
| `0xeaf76` | Item/processos | `Misc` | 10 | `Diversos` | 8 |  |
| `0xeaf81` | Item/processos | `Material` | 10 | `Material` | 8 | igual ao EN, sem patch |
| `0xeaf8c` | Item/processos | `Gem` | 11 | `Gema` | 4 |  |
| `0xeb010` | Item/processos | `Equipment` | 10 | `Equipam.` | 8 |  |
| `0xeb01b` | Item/processos | `Ornament` | 10 | `Acessório` | 9 |  |
| `0xeb026` | Item/processos | `Misc` | 10 | `Diversos` | 8 |  |
| `0xeb031` | Item/processos | `Ingredient` | 10 | `Ingred.` | 7 |  |
| `0xeb058` | Item/processos | `Move` | 12 | `Mover` | 5 |  |
| `0xeb065` | Item/processos | `Equip` | 12 | `Equipar` | 7 |  |
| `0xeb072` | Item/processos | `Disarm` | 12 | `Desequipar` | 10 |  |
| `0xeb07f` | Item/processos | `Use` | 12 | `Usar` | 4 |  |
| `0xeb08c` | Item/processos | `Dispose` | 12 | `Descartar` | 9 |  |
| `0xeb099` | Item/processos | `Quick Slot` | 12 | `Slot rápido` | 11 |  |
| `0xeb0a6` | Item/processos | `Disable Slot` | 12 | `Liberar slot` | 12 |  |
| `0xeb0b3` | Item/processos | `Analyze` | 12 | `Examinar` | 8 |  |
| `0xeb0c0` | Item/processos | `Repair` | 15 | `Reparar` | 7 |  |
| `0xeb110` | Item/processos | `Refining   ` | 11 | `Refinando  ` | 11 | ptr 0xfbe0c |
| `0xeb11c` | Item/processos | `Refining.  ` | 11 | `Refinando. ` | 11 | ptr 0xfbe10 |
| `0xeb128` | Item/processos | `Refining.. ` | 11 | `Refinando..` | 11 | ptr 0xfbe14 |
| `0xeb140` | Item/processos | `Refining complete` | 19 | `Refino concluído` | 16 | ptr 0xfbe1c |
| `0xeb190` | Item/processos | `Combining   ` | 15 | `Combinando   ` | 13 | ptr 0xfbe34 |
| `0xeb1a0` | Item/processos | `Combining.  ` | 15 | `Combinando.  ` | 13 | ptr 0xfbe38 |
| `0xeb1b0` | Item/processos | `Combining.. ` | 15 | `Combinando.. ` | 13 | ptr 0xfbe3c |
| `0xeb1d0` | Item/processos | `Combining complete` | 19 | `Combinação pronta` | 17 | ptr 0xfbe44 |
| `0xeb220` | Item/processos | `Examining   ` | 15 | `Examinando   ` | 13 | ptr 0xfbe5c |
| `0xeb230` | Item/processos | `Examining.  ` | 15 | `Examinando.  ` | 13 | ptr 0xfbe60 |
| `0xeb240` | Item/processos | `Examining.. ` | 15 | `Examinando.. ` | 13 | ptr 0xfbe64 |
| `0xeb260` | Item/processos | `Examining complete` | 19 | `Exame concluído` | 15 | ptr 0xfbe6c |
| `0xeb274` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe70 |
| `0xeb290` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe74 |
| `0xeb2ac` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe78 |
| `0xeb2c8` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe7c |
| `0xeb2e4` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe80 |
| `0xeb300` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe84 |
| `0xeb31c` | Item/processos | `It's an useful equipment` | 27 | `É um equipamento útil` | 21 | ptr 0xfbe88 |
| `0xeb338` | Item/processos | `It's an useful equipment?` | 27 | `É um equipamento útil?` | 22 | ptr 0xfbe8c |
| `0xeb420` | Item/processos | `!C!cFFFF00Select the item.` | 27 | `!C!cFFFF00Selecione o item.` | 27 |  |
| `0xeb5c8` | Item/processos | `Weapon` | 10 | `Arma` | 4 |  |
| `0xeb5d3` | Item/processos | `Helmet` | 10 | `Elmo` | 4 |  |
| `0xeb5de` | Item/processos | `Armor` | 10 | `Armadura` | 8 |  |
| `0xeb5e9` | Item/processos | `Glove` | 10 | `Luvas` | 5 |  |
| `0xeb5f4` | Item/processos | `Shoe` | 10 | `Botas` | 5 |  |
| `0xeb5ff` | Item/processos | `Sub Weapon` | 10 | `Arma sec.` | 9 |  |
| `0xeb60a` | Item/processos | `Necklace` | 10 | `Colar` | 5 |  |
| `0xeb615` | Item/processos | `Cape` | 10 | `Capa` | 4 |  |
| `0xeb620` | Item/processos | `Ring` | 10 | `Anel` | 4 |  |
| `0xeb62b` | Item/processos | `Amulet` | 10 | `Amuleto` | 7 |  |
| `0xeb636` | Item/processos | `Misc` | 10 | `Diversos` | 8 |  |
| `0xeb641` | Item/processos | `Material` | 10 | `Material` | 8 | igual ao EN, sem patch |
| `0xeb64c` | Item/processos | `Gem` | 12 | `Gema` | 4 |  |
| `0xeb673` | Item/processos | `Armor` | 10 | `Armadura` | 8 |  |
| `0xeb67e` | Item/processos | `Ingredient` | 10 | `Ingred.` | 7 |  |
| `0xeb689` | Item/processos | `Other` | 10 | `Outro` | 5 |  |
| `0xeb6d8` | Item/processos | `Hoe` | 3 | `Enxada` | 6 | **não cabe** — relocação/espaço do par coreano |
| `0xeb6e4` | Item/processos | `!cFFFFFFSuccessfully restored.` | 31 | `!cFFFFFFRestaurado com sucesso.` | 31 |  |
| `0xeb724` | Rede/mapa | `!cFF0000Failed to restore!` | 27 | `!cFF0000Falha ao restaurar!` | 27 |  |
| `0xeb760` | Rede/mapa | `[%s] combine scroll is full` | 27 | `[%s] livro cheio` | 16 |  |
| `0xebaa8` | Rede/mapa | `!CYES` | 7 | `!CSIM` | 5 |  |
| `0xebab0` | Rede/mapa | `!CNO` | 7 | `!CNÃO` | 5 |  |
| `0xebacc` | Rede/mapa | `!cFFFFFFReturn town set:!c00FF00%s` | 35 | `!cFFFFFFRetorno definido:!c00FF00%s` | 35 |  |
| `0xebb14` | Rede/mapa | `!CPrius Sea` | 11 | `!CMar Prius` | 11 |  |
| `0xebe74` | Rede/mapa | `!C!cFFFF00* Landmark *!N` | 255 | `!C!cFFFF00* Marco *!N` | 21 |  |
| `0xebf74` | Rede/mapa | `North` | 5 | `Norte` | 5 |  |
| `0xebf7a` | Rede/mapa | `East` | 5 | `Leste` | 5 |  |
| `0xebf80` | Rede/mapa | `South` | 5 | `Sul` | 3 |  |
| `0xebf86` | Rede/mapa | `West` | 5 | `Oeste` | 5 |  |
| `0xec027` | Rede/loja/correio | `PvP group` | 16 | `Grupo PvP` | 9 |  |
| `0xec078` | Rede/loja/correio | `Connecting` | 11 | `Conectando` | 10 | ptr 0xfbf90,0xfbf9c |
| `0xec084` | Rede/loja/correio | `Uploading Data` | 15 | `Enviando dados` | 14 | ptr 0xfbf94 |
| `0xec094` | Rede/loja/correio | `Restoring Data` | 15 | `Baixando dados` | 14 | ptr 0xfbf98 |
| `0xec0bc` | Rede/loja/correio | `!CRanking` | 11 | `!CRanking` | 9 | igual ao EN, sem patch; ptr 0x1019fc |
| `0xec0c8` | Rede/loja/correio | `!CCharacter Backup` | 19 | `!CEnviar personagem` | 19 | ptr 0x101a00 |
| `0xec0dc` | Rede/loja/correio | `!CCharacter Restore` | 19 | `!CBaixar personagem` | 19 | ptr 0x101a04 |
| `0xec0f0` | Rede/loja/correio | `!CRegister Group` | 19 | `!CRegistrar grupo` | 17 | ptr 0x101a08 |
| `0xec13c` | Rede/loja/correio | `Network` | 7 | `Rede` | 4 |  |
| `0xec15c` | Rede/loja/correio | `Ranking` | 7 | `Ranking` | 7 | igual ao EN, sem patch |
| `0xec1a0` | Rede/loja/correio | `No PvP record exists.` | 23 | `Não há registro de PvP.` | 23 |  |
| `0xec234` | Rede/loja/correio | `Help` | 7 | `Ajuda` | 5 |  |
| `0xec244` | Rede/loja/correio | `Option` | 7 | `Opções` | 6 |  |
| `0xec268` | Rede/loja/correio | `!C%d-%d-%d %02d:%02d!NPlay Time:%dHR %dMIN!N%s(Level%d)` | 55 | `!C%d-%d-%d %02d:%02d!NTempo:%dH %dMIN!N%s(Nível %d)` | 51 |  |
| `0xec314` | Rede/loja/correio | `!CEMPTY` | 7 | `!CVAZIO` | 7 |  |
| `0xec31c` | Rede/loja/correio | `!C!cFF2F2FWould you like to exit the game?` | 43 | `!C!cFF2F2FDeseja sair do jogo?` | 30 |  |
| `0xec41d` | Rede/loja/correio | `Equip` | 12 | `Equipar` | 7 |  |
| `0xec42a` | Rede/loja/correio | `Disarm` | 12 | `Desequipar` | 10 |  |
| `0xec437` | Rede/loja/correio | `Use` | 12 | `Usar` | 4 |  |
| `0xec444` | Rede/loja/correio | `Dispose` | 12 | `Descartar` | 9 |  |
| `0xec451` | Rede/loja/correio | `Quick Slot` | 12 | `Slot rápido` | 11 |  |
| `0xec45e` | Rede/loja/correio | `Disable Slot` | 12 | `Liberar slot` | 12 |  |
| `0xec46b` | Rede/loja/correio | `Analyze` | 12 | `Examinar` | 8 |  |
| `0xec478` | Rede/loja/correio | `Repair` | 15 | `Reparar` | 7 |  |
| `0xec4c8` | Rede/loja/correio | `Weapon` | 7 | `Arma` | 4 | ptr 0xfbfb4 |
| `0xec4d0` | Rede/loja/correio | `Armor` | 7 | `Armadura` | 8 | **não cabe** — relocação/espaço do par coreano; ptr 0xfbfb8 |
| `0xec4d8` | Rede/loja/correio | `Ingredient` | 11 | `Ingred.` | 7 | ptr 0xfbfbc |
| `0xec4e4` | Rede/loja/correio | `Other` | 7 | `Outro` | 5 | ptr 0xfbfc0 |
| `0xec520` | Rede/loja/correio | `Cost` | 7 | `Custo` | 5 |  |
| `0xec530` | Rede/loja/correio | `!C!cFFFF00%dGold` | 19 | `!C!cFFFF00%d ouro` | 17 |  |
| `0xec558` | Rede/loja/correio | `O K` | 3 | `O K` | 3 | igual ao EN, sem patch |
| `0xec564` | Rede/loja/correio | `Remove` | 7 | `Remover` | 7 |  |
| `0xec574` | Rede/loja/correio | `Add` | 3 | `Por` | 3 |  |
| `0xec7fc` | Rede/loja/correio | `!N!cFFFF00%d Gold` | 19 | `!N!cFFFF00%d ouro` | 17 |  |
| `0xec920` | Rede/loja/correio | `!CSend Letter` | 15 | `!CEnviar carta` | 14 | ptr 0xfbfd4 |
| `0xec930` | Rede/loja/correio | `!CRead Letter` | 15 | `!CLer carta` | 11 | ptr 0xfbfd8 |
| `0xec940` | Rede/loja/correio | `!CBuy Item` | 11 | `!CComprar` | 9 | ptr 0xfbfdc |
| `0xec9f0` | Rede/loja/correio | `!cFFFF00[Opponent]` | 19 | `!cFFFF00[Oponente]` | 18 |  |
| `0xeca04` | Rede/loja/correio | `!c00ff00[Search]` | 19 | `!c00ff00[Buscar]` | 16 |  |
| `0xeca48` | Rede/loja/correio | `!CNetwork` | 11 | `!CRede` | 6 |  |
| `0xeca60` | Rede/loja/correio | `!c80FF00Select item to buy.` | 27 | `!c80FF00Selecione o item.` | 25 |  |
| `0xecab0` | Rede/loja/correio | `Close` | 7 | `Fechar` | 6 |  |
| `0xecadc` | Rede/loja/correio | `!cFF2F2FCan't send quest item.` | 31 | `!cFF2F2FItem de missão não vai` | 30 |  |
| `0xecb28` | Rede/loja/correio | `!cFF2F2FCan't send Special item` | 31 | `!cFF2F2FItem especial não vai` | 29 |  |
| `0xecb74` | Rede/loja/correio | `!cFF2F2FOnly refined item can be sent.` | 39 | `!cFF2F2FSó item refinado é enviável` | 35 |  |
| `0xecbc8` | Rede/loja/correio | `!cFF2F2FSend refined item using the \"Send Refined Item\" menu` | 63 | `!cFF2F2FEnvie pelo menu \"Enviar item refinado\"` | 46 |  |
| `0xecc48` | Rede/loja/correio | `!C!c80FF00Select item to gift.` | 31 | `!C!c80FF00Selecione o presente.` | 31 |  |
| `0xecc90` | Rede/loja/correio | `!cFF2F2FSelect refined item.` | 31 | `!cFF2F2FSelecione item refinado` | 31 |  |
| `0xeccd4` | Rede/loja/correio | `Send` | 7 | `Enviar` | 6 |  |
| `0xecce8` | Rede/loja/correio | `!cFFFFFFSearch PvP ID` | 23 | `!cFFFFFFBuscar ID PvP` | 21 |  |
| `0xecd18` | Rede/loja/correio | `!C!cFFFFFFOK` | 15 | `!C!cFFFFFFOK` | 12 | igual ao EN, sem patch |
| `0xecd38` | Rede/loja/correio | `!C!cFFFFFFCancel` | 19 | `!C!cFFFFFFCancelar` | 18 |  |
| `0xed067` | Missões/recompensas | `\n!C!NReturn to Main Menu` | 24 | `\n!C!NVoltar ao menu` | 19 |  |
| `0xed178` | Missões/recompensas | `Experience %d!N` | 15 | `EXP %d!N` | 8 |  |
| `0xed194` | Missões/recompensas | `Reward %d!N` | 11 | `Prêmio %d!N` | 11 |  |
| `0xed1ac` | Missões/recompensas | `Skill Point %d` | 15 | `Pontos hab. %d` | 14 |  |
| `0xed1cc` | Missões/recompensas | `%s!N %s Acquired` | 19 | `%s!N %s obtido` | 14 |  |
| `0xed1f4` | Missões/recompensas | `!c%sExamine %s!N` | 19 | `!c%sExaminar %s!N` | 17 |  |
| `0xed21c` | Missões/recompensas | `!c%sMove to %s!N` | 19 | `!c%sIr para %s!N` | 16 |  |
| `0xed258` | Missões/recompensas | `Hunt` | 7 | `Caçar` | 5 |  |
| `0xed260` | Missões/recompensas | `Slay` | 7 | `Matar` | 5 |  |
| `0xed290` | Missões/recompensas | `!c%sCollect: %s %d/%d!N` | 23 | `!c%sColetar: %s %d/%d!N` | 23 |  |
| `0xed2d0` | Missões/recompensas | `Examine` | 7 | `Examinar` | 8 | **não cabe** — relocação/espaço do par coreano |
| `0xed2fc` | Missões/recompensas | ` !c%sConnect to network !N` | 27 | ` !c%sConectar à rede !N` | 23 |  |
| `0xed330` | Missões/recompensas | `Talk to` | 7 | `Falar:` | 6 |  |
| `0xed37c` | Missões/recompensas | `!cFFFF00[%s] quest completed.` | 31 | `!cFFFF00[%s] missão concluída.` | 30 |  |
| `0xed3c4` | Missões/recompensas | `!cFF0000[%s] quest cancelled` | 31 | `!cFF0000[%s] missão cancelada` | 29 |  |
| `0xed40c` | Missões/recompensas | `[%s] quest started.` | 19 | `[%s] missão começou` | 19 |  |
| `0xed44c` | Missões/recompensas | `Select Item` | 11 | `Selecione` | 9 |  |
| `0xed468` | Missões/recompensas | `Supplement` | 11 | `Suplemento` | 10 |  |
| `0xed480` | Missões/recompensas | `Refine` | 7 | `Refinar` | 7 |  |
| `0xed4dc` | Missões/recompensas | `Number` | 7 | `Número` | 6 | ptr 0x101a38 |
| `0xed4e4` | Missões/recompensas | `Emoticon` | 11 | `Emoticon` | 8 | igual ao EN, sem patch; ptr 0x101a3c |
| `0xed4f0` | Missões/recompensas | `Shadow` | 7 | `Sombra` | 6 | ptr 0x101a40 |
| `0xed4f8` | Missões/recompensas | `Fairy` | 7 | `Fada` | 4 | ptr 0x101a44 |
| `0xed508` | Missões/recompensas | `Frog` | 7 | `Sapo` | 4 | ptr 0x101a4c |
| `0xed5c0` | Missões/recompensas | `Cloud` | 7 | `Nuvem` | 5 | ptr 0x101a80 |
| `0xed6a8` | Missões/recompensas | `Title` | 7 | `Título` | 6 | ptr 0x101acc |
| `0xed767` | Categorias/atributos | `Gun` | 10 | `Arma` | 4 |  |
| `0xed772` | Categorias/atributos | `Armlet` | 10 | `Braçadeira` | 10 |  |
| `0xed77d` | Categorias/atributos | `Glove` | 10 | `Luvas` | 5 |  |
| `0xed788` | Categorias/atributos | `Sub Weapon` | 11 | `Arma sec.` | 9 |  |
| `0xed7c4` | Categorias/atributos | `Weapon` | 10 | `Arma` | 4 |  |
| `0xed7cf` | Categorias/atributos | `Helmet` | 10 | `Elmo` | 4 |  |
| `0xed7da` | Categorias/atributos | `Armor` | 10 | `Armadura` | 8 |  |
| `0xed7e5` | Categorias/atributos | `Glove` | 10 | `Luvas` | 5 |  |
| `0xed7f0` | Categorias/atributos | `Shoe` | 10 | `Botas` | 5 |  |
| `0xed7fb` | Categorias/atributos | `Sub Weapon` | 10 | `Arma sec.` | 9 |  |
| `0xed806` | Categorias/atributos | `Necklace` | 10 | `Colar` | 5 |  |
| `0xed811` | Categorias/atributos | `Cape` | 10 | `Capa` | 4 |  |
| `0xed81c` | Categorias/atributos | `Ring` | 10 | `Anel` | 4 |  |
| `0xed827` | Categorias/atributos | `Amulet` | 10 | `Amuleto` | 7 |  |
| `0xed832` | Categorias/atributos | `Misc` | 10 | `Diversos` | 8 |  |
| `0xed83d` | Categorias/atributos | `Material` | 10 | `Material` | 8 | igual ao EN, sem patch |
| `0xed848` | Categorias/atributos | `Gem` | 11 | `Gema` | 4 |  |
| `0xed8cc` | Categorias/atributos | `Potion` | 15 | `Poção` | 5 |  |
| `0xed8dc` | Categorias/atributos | `Food` | 15 | `Comida` | 6 |  |
| `0xed8ec` | Categorias/atributos | `Supplement` | 15 | `Suplemento` | 10 |  |
| `0xed8fc` | Categorias/atributos | `Teleport Scroll` | 15 | `Perg. teleporte` | 15 |  |
| `0xed90c` | Categorias/atributos | `Other Equipment` | 15 | `Outro equipam.` | 14 |  |
| `0xed91c` | Categorias/atributos | `Ingredient` | 15 | `Ingred.` | 7 |  |
| `0xed964` | Categorias/atributos | `Special 1` | 14 | `Especial 1` | 10 |  |
| `0xed973` | Categorias/atributos | `Special 2` | 14 | `Especial 2` | 10 |  |
| `0xed982` | Categorias/atributos | `Special 3` | 14 | `Especial 3` | 10 |  |
| `0xed991` | Categorias/atributos | `Set Items` | 14 | `Conjuntos` | 9 |  |
| `0xed9c4` | Categorias/atributos | `Healing Potion` | 15 | `Poção de cura` | 13 |  |
| `0xed9e4` | Categorias/atributos | `!C!cFFFF00Price:%dGold` | 23 | `!C!cFFFF00Preço:%d ouro` | 23 |  |
| `0xeda20` | Categorias/atributos | `Attack` | 7 | `Ataque` | 6 | ptr 0xfc018 |
| `0xeda28` | Categorias/atributos | `Defense` | 7 | `Defesa` | 6 | ptr 0xfc01c |
| `0xeda30` | Categorias/atributos | `Magic Resistance` | 19 | `Resistência mágica` | 18 | ptr 0xfc020 |
| `0xeda44` | Categorias/atributos | `Confusion` | 11 | `Confusão` | 8 | ptr 0xfc024 |
| `0xeda50` | Categorias/atributos | `Slow` | 7 | `Lento` | 5 | ptr 0xfc028 |
| `0xeda58` | Categorias/atributos | `Stun` | 7 | `Atordoar` | 8 | **não cabe** — relocação/espaço do par coreano; ptr 0xfc02c |
| `0xeda60` | Categorias/atributos | `Paralysis` | 11 | `Paralisia` | 9 | ptr 0xfc030 |
| `0xeda6c` | Categorias/atributos | `Bleeding` | 11 | `Sangramento` | 11 | ptr 0xfc034 |
| `0xeda78` | Categorias/atributos | `Addiction` | 11 | `Vício` | 5 | ptr 0xfc038 |
| `0xeda84` | Categorias/atributos | `Protection` | 11 | `Proteção` | 8 | ptr 0xfc03c |
| `0xeda90` | Categorias/atributos | `SP Defense` | 11 | `Defesa SP` | 9 | ptr 0xfc040 |
| `0xeda9c` | Categorias/atributos | `HP Skill` | 11 | `Hab. HP` | 7 | ptr 0xfc044 |
| `0xedaa8` | Categorias/atributos | `Dec Attack/Inc Defense` | 23 | `-Ataque/+Defesa` | 15 | ptr 0xfc048 |
| `0xedac0` | Categorias/atributos | `Inc Attack/Dec Defense` | 23 | `+Ataque/-Defesa` | 15 | ptr 0xfc04c |
| `0xedad8` | Categorias/atributos | `Inc Critical/Dec Defense` | 27 | `+Crítico/-Defesa` | 16 | ptr 0xfc050 |
| `0xedaf4` | Categorias/atributos | `Inc Critical/Inc Attack` | 23 | `+Crítico/+Ataque` | 16 | ptr 0xfc054 |
| `0xedb0c` | Categorias/atributos | `SP Usage` | 11 | `Uso de SP` | 9 | ptr 0xfc058 |
| `0xedb18` | Categorias/atributos | `Cool Time` | 11 | `Recarga` | 7 | ptr 0xfc05c |
| `0xedb24` | Categorias/atributos | `Inc Attack/Inc Defense` | 23 | `+Ataque/+Defesa` | 15 | ptr 0xfc060 |
| `0xedb3c` | Categorias/atributos | `Evade` | 7 | `Evasão` | 6 | ptr 0xfc064 |
| `0xedb44` | Categorias/atributos | `Counter attack` | 15 | `Contra-ataque` | 13 | ptr 0xfc068 |
| `0xedb54` | Categorias/atributos | `Limited Attack` | 15 | `Ataque limitado` | 15 | ptr 0xfc06c |
| `0xedb64` | Categorias/atributos | `Immunity` | 11 | `Imunidade` | 9 | ptr 0xfc070 |
| `0xedb70` | Categorias/atributos | `Cloak` | 7 | `Manto` | 5 | ptr 0xfc074 |
| `0xedb78` | Categorias/atributos | `Complete Cloak` | 15 | `Manto completo` | 14 | ptr 0xfc078 |
| `0xedb88` | Categorias/atributos | `HP Restore` | 11 | `Recup. HP` | 9 | ptr 0xfc07c |
| `0xedb94` | Categorias/atributos | `Movement Speed` | 15 | `Vel. movimento` | 14 | ptr 0xfc080 |
| `0xedba4` | Categorias/atributos | `Mutation` | 11 | `Mutação` | 7 | ptr 0xfc084 |
| `0xedd18` | Categorias/atributos | `Final Damage/HP` | 15 | `Dano final/HP` | 13 | ptr 0xfc110 |
| `0xedd34` | Categorias/atributos | `SP Restore/SP` | 15 | `Recup. SP/SP` | 12 | ptr 0xfc118 |
| `0xedd50` | Categorias/atributos | `Physical Defense` | 19 | `Defesa física` | 13 | ptr 0xfc120 |
| `0xedd64` | Categorias/atributos | `Attack` | 7 | `Ataque` | 6 | ptr 0xfc124 |
| `0xedd6c` | Categorias/atributos | `Defense` | 7 | `Defesa` | 6 | ptr 0xfc128 |
| `0xedd74` | Categorias/atributos | `Magic Attack` | 15 | `Ataque mágico` | 13 | ptr 0xfc12c |
| `0xedd84` | Categorias/atributos | `Magic Defense` | 15 | `Defesa mágica` | 13 | ptr 0xfc130 |
| `0xedd94` | Categorias/atributos | `Accruracy` | 11 | `Precisão` | 8 | ptr 0xfc134 |
| `0xedda0` | Categorias/atributos | `Evade` | 7 | `Evasão` | 6 | ptr 0xfc138 |
| `0xedda8` | Categorias/atributos | `Critical Attack Chance` | 23 | `Chance de crítico` | 17 | ptr 0xfc13c |
| `0xeddc0` | Categorias/atributos | `Knock Down` | 11 | `Derrubar` | 8 | ptr 0xfc140 |
| `0xeddcc` | Categorias/atributos | `Increased Gold` | 15 | `Mais ouro` | 9 | ptr 0xfc144 |
| `0xedddc` | Categorias/atributos | `Increased EXP` | 15 | `Mais EXP` | 8 | ptr 0xfc148 |
| `0xeddec` | Categorias/atributos | `Knock Down Distance` | 19 | `Dist. derrubar` | 14 | ptr 0xfc14c |
| `0xede00` | Categorias/atributos | `Knock Up` | 11 | `Levantar` | 8 | ptr 0xfc150 |
| `0xede0c` | Categorias/atributos | `Critical Attack` | 15 | `Ataque crítico` | 14 | ptr 0xfc154 |
| `0xede1c` | Categorias/atributos | `Temptation` | 11 | `Tentação` | 8 | ptr 0xfc158 |
| `0xede28` | Categorias/atributos | `Summon` | 7 | `Invocar` | 7 | ptr 0xfc15c |
| `0xede30` | Categorias/atributos | `Projectile` | 11 | `Projétil` | 8 | ptr 0xfc160 |
| `0xede3c` | Categorias/atributos | `SP Convert` | 11 | `Converte SP` | 11 | ptr 0xfc164 |
| `0xede48` | Categorias/atributos | `HP Restore` | 11 | `Recup. HP` | 9 | ptr 0xfc168 |
| `0xedfac` | Categorias/atributos | `Next Level` | 11 | `Próx. nível` | 11 |  |
| `0xedfd8` | Categorias/atributos | `Additional Damage` | 19 | `Dano adicional` | 14 |  |
| `0xedff8` | Categorias/atributos | `Continuous Damage(%d%s)` | 23 | `Dano contínuo(%d%s)` | 19 |  |
| `0xee0d0` | Atributos (status) | `Strength` | 11 | `Força` | 5 | ptr 0xfc1e0 |
| `0xee0dc` | Atributos (status) | `Agility` | 7 | `Agilidade` | 9 | **não cabe** — relocação/espaço do par coreano; ptr 0xfc1e4 |
| `0xee0e4` | Atributos (status) | `Health` | 7 | `Saúde` | 5 | ptr 0xfc1e8 |
| `0xee0ec` | Atributos (status) | `Stamina` | 7 | `Vigor` | 5 | ptr 0xfc1ec |
| `0xee0f4` | Atributos (status) | `Attack` | 7 | `Ataque` | 6 | ptr 0xfc1f0 |
| `0xee0fc` | Atributos (status) | `Defense` | 7 | `Defesa` | 6 | ptr 0xfc1f4 |
| `0xee104` | Atributos (status) | `Accuracy` | 11 | `Precisão` | 8 | ptr 0xfc1f8 |
| `0xee110` | Atributos (status) | `Evade` | 7 | `Evasão` | 6 | ptr 0xfc1fc |
| `0xee118` | Atributos (status) | `Critical` | 11 | `Crítico` | 7 | ptr 0xfc200 |
| `0xee124` | Atributos (status) | `Flame Attack` | 15 | `Ataque de fogo` | 14 | ptr 0xfc204 |
| `0xee134` | Atributos (status) | `Frost Attack` | 15 | `Ataque de gelo` | 14 | ptr 0xfc208 |
| `0xee144` | Atributos (status) | `Holy Attack` | 11 | `Atq.sagrado` | 11 | ptr 0xfc20c |
| `0xee150` | Atributos (status) | `Aphotic Attack` | 15 | `Ataque sombrio` | 14 | ptr 0xfc210 |
| `0xee160` | Atributos (status) | `Flame Resist` | 15 | `Resist. fogo` | 12 | ptr 0xfc214 |
| `0xee170` | Atributos (status) | `Frost Resist` | 15 | `Resist. gelo` | 12 | ptr 0xfc218 |
| `0xee180` | Atributos (status) | `Holy Resist` | 11 | `Res.sagrada` | 11 | ptr 0xfc21c |
| `0xee18c` | Atributos (status) | `Aphotic Resist` | 15 | `Resist. sombria` | 15 | ptr 0xfc220 |
| `0xee19c` | Atributos (status) | `Final Damage` | 15 | `Dano final` | 10 | ptr 0xfc224 |
| `0xee1ac` | Atributos (status) | `Critical Damage` | 15 | `Dano crítico` | 12 | ptr 0xfc228 |
| `0xee1bc` | Atributos (status) | `SP Usage` | 11 | `Uso de SP` | 9 | ptr 0xfc22c |
| `0xee1c8` | Atributos (status) | `Max HP` | 7 | `HP máx.` | 7 | ptr 0xfc230 |
| `0xee1d0` | Atributos (status) | `Max SP` | 7 | `SP máx.` | 7 | ptr 0xfc234 |
| `0xee1d8` | Atributos (status) | `HP Restore` | 11 | `Recup. HP` | 9 | ptr 0xfc238 |
| `0xee1e4` | Atributos (status) | `SP Restore` | 11 | `Recup. SP` | 9 | ptr 0xfc23c |
| `0xee1f0` | Atributos (status) | `Hunger Restore` | 15 | `Recup. fome` | 11 | ptr 0xfc240 |
| `0xee200` | Atributos (status) | `Critical Evade` | 15 | `Evasão crítica` | 14 | ptr 0xfc244 |
| `0xee210` | Atributos (status) | `Cool time` | 11 | `Recarga` | 7 | ptr 0xfc248 |
| `0xee21c` | Atributos (status) | `HP Absorb` | 11 | `Absorção HP` | 11 | ptr 0xfc24c |
| `0xee228` | Atributos (status) | `SP Absorb` | 11 | `Absorção SP` | 11 | ptr 0xfc250 |
| `0xee234` | Atributos (status) | `Counter Attack` | 15 | `Contra-ataque` | 13 | ptr 0xfc254 |
| `0xee244` | Atributos (status) | `Knock Down` | 11 | `Derrubar` | 8 | ptr 0xfc258 |
| `0xee250` | Atributos (status) | `Movement Speed` | 15 | `Vel. movimento` | 14 | ptr 0xfc25c |
| `0xee260` | Atributos (status) | `Item Drop` | 11 | `Mais drops` | 10 | ptr 0xfc260 |
| `0xee26c` | Atributos (status) | `Increased Gold` | 15 | `Mais ouro` | 9 | ptr 0xfc264 |
| `0xee3d0` | Atributos (status) | `Attack` | 7 | `Ataque` | 6 | ptr 0xfc2f0 |
| `0xee3d8` | Atributos (status) | `Defense` | 7 | `Defesa` | 6 | ptr 0xfc2f4 |
| `0xee3e0` | Atributos (status) | `Evade` | 7 | `Evasão` | 6 | ptr 0xfc2f8 |
| `0xee3e8` | Atributos (status) | `Critical` | 11 | `Crítico` | 7 | ptr 0xfc2fc |
| `0xee3f4` | Atributos (status) | `Critical evade` | 15 | `Evasão crítica` | 14 | ptr 0xfc300 |
| `0xee404` | Atributos (status) | `Accuracy` | 11 | `Precisão` | 8 | ptr 0xfc304 |
| `0xee410` | Atributos (status) | `Max HP` | 7 | `HP máx.` | 7 | ptr 0xfc308 |
| `0xee418` | Atributos (status) | `Max SP` | 7 | `SP máx.` | 7 | ptr 0xfc30c |
| `0xee420` | Atributos (status) | `Total damage` | 15 | `Dano total` | 10 | ptr 0xfc310 |
| `0xee430` | Atributos (status) | `Recover SP` | 11 | `Recupera SP` | 11 | ptr 0xfc314 |
| `0xee4b0` | Atributos (status) | `Weight` | 7 | `Peso` | 4 |  |
| `0xee502` | Sistema/opções/ajuda | `Option` | 9 | `Opções` | 6 |  |
| `0xee50c` | Sistema/opções/ajuda | `Help` | 9 | `Ajuda` | 5 |  |
| `0xee514` | Sistema/opções/ajuda | `D-pad` | 9 | `D-pad` | 5 | igual ao EN, sem patch |
| `0xee520` | Sistema/opções/ajuda | `Main Menu` | 11 | `Menu` | 4 |  |
| `0xee52c` | Sistema/opções/ajuda | `Low` | 4 | `Mín.` | 4 |  |
| `0xee531` | Sistema/opções/ajuda | `Med` | 4 | `Méd.` | 4 |  |
| `0xee536` | Sistema/opções/ajuda | `High` | 5 | `Máx.` | 4 |  |
| `0xee548` | Sistema/opções/ajuda | `KOR` | 3 | `KOR` | 3 | igual ao EN, sem patch |
| `0xee54c` | Sistema/opções/ajuda | `ENG` | 3 | `POR` | 3 |  |
| `0xee550` | Sistema/opções/ajuda | `ON` | 4 | `ON` | 2 | igual ao EN, sem patch |
| `0xee554` | Sistema/opções/ajuda | `OFF` | 3 | `OFF` | 3 | igual ao EN, sem patch |
| `0xee558` | Sistema/opções/ajuda | `Sound` | 9 | `Som` | 3 |  |
| `0xee562` | Sistema/opções/ajuda | `Vibration` | 9 | `Vibração` | 8 |  |
| `0xee56c` | Sistema/opções/ajuda | `Quality` | 9 | `Qualidade` | 9 |  |
| `0xee576` | Sistema/opções/ajuda | `Speed` | 9 | `Rapidez` | 7 |  |
| `0xee58a` | Sistema/opções/ajuda | `Auto Save` | 9 | `Salv.Auto` | 9 |  |
| `0xee5cc` | Sistema/opções/ajuda | `Control method` | 16 | `Controles` | 9 |  |
| `0xee5dd` | Sistema/opções/ajuda | `Character` | 16 | `Personagem` | 10 |  |
| `0xee5ee` | Sistema/opções/ajuda | `Ability` | 16 | `Atributos` | 9 |  |
| `0xee5ff` | Sistema/opções/ajuda | `Status Info` | 16 | `Status` | 6 |  |
| `0xee610` | Sistema/opções/ajuda | `SKill` | 16 | `Habilidade` | 10 |  |
| `0xee621` | Sistema/opções/ajuda | `Item` | 16 | `Item` | 4 | igual ao EN, sem patch |
| `0xee632` | Sistema/opções/ajuda | `System` | 16 | `Sistema` | 7 |  |
| `0xee643` | Sistema/opções/ajuda | `Time change` | 16 | `Tempo` | 5 |  |
| `0xee654` | Sistema/opções/ajuda | `Food` | 16 | `Comida` | 6 |  |
| `0xee665` | Sistema/opções/ajuda | `Quest` | 16 | `Missão` | 6 |  |
| `0xee676` | Sistema/opções/ajuda | `Condition effect` | 16 | `Efeitos` | 7 |  |
| `0xee687` | Sistema/opções/ajuda | `Community` | 16 | `Comunidade` | 10 |  |
| `0xee698` | Sistema/opções/ajuda | `Contact` | 19 | `Contato` | 7 |  |
| `0xee73f` | Sistema/opções/ajuda | `D-pad` | 8 | `D-pad` | 5 | igual ao EN, sem patch |
| `0xee760` | Sistema/opções/ajuda | `!C!cFF2F2F[Abnormal save data]!N!L!cFFFF00Contact official website` | 67 | `!C!cFF2F2F[Dados salvos anormais]!N!L!cFFFF00Contate o site oficial` | 67 |  |
| `0xee85c` | Sistema/opções/ajuda | `!COFF` | 7 | `!COFF` | 5 | igual ao EN, sem patch |
| `0xee864` | Sistema/opções/ajuda | `!CON` | 7 | `!CON` | 4 | igual ao EN, sem patch |
| `0xee99c` | Sistema/opções/ajuda | `Connecting` | 11 | `Conectando` | 10 |  |
| `0x101990` | Título (.data) | `Continue` | 9 | `Continuar` | 9 |  |
| `0x10199a` | Título (.data) | `New Game` | 9 | `Novo Jogo` | 9 |  |
| `0x1019a4` | Título (.data) | `Option` | 9 | `Opções` | 6 |  |
| `0x1019ae` | Título (.data) | `Help` | 9 | `Ajuda` | 5 |  |
| `0x1019b8` | Título (.data) | `Network` | 11 | `Rede` | 4 |  |
| `0x101ae4` | Título (.data) | `Learn` | 12 | `Aprender` | 8 |  |
| `0x101af1` | Título (.data) | `Quick Slot` | 12 | `Slot rápido` | 11 |  |
| `0x101afe` | Título (.data) | `Disable Slot` | 13 | `Liberar slot` | 12 |  |

## Não cabem no lugar — relocação

| vaddr | EN | máx (B) | PT-BR desejado | PT (B) | referência |
|---|---|---:|---|---:|---|
| `0xea4e0` | `Combine` | 7 | `Combinar` | 8 | ptr 0xfbbdc |
| `0xea96c` | `Agility` | 7 | `Agilidade` | 9 | ptr 0xfbcd8 |
| `0xeb6d8` | `Hoe` | 3 | `Enxada` | 6 | sem ptr direto (stride/offset) |
| `0xec4d0` | `Armor` | 7 | `Armadura` | 8 | ptr 0xfbfb8 |
| `0xed2d0` | `Examine` | 7 | `Examinar` | 8 | sem ptr direto (stride/offset) |
| `0xeda58` | `Stun` | 7 | `Atordoar` | 8 | ptr 0xfc02c |
| `0xee0dc` | `Agility` | 7 | `Agilidade` | 9 | ptr 0xfc1e4 |

Opções, em ordem de preferência (inferências de implementação):

1. **Strings com ponteiro em tabela** (`Combine` 0xea4e0,
   `Agility` 0xea96c, `Armor` 0xec4d0, `Stun` 0xeda58): escrever o
   PT numa área livre do guest (ex.: região reservada no mapa de
   memória do wrapper) e patchar a entrada da tabela
   (`.data.rel.ro`, já relocada pelo loader — patchar depois das
   relocações, somando BASE ao novo endereço). Sem tocar no resto.
2. **Sem ponteiro direto** (`Hoe` 0xeb6d8, `Examine` 0xed2d0,
   `Agility` 0xee0dc — acessadas por base+offset/stride): ou
   encurtar (`Enxada`→`Pá` muda o item; `Examinar`→`Examin.`;
   `Agilidade`→`Agilid.`), ou estender sobre o par coreano
   seguinte movendo o NUL (sacrifica o KOR daquela string; só vale
   onde o par existe — `Hoe` é seguido de formato `%s%s %s`, não
   dá), ou achar o site que calcula o endereço e patchar o offset.
   Recomendação: aceitar a abreviação nestas 3 e manter o resto
   íntegro.

## Só em coreano (sem par EN)

Certificação de operadora (0xe5ea8–0xe6330, prefixo `[0x517216]`/
`[0xE1975F]` é cor — manter), página de informações (0xe97c0) e
espaço insuficiente (0xee7fc). No wrapper a certificação não
bloqueou a chegada ao título, então provavelmente nunca aparecem
(inferência); traduções prontas, todas cabendo no espaço, para
patchar junto por segurança:

| vaddr | máx (B) | PT-BR (latin1) |
|---|---:|---|
| `0xe5ea8` | 27 | `[0x517216]Falha de rede` |
| `0xe5ec4` | 27 | `[0x517216]ocorreu.` |
| `0xe5ee0` | 23 | `[0x517216]Obrigado.` |
| `0xe5ef8` | 31 | `[0x517216]Iniciando o jogo.` |
| `0xe5f18` | 31 | `[0x517216]Aceita receber SMS` |
| `0xe5f38` | 31 | `[0x517216]com benefícios da` |
| `0xe5f58` | 23 | `[0x517216]Gamevil?` |
| `0xe5f70` | 35 | `[0x517216]Certificação concluída.` |
| `0xe5f94` | 35 | `[0x517216]Falha na certificação.` |
| `0xe5fb8` | 23 | `[0xE1975F]Ao reabrir,` |
| `0xe5fd0` | 35 | `[0xE1975F]certificará novamente.` |
| `0xe5ff4` | 23 | `[0x517216][Contato]` |
| `0xe6024` | 31 | `[0x517216]Internet bloqueada.` |
| `0xe6044` | 31 | `[0x517216]Desbloqueie e` |
| `0xe6064` | 31 | `[0x517216]e tente novamente.` |
| `0xe6084` | 31 | `[0x517216]Área com roaming` |
| `0xe60a4` | 23 | `[0x517216]disponível.` |
| `0xe60bc` | 35 | `[0x517216]Área sem roaming de dados` |
| `0xe60e0` | 31 | `[0x517216]Já tentando conectar` |
| `0xe6100` | 23 | `[0x517216]à internet.` |
| `0xe6118` | 31 | `[0x517216]Modo avião ativado.` |
| `0xe6138` | 31 | `[0x517216]Desative o modo avião` |
| `0xe6158` | 31 | `[0x517216]Internet conectada.` |
| `0xe6190` | 31 | `[0x517216]Roaming bloqueado.` |
| `0xe61b0` | 27 | `[0x517216]Desbloqueie e` |
| `0xe61cc` | 27 | `[0x517216]tente novamente.` |
| `0xe6200` | 31 | `[0x517216]Falha de conexão(%d)` |
| `0xe6220` | 27 | `[0x517216]Contate o suporte` |
| `0xe623c` | 27 | `[0x517216]da Gamevil!` |
| `0xe6258` | 31 | `[0x517216]Sem certificação,` |
| `0xe6278` | 27 | `[0x517216]o jogo não` |
| `0xe6294` | 19 | `[0x517216]seguirá.` |
| `0xe62a8` | 23 | `[0xE1975F]Deseja sair` |
| `0xe62c0` | 23 | `[0xE1975F]do jogo?` |
| `0xe62d8` | 27 | `[0x517216]Certificando` |
| `0xe62f4` | 31 | `[0x517216]para abrir o jogo.` |
| `0xe6314` | 27 | `[0xE1975F](custo mínimo)` |
| `0xe6330` | 23 | `[0x517216]Conectando...` |
| `0xe97c0` | 427 | `!C!cF20000- Informações -!L!N!N!cFFFF00Não foi possível carregar os dados do jogo.!NFeche e abra novamente!!N!N!cFFFFFF* Verificações para abrir o jogo!N1.Confira se o chip USIM está inserido!N2.Desative o [modo avião], se estiver ativo!N3.O jogo não roda em [roaming internacional].!N!NSe o erro persistir após reabrir, contate o !cFFFF00suporte (1588-4263)!N!cFFFFFF.` |
| `0xee7fc` | 95 | `!C!cFF2F2F[Espaço insuficiente]!N!LPrecisa de %dKB livres.!NNecessário:%dKB!NLivre:%dKB` |

## classes.dex — nada a traduzir no nosso Java

2.664 strings no dex. As únicas voltadas ao jogador são os alertas
da licença LVL do Android Market ("The application was not
recognized by Android Market…", "Unauthorized User", "Network
Error", botões BUY/EXIT/RETRY…), que o nosso Java próprio não usa —
a verificação de licença original não foi recriada. O resto é log,
SQL, nomes de método/classe e constantes. Nenhum callback do guest
entrega texto para o Java exibir: os callbacks com String são
caminhos de asset/arquivo (`isAssetExist`, `readAssete`, `loadFile`,
`saveFile`) e respostas de `getVersion`/`getLanguage`/`getCountry`
(hoje "1.0.5"/"pt"/"BR" no `callJava`); `OnMessage`,
`showLoadingDialog`/`hideLoadingDialog`, `openUrl` etc. caem no
stub logado do wrapper. Se algum dia forem implementados, o texto
vem do guest (já coberto pela tabela acima) ou deve nascer em PT-BR
no nosso Java.

Fora do escopo, registrados: versão `1.0.2` em 0xee8f4 (exibida?
inferência), `FPS:%02d` em 0xe63b0 (debug), IP de servidor em
0xee900, grupos de letras do teclado IME (0xe9040…), modelos de
celular/carriers (0xe910c…), `CHARACTER_CLASS_*` (0xed098…,
analytics — inferência).

## Plano de patch (guest.cpp)

Aplicar em `guest::init`, depois de `loadElf` (relocações já
feitas) e antes de `JNI_OnLoad`, junto aos patches de largura e
fonte. Bytes latin1 com escapes `\xNN` para não depender da
codificação do fonte C++ (literais adjacentes `"\xe7" "a"` evitam que o escape hex engula o caractere seguinte):

```cpp
// Textos hardcoded PT-BR (docs/textos-hardcoded.md): patch no lugar,
// cada PT cabe no espaço EN+padding. Endereços = vaddr do ELF.
static const struct { uint32_t vaddr; const char* pt; } kTextPatches[] = {
    {0x0e95e4, "!C!cFFFFFFSIM"},
    {0x0e95f4, "!C!cFFFFFFN\xc3O"},
    {0x0e996c, "!c00FFFFMeu celular. %s"},
    {0x0ea084, "!cFF2F2FO arquivo salvo n\xe3o p\xf4" "de ser carregado. Inicie um novo jogo"},
    {0x0ea30c, "Equipar"},
    {0x0ea318, "Habilidade"},
    {0x0ea324, "Fada"},
    {0x0ea330, "Miss\xe3o"},
    {0x0ea33c, "Sistema"},
    {0x0ea348, "Loja"},
    {0x0ea354, "Combinar"},
    {0x0ea360, "Refinar"},
    {0x0ea36c, "Rede"},
    {0x0ea378, "Oponente"},
    {0x0ea390, "Oponente"},
    {0x0ea48c, "Definir cidade destino"},
    {0x0ea4a4, "Viajar p/ cidades"},
    {0x0ea4d8, "Reparar"},
    {0x0ea4e8, "Refinar"},
    {0x0ea588, "!C!cFFFFFFInfo PvP"},
    {0x0ea5b0, "!C!cFFFFFFNv.!NAtaque!NDefesa"},
    {0x0ea5f0, "!C!cFFFFFFJogar"},
    {0x0ea620, "!C!c000000SIM"},
    {0x0ea640, "!C!c000000N\xc3O"},
    {0x0ea688, "O mapa n\xe3o pode ser visto daqui"},
    {0x0ea7d0, "Arma"},
    {0x0ea7db, "Elmo"},
    {0x0ea7e6, "Armadura"},
    {0x0ea7f1, "Luvas"},
    {0x0ea7fc, "Botas"},
    {0x0ea807, "Arma sec."},
    {0x0ea812, "Colar"},
    {0x0ea81d, "Capa"},
    {0x0ea828, "Anel"},
    {0x0ea833, "Amuleto"},
    {0x0ea83e, "Diversos"},
    {0x0ea854, "Gema"},
    {0x0ea960, "For\xe7" "a"},
    {0x0ea974, "Sa\xfa" "de"},
    {0x0ea97c, "Vigor"},
    {0x0ea984, "Ataque"},
    {0x0ea98c, "Defesa"},
    {0x0ea994, "Precis\xe3o"},
    {0x0ea9a0, "Evas\xe3o"},
    {0x0ea9a8, "Cr\xedtico"},
    {0x0ea9b4, "Ataque de fogo"},
    {0x0ea9c4, "Ataque de gelo"},
    {0x0ea9d4, "Atq.sagrado"},
    {0x0ea9e0, "Ataque sombrio"},
    {0x0ea9f0, "Resist. fogo"},
    {0x0eaa00, "Resist. gelo"},
    {0x0eaa10, "Res.sagrada"},
    {0x0eaa1c, "Resist. sombria"},
    {0x0eaa2c, "Dano final"},
    {0x0eaa3c, "Dano cr\xedtico"},
    {0x0eaa4c, "Uso de SP"},
    {0x0eaa58, "HP m\xe1x."},
    {0x0eaa60, "SP m\xe1x."},
    {0x0eaa68, "Recup. HP"},
    {0x0eaa74, "Recup. SP"},
    {0x0eaa80, "Recup. fome"},
    {0x0eaa90, "Evas\xe3o cr\xedtica"},
    {0x0eaaa0, "Recarga"},
    {0x0eaaac, "Absor\xe7\xe3o HP"},
    {0x0eaab8, "Absor\xe7\xe3o SP"},
    {0x0eaac4, "Contra-ataque"},
    {0x0eaad4, "Derrubar"},
    {0x0eaae0, "Vel. movimento"},
    {0x0eaaf0, "Mais drops"},
    {0x0eaafc, "Mais ouro"},
    {0x0eac60, "%s %d ativo"},
    {0x0eac70, "%s %d%s ativo"},
    {0x0eacc4, "N\xedvel necess\xe1rio %d"},
    {0x0eacf0, "Conj.%s"},
    {0x0ead5c, "%s!cFFFFFF/Peso %d"},
    {0x0ead88, "!c31E0C1Retorno:%s"},
    {0x0eadb4, "!cFF6EEDRetorno:n\xe3o definido"},
    {0x0eae00, "Durabilidade %d/%d"},
    {0x0eae38, "M\xe1gico"},
    {0x0eae40, "Raro"},
    {0x0eae48, "\xc9pico"},
    {0x0eae50, "\xdanico"},
    {0x0eaf08, "Arma"},
    {0x0eaf13, "Elmo"},
    {0x0eaf1e, "Armadura"},
    {0x0eaf29, "Luvas"},
    {0x0eaf34, "Botas"},
    {0x0eaf3f, "Arma sec."},
    {0x0eaf4a, "Colar"},
    {0x0eaf55, "Capa"},
    {0x0eaf60, "Anel"},
    {0x0eaf6b, "Amuleto"},
    {0x0eaf76, "Diversos"},
    {0x0eaf8c, "Gema"},
    {0x0eb010, "Equipam."},
    {0x0eb01b, "Acess\xf3rio"},
    {0x0eb026, "Diversos"},
    {0x0eb031, "Ingred."},
    {0x0eb058, "Mover"},
    {0x0eb065, "Equipar"},
    {0x0eb072, "Desequipar"},
    {0x0eb07f, "Usar"},
    {0x0eb08c, "Descartar"},
    {0x0eb099, "Slot r\xe1pido"},
    {0x0eb0a6, "Liberar slot"},
    {0x0eb0b3, "Examinar"},
    {0x0eb0c0, "Reparar"},
    {0x0eb110, "Refinando  "},
    {0x0eb11c, "Refinando. "},
    {0x0eb128, "Refinando.."},
    {0x0eb140, "Refino conclu\xed" "do"},
    {0x0eb190, "Combinando   "},
    {0x0eb1a0, "Combinando.  "},
    {0x0eb1b0, "Combinando.. "},
    {0x0eb1d0, "Combina\xe7\xe3o pronta"},
    {0x0eb220, "Examinando   "},
    {0x0eb230, "Examinando.  "},
    {0x0eb240, "Examinando.. "},
    {0x0eb260, "Exame conclu\xed" "do"},
    {0x0eb274, "\xc9 um equipamento \xfatil"},
    {0x0eb290, "\xc9 um equipamento \xfatil"},
    {0x0eb2ac, "\xc9 um equipamento \xfatil"},
    {0x0eb2c8, "\xc9 um equipamento \xfatil"},
    {0x0eb2e4, "\xc9 um equipamento \xfatil"},
    {0x0eb300, "\xc9 um equipamento \xfatil"},
    {0x0eb31c, "\xc9 um equipamento \xfatil"},
    {0x0eb338, "\xc9 um equipamento \xfatil?"},
    {0x0eb420, "!C!cFFFF00Selecione o item."},
    {0x0eb5c8, "Arma"},
    {0x0eb5d3, "Elmo"},
    {0x0eb5de, "Armadura"},
    {0x0eb5e9, "Luvas"},
    {0x0eb5f4, "Botas"},
    {0x0eb5ff, "Arma sec."},
    {0x0eb60a, "Colar"},
    {0x0eb615, "Capa"},
    {0x0eb620, "Anel"},
    {0x0eb62b, "Amuleto"},
    {0x0eb636, "Diversos"},
    {0x0eb64c, "Gema"},
    {0x0eb673, "Armadura"},
    {0x0eb67e, "Ingred."},
    {0x0eb689, "Outro"},
    {0x0eb6e4, "!cFFFFFFRestaurado com sucesso."},
    {0x0eb724, "!cFF0000Falha ao restaurar!"},
    {0x0eb760, "[%s] livro cheio"},
    {0x0ebaa8, "!CSIM"},
    {0x0ebab0, "!CN\xc3O"},
    {0x0ebacc, "!cFFFFFFRetorno definido:!c00FF00%s"},
    {0x0ebb14, "!CMar Prius"},
    {0x0ebe74, "!C!cFFFF00* Marco *!N"},
    {0x0ebf74, "Norte"},
    {0x0ebf7a, "Leste"},
    {0x0ebf80, "Sul"},
    {0x0ebf86, "Oeste"},
    {0x0ec027, "Grupo PvP"},
    {0x0ec078, "Conectando"},
    {0x0ec084, "Enviando dados"},
    {0x0ec094, "Baixando dados"},
    {0x0ec0c8, "!CEnviar personagem"},
    {0x0ec0dc, "!CBaixar personagem"},
    {0x0ec0f0, "!CRegistrar grupo"},
    {0x0ec13c, "Rede"},
    {0x0ec1a0, "N\xe3o h\xe1 registro de PvP."},
    {0x0ec234, "Ajuda"},
    {0x0ec244, "Op\xe7\xf5" "es"},
    {0x0ec268, "!C%d-%d-%d %02d:%02d!NTempo:%dH %dMIN!N%s(N\xedvel %d)"},
    {0x0ec314, "!CVAZIO"},
    {0x0ec31c, "!C!cFF2F2FDeseja sair do jogo?"},
    {0x0ec41d, "Equipar"},
    {0x0ec42a, "Desequipar"},
    {0x0ec437, "Usar"},
    {0x0ec444, "Descartar"},
    {0x0ec451, "Slot r\xe1pido"},
    {0x0ec45e, "Liberar slot"},
    {0x0ec46b, "Examinar"},
    {0x0ec478, "Reparar"},
    {0x0ec4c8, "Arma"},
    {0x0ec4d8, "Ingred."},
    {0x0ec4e4, "Outro"},
    {0x0ec520, "Custo"},
    {0x0ec530, "!C!cFFFF00%d ouro"},
    {0x0ec564, "Remover"},
    {0x0ec574, "Por"},
    {0x0ec7fc, "!N!cFFFF00%d ouro"},
    {0x0ec920, "!CEnviar carta"},
    {0x0ec930, "!CLer carta"},
    {0x0ec940, "!CComprar"},
    {0x0ec9f0, "!cFFFF00[Oponente]"},
    {0x0eca04, "!c00ff00[Buscar]"},
    {0x0eca48, "!CRede"},
    {0x0eca60, "!c80FF00Selecione o item."},
    {0x0ecab0, "Fechar"},
    {0x0ecadc, "!cFF2F2FItem de miss\xe3o n\xe3o vai"},
    {0x0ecb28, "!cFF2F2FItem especial n\xe3o vai"},
    {0x0ecb74, "!cFF2F2FS\xf3 item refinado \xe9 envi\xe1vel"},
    {0x0ecbc8, "!cFF2F2FEnvie pelo menu \"Enviar item refinado\""},
    {0x0ecc48, "!C!c80FF00Selecione o presente."},
    {0x0ecc90, "!cFF2F2FSelecione item refinado"},
    {0x0eccd4, "Enviar"},
    {0x0ecce8, "!cFFFFFFBuscar ID PvP"},
    {0x0ecd38, "!C!cFFFFFFCancelar"},
    {0x0ed067, "\n!C!NVoltar ao menu"},
    {0x0ed178, "EXP %d!N"},
    {0x0ed194, "Pr\xeamio %d!N"},
    {0x0ed1ac, "Pontos hab. %d"},
    {0x0ed1cc, "%s!N %s obtido"},
    {0x0ed1f4, "!c%sExaminar %s!N"},
    {0x0ed21c, "!c%sIr para %s!N"},
    {0x0ed258, "Ca\xe7" "ar"},
    {0x0ed260, "Matar"},
    {0x0ed290, "!c%sColetar: %s %d/%d!N"},
    {0x0ed2fc, " !c%sConectar \xe0 rede !N"},
    {0x0ed330, "Falar:"},
    {0x0ed37c, "!cFFFF00[%s] miss\xe3o conclu\xed" "da."},
    {0x0ed3c4, "!cFF0000[%s] miss\xe3o cancelada"},
    {0x0ed40c, "[%s] miss\xe3o come\xe7ou"},
    {0x0ed44c, "Selecione"},
    {0x0ed468, "Suplemento"},
    {0x0ed480, "Refinar"},
    {0x0ed4dc, "N\xfamero"},
    {0x0ed4f0, "Sombra"},
    {0x0ed4f8, "Fada"},
    {0x0ed508, "Sapo"},
    {0x0ed5c0, "Nuvem"},
    {0x0ed6a8, "T\xedtulo"},
    {0x0ed767, "Arma"},
    {0x0ed772, "Bra\xe7" "adeira"},
    {0x0ed77d, "Luvas"},
    {0x0ed788, "Arma sec."},
    {0x0ed7c4, "Arma"},
    {0x0ed7cf, "Elmo"},
    {0x0ed7da, "Armadura"},
    {0x0ed7e5, "Luvas"},
    {0x0ed7f0, "Botas"},
    {0x0ed7fb, "Arma sec."},
    {0x0ed806, "Colar"},
    {0x0ed811, "Capa"},
    {0x0ed81c, "Anel"},
    {0x0ed827, "Amuleto"},
    {0x0ed832, "Diversos"},
    {0x0ed848, "Gema"},
    {0x0ed8cc, "Po\xe7\xe3o"},
    {0x0ed8dc, "Comida"},
    {0x0ed8ec, "Suplemento"},
    {0x0ed8fc, "Perg. teleporte"},
    {0x0ed90c, "Outro equipam."},
    {0x0ed91c, "Ingred."},
    {0x0ed964, "Especial 1"},
    {0x0ed973, "Especial 2"},
    {0x0ed982, "Especial 3"},
    {0x0ed991, "Conjuntos"},
    {0x0ed9c4, "Po\xe7\xe3o de cura"},
    {0x0ed9e4, "!C!cFFFF00Pre\xe7o:%d ouro"},
    {0x0eda20, "Ataque"},
    {0x0eda28, "Defesa"},
    {0x0eda30, "Resist\xeancia m\xe1gica"},
    {0x0eda44, "Confus\xe3o"},
    {0x0eda50, "Lento"},
    {0x0eda60, "Paralisia"},
    {0x0eda6c, "Sangramento"},
    {0x0eda78, "V\xed" "cio"},
    {0x0eda84, "Prote\xe7\xe3o"},
    {0x0eda90, "Defesa SP"},
    {0x0eda9c, "Hab. HP"},
    {0x0edaa8, "-Ataque/+Defesa"},
    {0x0edac0, "+Ataque/-Defesa"},
    {0x0edad8, "+Cr\xedtico/-Defesa"},
    {0x0edaf4, "+Cr\xedtico/+Ataque"},
    {0x0edb0c, "Uso de SP"},
    {0x0edb18, "Recarga"},
    {0x0edb24, "+Ataque/+Defesa"},
    {0x0edb3c, "Evas\xe3o"},
    {0x0edb44, "Contra-ataque"},
    {0x0edb54, "Ataque limitado"},
    {0x0edb64, "Imunidade"},
    {0x0edb70, "Manto"},
    {0x0edb78, "Manto completo"},
    {0x0edb88, "Recup. HP"},
    {0x0edb94, "Vel. movimento"},
    {0x0edba4, "Muta\xe7\xe3o"},
    {0x0edd18, "Dano final/HP"},
    {0x0edd34, "Recup. SP/SP"},
    {0x0edd50, "Defesa f\xedsica"},
    {0x0edd64, "Ataque"},
    {0x0edd6c, "Defesa"},
    {0x0edd74, "Ataque m\xe1gico"},
    {0x0edd84, "Defesa m\xe1gica"},
    {0x0edd94, "Precis\xe3o"},
    {0x0edda0, "Evas\xe3o"},
    {0x0edda8, "Chance de cr\xedtico"},
    {0x0eddc0, "Derrubar"},
    {0x0eddcc, "Mais ouro"},
    {0x0edddc, "Mais EXP"},
    {0x0eddec, "Dist. derrubar"},
    {0x0ede00, "Levantar"},
    {0x0ede0c, "Ataque cr\xedtico"},
    {0x0ede1c, "Tenta\xe7\xe3o"},
    {0x0ede28, "Invocar"},
    {0x0ede30, "Proj\xe9til"},
    {0x0ede3c, "Converte SP"},
    {0x0ede48, "Recup. HP"},
    {0x0edfac, "Pr\xf3x. n\xedvel"},
    {0x0edfd8, "Dano adicional"},
    {0x0edff8, "Dano cont\xednuo(%d%s)"},
    {0x0ee0d0, "For\xe7" "a"},
    {0x0ee0e4, "Sa\xfa" "de"},
    {0x0ee0ec, "Vigor"},
    {0x0ee0f4, "Ataque"},
    {0x0ee0fc, "Defesa"},
    {0x0ee104, "Precis\xe3o"},
    {0x0ee110, "Evas\xe3o"},
    {0x0ee118, "Cr\xedtico"},
    {0x0ee124, "Ataque de fogo"},
    {0x0ee134, "Ataque de gelo"},
    {0x0ee144, "Atq.sagrado"},
    {0x0ee150, "Ataque sombrio"},
    {0x0ee160, "Resist. fogo"},
    {0x0ee170, "Resist. gelo"},
    {0x0ee180, "Res.sagrada"},
    {0x0ee18c, "Resist. sombria"},
    {0x0ee19c, "Dano final"},
    {0x0ee1ac, "Dano cr\xedtico"},
    {0x0ee1bc, "Uso de SP"},
    {0x0ee1c8, "HP m\xe1x."},
    {0x0ee1d0, "SP m\xe1x."},
    {0x0ee1d8, "Recup. HP"},
    {0x0ee1e4, "Recup. SP"},
    {0x0ee1f0, "Recup. fome"},
    {0x0ee200, "Evas\xe3o cr\xedtica"},
    {0x0ee210, "Recarga"},
    {0x0ee21c, "Absor\xe7\xe3o HP"},
    {0x0ee228, "Absor\xe7\xe3o SP"},
    {0x0ee234, "Contra-ataque"},
    {0x0ee244, "Derrubar"},
    {0x0ee250, "Vel. movimento"},
    {0x0ee260, "Mais drops"},
    {0x0ee26c, "Mais ouro"},
    {0x0ee3d0, "Ataque"},
    {0x0ee3d8, "Defesa"},
    {0x0ee3e0, "Evas\xe3o"},
    {0x0ee3e8, "Cr\xedtico"},
    {0x0ee3f4, "Evas\xe3o cr\xedtica"},
    {0x0ee404, "Precis\xe3o"},
    {0x0ee410, "HP m\xe1x."},
    {0x0ee418, "SP m\xe1x."},
    {0x0ee420, "Dano total"},
    {0x0ee430, "Recupera SP"},
    {0x0ee4b0, "Peso"},
    {0x0ee502, "Op\xe7\xf5" "es"},
    {0x0ee50c, "Ajuda"},
    {0x0ee520, "Menu"},
    {0x0ee52c, "M\xedn."},
    {0x0ee531, "M\xe9" "d."},
    {0x0ee536, "M\xe1x."},
    {0x0ee54c, "POR"},
    {0x0ee558, "Som"},
    {0x0ee562, "Vibra\xe7\xe3o"},
    {0x0ee56c, "Qualidade"},
    {0x0ee576, "Rapidez"},
    {0x0ee58a, "Salv.Auto"},
    {0x0ee5cc, "Controles"},
    {0x0ee5dd, "Personagem"},
    {0x0ee5ee, "Atributos"},
    {0x0ee5ff, "Status"},
    {0x0ee610, "Habilidade"},
    {0x0ee632, "Sistema"},
    {0x0ee643, "Tempo"},
    {0x0ee654, "Comida"},
    {0x0ee665, "Miss\xe3o"},
    {0x0ee676, "Efeitos"},
    {0x0ee687, "Comunidade"},
    {0x0ee698, "Contato"},
    {0x0ee760, "!C!cFF2F2F[Dados salvos anormais]!N!L!cFFFF00Contate o site oficial"},
    {0x0ee99c, "Conectando"},
    {0x101990, "Continuar"},
    {0x10199a, "Novo Jogo"},
    {0x1019a4, "Op\xe7\xf5" "es"},
    {0x1019ae, "Ajuda"},
    {0x1019b8, "Rede"},
    {0x101ae4, "Aprender"},
    {0x101af1, "Slot r\xe1pido"},
    {0x101afe, "Liberar slot"},
};
for (auto& p : kTextPatches)
    uc_mem_write(g_uc, BASE + p.vaddr, p.pt, strlen(p.pt) + 1);
```

Notas de implementação (inferências marcadas):

- O `+1` escreve o NUL; bytes antigos além dele ficam órfãos e
  nunca são lidos (toda leitura é por C string).
- Strings em `.data` (título) são graváveis no guest de qualquer
  forma (memória mapeada RWX); mesmo patch serve.
- Conferir em jogo os encurtamentos forçados por slot: `Salv.Auto`
  (Auto Save, slot 9), `Rapidez` (Speed), `Mín./Méd./Máx.`
  (Quality), `POR` (ENG), `Arma sec.`, `Atq.sagrado`,
  `Res.sagrada`, `HP máx.`, `Equipam.`, `Ingred.`, `Conj.%s`,
  `Retorno:%s`, `Por` (Add, contexto inferido), `Falar:` (Talk to,
  rastreador de missão), `Jogar` (Start do PvP), `Baixando dados`
  (Restoring Data = baixar personagem), `Enviar/Baixar personagem`
  (Character Backup/Restore, pela ajuda traduzida).
- `Lvl`/`LVL`/`Att`/`Def` em formatos (0xec974, 0xec984, 0xec990,
  0xec9c4) foram mantidos: cabem trocas `Nv.`/`ATQ`/`DEF` se
  quiser, mas os catálogos usam ATT/DEF — decisão em aberto.
