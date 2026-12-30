#!/usr/bin/env bash
# PockyRaa Lengkap
# SPDX-License-Identifier: MIT
# DIBUAT OTOMATIS oleh build.sh - jangan diedit langsung.
set -Eeuo pipefail
TITLE="PockyRaa Lengkap"
SCRIPT="install-full.sh"
WANT_MENU=1
WANT_DOCK=1
FILES=(pockyraa.py pockyraa_menu.py pockyraa_dock.py)
# ---------------------------------------------------------------------------
REPO="${POCKYRAA_REPO:-raarion/pockyraa}"
REF="${POCKYRAA_REF:-main}"
RAW="https://raw.githubusercontent.com/$REPO/$REF"
SRC="${POCKYRAA_SRC:-}"      # folder lokal berisi *.py (untuk pengujian/offline)
FONT_URL="https://raw.githubusercontent.com/google/fonts/main/ofl/nunito/Nunito%5Bwght%5D.ttf"
PY=/usr/bin/python3          # sengaja bukan pyenv/conda: butuh modul gi milik sistem

DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$HOME/.local/share/pockyraa"   # lokasi ini dicari oleh aplikasi
BIN_DIR="$HOME/.local/bin"
STATE_DIR="$HOME/.local/state/pockyraa"
CACHE_DIR="$HOME/.cache/pockyraa"
AUTO_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
MENU_DIR="$DATA/applications"
ICON="$DATA/icons/hicolor/scalable/apps/pockyraa.svg"
FONT_DIR="$DATA/fonts/pockyraa"
PREFS="$STATE_DIR/prefs.txt"
MARK="pockyraa-installer"

DRY=0 AUTOSTART=1 START=1 OPTIONAL=1 COMPOSITOR=1 UNINSTALL=0 PURGE=0 TMP=""

if [ -t 1 ]; then G=$'\e[32m' Y=$'\e[33m' R=$'\e[31m' B=$'\e[1m' N=$'\e[0m'; else G="" Y="" R="" B="" N=""; fi
step(){ printf '\n%s==> %s%s\n' "$B" "$*" "$N"; }
ok(){ printf '  %s[ok]%s %s\n' "$G" "$N" "$*"; }
warn(){ printf '  %s[!]%s %s\n' "$Y" "$N" "$*" >&2; }
die(){ printf '%s[gagal]%s %s\n' "$R" "$N" "$*" >&2; exit 1; }
have(){ command -v "$1" >/dev/null 2>&1; }
run(){ if [ "$DRY" = 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }
cleanup(){ if [ -n "$TMP" ]; then rm -rf "$TMP"; fi; }

usage(){ cat <<USAGE
Installer $TITLE
Pakai: bash $SCRIPT [opsi]
  --dry-run        tampilkan rencana tanpa mengubah apa pun
  --no-autostart   jangan jalankan otomatis saat login
  --no-start       jangan langsung dijalankan setelah pasang
  --minimal        lewati dependensi opsional & font
  --no-compositor  jangan ubah pengaturan compositor XFCE
  --uninstall      copot SEMUA komponen PockyRaa (data tetap disimpan)
  --purge          seperti --uninstall, plus hapus config & cache
Variabel: POCKYRAA_REF=<branch|tag|commit>  POCKYRAA_REPO=<user/repo>
USAGE
}

parse_args(){
  while [ $# -gt 0 ]; do
    case $1 in
      --dry-run) DRY=1;; --no-autostart) AUTOSTART=0;; --no-start) START=0;;
      --minimal) OPTIONAL=0;; --no-compositor) COMPOSITOR=0;;
      --uninstall) UNINSTALL=1;; --purge) UNINSTALL=1; PURGE=1;;
      -h|--help) usage; exit 0;;
      *) die "Opsi tidak dikenal: $1 (lihat --help)";;
    esac
    shift
  done
}

preflight(){
  step "Memeriksa sistem"
  [ "$(uname -s)" = Linux ] || die "Hanya untuk Linux."
  [ "$(id -u)" != 0 ] || [ "${POCKYRAA_ALLOW_ROOT:-0}" = 1 ] ||
    die "Jangan pakai sudo/root. Jalankan sebagai user biasa; sudo diminta hanya bila perlu."
  [ -n "${HOME:-}" ] && [ -w "$HOME" ] || die "HOME tidak bisa ditulis."
  local name="Linux"
  if [ -r /etc/os-release ]; then name=$(. /etc/os-release; echo "${PRETTY_NAME:-Linux}"); fi
  ok "$name"
  case "${XDG_CURRENT_DESKTOP:-}" in
    *XFCE*) ok "Desktop XFCE";;
    *) warn "Desktop '${XDG_CURRENT_DESKTOP:-tidak diketahui}': PockyRaa dirancang untuk XFCE.";;
  esac
  if [ "${XDG_SESSION_TYPE:-}" = wayland ]; then warn "Sesi Wayland: posisi jendela & daftar jendela bisa tidak bekerja. Disarankan X11."; fi
}

# ---------- dependensi ----------
py_ok(){ [ -x "$PY" ] && "$PY" -c "import gi,cairo
gi.require_version('Gtk','3.0');gi.require_version('Gdk','3.0');gi.require_version('PangoCairo','1.0');gi.require_version('GdkPixbuf','2.0')
from gi.repository import Gtk,PangoCairo,GdkPixbuf
gi.require_foreign('cairo')" >/dev/null 2>&1; }

SUDO=""
get_sudo(){
  if [ "$(id -u)" = 0 ]; then SUDO=""; return 0; fi
  have sudo || return 1
  SUDO="sudo"; sudo -v
}
UPDATED=0
apt_install(){
  local log="$TMP/apt.log"
  if [ "$UPDATED" = 0 ]; then
    $SUDO apt-get update </dev/null >"$log" 2>&1 || warn "apt-get update bermasalah, tetap dicoba."
    UPDATED=1
  fi
  $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$@" </dev/null >>"$log" 2>&1
}

install_deps(){
  step "Memeriksa dependensi"
  local need=() opt=() p
  py_ok || need+=(python3 python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-pango-1.0)
  have curl || have wget || need+=(curl ca-certificates)
  have pgrep || need+=(procps)
  if [ "$OPTIONAL" = 1 ]; then
    have xdg-open || opt+=(xdg-utils)
    have pactl || opt+=(pulseaudio-utils)
    have playerctl || opt+=(playerctl)
    have fc-cache || opt+=(fontconfig)
    have fc-list && [ -n "$(fc-list ':charset=1f4cd' 2>/dev/null)" ] || opt+=(fonts-noto-color-emoji)
    if [ "$WANT_DOCK" = 1 ]; then
      have wmctrl || opt+=(wmctrl)
      have xdotool || opt+=(xdotool)
      have xprop || opt+=(x11-utils)
      have fd || have fdfind || opt+=(fd-find)
    fi
  fi
  if [ ${#need[@]} -eq 0 ] && [ ${#opt[@]} -eq 0 ]; then ok "Semua sudah terpasang, dilewati"; return 0; fi
  if ! have apt-get; then
    [ ${#need[@]} -eq 0 ] || die "apt tidak ada. Pasang manual dulu: Python 3, PyGObject, pycairo, GTK 3, curl, procps."
    warn "apt tidak ada; dependensi opsional dilewati: ${opt[*]}"; return 0
  fi
  echo "  Akan dipasang: ${need[*]:-} ${opt[*]:-}"
  if [ "$DRY" = 1 ]; then return 0; fi
  if ! get_sudo; then
    [ ${#need[@]} -eq 0 ] || die "Butuh sudo. Minta admin menjalankan: apt-get install ${need[*]}"
    warn "Tanpa sudo; opsional dilewati."; return 0
  fi
  if [ ${#need[@]} -gt 0 ]; then
    apt_install "${need[@]}" || { tail -n 15 "$TMP/apt.log" >&2; die "Gagal memasang dependensi wajib."; }
    ok "Dependensi wajib terpasang"
  fi
  if [ ${#opt[@]} -gt 0 ]; then
    for p in "${opt[@]}"; do
      if apt_install "$p"; then ok "$p"; else warn "$p gagal (opsional, dilewati)"; fi
    done
  fi
}

# ---------- unduh ----------
fetch(){ # url tujuan
  if have curl; then curl -fsSL --retry 3 --connect-timeout 15 -o "$2" "$1"
  else wget -q --tries=3 --timeout=30 -O "$2" "$1"; fi
}

download_apps(){
  step "Mengunduh aplikasi ($REPO@$REF)"
  local f
  for f in "${FILES[@]}"; do
    if [ -n "$SRC" ]; then cp "$SRC/$f" "$TMP/$f" || die "Tidak ada: $SRC/$f"
    else fetch "$RAW/$f" "$TMP/$f" || die "Gagal mengunduh $f. Periksa internet / POCKYRAA_REF."; fi
    [ -s "$TMP/$f" ] || die "$f kosong."
    "$PY" -c 'import sys;compile(open(sys.argv[1],"rb").read(),sys.argv[1],"exec")' "$TMP/$f" ||
      die "$f rusak / tidak valid; pemasangan dibatalkan tanpa mengubah apa pun."
    ok "$f (terverifikasi sintaks)"
  done
}

install_font(){
  [ "$OPTIONAL" = 1 ] || return 0
  step "Font Nunito"
  if have fc-list && fc-list : family | grep -qi '^nunito\(,\|$\)'; then ok "Sudah ada, dilewati"; return 0; fi
  if [ "$DRY" = 1 ]; then echo "  [dry-run] unduh Nunito ke $FONT_DIR"; return 0; fi
  if fetch "$FONT_URL" "$TMP/Nunito.ttf" && [ -s "$TMP/Nunito.ttf" ]; then
    mkdir -p "$FONT_DIR"; install -m 644 "$TMP/Nunito.ttf" "$FONT_DIR/Nunito.ttf"
    if have fc-cache; then fc-cache -f "$FONT_DIR" >/dev/null 2>&1 || true; fi
    ok "Nunito terpasang untuk user ini"
  else warn "Font gagal diunduh; memakai font sistem."; fi
}

# ---------- proses ----------
running(){ pgrep -u "$(id -u)" -f "^[^ ]*python[0-9.]* .*$1\\.py( |\$)" >/dev/null 2>&1; }
stop_one(){
  have pgrep || return 0
  running "$1" || return 0
  run pkill -u "$(id -u)" -f "^[^ ]*python[0-9.]* .*$1\\.py( |\$)" || true
  local _; for _ in 1 2 3 4 5 6 7 8 9 10; do running "$1" || return 0; sleep 0.2; done
}
stop_apps(){ local n; for n in pockyraa pockyraa_menu pockyraa_dock; do stop_one "$n"; done; }

# ---------- berkas ----------
write_file(){ # tujuan mode  (isi dari stdin); cadangkan berkas asing
  local dst=$1 mode=$2
  if [ "$DRY" = 1 ]; then cat >/dev/null; echo "  [dry-run] tulis $dst"; return 0; fi
  mkdir -p "$(dirname "$dst")"
  if [ -f "$dst" ] && ! grep -q "$MARK" "$dst"; then cp -p "$dst" "$dst.bak"; warn "Cadangan: $dst.bak"; fi
  cat >"$dst.tmp"; chmod "$mode" "$dst.tmp"; mv -f "$dst.tmp" "$dst"
}

make_wrapper(){ # nama modul
  local name=$1 mod=$2 app
  app=$(printf '%q' "$APP_DIR/$mod.py")
  {
    printf '#!/usr/bin/env bash\n# %s\n' "$MARK"
    if [ "$mod" = pockyraa_menu ]; then
      # menu sudah single-instance (klik lagi = tutup)
      printf 'exec %s %s "$@"\n' "$PY" "$app"
    else
      cat <<W
PAT='^[^ ]*python[0-9.]* .*$mod\\.py( |\$)'
case "\${1:-}" in
  --stop) pkill -u "\$(id -u)" -f "\$PAT"; exit 0;;
  --restart) pkill -u "\$(id -u)" -f "\$PAT" && sleep 1; shift;;
  --autostart) shift
    if [ $mod = pockyraa_dock ] && grep -qx 'dock_enabled=0' $(printf '%q' "$PREFS") 2>/dev/null; then exit 0; fi
    sleep 2;;
esac
FG=0
[ "\${1:-}" = --foreground ] && { FG=1; shift; }
pgrep -u "\$(id -u)" -f "\$PAT" >/dev/null && { echo "$name sudah berjalan."; exit 0; }
# dari terminal: lepas ke latar belakang, terminal boleh ditutup
if [ "\$FG" = 0 ] && [ -t 1 ]; then
  mkdir -p $(printf '%q' "$STATE_DIR")
  setsid -f $PY $app "\$@" </dev/null >$(printf '%q' "$STATE_DIR/$name.log") 2>&1
  echo "$name berjalan di latar belakang. Log: $STATE_DIR/$name.log"
  exit 0
fi
exec $PY $app "\$@"
W
    fi
  } | write_file "$BIN_DIR/$name" 755
}

desktop_entry(){ # tujuan nama perintah
  write_file "$1" 644 <<D
[Desktop Entry]
# $MARK
Type=Application
Name=$2
Comment=Ekosistem PockyRaa untuk XFCE
Exec=$3
Icon=pockyraa
Terminal=false
Categories=Utility;
D
}
autostart_entry(){ # berkas nama perintah
  [ "$AUTOSTART" = 1 ] || return 0
  if [ -f "$AUTO_DIR/$1" ] && grep -q '^Hidden=true' "$AUTO_DIR/$1"; then ok "Autostart $2 dimatikan olehmu; dibiarkan"; return 0; fi
  desktop_entry "$AUTO_DIR/$1" "$2" "\"$BIN_DIR/$3\" --autostart"
}

set_pref(){ # kunci nilai
  if [ "$DRY" = 1 ]; then echo "  [dry-run] prefs: $1=$2"; return 0; fi
  { grep -v "^$1=" "$PREFS" 2>/dev/null || true; printf '%s=%s\n' "$1" "$2"; } >"$PREFS.tmp"
  mv -f "$PREFS.tmp" "$PREFS"
}
get_pref(){ if [ -f "$PREFS" ]; then sed -n "s/^$1=//p" "$PREFS" | tail -n 1; fi; }

# Berkas data default dibuat oleh kode aplikasi sendiri (hanya yang belum ada).
seed_data(){
  if [ "$DRY" = 1 ]; then echo "  [dry-run] buat config/cache default"; return 0; fi
  POCKYRAA_DETACHED=1 POCKYRAA_DOCK_DETACHED=1 PYTHONDONTWRITEBYTECODE=1 \
  "$PY" - "$APP_DIR" "$WANT_DOCK" <<'P' >/dev/null 2>&1 || warn "Berkas default akan dibuat saat aplikasi pertama dijalankan."
import sys
sys.path.insert(0, sys.argv[1])
import pockyraa
pockyraa.PockyState()
if sys.argv[2] == "1":
    import pockyraa_dock as d
    if not d.DOCK_CONFIG_FILE.exists():
        d.save_config(d.load_config())
P
}

install_files(){
  step "Memasang berkas"
  stop_apps
  run mkdir -p "$APP_DIR" "$BIN_DIR" "$STATE_DIR" "$CACHE_DIR" "$AUTO_DIR" "$MENU_DIR" "$(dirname "$ICON")"
  local f
  for f in "${FILES[@]}"; do
    if [ -f "$APP_DIR/$f" ] && ! cmp -s "$TMP/$f" "$APP_DIR/$f"; then run cp -p "$APP_DIR/$f" "$APP_DIR/$f.bak"; fi
    run install -m 755 "$TMP/$f" "$APP_DIR/$f"
  done
  write_file "$ICON" 644 <<I
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000"><!-- $MARK -->
<path fill="#7d1c36" d="M296 152C268 152 242 202 208 288C194 324 180 343 155 358C90 398 46 470 46 568C46 672 110 755 232 782C325 798 675 798 768 782C890 755 954 672 954 568C954 470 910 398 845 358C820 343 806 324 792 288C758 202 732 152 704 152C680 152 650 208 610 266C586 300 562 308 530 308H470C438 308 414 300 390 266C350 208 320 152 296 152Z"/>
<rect x="92" y="372" width="816" height="368" rx="170" fill="#242527"/>
<path fill="#fbfdfd" d="M399 476C420 476 462 545 462 588C462 618 435 638 399 638S336 618 336 588C336 545 378 476 399 476ZM601 476C622 476 664 545 664 588C664 618 637 638 601 638S538 618 538 588C538 545 580 476 601 476Z"/></svg>
I
  make_wrapper pockyraa pockyraa
  desktop_entry "$MENU_DIR/pockyraa.desktop" "PockyRaa" "\"$BIN_DIR/pockyraa\""
  autostart_entry pockyraa.desktop PockyRaa pockyraa
  if [ "$WANT_MENU" = 1 ]; then
    make_wrapper pockyraa-menu pockyraa_menu
    desktop_entry "$MENU_DIR/pockyraa-menu.desktop" "PockyRaa Menu" "\"$BIN_DIR/pockyraa-menu\""
  fi
  if [ "$WANT_DOCK" = 1 ]; then
    make_wrapper pockyraa-dock pockyraa_dock
    desktop_entry "$MENU_DIR/pockyraa-dock.desktop" "PockyRaa Dock" "\"$BIN_DIR/pockyraa-dock\""
    autostart_entry pockyraa-dock.desktop "PockyRaa Dock" pockyraa-dock
  fi
  ok "Aplikasi: $APP_DIR"
  ok "Perintah: $BIN_DIR"
}

configure(){
  step "Menyiapkan konfigurasi"
  seed_data
  if [ "$WANT_MENU" = 1 ]; then
    local cur; cur=$(get_pref slime_cmd)
    case "$cur" in
      ""|"xfce4-popup-whiskermenu || xfce4-appfinder &"|*pockyraa-menu*)
        set_pref slime_cmd "$(printf '%q' "$BIN_DIR/pockyraa-menu")";;
      *) warn "Perintah tombol menu buatanmu dipertahankan: $cur";;
    esac
    set_pref menu_enabled 1; ok "Menu tersambung ke tangan slime"
  fi
  if [ "$WANT_DOCK" = 1 ]; then set_pref dock_enabled 1; ok "Dock diaktifkan"; fi
  # PATH
  case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) if ! grep -qs "$MARK" "$HOME/.profile" && [ "$DRY" = 0 ]; then
         printf '\n# %s\nexport PATH="$HOME/.local/bin:$PATH"\n' "$MARK" >>"$HOME/.profile"
         warn "PATH ditambahkan ke ~/.profile (aktif setelah login ulang)."
       fi;;
  esac
  # Compositor diperlukan agar jendela transparan
  if [ "$COMPOSITOR" = 1 ] && have xfconf-query &&
     [ "$(xfconf-query -c xfwm4 -p /general/use_compositing 2>/dev/null)" = false ]; then
    if run xfconf-query -c xfwm4 -p /general/use_compositing -s true; then ok "Compositor XFCE diaktifkan"; fi
  fi
  ok "Config: $STATE_DIR | Data: $CACHE_DIR"
}

start_apps(){
  [ "$START" = 1 ] && [ "$DRY" = 0 ] || return 0
  if [ -z "${DISPLAY:-}" ]; then warn "Tidak ada sesi grafis; PockyRaa akan jalan saat login."; return 0; fi
  step "Menjalankan"
  setsid -f "$BIN_DIR/pockyraa" </dev/null >/dev/null 2>&1 || warn "Gagal menjalankan."
  if [ "$WANT_DOCK" = 1 ]; then setsid -f "$BIN_DIR/pockyraa-dock" </dev/null >/dev/null 2>&1 || true; fi
  sleep 2
  if running pockyraa; then ok "PockyRaa berjalan"; else warn "PockyRaa tidak bertahan. Cek: pockyraa --foreground"; fi
  if [ "$WANT_DOCK" = 1 ]; then
    if running pockyraa_dock; then ok "Dock berjalan"; else warn "Dock tidak bertahan. Cek: pockyraa-dock --foreground"; fi
  fi
}

uninstall(){
  step "Mencopot PockyRaa"
  stop_apps
  local f n
  for n in pockyraa pockyraa-menu pockyraa-dock; do
    for f in "$BIN_DIR/$n" "$MENU_DIR/$n.desktop" "$AUTO_DIR/$n.desktop"; do
      if [ -f "$f" ] && grep -q "$MARK" "$f"; then run rm -f "$f"; fi
    done
  done
  run rm -f "$ICON"
  run rm -rf "$APP_DIR" "$FONT_DIR"
  if [ "$PURGE" = 1 ]; then run rm -rf "$STATE_DIR" "$CACHE_DIR"; ok "Config & cache dihapus"
  elif [ -f "$PREFS" ]; then
    set_pref menu_enabled 0; set_pref dock_enabled 0
    case "$(get_pref slime_cmd)" in *pockyraa-menu*) set_pref slime_cmd "xfce4-popup-whiskermenu || xfce4-appfinder &";; esac
    ok "Data disimpan di $STATE_DIR dan $CACHE_DIR"
  fi
  ok "Selesai. Paket sistem tidak dihapus."
}

main(){
  parse_args "$@"
  trap cleanup EXIT
  trap 'printf "\n[gagal] Berhenti di baris %s. Aman untuk dijalankan ulang.\n" "$LINENO" >&2' ERR
  printf '%s%s%s\n' "$B" "$TITLE" "$N"
  if [ "$UNINSTALL" = 1 ]; then uninstall; return 0; fi
  preflight
  TMP=$(mktemp -d)
  install_deps
  if [ "$DRY" = 1 ]; then
    step "Rencana"; echo "  Unduh: ${FILES[*]} dari $RAW"
  else
    download_apps
  fi
  install_font
  install_files
  configure
  start_apps
  step "Beres!"
  echo "  Jalankan: pockyraa    Copot: bash $SCRIPT --uninstall"
}
main "$@"
