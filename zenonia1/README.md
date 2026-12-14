# Zenonia 1 - Rebuild

Versão final funcionando nos Android atuais, com tradução PT-BR completa
(com acentos), controles originais e som.

- Pacote: `com.gamevil.zenonia` 1.6.6, arm64, Android 4.4 ou mais novo.
- Como funciona: wrapper arm64 executando o código ARM32 do jogo por
  emulação (Unicorn), com a camada Java original do jogo.
- Acentos: codificação substituta na fonte editada do jogo; setas do
  seletor corrigidas (antes apareciam como ã/ê).
- Desempenho: patch de ritmo para **27 fps** no Speed 4 (original: teto de
  23 fps com dois limitadores em série). 30 fps foi testado e descartado:
  bugou o áudio sem ganho perceptível. Detalhes em
  [docs/desempenho.md](docs/desempenho.md).
- Save: `Save%d.dat` em `Android/data/com.gamevil.zenonia`.

Análise completa de como o port foi feito: [docs/analise.md](docs/analise.md).

Tradução: catálogos PT-BR extraídos das tabelas do jogo em
`translation/` (GST, diálogos e Xls, acentos decodificados para UTF-8
legível), ferramentas de leitura/reconstrução em `tools/` com round-trip
validado contra o APK final, e contagens em
[docs/traducao-status.md](docs/traducao-status.md).

Download do APK pronto: release v1.0 do repositório Zenonia Revive.
