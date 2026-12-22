#!/usr/bin/env bash
# Membangun installer mandiri dari src/common.sh. Edit common.sh, lalu jalankan ini.
set -euo pipefail
cd "$(dirname "$0")"
gen(){ # nama judul menu dock
  local out="installers/$1" files="pockyraa.py"
  [ "$3" = 1 ] && files="$files pockyraa_menu.py"
  [ "$4" = 1 ] && files="$files pockyraa_dock.py"
  {
    printf '#!/usr/bin/env bash\n# %s\n# SPDX-License-Identifier: MIT\n# DIBUAT OTOMATIS oleh build.sh - jangan diedit langsung.\n' "$2"
    printf 'set -Eeuo pipefail\nTITLE="%s"\nSCRIPT="%s"\nWANT_MENU=%s\nWANT_DOCK=%s\nFILES=(%s)\n' "$2" "$1" "$3" "$4" "$files"
    cat src/common.sh
    # pemanggilan di baris terakhir: unduhan terpotong tidak akan mengeksekusi apa pun
    printf 'main "$@"\n'
  } >"$out"
  chmod +x "$out"; bash -n "$out"
}
gen install-core.sh "PockyRaa (inti)"    0 0
gen install-menu.sh "PockyRaa + Menu"    1 0
gen install-dock.sh "PockyRaa + Dock"    0 1
gen install-full.sh "PockyRaa Lengkap"   1 1
echo "4 installer dibuat di installers/"
