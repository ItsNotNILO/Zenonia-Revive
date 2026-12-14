#!/usr/bin/env bash
# Extracts game data from Danilo's original 1.0.5 APK into build/assets/game/.
# Game data is never committed/published; it only goes into local test APKs.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APK="${1:-$HOME/workspace/user/files/zenonia2-1-0-5_0_2ni9.apk}"
DEST="$ROOT/build/assets/game"
rm -rf "$ROOT/build/assets"
mkdir -p "$DEST"
python3 - "$APK" "$DEST" <<'PY'
import sys, zipfile, pathlib
apk, dest = sys.argv[1], pathlib.Path(sys.argv[2])
z = zipfile.ZipFile(apk)
count = 0
for name in z.namelist():
    if name.startswith('assets/') and not name.endswith('/'):
        out = dest / name[len('assets/'):]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(z.read(name)); count += 1
    elif name.startswith('res/raw/') and name.endswith('.ogg'):
        out = dest / 'sound' / name[len('res/raw/'):]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(z.read(name)); count += 1
    elif name == 'lib/armeabi/libzenonia2.so':
        (dest / 'libzenonia2.so').write_bytes(z.read(name)); count += 1
print(f'{count} game files -> {dest}')
PY
du -sh "$DEST"
