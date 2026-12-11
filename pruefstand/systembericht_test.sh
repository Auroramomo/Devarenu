#!/usr/bin/env bash
# Der Systembericht nach dem Update (systembericht.sh, 0.6.1).
#
#   bash pruefstand/systembericht_test.sh > .tmp/systembericht.txt 2>&1
#
# WAS GEPRUEFT WIRD
#
# A. systembericht.sh fuer sich, in einer kleinen Kopie: was im Bericht
#    steht (Kurzfassung oben), wann es zwei Meldungen werden, dass "leer"
#    so heisst, dass nichts aus zustand.json, netz.json, meldung.json
#    hinausgeht, und dass auf dem Stick-Weg nicht auf Netz gewartet wird.
#    Seit 0.6.2: dass er auf die Startkette wartet, hoechstens 60 s
#    (A7 bis A9), und nur echte oom-Ereignisse zaehlt (A1). Seit 0.6.3
#    der Ton (A10 bis A14): Strom laeuft, haengt, stockt, /api/zustand
#    antwortet nicht, Programme fehlen; wann es zwei Meldungen statt
#    einer oder drei werden (A15); welche Kernel-Zeilen zum Ton zaehlen,
#    nur fuer das Audiogeraet und seine Hubs, auch an einem frueheren
#    Anschluss (A16); bei vielen Zeilen Anfang und Ende, gleiche Zeilen
#    seit 0.6.4 als eine (A17); beim Kuerzen zuerst der Block "was das
#    System sieht", dann die Journale (A18, und im grossen Fall) -- und
#    dass weder eine
#    Abschnittszeile aus dem Journal noch etwas anderes aus zustand.json
#    als Geraet und Kanal hinausgeht.
# B. Das ganze Update von v0.6.0 auf diesen Stand, ueber den Kern von
#    v0.6.0 wie im Wartungsfenster (DEVARENU_UEBER_FENSTER=1): der
#    Bericht geht hinaus, die Zeile "Übersetzung: ..." bleibt die letzte
#    von aktualisierung.sh, und fehlt systembericht.sh, bricht es ab,
#    haengt es oder scheitert meldung.sh, endet das Update trotzdem mit 0
#    und sonst unveraendert. Ebenso, wenn ein Enkel haengt (meldung.sh),
#    auch einer, der SIGTERM ueberhoert: hoechstens 95 s mehr.
#
# WAS ECHT IST UND WAS NICHT
#
# Echt: systembericht.sh, meldung.sh, startkette.py, zustand.py,
# aktualisieren.sh aus v0.6.0, aktualisierung.sh und gesundheit.sh
# dieses Stands. Wie in update_handlauf_test.sh sind sudo, systemctl,
# curl, nvidia-smi Attrappen, dazu hier journalctl, free, swapon,
# arecord, lsusb, /proc/asound und /sys/bus/usb (DEVARENU_ASOUND,
# DEVARENU_USB_SYS) und der ntfy-Aufruf von meldung.sh (DEVARENU_CURL).
# tee schreibt zusaetzlich mit, was aktualisierung.sh ausgibt -- der
# Kern wirft seinen Mitschnitt weg. Hinaus geht nichts.
#
# Die Faelle "enkel" und "taub" dauern mit Absicht je etwa 90 Sekunden,
# "haengt" etwa 190 und A9 etwa 180: die Zeitgrenzen in
# systembericht.sh und aktualisierung.sh stehen fest.

set -u
ECHT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ECHT/.tmp"
BASIS="$(mktemp -d "$ECHT/.tmp/systembericht-XXXXXX")"
TEE_ECHT="$(command -v tee)"
START=v0.6.0
NIRGENDS="http://127.0.0.1:9"
NEU="$(tr -d '[:space:]' < "$ECHT/VERSION")"

GRUEN="\033[32m"; ROT="\033[31m"; AUS="\033[0m"
FEHLER=0
PIDS=""

aufraeumen() {
  [ -n "$PIDS" ] && kill $PIDS 2>/dev/null
  git -C "$ECHT" worktree remove --force "$BASIS/baum-$START" 2>/dev/null || true
  git -C "$ECHT" worktree prune 2>/dev/null || true
  rm -rf "$BASIS"
}
trap aufraeumen EXIT INT TERM

pruefe() {  # was erwartet ist
  if [ "$2" = "$3" ]; then
    printf "   ${GRUEN}ok${AUS}    %s\n" "$1"
  else
    printf "   ${ROT}FEHL${AUS}  %s: erwartet %s, ist %s\n" "$1" "$2" "$3"
    FEHLER=$((FEHLER + 1))
  fi
}
titel() { printf "\n\033[1m== %s\033[0m\n" "$*"; }
farblos() { sed 's/\x1b\[[0-9;]*m//g' "$@"; }
ja_nein() { if "$@"; then echo ja; else echo nein; fi; }

# ------------------------------------------------------- Attrappen
# Eigene vor den gemeinsamen: was hier nicht gemeint ist, reichen sie an
# pruefstand/attrappen weiter.
GEMEINSAM="$ECHT/pruefstand/attrappen"
EIGEN="$BASIS/attrappen"
mkdir -p "$EIGEN"

printf '%s\n' \
  '#!/usr/bin/env bash' \
  '# journalctl: was systembericht.sh fragt, aus $STUB_BERICHT.' \
  'd="${STUB_BERICHT:-}"' \
  'case " $* " in' \
  '  *" --list-boots "*)' \
  '    [ -n "$d" ] || exec "$STUB_GEMEINSAM/journalctl" "$@"' \
  '    printf "%s\n" "IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY"' \
  '    printf "%s\n" " -4 0123456789abcdef0123456789abcdef Mon 2026-11-02 08:01:12 CET Mon 2026-11-02 13:40:00 CET"' \
  '    printf "%s\n" "  0 fedcba9876543210fedcba9876543210 Sun 2026-11-15 08:30:05 CET Sun 2026-11-15 13:02:44 CET"' \
  '    exit 0 ;;' \
  '  *" _TRANSPORT=kernel "*"24 hours ago"*|*"24 hours ago"*" _TRANSPORT=kernel "*)' \
  '                           [ -n "$d" ] && cat "$d/ton-kern.txt" 2>/dev/null; exit 0 ;;' \
  '  *"24 hours ago"*)        [ -n "$d" ] && cat "$d/ton-dienst.txt" 2>/dev/null; exit 0 ;;' \
  '  *" _TRANSPORT=kernel "*)   [ -n "$d" ] && cat "$d/kern.txt" 2>/dev/null; exit 0 ;;' \
  '  *" systemd-oomd.service "*) [ -n "$d" ] && cat "$d/dienste.txt" 2>/dev/null; exit 0 ;;' \
  '  *" -b "*)                 [ -n "$d" ] && cat "$d/start.txt" 2>/dev/null; exit 0 ;;' \
  'esac' \
  'exec "$STUB_GEMEINSAM/journalctl" "$@"' > "$EIGEN/journalctl"

printf '%s\n' \
  '#!/usr/bin/env bash' \
  '# systemctl: "cat" aus $STUB_BERICHT/<unit>, systemd-oomd aktiv; sonst die gemeinsame.' \
  'case "$1" in' \
  '  cat) [ -n "${STUB_BERICHT:-}" ] && [ -f "$STUB_BERICHT/$2" ] \' \
  '         && { cat "$STUB_BERICHT/$2"; exit 0; }' \
  '       echo "No files found for $2." >&2; exit 1 ;;' \
  '  is-active) [ "${2:-}" = systemd-oomd ] && { echo active; exit 0; } ;;' \
  'esac' \
  'exec "$STUB_GEMEINSAM/systemctl" "$@"' > "$EIGEN/systemctl"

printf '%s\n' \
  '#!/usr/bin/env bash' \
  'printf "%s\n" "               total        used        free      shared  buff/cache   available"' \
  'printf "%s\n" "Mem:            15Gi        11Gi       1.2Gi       0.3Gi       3.1Gi       3.6Gi"' \
  'printf "%s\n" "Swap:          ${STUB_SWAP:-4.0Gi}       1.1Gi       2.9Gi"' > "$EIGEN/free"

printf '%s\n' \
  '#!/usr/bin/env bash' \
  '[ "${STUB_SWAP:-4.0Gi}" = 0B ] && exit 0' \
  'printf "%s\n" "NAME       TYPE      SIZE USED PRIO"' \
  'printf "%s\n" "/dev/zram0 partition   4G 1.1G  100"' > "$EIGEN/swapon"

# Der ntfy-Aufruf von meldung.sh: jede Meldung als <n>.kopf und <n>.text
# in $STUB_POST. STUB_POST_RC: so endet curl (7 = keine Verbindung).
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'n=$(( $(cat "$STUB_POST/zahl" 2>/dev/null || echo 0) + 1 ))' \
  'rc="${STUB_POST_RC:-0}"' \
  'f="$STUB_POST/$n"' \
  'while [ $# -gt 0 ]; do' \
  '  case "$1" in' \
  '    -H) printf "%s\n" "$2" >> "$f.kopf"; shift 2 ;;' \
  '    -d) printf "%s" "$2" > "$f.text"; shift 2 ;;' \
  '    -m) shift 2 ;;' \
  '    *) printf "%s\n" "$1" > "$f.ziel"; shift ;;' \
  '  esac' \
  'done' \
  'if [ "$rc" = 0 ]; then echo "$n" > "$STUB_POST/zahl"; else rm -f "$f".*; fi' \
  'exit "$rc"' > "$EIGEN/ntfy_curl"

# tee: wie das echte, und zusaetzlich nach $STUB_ROH.
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'exec "$STUB_TEE_ECHT" "$@" "${STUB_ROH:-/dev/null}"' > "$EIGEN/tee"

# curl fuer die Tonprobe (0.6.3): /api/zustand und /api/pegel aus
# $STUB_TON_DATEN/<art>-<wo>[-<n>].json, n zaehlt die Abfragen von
# /api/zustand je Fall. STUB_TON: laeuft, haengt, stockt; weg (keine
# Verbindung) oder schweigt (antwortet nie). Ohne STUB_TON und fuer
# alles andere die gemeinsame Attrappe.
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'art="${STUB_TON:-}"' \
  'case "$*" in' \
  '  *api/zustand*) wo=zustand ;;' \
  '  *api/pegel*)   wo=pegel ;;' \
  '  *) exec "$STUB_GEMEINSAM/curl" "$@" ;;' \
  'esac' \
  '[ -n "$art" ] || exec "$STUB_GEMEINSAM/curl" "$@"' \
  'case "$art" in weg) exit 7 ;; schweigt) exec sleep 30 ;; esac' \
  'if [ "$wo" = zustand ]; then' \
  '  n=$(( $(cat "$STUB_POST/ton-zahl" 2>/dev/null || echo 0) + 1 ))' \
  '  echo "$n" > "$STUB_POST/ton-zahl"' \
  'else' \
  '  n="$(cat "$STUB_POST/ton-zahl" 2>/dev/null || echo 1)"' \
  'fi' \
  'cat "$STUB_TON_DATEN/$art-$wo-$n.json" 2>/dev/null || cat "$STUB_TON_DATEN/$art-$wo.json"' \
  > "$EIGEN/curl"

printf '%s\n' \
  '#!/usr/bin/env bash' \
  'printf "%s\n" "**** List of CAPTURE Hardware Devices ****"' \
  'printf "%s\n" "card 0: USB [Scarlett 2i2 USB], device 0: USB Audio [USB Audio]"' \
  'printf "%s\n" "  Subdevices: 0/1"' \
  'printf "%s\n" "  Subdevice #0: subdevice #0"' > "$EIGEN/arecord"

# Mit STUB_LSUSB=viel wie an einem echten Rechner: neben dem
# Audiogeraet Wurzel-Hubs, Tastatur, Maus, Stick, Bluetooth (0.6.4: die
# kurze Fassung behaelt davon nur die Scarlett, Bus 001 Device 006).
# Sonst nur Scarlett und Tastatur, damit die Groessen der anderen Faelle
# bleiben.
printf '%s\n' \
  '#!/usr/bin/env bash' \
  '[ "${STUB_LSUSB:-}" = viel ] && printf "%s\n" "Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub"' \
  'printf "%s\n" "Bus 001 Device 006: ID 1235:8210 Focusrite-Novation Scarlett 2i2 3rd Gen"' \
  'printf "%s\n" "Bus 001 Device 003: ID 046d:c31c Logitech, Inc. Keyboard K120"' \
  '[ "${STUB_LSUSB:-}" = viel ] || exit 0' \
  'printf "%s\n" "Bus 001 Device 004: ID 046d:c077 Logitech, Inc. Mouse M105"' \
  'printf "%s\n" "Bus 001 Device 016: ID 0951:1666 Kingston Technology DataTraveler 100 G3/G4/SE9 G2/50 Kyson"' \
  'printf "%s\n" "Bus 001 Device 007: ID 8087:0026 Intel Corp. AX201 Bluetooth"' \
  'printf "%s\n" "Bus 002 Device 001: ID 1d6b:0003 Linux Foundation 3.0 root hub"' > "$EIGEN/lsusb"

chmod 755 "$EIGEN"/*
export PATH="$EIGEN:$GEMEINSAM:$PATH"
export STUB_GEMEINSAM="$GEMEINSAM" STUB_TEE_ECHT="$TEE_ECHT"

# ------------------------------------------------------ Testdaten
DATEN="$BASIS/journal"
mkdir -p "$DATEN"
printf '%s\n' \
  '2026-11-12T09:14:03+0100 gemeinde kernel: python3 invoked oom-killer: gfp_mask=0x140cca, order=0, oom_score_adj=0' \
  '2026-11-12T09:14:03+0100 gemeinde kernel: Out of memory: Killed process 4242 (python3) total-vm:23456789kB, anon-rss:9876543kB' \
  '2026-11-12T09:14:04+0100 gemeinde kernel: usb 1-4: new high-speed USB device number 5' > "$DATEN/kern.txt"
printf '%s\n' \
  '2026-11-12T09:14:04+0100 gemeinde systemd[1]: devarenu.service: A process of this unit has been killed by the OOM killer.' \
  '2026-11-12T09:14:05+0100 gemeinde systemd[1]: devarenu.service: Main process exited, code=killed, status=9/KILL' \
  "2026-11-12T09:14:05+0100 gemeinde systemd[1]: devarenu.service: Failed with result 'oom-kill'." \
  '2026-11-12T09:14:06+0100 gemeinde python[5151]: Aufnahme beendet' \
  '2026-11-12T09:14:07+0100 gemeinde python[5151]: [  12] 4.2s Ton, STT 0.81s | GEHEIM-PREDIGT memory kill oom' \
  '2026-11-12T09:14:08+0100 gemeinde python[5151]: [   .] 2.1s Ton, sammle | GEHEIM-PREDIGT Memory' \
  '2026-11-12T09:14:09+0100 gemeinde python[5151]: Nachricht aus dem Saal (de): GEHEIM-ZUSCHRIFT killt den Speicher' \
  '2026-11-12T09:14:10+0100 gemeinde python[5151]: Manuskript: GEHEIM-MANUSKRIPT oom' \
  '2026-11-14T13:02:10+0100 gemeinde systemd[1]: devarenu.service: Main process exited, code=killed, status=15/TERM' \
  '2026-11-14T13:02:11+0100 gemeinde systemd[1]: devarenu-llama.service: Consumed 3min 12.345s CPU time, 9.1G memory peak.' \
  '2026-11-14T13:02:12+0100 gemeinde systemd[1]: devarenu-llama.service: Deactivated successfully.' \
  > "$DATEN/dienste.txt"
printf '%s\n' \
  '2026-11-16T08:30:41+0100 gemeinde python[811]: cuda_abwarten: CUDA meldet 1 Geraet nach 4 s' \
  '2026-11-16T08:30:52+0100 gemeinde python[830]: startkette: llama-server rechnet auf der Karte (9.6 GB)' \
  '2026-11-16T08:31:20+0100 gemeinde python[811]: Startkette: bereit nach 41.2 s (Grafikkarte ok 4.0 s; Sprachmodell (llama-server) ok 12.3 s; Spracherkennung (Whisper) ok 20.1 s).' \
  '2026-11-16T08:31:21+0100 gemeinde python[811]: Pult unter http://10.0.0.1:8000/pult' > "$DATEN/start.txt"
printf '%s\n' \
  '# /etc/systemd/system/devarenu-llama.service' \
  '# MemoryMax=10G  ein Kommentar, der nicht hinausgeht' \
  'ExecStart=/opt/devarenu-llama/llama-server -m /opt/m.gguf --port 8081 --cache-ram 0' \
  'ExecStartPost=~/Devarenu/.venv/bin/python -u ~/Devarenu/startkette.py llama /opt/devarenu-llama/llama-server 8081' \
  'MemoryHigh=9G' 'MemoryMax=10G' 'Restart=on-failure' > "$DATEN/devarenu-llama.service"
printf '%s\n' \
  '# /etc/systemd/system/devarenu.service' \
  'Environment=DEVARENU_STARTKETTE=1' 'Environment=DEVARENU_WLAN=geheim' \
  'TimeoutStopSec=30' 'MemoryHigh=5G' 'MemoryMax=7G' \
  'ExecStopPost=-~/Devarenu/.venv/bin/python ~/Devarenu/dienst_ende.py' \
  > "$DATEN/devarenu.service"
# Zum Ton (0.6.3). Die Zeilen mit GEHEIM-PREDIGT zeigen einen Abschnitt
# und duerfen nie hinaus, auch wenn "Kanal" oder "Tonstrom" darin steht.
printf '%s\n' \
  '2026-12-10T07:12:01+0100 gemeinde python[811]: Mikrofon offen: 48000 Hz -> 16000 Hz, Kanal L.' \
  '2026-12-10T07:12:15+0100 gemeinde python[811]: Tonstrom tot (seit ueber 9 s kein Block), oeffne Scarlett 2i2 USB neu.' \
  '2026-12-10T07:12:16+0100 gemeinde python[811]: Tonstrom wieder offen.' \
  '2026-12-10T07:12:20+0100 gemeinde python[811]:   Audio: input overflow' \
  '2026-12-10T07:13:02+0100 gemeinde python[811]: [  12] 4.2s Ton, STT 0.81s, gesamt 1.20s | GEHEIM-PREDIGT Kanal Geraet Tonquelle' \
  '2026-12-10T07:13:05+0100 gemeinde python[811]: [   .] 2.1s Ton, sammle | GEHEIM-PREDIGT Tonstrom Mikrofon' \
  '2026-12-10T07:13:06+0100 gemeinde python[811]: [   !] Notbremse nach 30s | GEHEIM-PREDIGT Kanal' \
  '2026-12-10T07:13:07+0100 gemeinde python[811]: Nachricht aus dem Saal (de): GEHEIM-PREDIGT am Geraet' \
  '2026-12-10T07:13:08+0100 gemeinde python[811]: Whisper laedt das Modell' > "$DATEN/ton-dienst.txt"
printf '%s\n' \
  '2026-12-10T07:11:58+0100 gemeinde kernel: usb 1-4: USB disconnect, device number 5' \
  '2026-12-10T07:11:59+0100 gemeinde kernel: usb 1-4: new high-speed USB device number 6 using xhci_hcd' \
  '2026-12-10T07:12:00+0100 gemeinde kernel: usb 1-4: 1:1: cannot set freq 48000 to ep 0x81' \
  '2026-12-10T07:12:00+0100 gemeinde kernel: EXT4-fs (sda2): mounted filesystem with ordered data mode' \
  > "$DATEN/ton-kern.txt"
# Was ALSA und /sys zeigen (DEVARENU_ASOUND, DEVARENU_USB_SYS).
ASOUND_ATTRAPPE="$BASIS/asound"
mkdir -p "$ASOUND_ATTRAPPE/card0/pcm0c/sub0" "$ASOUND_ATTRAPPE/card1/pcm0c/sub0"
printf '%s\n' \
  ' 0 [USB            ]: USB-Audio - Scarlett 2i2 USB' \
  '                      Focusrite Scarlett 2i2 USB at usb-0000:00:14.0-4, high speed' \
  ' 1 [PCH            ]: HDA-Intel - HDA Intel PCH' \
  '                      HDA Intel PCH at 0xf7f10000 irq 31' > "$ASOUND_ATTRAPPE/cards"
printf '%s\n' 'access: RW_INTERLEAVED' 'format: S32_LE' 'subformat: STD' \
  'channels: 2' 'rate: 48000 (48000/1)' 'period_size: 1024' 'buffer_size: 4096' \
  > "$ASOUND_ATTRAPPE/card0/pcm0c/sub0/hw_params"
printf '%s\n' 'state: RUNNING' 'owner_pid   : 811' > "$ASOUND_ATTRAPPE/card0/pcm0c/sub0/status"
printf '%s\n' 'closed' > "$ASOUND_ATTRAPPE/card1/pcm0c/sub0/hw_params"
USB_ATTRAPPE="$BASIS/usb"
mkdir -p "$USB_ATTRAPPE/1-4" "$USB_ATTRAPPE/1-4:1.0" "$USB_ATTRAPPE/1-4:1.1" \
         "$USB_ATTRAPPE/1-5" "$USB_ATTRAPPE/1-5:1.0"
printf '%s\n' 'Scarlett 2i2 USB' > "$USB_ATTRAPPE/1-4/product"
printf '%s\n' 'Focusrite' > "$USB_ATTRAPPE/1-4/manufacturer"
printf '%s\n' 1235 > "$USB_ATTRAPPE/1-4/idVendor"
printf '%s\n' 8210 > "$USB_ATTRAPPE/1-4/idProduct"
printf '%s\n' 480 > "$USB_ATTRAPPE/1-4/speed"
printf '%s\n' 1 > "$USB_ATTRAPPE/1-4/busnum"
printf '%s\n' 6 > "$USB_ATTRAPPE/1-4/devnum"
printf '%s\n' 1 > "$USB_ATTRAPPE/1-5/busnum"
printf '%s\n' 3 > "$USB_ATTRAPPE/1-5/devnum"
printf '%s\n' 01 > "$USB_ATTRAPPE/1-4:1.0/bInterfaceClass"
printf '%s\n' 01 > "$USB_ATTRAPPE/1-4:1.1/bInterfaceClass"
printf '%s\n' 'USB Keyboard' > "$USB_ATTRAPPE/1-5/product"
printf '%s\n' 03 > "$USB_ATTRAPPE/1-5:1.0/bInterfaceClass"
# Die Antworten des Servers. Mit Feldern, die NICHT hinausgehen duerfen.
TON_DATEN="$BASIS/ton"
mkdir -p "$TON_DATEN"
export STUB_TON_DATEN="$TON_DATEN"
GEHEIM_FELDER='"gemeinde": "GEHEIM-GEMEINDE", "kontakt": "GEHEIM-KONTAKT", "letzte": ["GEHEIM-PREDIGT"], "prompt": "GEHEIM-PROMPT"'
printf '{"live": true, "audio_quelle": 0.04, "ton": null, %s}\n' "$GEHEIM_FELDER" \
  > "$TON_DATEN/laeuft-zustand.json"
printf '{"lage": "ruhig", "lage_text": "GEHEIM-PEGELTEXT", "jetzt": 0.0123, "spitze": 0.0456}\n' \
  > "$TON_DATEN/laeuft-pegel.json"
# haengt: das Alter waechst mit jeder Abfrage um 5 s, der Pegel steht.
for n in 1 2 3 4 5 6; do
  printf '{"live": true, "audio_quelle": %s, "ton": null, %s}\n' \
    "$((7 + 5 * n)).3" "$GEHEIM_FELDER" > "$TON_DATEN/haengt-zustand-$n.json"
done
printf '{"lage": "ruhig", "jetzt": 0.0031, "spitze": 0.0031}\n' > "$TON_DATEN/haengt-pegel.json"
# stockt: das Bild aus Rostock -- ein paar Bloecke, dann Stillstand, und
# ab der vierten Abfrage meldet die Tonquelle "neu geoeffnet".
n=0
for alter in 0.1 3.8 12.5 0.2 7.0 14.9; do
  n=$((n + 1))
  ton=null
  [ "$n" -ge 4 ] && ton='{"lage": "neu_geoeffnet", "name": "Scarlett 2i2 USB", "einzelheit": ""}'
  printf '{"live": true, "audio_quelle": %s, "ton": %s, %s}\n' \
    "$alter" "$ton" "$GEHEIM_FELDER" > "$TON_DATEN/stockt-zustand-$n.json"
done
cp "$TON_DATEN/haengt-pegel.json" "$TON_DATEN/stockt-pegel.json"
# Viel Journal: ergibt drei Meldungen (0.6.2: zwei).
VIEL="$BASIS/journal-viel"
cp -r "$DATEN" "$VIEL"
for i in $(seq 10 59); do
  printf '2026-11-%02dT03:00:%02d+0100 gemeinde kernel: Out of memory: Killed process %d (llama-server) total-vm:1234567890kB, anon-rss:1234567890kB, file-rss:0kB, shmem-rss:0kB, UID:1000 pgtables:12345kB oom_score_adj:0\n' \
    $((i / 5)) "$i" "$((4000 + i))" >> "$VIEL/kern.txt"
  printf '2026-11-%02dT03:00:%02d+0100 gemeinde llama-server[%d]: load_tensors: CUDA0 model buffer size = 7000.00 MiB, memory used %d MiB, memory free 1234 MiB, und noch etwas Text\n' \
    $((i / 5)) "$i" "$((6000 + i))" "$i" >> "$VIEL/dienste.txt"
done

# ============================================ A) systembericht.sh fuer sich
KOPIE="$BASIS/kopie"
mkdir -p "$KOPIE/.venv/bin" "$KOPIE/update/startkette"
for f in systembericht.sh tonjournal.sh meldung.sh startkette.py cuda_abwarten.py \
         entwicklung.py zustand.py config.py VERSION; do
  cp "$ECHT/$f" "$KOPIE/$f"
done
ln -sf "$(command -v python3)" "$KOPIE/.venv/bin/python"
printf '{"ntfy": "%s/pruefstand-thema-GEHEIM-NTFY"}\n' "$NIRGENDS" > "$KOPIE/meldung.json"
chmod 600 "$KOPIE/meldung.json"
# Fassung 3: zustand.laden() legte dafuer eine Sicherung an. Der Bericht
# darf das nicht (er laeuft als root) -- geprueft in A10.
printf '{"fassung": 3, "geraet": 4, "geraet_name": "Scarlett 2i2 USB", "geraet_kanal": 1, "geraet_kanaele": 2, "wlan": {"ssid": "GEHEIM-SSID", "passwort": "GEHEIM-WLAN"}, "pult_passwort": "GEHEIM-HASH", "kontakt": "GEHEIM-KONTAKT", "wlan_passwort": "GEHEIM-ZUSTAND", "predigt": "GEHEIM-PREDIGT"}\n' \
  > "$KOPIE/zustand.json"
printf '{"router": false, "schluessel": "GEHEIM-NETZ"}\n' > "$KOPIE/netz.json"
# Die Startkette, wie sie nach einem guten Start dasteht -- fuer einen
# Prozess, der lebt (dieses Skript).
for s in karte-llama:karte llama:llama whisper:whisper; do
  printf '{"schritt": "%s", "zustand": "ok", "grund": "", "dauer_s": 4.0, "pid": %d}\n' \
    "${s#*:}" "$$" > "$KOPIE/update/startkette/${s%%:*}.json"
done
printf 'Datei steht nur da\n' > "$KOPIE/devarenu-llama.service"

# Die Tonprobe laeuft hier ohne Abstand (DEVARENU_TON_ABSTAND=0) und
# findet laufenden Ton, wenn der Fall nichts anderes sagt. Den vollen
# Abstand von 5 s rechnet A9 nach.
bericht() {  # $1 Fall, $2 Journaldaten, dann Umgebung -> Ausgabe in $BASIS/a-$1.*
  local fall="$1" daten="$2"; shift 2
  rm -rf "$BASIS/post-$fall"; mkdir -p "$BASIS/post-$fall"
  local beginn=$SECONDS
  ( cd "$KOPIE" && env STUB_BERICHT="$daten" STUB_POST="$BASIS/post-$fall" \
      DEVARENU_CURL="$EIGEN/ntfy_curl" DEVARENU_UNIT_ORDNER="$KOPIE" \
      DEV_VERSION="$NEU" DEV_HIER=0.6.0 DEV_REF="refs/online/v$NEU" \
      DEVARENU_TON_ABSTAND=0 STUB_TON=laeuft \
      DEVARENU_ASOUND="$ASOUND_ATTRAPPE" DEVARENU_USB_SYS="$USB_ATTRAPPE" \
      "$@" bash ./systembericht.sh </dev/null ) > "$BASIS/a-$fall.aus" 2>&1
  echo "$?" > "$BASIS/a-$fall.rc"
  echo $((SECONDS - beginn)) > "$BASIS/a-$fall.dauer"
  farblos "$BASIS/a-$fall.aus" > "$BASIS/a-$fall.klar"
  # Alle Meldungen hintereinander (0.6.3: bis zu drei). Die Attrappe
  # schreibt jeden Text ohne Zeilenende -- daher das echo dazwischen.
  local f
  for f in "$BASIS/post-$fall"/[0-9]*.text; do
    [ -f "$f" ] && { cat "$f"; echo; }
  done > "$BASIS/post-$fall/alle.txt"
}
text() { cat "$BASIS/post-$1/$2.text" 2>/dev/null; }

titel "A1) Ein Bericht, alles gut"
bericht gut "$DATEN"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-gut.rc")"
pruefe "genau eine Zeile auf dem Bildschirm" 1 "$(grep -c . "$BASIS/a-gut.klar")"
# Drei Meldungen seit 0.6.3: Kurzfassung, Rest, Ton. Die Einzelheiten
# stehen darum unten in alle.txt, die Kurzfassung in der ersten.
pruefe "  und die sagt geschickt" "ok    Systembericht geschickt (3 Meldungen)" \
  "$(sed 's/^ *//' "$BASIS/a-gut.klar")"
pruefe "drei Meldungen hinausgegangen" 3 "$(cat "$BASIS/post-gut/zahl" 2>/dev/null)"
pruefe "die Kurzfassung steht oben" \
  "Systembericht nach dem Update (0.6.0 -> $NEU, ueber das Netz)" \
  "$(text gut 1 | head -n 1)"
pruefe "  Bereit: ja" "ja" "$(text gut 1 | sed -n 's/^Bereit: *//p')"
pruefe "  Startdauer aus dem Journal" "41.2 s (Journal 2026-11-16T08:31:20+0100)" \
  "$(text gut 1 | sed -n 's/^Startdauer: *//p')"
pruefe "  Speicher und Swap" "15Gi gesamt, 3.6Gi verfuegbar, Swap 4.0Gi" \
  "$(text gut 1 | sed -n 's/^Speicher: *//p')"
pruefe "  wie weit das Journal reicht" \
  "ab 2026-11-02 08:01:12 CET (2 Start(s) im Journal)" \
  "$(text gut 1 | sed -n 's/^Journal: *//p')"
pruefe "  auffaellig: der oom-kill im Kernel" "ja" \
  "$(ja_nein grep -q '^- Kernel-Journal: 2 Zeile(n) zu oom in 14 Tagen$' "$BASIS/post-gut/1.text")"
# Gezaehlt nur die beiden echten Ereignisse ("OOM killer", "oom-kill"),
# nicht das Beenden mit TERM, nicht "memory peak", nicht das KILL danach
# (0.6.2; Rostock zaehlte vorher 2072).
pruefe "  auffaellig: der oom-kill beim Dienst, nur echte Ereignisse" "ja" \
  "$(ja_nein grep -q '^- Dienste: 2 Zeile(n) zu oom-Ereignissen in 14 Tagen$' "$BASIS/post-gut/1.text")"
pruefe "  aufgelistet bleiben auch TERM und memory peak" "ja ja" \
  "$(for w in 'status=15/TERM' 'memory peak'; do ja_nein grep -q "$w" "$BASIS/post-gut/alle.txt"; done | paste -sd ' ')"
pruefe "  gewartet: 0 s (die Kette war fertig)" "0 s auf die Startkette" \
  "$(text gut 1 | sed -n 's/^Gewartet: *//p')"
pruefe "  sonst nichts auffaellig (Startkette ok, Units vollstaendig)" 2 \
  "$(text gut 1 | grep -c '^- ')"
for abschnitt in "startkette.py --stand" "free -h" "swapon --show" \
                 "systemctl is-active systemd-oomd" \
                 "Kernel, 14 Tage" "devarenu, devarenu-llama, systemd-oomd, 14 Tage" \
                 "systemctl cat devarenu-llama" "systemctl cat devarenu:"; do
  pruefe "Abschnitt: $abschnitt" "ja" \
    "$(ja_nein grep -qF "== $abschnitt" "$BASIS/post-gut/alle.txt")"
done
pruefe "  und die erste ist nur die Kurzfassung" "nein" \
  "$(ja_nein grep -q '^== ' "$BASIS/post-gut/1.text")"
pruefe "Startkette nach Schritt" "ja" \
  "$(ja_nein grep -qE '^Spracherkennung \(Whisper\) +ok, 4.0 s$' "$BASIS/post-gut/alle.txt")"
pruefe "die Kernel-Zeile ohne USB, ohne Rechnernamen" \
  "2026-11-12T09:14:03+0100 kernel: Out of memory: Killed process 4242 (python3) total-vm:23456789kB, anon-rss:9876543kB" \
  "$(grep 'Killed process 4242' "$BASIS/post-gut/alle.txt")"
pruefe "die Dienstzeilen ohne 'Aufnahme beendet'" "nein" \
  "$(ja_nein grep -q 'Aufnahme beendet' "$BASIS/post-gut/alle.txt")"
# 0.6.4: die oom-Abschnitte ohne ABSCHNITT_ZEILE -- dort stand "memory"
# oder "kill" mitten im Predigttext und ging bis 0.6.3 hinaus.
pruefe "oom vom Dienst: keine Abschnittszeile, Zuschrift, Manuskript" "" \
  "$(grep -oE 'GEHEIM-[A-Z]*|sammle|STT [0-9]|Nachricht aus dem Saal|Manuskript' "$BASIS/post-gut/alle.txt" | sort -u | paste -sd ' ')"
pruefe "die Startkette ohne die Pult-Zeile" "nein" \
  "$(ja_nein grep -q 'Pult unter' "$BASIS/post-gut/alle.txt")"
pruefe "Unit-Zeilen: nur die genannten, kein Kommentar" \
  "ExecStart=/opt/devarenu-llama/llama-server -m /opt/m.gguf --port 8081 --cache-ram 0|MemoryHigh=9G|MemoryMax=10G" \
  "$(grep -E '^(ExecStart=|Memory)' "$BASIS/post-gut/alle.txt" | grep -v 7G | grep -v 5G | paste -sd '|')"
pruefe "aus devarenu.service nicht die WLAN-Zeile" "nein" \
  "$(ja_nein grep -q 'DEVARENU_WLAN' "$BASIS/post-gut/alle.txt")"
pruefe "nichts aus zustand.json, netz.json, meldung.json" "" \
  "$(cat "$BASIS"/post-gut/*.text "$BASIS"/post-gut/*.kopf | grep -o 'GEHEIM-[A-Z]*' | sort -u | paste -sd ' ')"
pruefe "kein festes Datum in systembericht.sh" "" \
  "$(grep -v '^ *#' "$ECHT/systembericht.sh" | grep -oE '20[0-9]{2}-[0-9]{2}-[0-9]{2}|[0-9]{1,2}\.[0-9]{1,2}\.20[0-9]{2}' | paste -sd ' ')"
pruefe "jede Meldung ist unter 4096 Bytes" "ja ja ja" \
  "$(for n in 1 2 3; do [ "$(wc -c < "$BASIS/post-gut/$n.text")" -le 4096 ] && echo ja || echo nein; done | paste -sd ' ')"
pruefe "Betreff" "Title: Devarenu $(hostname): Systembericht $NEU (1/3)" \
  "$(grep '^Title:' "$BASIS/post-gut/1.kopf")"
pruefe "  die dritte ist der Ton" "== Ton: Tonstrom, 6 Abfragen im Abstand von 0 s (/api/zustand, /api/pegel)" \
  "$(text gut 3 | head -n 1)"

titel "A2) Viel Journal: drei Meldungen, Kurzfassung zuerst (0.6.2: zwei)"
bericht viel "$VIEL"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-viel.rc")"
pruefe "die Zeile" "ok    Systembericht geschickt (3 Meldungen)" \
  "$(sed 's/^ *//' "$BASIS/a-viel.klar")"
pruefe "drei Meldungen" 3 "$(cat "$BASIS/post-viel/zahl" 2>/dev/null)"
pruefe "die erste ist die Kurzfassung" "Systembericht nach dem Update (0.6.0 -> $NEU, ueber das Netz)" \
  "$(text viel 1 | head -n 1)"
pruefe "  und nur sie" "nein" "$(ja_nein grep -q '^== ' "$BASIS/post-viel/1.text")"
pruefe "die zweite beginnt mit der Startkette" "== startkette.py --stand" \
  "$(text viel 2 | head -n 1)"
pruefe "  und hat keinen Ton" "nein" "$(ja_nein grep -q '^== Ton' "$BASIS/post-viel/2.text")"
pruefe "die dritte ist der Ton" "== Ton: Tonstrom, 6 Abfragen im Abstand von 0 s (/api/zustand, /api/pegel)" \
  "$(text viel 3 | head -n 1)"
pruefe "die Betreffe (1/3), (2/3), (3/3)" "(1/3) (2/3) (3/3)" \
  "$(grep -ho '([123]/3)$' "$BASIS/post-viel/1.kopf" "$BASIS/post-viel/2.kopf" "$BASIS/post-viel/3.kopf" | paste -sd ' ')"
pruefe "alle unter 4096 Bytes" "ja ja ja" \
  "$(for n in 1 2 3; do [ "$(wc -c < "$BASIS/post-viel/$n.text")" -le 4096 ] && echo ja || echo nein; done | paste -sd ' ')"
KERN_KOPF="$(text viel 2 | grep '^== Kernel')"
pruefe "aus dem Kernel weniger Zeilen, und das steht dabei" "ja" \
  "$(printf '%s' "$KERN_KOPF" | grep -qE '\(letzte [0-9]+ von 52\)$' && echo ja || echo "nein ($KERN_KOPF)")"
N_KERN="$(printf '%s' "$KERN_KOPF" | sed -nE 's/.*letzte ([0-9]+) von.*/\1/p')"
pruefe "  so viele, wie der Kopf sagt" "${N_KERN:-?}" \
  "$(text viel 2 | sed -n '/^== Kernel/,/^$/p' | grep -c 'kernel:')"
pruefe "  und die neueste ist dabei" "ja" \
  "$(ja_nein grep -q 'Killed process 4059 ' "$BASIS/post-viel/2.text")"
pruefe "  die Units fehlen nicht" "ja ja" \
  "$(for w in 'ExecStartPost=' 'TimeoutStopSec=30'; do ja_nein grep -q "^$w" "$BASIS/post-viel/2.text"; done | paste -sd ' ')"
pruefe "  nichts abgeschnitten" "nein" \
  "$(ja_nein grep -q 'gekuerzt, die Meldung waere zu lang' "$BASIS/post-viel/2.text")"
pruefe "Zeilen auf 160 Zeichen gekuerzt" "ja" \
  "$(ja_nein grep -q ' \[\.\.\.\]$' "$BASIS/post-viel/2.text")"
pruefe "die Kurzfassung zaehlt alle 52 Kernel-Zeilen" "ja" \
  "$(ja_nein grep -q '^- Kernel-Journal: 52 Zeile(n) zu oom in 14 Tagen$' "$BASIS/post-viel/1.text")"
pruefe "  und bei den Diensten nur oom-Ereignisse, nicht jedes 'memory'" "ja" \
  "$(ja_nein grep -q '^- Dienste: 2 Zeile(n) zu oom-Ereignissen in 14 Tagen$' "$BASIS/post-viel/1.text")"

titel "A3) Leeres Journal, kein Swap, keine Units"
LEER="$BASIS/journal-leer"; mkdir -p "$LEER"
bericht leer "$LEER" STUB_SWAP=0B
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-leer.rc")"
pruefe "geschickt" "ok    Systembericht geschickt" "$(sed 's/^ *//' "$BASIS/a-leer.klar")"
pruefe "Kernel: leer heisst leer, mit dem Journalbeginn" "ja" \
  "$(ja_nein grep -q '^(leer: keine Zeile in 14 Tagen, Journal ab 2026-11-02 08:01:12 CET' "$BASIS/post-leer/1.text")"
pruefe "Bereit: unbekannt" "unbekannt: keine Zeile der Startkette seit dem Einschalten" \
  "$(text leer 1 | sed -n 's/^Bereit: *//p')"
pruefe "auffaellig: kein Swap" "ja" "$(ja_nein grep -q '^- kein Swap$' "$BASIS/post-leer/1.text")"
pruefe "auffaellig: devarenu.service unbekannt" "ja" \
  "$(ja_nein grep -q '^- systemctl kennt devarenu.service nicht$' "$BASIS/post-leer/1.text")"

titel "A4) Stick-Weg ohne Netz: nicht warten, vormerken"
rm -f "$KOPIE/meldung-offen.txt"
bericht stick "$DATEN" DEV_REF="refs/stick/v$NEU" STUB_POST_RC=7
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-stick.rc")"
pruefe "die Zeile" "!     Systembericht nicht geschickt: ging nicht hinaus, liegt vorgemerkt" \
  "$(sed 's/^ *//' "$BASIS/a-stick.klar")"
pruefe "vorgemerkt in meldung-offen.txt" "ja" \
  "$(ja_nein grep -q 'Systembericht nach dem Update (0.6.0 -> '"$NEU"', vom Stick)' "$KOPIE/meldung-offen.txt")"
pruefe "ohne Warten (unter 10 s)" "ja" \
  "$([ "$(cat "$BASIS/a-stick.dauer")" -lt 10 ] && echo ja || echo nein)"
rm -f "$KOPIE/meldung-offen.txt"

titel "A5) Keine Rueckmeldung eingerichtet"
mv "$KOPIE/meldung.json" "$KOPIE/meldung.json.weg"
bericht ohne "$DATEN"
mv "$KOPIE/meldung.json.weg" "$KOPIE/meldung.json"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-ohne.rc")"
pruefe "die Zeile" "!     Systembericht nicht geschickt: keine Rueckmeldung eingerichtet (meldung.json fehlt)" \
  "$(sed 's/^ *//' "$BASIS/a-ohne.klar")"
pruefe "nichts vorgemerkt" "nein" "$(ja_nein test -e "$KOPIE/meldung-offen.txt")"

titel "A6) Entwicklungsrechner"
: > "$KOPIE/ENTWICKLUNG"
printf '%s\n' '#!/usr/bin/env python3' 'raise SystemExit(0)' > "$KOPIE/entwicklung.py"
bericht entw "$DATEN"
rm -f "$KOPIE/ENTWICKLUNG"; cp "$ECHT/entwicklung.py" "$KOPIE/entwicklung.py"
pruefe "die Zeile" "!     Systembericht nicht geschickt: Entwicklungsrechner, hier wird nichts gesendet" \
  "$(sed 's/^ *//' "$BASIS/a-entw.klar")"
pruefe "nichts hinausgegangen" "" "$(cat "$BASIS/post-entw/zahl" 2>/dev/null)"

# Whisper in der Startkette, wie es nach dem Neustart dasteht.
whisper_stand() {  # $1 Zustand
  printf '{"schritt": "whisper", "zustand": "%s", "grund": "", "dauer_s": 4.0, "pid": %d}\n' \
    "$1" "$$" > "$KOPIE/update/startkette/whisper.json"
}

titel "A7) Die Startkette laeuft noch: warten, bis sie fertig ist (0.6.2)"
whisper_stand laeuft
( sleep 5; whisper_stand ok ) &
NACHZUEGLER=$!
bericht warten "$DATEN"
wait "$NACHZUEGLER" 2>/dev/null
GEW="$(text warten 1 | sed -nE 's/^Gewartet: *([0-9]+) s auf die Startkette$/\1/p')"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 ok    Systembericht geschickt (3 Meldungen)" \
  "$(cat "$BASIS/a-warten.rc") $(sed 's/^ *//' "$BASIS/a-warten.klar")"
pruefe "gewartet, bis Whisper fertig war (4 bis 12 s)" "ja" \
  "$([ -n "$GEW" ] && [ "$GEW" -ge 4 ] && [ "$GEW" -le 12 ] && echo ja || echo "nein (${GEW:-?})")"
pruefe "im Bericht steht Whisper fertig, nicht mitten im Laden" "ja" \
  "$(ja_nein grep -qE '^Spracherkennung \(Whisper\) +ok, 4.0 s$' "$BASIS/post-warten/alle.txt")"
pruefe "nichts zur Startkette auffaellig" "nein" \
  "$(ja_nein grep -q '^- Startkette' "$BASIS/post-warten/1.text")"

titel "A8) Die Startkette wird nicht fertig: hoechstens so lange, dann sagen"
whisper_stand laeuft
bericht nicht-fertig "$DATEN" DEVARENU_BERICHT_WARTEN=4
GEW="$(text nicht-fertig 1 | sed -nE 's/^Gewartet: *([0-9]+) s auf die Startkette$/\1/p')"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 ok    Systembericht geschickt (3 Meldungen)" \
  "$(cat "$BASIS/a-nicht-fertig.rc") $(sed 's/^ *//' "$BASIS/a-nicht-fertig.klar")"
pruefe "nicht laenger als die Grenze gewartet (4 bis 6 s)" "ja" \
  "$([ -n "$GEW" ] && [ "$GEW" -ge 4 ] && [ "$GEW" -le 6 ] && echo ja || echo "nein (${GEW:-?})")"
pruefe "auffaellig: noch nicht fertig, mit der Zeit" "ja" \
  "$(ja_nein grep -q "^- Startkette nach $GEW s Warten noch nicht fertig$" "$BASIS/post-nicht-fertig/1.text")"
pruefe "  und welcher Schritt" "ja" \
  "$(ja_nein grep -qE '^- Startkette: Spracherkennung \(Whisper\) laeuft' "$BASIS/post-nicht-fertig/1.text")"

titel "A9) Schlechtester Fall: 60 s gewartet, 30 s Tonprobe ohne Antwort, meldung.sh ueberhoert SIGTERM"
# Die Rechnung hinter den 190 s in aktualisierung.sh: 60 s Warten, 30 s
# Tonprobe (0.6.3; sechs Abfragen im Abstand von 5 s, keine antwortet),
# dann senden() bis FRIST (85 s nach der Probe), dann 5 s bis SIGKILL.
# Die Kurzfassung geht durch, die naechste Meldung haengt: so reicht
# senden() bis FRIST, auch wenn es mehrere Meldungen sind.
cp "$KOPIE/meldung.sh" "$BASIS/meldung-a9-echt.sh"
printf '%s\n' '#!/usr/bin/env bash' \
  "# Attrappe (systembericht_test.sh A9): taub beim Systembericht" \
  'case "${1:-}" in *"(1/"*) exit 0 ;; esac' \
  "trap '' TERM; sleep 603; exit 0" > "$KOPIE/meldung.sh"
bericht schlimm "$DATEN" DEVARENU_TON_ABSTAND=5 STUB_TON=schweigt
cp "$BASIS/meldung-a9-echt.sh" "$KOPIE/meldung.sh"
whisper_stand ok
D9="$(cat "$BASIS/a-schlimm.dauer")"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-schlimm.rc")"
pruefe "die Zeile" "!     Systembericht zum Teil nicht geschickt: Kurzfassung ja, Einzelheiten meldung.sh kam nicht in der Zeitgrenze durch" \
  "$(sed 's/^ *//' "$BASIS/a-schlimm.klar")"
pruefe "fertig binnen 185 s, unter den 190 von aktualisierung.sh" "ja" \
  "$([ "$D9" -ge 170 ] && [ "$D9" -le 185 ] && echo ja || echo "nein ($D9 s)")"
pruefe "kein sleep 603 bleibt zurueck (timeout -k 5)" "nein" \
  "$(ja_nein pgrep -f 'sleep 603' -u "$UID")"
pkill -KILL -f 'sleep 603' -u "$UID" 2>/dev/null || true

# ---------------------------------------------------- Ton (0.6.3)
alle_texte() { cat "$BASIS/post-$1/alle.txt" 2>/dev/null; }
ton_kurz() { text "$1" 1 | sed -n 's/^Ton: *//p'; }
alle_hat() {  # $1 Fall, $2 Muster (grep -E) -> ja/nein
  if alle_texte "$1" | grep -qE -- "$2"; then echo ja; else echo nein; fi
}
geschickt_eine_zeile() {  # $1 Fall -> "Rueckgabe Zeilen ok|nicht"
  printf '%s %s %s' "$(cat "$BASIS/a-$1.rc")" "$(grep -c . "$BASIS/a-$1.klar")" \
    "$(grep -q '^ *ok    Systembericht geschickt' "$BASIS/a-$1.klar" && echo ok || echo nicht)"
}

titel "A10) Ton laeuft: Bloecke kommen"
rm -f "$KOPIE"/zustand.json.vor-*
bericht ton-laeuft "$DATEN"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile ton-laeuft)"
pruefe "die Kurzfassung steht oben in der ersten" \
  "Systembericht nach dem Update (0.6.0 -> $NEU, ueber das Netz)" "$(text ton-laeuft 1 | head -n 1)"
pruefe "  mit der Zeile zum Ton" "Bloecke kommen (6 Abfragen, hoechstens 0.0 s alt)" \
  "$(ton_kurz ton-laeuft)"
pruefe "sechs Abfragen, nur die Felder zum Ton" 6 \
  "$(alle_texte ton-laeuft | grep -c '^+0 s: letzter Block vor 0.0 s, Tonquelle -, live ja, Pegel 0.0123, Spitze 0.0456$')"
for abschnitt in "Ton: Tonstrom, 6 Abfragen im Abstand von 0 s" "Ton: gewaehltes Geraet" \
                 "Ton: was das System sieht" "Ton: devarenu, 24 Stunden" "Ton: Kernel, 24 Stunden"; do
  pruefe "Abschnitt: $abschnitt" "ja" "$(alle_hat ton-laeuft "^== $abschnitt")"
done
pruefe "aus zustand.json Geraet und Kanal" \
  "Geraet:     Scarlett 2i2 USB|Kanal:      R (Kanal 2 von 2)" \
  "$(alle_texte ton-laeuft | grep -E '^(Geraet|Kanal): ' | paste -sd '|')"
pruefe "  und keine Sicherung zustand.json.vor-3 (laden() wurde nicht gerufen)" "nein" \
  "$(ja_nein test -e "$KOPIE/zustand.json.vor-3")"
pruefe "der offene Aufnahmekanal mit Zustand und Format" \
  "card0/pcm0c/sub0: state RUNNING, format S32_LE, channels 2, rate 48000 (48000/1), period_size 1024, buffer_size 4096" \
  "$(alle_texte ton-laeuft | grep '^card0/pcm0c')"
pruefe "  der geschlossene nicht" "nein" "$(alle_hat ton-laeuft '^card1/pcm0c')"
pruefe "/proc/asound/cards, arecord -l (ohne 'Subdevice #'), lsusb" "ja ja nein ja" \
  "$(alle_hat ton-laeuft 'USB-Audio - Scarlett 2i2 USB$') $(alle_hat ton-laeuft '^card 0: USB \[Scarlett') $(alle_hat ton-laeuft 'Subdevice #') $(alle_hat ton-laeuft 'ID 1235:8210 Focusrite-Novation')"
pruefe "USB-Audio laut /sys, ohne die Tastatur" \
  "1-4 1235:8210 Focusrite Scarlett 2i2 USB (480 Mbit/s)|nein" \
  "$(alle_texte ton-laeuft | grep '^1-4 ')|$(alle_hat ton-laeuft 'USB Keyboard')"
pruefe "PipeWire: nicht abgefragt, und warum" "ja" \
  "$(alle_hat ton-laeuft '^-- PipeWire/pactl: nicht abgefragt\. Der Bericht laeuft als root ohne$')"
pruefe "Journal: die Zeilen zum Ton" "ja ja ja ja" \
  "$(for w in 'Mikrofon offen: 48000 Hz' 'Tonstrom tot \(seit' 'Tonstrom wieder offen' 'Audio: input overflow'; do alle_hat ton-laeuft "$w"; done | paste -sd ' ')"
pruefe "Journal: keine Abschnittszeile, kein Predigttext, keine Zuschrift" "" \
  "$(alle_texte ton-laeuft | grep -oE 'GEHEIM-PREDIGT|sammle|STT [0-9]|Notbremse|Nachricht aus dem Saal' | sort -u | paste -sd ' ')"
pruefe "  und nichts, was nicht zum Ton gehoert" "nein" "$(alle_hat ton-laeuft 'Whisper laedt')"
pruefe "Kernel: Abriss und Frequenz ja, anderes nein" "ja ja nein nein" \
  "$(alle_hat ton-laeuft 'kernel: usb 1-4: USB disconnect') $(alle_hat ton-laeuft 'cannot set freq 48000') $(alle_hat ton-laeuft 'EXT4-fs') $(alle_hat ton-laeuft 'new high-speed USB device number 6')"
pruefe "nichts aus zustand.json sonst, nichts sonst aus der Serverantwort" "" \
  "$(cat "$BASIS"/post-ton-laeuft/*.text "$BASIS"/post-ton-laeuft/*.kopf | grep -o 'GEHEIM-[A-Z]*' | sort -u | paste -sd ' ')"
pruefe "jede Meldung unter 4096 Bytes" "" \
  "$(for f in "$BASIS"/post-ton-laeuft/*.text; do [ "$(wc -c < "$f")" -le 4096 ] || echo "${f##*/}"; done)"

titel "A11) Ton haengt: das Alter waechst"
bericht ton-haengt "$DATEN" STUB_TON=haengt
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile ton-haengt)"
pruefe "in der Kurzfassung" "letzter Block vor 37.3 s, haengt" "$(ton_kurz ton-haengt)"
pruefe "die sechs Abfragen, das Alter waechst" "12.3 17.3 22.3 27.3 32.3 37.3" \
  "$(alle_texte ton-haengt | sed -nE 's/^\+[0-9]+ s: letzter Block vor ([0-9.]+) s,.*/\1/p' | paste -sd ' ')"
pruefe "  der Pegel steht" 6 "$(alle_texte ton-haengt | grep -c 'Pegel 0.0031, Spitze 0.0031$')"

titel "A12) Ton stockt: das Bild aus Rostock"
bericht ton-stockt "$DATEN" STUB_TON=stockt
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile ton-stockt)"
pruefe "in der Kurzfassung" \
  "stockt, 2 von 6 Abfragen ohne Block seit ueber 10 s (bis 14.9 s); Aufseher hat neu geoeffnet" \
  "$(ton_kurz ton-stockt)"
pruefe "die Lage der Tonquelle in den Abfragen" 3 \
  "$(alle_texte ton-stockt | grep -c 'Tonquelle neu_geoeffnet, Geraet Scarlett 2i2 USB, live ja')"

titel "A13) /api/zustand antwortet nicht"
bericht ton-weg "$DATEN" STUB_TON=weg
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile ton-weg)"
pruefe "in der Kurzfassung" "unbekannt, /api/zustand antwortete nicht (6 Versuche)" \
  "$(ton_kurz ton-weg)"
pruefe "sechsmal 'keine Antwort'" 6 "$(alle_texte ton-weg | grep -c '^+0 s: keine Antwort$')"
pruefe "der Rest des Abschnitts steht trotzdem da" "ja ja" \
  "$(alle_hat ton-weg '^Geraet:     Scarlett') $(alle_hat ton-weg 'Tonstrom wieder offen')"

titel "A14) Programme fehlen: curl, arecord, lsusb, journalctl"
OHNE="$BASIS/ohne"
mkdir -p "$OHNE/bin" "$OHNE/eigen" "$OHNE/gemeinsam"
ln -s /usr/bin/* "$OHNE/bin/" 2>/dev/null
ln -s "$EIGEN"/* "$OHNE/eigen/"
ln -s "$GEMEINSAM"/* "$OHNE/gemeinsam/"
for p in curl arecord lsusb journalctl; do rm -f "$OHNE/bin/$p" "$OHNE/eigen/$p" "$OHNE/gemeinsam/$p"; done
bericht ton-ohne "$DATEN" PATH="$OHNE/eigen:$OHNE/gemeinsam:$OHNE/bin"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile ton-ohne)"
pruefe "in der Kurzfassung" "unbekannt, curl fehlt" "$(ton_kurz ton-ohne)"
pruefe "je eine Zeile 'fehlt'" "ja ja ja" \
  "$(alle_hat ton-ohne '^fehlt: curl$') $(alle_hat ton-ohne '^fehlt: arecord$') $(alle_hat ton-ohne '^fehlt: journalctl$')"
pruefe "ohne lsusb: die Namen aus /sys" "ja ja ja" \
  "$(alle_hat ton-ohne '^-- USB \(fehlt: lsusb') $(alle_hat ton-ohne '^1-4 Scarlett 2i2 USB$') $(alle_hat ton-ohne '^1-5 USB Keyboard$')"
pruefe "  und weiter: Geraet, ALSA, USB-Audio" "ja ja ja" \
  "$(alle_hat ton-ohne '^Geraet:     Scarlett') $(alle_hat ton-ohne '^card0/pcm0c/sub0: state RUNNING') $(alle_hat ton-ohne '^1-4 1235:8210 ')"
pruefe "ohne Warten (unter 10 s)" "ja" \
  "$([ "$(cat "$BASIS/a-ton-ohne.dauer")" -lt 10 ] && echo ja || echo nein)"

titel "A15) Zwei Meldungen: alles zu lang, Rest und Ton passen zusammen"
# Zwei Meldungen gibt es genau dann, wenn Kurzfassung, Rest und Ton
# zusammen ueber GRENZE liegen, Rest und Ton ungekuerzt aber darunter --
# ein Fenster so breit wie die Kurzfassung. Statt einer festen Groesse,
# die beim naechsten Umbau verrutscht: ein kleiner Bericht, dem Zeile um
# Zeile Kernel-Journal zum Ton zuwaechst, bis es mehr als eine Meldung
# wird. Eine Zeile ist kuerzer als die Kurzfassung, also muss das
# Fenster getroffen werden.
# Ohne die Dienstzeilen zum Ton, damit der Anfang sicher in eine
# Meldung passt (mit ihnen waren es schon zwei).
ZWEI="$BASIS/journal-zwei"
mkdir -p "$ZWEI"
ZWEI_ZAHLEN=""
ZWEI_BEI=""
for k in $(seq 0 18); do
  cp "$DATEN/ton-kern.txt" "$ZWEI/ton-kern.txt"
  for i in $(seq 1 "$k"); do
    printf '2026-12-10T07:20:%02d+0100 gemeinde kernel: snd-usb-audio 1-4:1.0: Polsterzeile %02d fuer den Pruefstand, damit der Bericht waechst\n' \
      "$i" "$i" >> "$ZWEI/ton-kern.txt"
  done
  bericht zwei "$ZWEI"
  z="$(cat "$BASIS/post-zwei/zahl" 2>/dev/null || echo 0)"
  ZWEI_ZAHLEN="$ZWEI_ZAHLEN $z"
  if [ "$z" != 1 ]; then ZWEI_BEI="$k"; break; fi
done
pruefe "erst eine Meldung, dann zwei (Meldungen je Schritt:$ZWEI_ZAHLEN)" "1 2" \
  "$(printf '%s\n' $ZWEI_ZAHLEN | head -n 1) $(printf '%s\n' $ZWEI_ZAHLEN | tail -n 1)"
pruefe "  der Uebergang liegt innerhalb der 18 Polsterzeilen" "ja" \
  "$([ -n "$ZWEI_BEI" ] && [ "$ZWEI_BEI" -gt 0 ] && echo ja || echo nein)"
pruefe "Rueckgabe 0, die Zeile" "0 ok    Systembericht geschickt (2 Meldungen)" \
  "$(cat "$BASIS/a-zwei.rc") $(sed 's/^ *//' "$BASIS/a-zwei.klar")"
pruefe "die erste ist nur die Kurzfassung" "Systembericht nach dem Update (0.6.0 -> $NEU, ueber das Netz)|nein" \
  "$(text zwei 1 | head -n 1)|$(ja_nein grep -q '^== ' "$BASIS/post-zwei/1.text")"
pruefe "  mit der Zeile zum Ton" "Bloecke kommen (6 Abfragen, hoechstens 0.0 s alt)" "$(ton_kurz zwei)"
pruefe "die zweite: erst der Rest, dann der Ton" "== startkette.py --stand|ja" \
  "$(text zwei 2 | head -n 1)|$(alle_hat zwei '^== Ton: Tonstrom')"
pruefe "  und der Ton steht hinter dem Rest" "ja" \
  "$(a="$(grep -n '^== systemctl cat devarenu:' "$BASIS/post-zwei/2.text" | cut -d: -f1)"
     b="$(grep -n '^== Ton: Tonstrom' "$BASIS/post-zwei/2.text" | cut -d: -f1)"
     [ -n "$a" ] && [ -n "$b" ] && [ "$a" -lt "$b" ] && echo ja || echo "nein ($a/$b)")"
pruefe "  ungekuerzt: alle Polsterzeilen, nichts abgeschnitten" "$ZWEI_BEI|nein" \
  "$(grep -c 'Polsterzeile' "$BASIS/post-zwei/2.text")|$(ja_nein grep -q 'gekuerzt, die Meldung waere zu lang' "$BASIS/post-zwei/2.text")"
pruefe "die Betreffe (1/2) und (2/2)" "(1/2) (2/2)" \
  "$(grep -ho '([12]/2)$' "$BASIS/post-zwei/1.kopf" "$BASIS/post-zwei/2.kopf" | paste -sd ' ')"
pruefe "beide unter 4096 Bytes" "ja ja" \
  "$(for n in 1 2; do [ "$(wc -c < "$BASIS/post-zwei/$n.text")" -le 4096 ] && echo ja || echo nein; done | paste -sd ' ')"
printf '         (Groessen: %s Bytes, Grenze 4000)\n' \
  "$(wc -c < "$BASIS/post-zwei/1.text") + $(wc -c < "$BASIS/post-zwei/2.text")"

titel "A16) Kernel: die typischen USB-Audio-Fehler, nur fuer das Audiogeraet"
# Die Scarlett steckt jetzt an 1-4 (USB_ATTRAPPE), heute frueh steckte
# sie an 1-3: das steht nur noch im Journal. Die ersten acht Zeilen und
# die beiden von 1-3 muessen in den Bericht; die von 1-5, 1-6 und 1-4.1
# (ein anderes Geraet hinter einem Hub an 1-4) nicht, ebenso wenig die
# eingebaute Soundkarte (snd_hda_*).
KERNFEHLER="$BASIS/journal-kernfehler"
mkdir -p "$KERNFEHLER"
printf '%s\n' \
  '2026-12-10T06:50:01+0100 gemeinde kernel: usb 1-3: 1:1: cannot set freq 48000 to ep 0x81' \
  '2026-12-10T06:50:02+0100 gemeinde kernel: usb 1-3: USB disconnect, device number 4' \
  '2026-12-10T06:55:00+0100 gemeinde kernel: snd_hda_codec_realtek hdaudioC0D0: autoconfig for ALC897: line_outs=1 (0x14/0x0/0x0/0x0/0x0) type:line' \
  '2026-12-10T07:30:01+0100 gemeinde kernel: usb 1-4: 1:1: cannot submit urb 0, error -19: no device' \
  '2026-12-10T07:30:02+0100 gemeinde kernel: retire_capture_urb: 31 callbacks suppressed' \
  '2026-12-10T07:30:03+0100 gemeinde kernel: xhci_hcd 0000:00:14.0: WARN Event TRB for slot 5 ep 2 with no TDs queued?' \
  '2026-12-10T07:30:04+0100 gemeinde kernel: usb 1-4: USB disconnect, device number 5' \
  '2026-12-10T07:30:05+0100 gemeinde kernel: usb 1-4: 1:1: usb_set_interface failed (-71)' \
  '2026-12-10T07:30:06+0100 gemeinde kernel: usb 1-4: 1:1: cannot set freq 48000 to ep 0x81' \
  '2026-12-10T07:30:07+0100 gemeinde kernel: usb 1-4: device descriptor read/64, error -71' \
  '2026-12-10T07:30:08+0100 gemeinde kernel: usb 1-4: reset high-speed USB device number 5 using xhci_hcd' \
  '2026-12-10T07:31:01+0100 gemeinde kernel: usb 1-5: USB disconnect, device number 3' \
  '2026-12-10T07:31:02+0100 gemeinde kernel: usb 1-5: reset low-speed USB device number 3 using xhci_hcd' \
  '2026-12-10T07:31:03+0100 gemeinde kernel: usb 1-5: device descriptor read/64, error -71' \
  '2026-12-10T07:31:04+0100 gemeinde kernel: usb 1-4.1: USB disconnect, device number 8' \
  '2026-12-10T07:31:05+0100 gemeinde kernel: usb 1-6: new high-speed USB device number 7 using xhci_hcd' \
  > "$KERNFEHLER/ton-kern.txt"
KERN_TITEL='== Ton: Kernel, 24 Stunden'
kern_abschnitt() {  # $1 Fall -> nur die Zeilen des Kernel-Abschnitts zum Ton
  alle_texte "$1" | sed -n "/^$KERN_TITEL/,/^\$/p" | grep 'kernel: '
}
bericht kernfehler "$KERNFEHLER"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile kernfehler)"
pruefe "die Ueberschrift nennt die alte und die jetzige Adresse, und die Zahl" "ja" \
  "$(alle_hat kernfehler "^$KERN_TITEL: .*Abriss/Reset/Deskriptor nur USB 1-3 1-4 \(10 Zeile\(n\), 10 verschieden\)$")"
for w in 'cannot submit urb' 'retire_capture_urb' 'xhci_hcd 0000:00:14.0: WARN' \
         'usb 1-4: USB disconnect' 'usb_set_interface failed' 'usb 1-4: 1:1: cannot set freq' \
         'usb 1-4: device descriptor read' 'usb 1-4: reset high-speed USB device' \
         'usb 1-3: 1:1: cannot set freq' 'usb 1-3: USB disconnect'; do
  pruefe "  dabei: $w" "ja" "$(kern_abschnitt kernfehler | grep -qF -- "$w" && echo ja || echo nein)"
done
pruefe "  genau diese zehn" 10 "$(kern_abschnitt kernfehler | grep -c .)"
pruefe "  nicht: andere Geraete (1-5, 1-6, 1-4.1), nicht die eingebaute Karte" "|nein" \
  "$(kern_abschnitt kernfehler | grep -oE 'usb 1-(5|6|4\.1):' | sort -u | paste -sd ' ')|$(kern_abschnitt kernfehler | grep -q snd_hda && echo ja || echo nein)"

# Steckt das Audiogeraet hinter einem Hub (1-4.2), gehoert der Hub (1-4)
# dazu: setzt er zurueck, ist auch der Ton weg. Das Nachbargeraet am
# selben Hub (1-4.1) nicht.
USB_HUB="$BASIS/usb-hub"
mkdir -p "$USB_HUB/1-4.2" "$USB_HUB/1-4.2:1.0"
printf '%s\n' 'Scarlett 2i2 USB' > "$USB_HUB/1-4.2/product"
printf '%s\n' 01 > "$USB_HUB/1-4.2:1.0/bInterfaceClass"
printf '%s\n' \
  '2026-12-10T07:32:01+0100 gemeinde kernel: usb 1-4: reset high-speed USB device number 4 using xhci_hcd' \
  '2026-12-10T07:32:02+0100 gemeinde kernel: usb 1-4.2: USB disconnect, device number 9' \
  '2026-12-10T07:32:03+0100 gemeinde kernel: usb 1-4.1: USB disconnect, device number 8' \
  > "$BASIS/journal-hub-kern.txt"
HUB="$BASIS/journal-hub"
mkdir -p "$HUB"
cp "$BASIS/journal-hub-kern.txt" "$HUB/ton-kern.txt"
bericht hub "$HUB" DEVARENU_USB_SYS="$USB_HUB"
pruefe "hinter einem Hub: die Ueberschrift nennt Hub und Geraet" "ja" \
  "$(alle_hat hub "^$KERN_TITEL: .*nur USB 1-4 1-4\.2 \(2 Zeile\(n\), 2 verschieden\)$")"
pruefe "  Hub-Reset und Abriss des Geraets ja, Nachbar am Hub nein" "ja ja nein" \
  "$(for w in 'usb 1-4: reset' 'usb 1-4.2: USB disconnect' 'usb 1-4.1:'; do kern_abschnitt hub | grep -qF -- "$w" && echo ja || echo nein; done | paste -sd ' ')"

# Keine Adresse zu finden: kein USB-Audiogeraet in /sys (abgezogen) und
# im Journal keine Tonzeile mit Adresse. Dann alle Adressen, und das
# steht in der Ueberschrift.
OHNE_ADRESSE="$BASIS/journal-ohne-adresse"
mkdir -p "$OHNE_ADRESSE" "$BASIS/usb-leer"
printf '%s\n' \
  '2026-12-10T07:30:02+0100 gemeinde kernel: retire_capture_urb: 31 callbacks suppressed' \
  '2026-12-10T07:31:01+0100 gemeinde kernel: usb 1-5: USB disconnect, device number 3' \
  '2026-12-10T07:31:04+0100 gemeinde kernel: usb 1-4.1: USB disconnect, device number 8' \
  '2026-12-10T07:31:05+0100 gemeinde kernel: usb 1-6: new high-speed USB device number 7 using xhci_hcd' \
  > "$OHNE_ADRESSE/ton-kern.txt"
bericht kernfehler-ohne "$OHNE_ADRESSE" DEVARENU_USB_SYS="$BASIS/usb-leer"
pruefe "ohne jede Adresse: die Ueberschrift sagt alle Adressen" "ja" \
  "$(alle_hat kernfehler-ohne "^$KERN_TITEL: .*alle USB-Adressen, kein USB-Audiogeraet zu sehen \(3 Zeile\(n\), 3 verschieden\)$")"
pruefe "  dann auch 1-5 und 1-4.1, die Anmeldung von 1-6 aber nicht" "ja ja nein" \
  "$(for w in 'usb 1-5: USB disconnect' 'usb 1-4.1: USB disconnect' 'usb 1-6:'; do kern_abschnitt kernfehler-ohne | grep -qF -- "$w" && echo ja || echo nein; done | paste -sd ' ')"

titel "A17) Viele Zeilen: gleiche werden eine (0.6.4), von verschiedenen die ersten 5 und die letzten 15"
# 100 gleiche urb-Zeilen und 115 gleiche zur Uhr des Geraets: je eine
# Zeile mit erster und letzter Zeit und der Anzahl.
URB="$BASIS/journal-urb"
mkdir -p "$URB"
for i in $(seq 1 100); do
  printf '2026-12-10T07:%02d:%02d+0100 gemeinde kernel: usb 1-4: 1:1: cannot submit urb 0, error -19: no device\n' \
    $((40 + (i - 1) / 60)) $(( (i - 1) % 60 ))
done > "$URB/ton-kern.txt"
for i in $(seq 1 115); do
  printf '2026-12-10T08:%02d:%02d+0100 gemeinde kernel: usb 1-4: clock source 41 is not valid, cannot use\n' \
    $(( (i - 1) / 60 )) $(( (i - 1) % 60 ))
done >> "$URB/ton-kern.txt"
bericht urb "$URB"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile urb)"
pruefe "die Ueberschrift: Gesamtzahl und wie viele verschieden" "ja" \
  "$(alle_hat urb "^$KERN_TITEL: .* \(215 Zeile\(n\), 2 verschieden\)$")"
pruefe "  zwei Zeilen stehen da, mit erster und letzter Zeit und Anzahl" \
  "2026-12-10T07:40:00 – 2026-12-10T07:41:39 ×100 kernel: usb 1-4: 1:1: cannot submit urb 0, error -19: no device|2026-12-10T08:00:00 – 2026-12-10T08:01:54 ×115 kernel: usb 1-4: clock source 41 is not valid, cannot use" \
  "$(kern_abschnitt urb | paste -sd '|')"
pruefe "  nichts ausgelassen" "nein" "$(alle_hat urb '^… [0-9]* Zeilen ausgelassen …$')"
# 100 verschiedene: erste 5, Auslasszeile, letzte 15.
URB2="$BASIS/journal-urb-verschieden"
mkdir -p "$URB2"
for i in $(seq 1 100); do
  printf '2026-12-10T07:%02d:%02d+0100 gemeinde kernel: usb 1-4: 1:1: cannot submit urb %d, error -19: no device\n' \
    $((40 + (i - 1) / 60)) $(( (i - 1) % 60 )) "$i"
done > "$URB2/ton-kern.txt"
bericht urb2 "$URB2"
pruefe "verschiedene: Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" "$(geschickt_eine_zeile urb2)"
pruefe "  die Ueberschrift: Gesamtzahl, verschieden, erste 5, letzte 15" "ja" \
  "$(alle_hat urb2 "^$KERN_TITEL: .* \(100 Zeile\(n\), 100 verschieden, erste 5 und letzte 15\)$")"
pruefe "  20 Zeilen stehen da" 20 "$(kern_abschnitt urb2 | grep -c .)"
pruefe "  die ersten fuenf: die aeltesten" "07:40:00 07:40:01 07:40:02 07:40:03 07:40:04" \
  "$(kern_abschnitt urb2 | head -n 5 | sed -nE 's/^2026-12-10T([0-9:]+) ×1 .*/\1/p' | paste -sd ' ')"
pruefe "  dann die Auslasszeile" "… 80 Zeilen ausgelassen …" \
  "$(alle_texte urb2 | sed -n "/^$KERN_TITEL/,/^\$/p" | sed -n 7p)"
pruefe "  die letzten fuenfzehn, bis zur neuesten" "07:41:25|07:41:39" \
  "$(kern_abschnitt urb2 | tail -n 15 | head -n 1 | sed -nE 's/^2026-12-10T([0-9:]+) ×1 .*/\1/p')|$(kern_abschnitt urb2 | tail -n 1 | sed -nE 's/^2026-12-10T([0-9:]+) ×1 .*/\1/p')"
pruefe "jede Meldung unter 4096 Bytes" "" \
  "$(for f in "$BASIS"/post-urb/[0-9]*.text "$BASIS"/post-urb2/[0-9]*.text; do [ "$(wc -c < "$f")" -le 4096 ] || echo "${f##*/}"; done)"
# Dieselbe lange Dienstzeile mit python[812] und python[34974]: gekuerzt
# wird erst nach dem Entfernen der PID, also EINE Zeile mit x2.
PIDS_LANG="$BASIS/journal-pids-lang"
mkdir -p "$PIDS_LANG"
LANG_TEXT="Tonstrom tot (seit ueber 9 s kein Block), oeffne das Audiogeraet neu; Puffer leer, Abtastrate 48000 Hz, Kanal L, Blockgroesse 4800, Versuch 1 von 3, danach Neustart des Lesers"
printf '2026-12-10T07:00:00+0100 gemeinde python[812]: %s\n2026-12-10T07:30:00+0100 gemeinde python[34974]: %s\n' \
  "$LANG_TEXT" "$LANG_TEXT" > "$PIDS_LANG/ton-dienst.txt"
bericht pids-lang "$PIDS_LANG"
pruefe "lange Dienstzeile, PIDs verschieden lang: Rueckgabe 0, eine Zeile, geschickt" "0 1 ok" \
  "$(geschickt_eine_zeile pids-lang)"
pruefe "  eine Zeile mit x2 und beiden Zeiten, gekuerzt" \
  "2026-12-10T07:00:00 – 2026-12-10T07:30:00 ×2 $(printf '%s' "python: $LANG_TEXT" | cut -c1-160) [...]" \
  "$(alle_texte pids-lang | grep 'Blockgroesse 4800')"
pruefe "  die Ueberschrift: 2 Zeile(n), 1 verschieden" "ja" \
  "$(alle_hat pids-lang '^== Ton: devarenu, 24 Stunden: .* \(2 Zeile\(n\), 1 verschieden\)$')"

# Das Groesste, was vorkommen kann: je 100 lange Zeilen vom Dienst und
# vom Kernel, dazu viel Journal im Rest. Jede Meldung muss unter 4096
# bleiben, und die Ueberschriften sagen weiter die Gesamtzahl.
VOLL="$BASIS/journal-voll"
cp -r "$VIEL" "$VOLL"
for i in $(seq 1 100); do
  # Die Nummer vorn: was hinter Zeichen 160 steht, faellt weg, und dann
  # waeren alle hundert gleich -- und seit 0.6.4 eine Zeile.
  printf '2026-12-10T08:%02d:%02d+0100 gemeinde python[811]: Nr. %03d: Tonstrom tot (seit ueber 9 s kein Block), oeffne Scarlett 2i2 USB neu. Lang, damit die Zeile an die Grenze von 160 Zeichen stoesst\n' \
    $(( (i - 1) / 60 )) $(( (i - 1) % 60 )) "$i"
  printf '2026-12-10T09:%02d:%02d+0100 gemeinde kernel: usb 1-4: 1:1: usb_set_interface failed (-71), und noch Text, damit die Zeile an die Grenze von 160 Zeichen stoesst, Nr. %03d\n' \
    $(( (i - 1) / 60 )) $(( (i - 1) % 60 )) "$i" >&3
done > "$VOLL/ton-dienst.txt" 3> "$VOLL/ton-kern.txt"
bericht voll "$VOLL" STUB_LSUSB=viel
pruefe "Rueckgabe 0, die Zeile" "0 ok    Systembericht geschickt (3 Meldungen)" \
  "$(cat "$BASIS/a-voll.rc") $(sed 's/^ *//' "$BASIS/a-voll.klar")"
pruefe "jede Meldung unter 4096 Bytes" "ja ja ja" \
  "$(for n in 1 2 3; do [ "$(wc -c < "$BASIS/post-voll/$n.text")" -le 4096 ] && echo ja || echo nein; done | paste -sd ' ')"
pruefe "beide Ton-Journale mit Gesamtzahl und Auslasszeile" "ja ja 2" \
  "$(alle_hat voll '^== Ton: devarenu, 24 Stunden: .* \(100 Zeile\(n\), 100 verschieden, erste [0-9]+ und letzte [0-9]+\)$') $(alle_hat voll "^$KERN_TITEL: .* \(100 Zeile\(n\), 100 verschieden, erste [0-9]+ und letzte [0-9]+\)$") $(alle_texte voll | grep -c '^… [0-9]* Zeilen ausgelassen …$')"
pruefe "  nichts hart abgeschnitten" "nein" \
  "$(ja_nein grep -q 'gekuerzt, die Meldung waere zu lang' "$BASIS/post-voll/3.text")"
printf '         (Ton-Meldung: %s Bytes; Dienst %s; Kernel %s)\n' "$(wc -c < "$BASIS/post-voll/3.text")" \
  "$(grep '^== Ton: devarenu' "$BASIS/post-voll/3.text" | sed 's/.*Mikrofon //')" \
  "$(grep "^$KERN_TITEL" "$BASIS/post-voll/3.text" | sed 's/.*Deskriptor //')"
pruefe "  der Block 'was das System sieht' ist kurz (0.6.4)" "ja ja ja nein nein" \
  "$(ja_nein grep -q '^-- arecord -l: weggelassen' "$BASIS/post-voll/3.text") $(ja_nein grep -q '^-- lsusb: nur Audiogeraete und Hubs davor' "$BASIS/post-voll/3.text") $(ja_nein grep -q '^Bus 001 Device 006: ID 1235:8210 Focusrite' "$BASIS/post-voll/3.text") $(ja_nein grep -qE 'Keyboard|Mouse|DataTraveler|Bluetooth|root hub' "$BASIS/post-voll/3.text") $(ja_nein grep -q '^card 0: USB' "$BASIS/post-voll/3.text")"
pruefe "  die Karten stehen trotzdem da, USB-Audio laut /sys auch" "ja ja" \
  "$(ja_nein grep -q 'USB-Audio - Scarlett 2i2 USB$' "$BASIS/post-voll/3.text") $(ja_nein grep -q '^1-4 1235:8210 ' "$BASIS/post-voll/3.text")"
pruefe "ohne Kuerzen (A10): der volle Block, alle lsusb-Zeilen" "nein 2" \
  "$(alle_hat ton-laeuft 'arecord -l: weggelassen') $(alle_texte ton-laeuft | grep -c '^Bus 00[12] Device ')"

titel "A18) Kuerzen: erst der Block 'was das System sieht', dann die Journale (0.6.4)"
# Dem Dienst-Journal waechst Zeile um Zeile zu, alle verschieden. Sobald
# die Ton-Meldung nicht mehr passt, wird zuerst der Systemblock kurz --
# und weil eine Zeile kuerzer ist als das, was der kurze Block spart,
# stehen in diesem Schritt noch alle Journalzeilen da.
WACHS="$BASIS/journal-wachs"
A18_BEI=""
A18_ZAHLEN=""
for k in $(seq 0 25); do
  rm -rf "$WACHS"; cp -r "$DATEN" "$WACHS"
  for i in $(seq 1 "$k"); do
    printf '2026-12-10T07:30:%02d+0100 gemeinde python[811]: Tonstrom tot (seit ueber 9 s kein Block), Wachstumszeile %02d fuer den Pruefstand, lang genug\n' \
      "$i" "$i" >> "$WACHS/ton-dienst.txt"
  done
  bericht wachs "$WACHS" STUB_LSUSB=viel
  t="$BASIS/post-wachs/3.text"
  A18_ZAHLEN="$A18_ZAHLEN $(wc -c < "$t" 2>/dev/null || echo ?)"
  if grep -q '^-- arecord -l: weggelassen' "$t" 2>/dev/null; then A18_BEI="$k"; break; fi
done
pruefe "der Systemblock wird irgendwann kurz (Bytes je Schritt:$A18_ZAHLEN)" "ja" \
  "$([ -n "$A18_BEI" ] && [ "$A18_BEI" -gt 0 ] && echo ja || echo "nein (${A18_BEI:-nie})")"
pruefe "  in diesem Schritt: alle Wachstumszeilen, nichts ausgelassen" "${A18_BEI:-?}|nein" \
  "$(grep -c 'Wachstumszeile' "$BASIS/post-wachs/3.text")|$(ja_nein grep -q '^… [0-9]* Zeilen ausgelassen …$' "$BASIS/post-wachs/3.text")"
pruefe "  und die Meldung passt" "ja" \
  "$([ "$(wc -c < "$BASIS/post-wachs/3.text")" -le 4000 ] && echo ja || echo nein)"

pruefe "A1 bis A18: kein GEHEIM- in irgendeiner Meldung" "" \
  "$(cat "$BASIS"/post-*/*.text "$BASIS"/post-*/*.kopf 2>/dev/null | grep -o 'GEHEIM-[A-Z]*' | sort -u | paste -sd ' ')"

# ======================================== B) das ganze Update von v0.6.0
titel "B0) Vorbedingungen"
git -C "$ECHT" rev-parse -q --verify "refs/tags/$START" >/dev/null \
  || { printf "   ${ROT}!${AUS}     das Tag %s fehlt\n" "$START"; exit 1; }
git -C "$ECHT" worktree add -q --detach "$BASIS/baum-$START" "$START" 2>/dev/null \
  || { printf "   ${ROT}FEHL${AUS}  worktree fuer %s ging nicht\n" "$START"; exit 1; }

attrappe() {  # $1 ollama -> Adresse auf der Standardausgabe
  local aus="$BASIS/attrappe-$1.txt"
  python3 -c '
import sys, time
sys.path.insert(0, sys.argv[1])
import ollama_attrappe as a
print("ADRESSE", a.starten(sys.argv[2]), flush=True)
time.sleep(86400)' "$GEMEINSAM" "$1" > "$aus" &
  PIDS="$PIDS $!"
  for _ in $(seq 1 50); do
    grep -q '^ADRESSE ' "$aus" 2>/dev/null && break
    sleep 0.1
  done
  awk '/^ADRESSE /{print $2}' "$aus"
}
OLLAMA="$(attrappe ollama)"
pruefe "die Ollama-Attrappe laeuft" "ja" "$([ -n "$OLLAMA" ] && echo ja || echo nein)"

SCHLUESSEL="$BASIS/freigabe"
ssh-keygen -q -t ed25519 -N "" -C pruefstand -f "$SCHLUESSEL"

fern_anlegen() {  # $1 Ordner
  mkdir -p "$1"
  git -C "$1" init -q -b main
  git -C "$1" config user.email pruef@pruefstand
  git -C "$1" config user.name Pruefstand
  git -C "$1" config gpg.format ssh
  git -C "$1" config user.signingkey "$SCHLUESSEL.pub"
  git -C "$1" config commit.gpgsign false
}

# $1 Fernrepo, $2 Quellordner, $3 Fassung, $4 Tag, $5 systembericht.sh
# (leer: wie im Quellordner, "weg": keine, sonst diese Datei)
baum_hinein() {
  local fern="$1"
  find "$fern" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
  ( cd "$2" && git ls-files -z --cached --others --exclude-standard \
      | tar --null -cf - -T - ) | tar -xf - -C "$fern"
  echo "pruef@pruefstand $(cat "$SCHLUESSEL.pub")" > "$fern/schluessel.erlaubt"
  printf '%s\n' "$3" > "$fern/VERSION"
  sed -i -e "s|^OLLAMA_URL = .*|OLLAMA_URL = \"$OLLAMA\"|" \
         -e "s|^LLAMA_URL = .*|LLAMA_URL = \"$NIRGENDS\"|" "$fern/config.py"
  case "${5:-}" in
    "") ;;
    weg) rm -f "$fern/systembericht.sh" ;;
    *) cp "$5" "$fern/systembericht.sh" ;;
  esac
  if [ -n "${6:-}" ]; then
    mv "$fern/meldung.sh" "$fern/meldung-echt.sh"
    cp "$6" "$fern/meldung.sh"
  fi
  git -C "$fern" add -A >/dev/null 2>&1
  git -C "$fern" commit -q -m "$3" >/dev/null 2>&1
  git -C "$fern" tag -s "$4" -m "Devarenu $3" >/dev/null 2>&1
}

# Die Abwandlungen von systembericht.sh fuer die Faelle "bricht ab" und
# "haengt". "bricht ab" versucht dabei alles, was der Kern auswertet.
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'set -u' \
  'echo "   Übersetzung: bereit über GEFAELSCHT"' \
  'echo "MELDUNG|GEFAELSCHT"' \
  'echo "Fehler auf stderr" >&2' \
  'echo "$NICHT_GESETZT"' \
  'echo "hierhin kommt es nicht"' > "$BASIS/systembericht-bricht.sh"
printf '%s\n' \
  '#!/usr/bin/env bash' \
  'sleep 600' \
  'echo "   ok    Systembericht nach 600 s"' > "$BASIS/systembericht-haengt.sh"

# Ein haengender ENKEL: meldung.sh haengt beim Systembericht, alles andere
# geht an die echte. "haengt" laesst sich vom inneren timeout in
# systembericht.sh beenden, "taub" ueberhoert SIGTERM -- dann wartet das
# innere timeout ewig, und erst die 90 s in aktualisierung.sh halfen. Seit
# 0.6.2 beendet ihn timeout -k 5 in systembericht.sh selbst.
# (sleep 601 und 602: so findet der Test sie wieder.)
for art in haengt:601 taub:602; do
  printf '%s\n' \
    '#!/usr/bin/env bash' \
    "# Attrappe (systembericht_test.sh): ${art%%:*} beim Systembericht" \
    'case "${1:-}" in' \
    "  *Systembericht*) $([ "${art%%:*}" = taub ] && echo "trap '' TERM; ")sleep ${art#*:}; exit 0 ;;" \
    'esac' \
    'exec bash "$(dirname "${BASH_SOURCE[0]}")/meldung-echt.sh" "$@"' \
    > "$BASIS/meldung-${art%%:*}.sh"
done

UNITS="devarenu.service devarenu-stick@.service devarenu-update.service \
devarenu-update.timer devarenu-fenster.service devarenu-fenster.timer \
devarenu-fenster-wecker.service devarenu-onlineupdate.service \
devarenu-onlineupdate.timer"
units_schreiben() {  # $1 Vorlagenordner, $2 Unit-Ordner, $3 Projektordner
  mkdir -p "$2"
  local u
  for u in $UNITS; do
    sed -e "s|@ORDNER@|$3|g" -e "s|@BENUTZER@|$(id -un)|g" \
        -e "s|@PORT@|8000|g" "$1/$u.vorlage" > "$2/$u"
  done
}

# $1 Fall, $2 systembericht.sh (siehe baum_hinein), dann Umgebung;
# MELDUNG_ATTRAPPE davor ersetzt meldung.sh im neuen Stand.
durchlauf() {
  local fall="$1" art="$2"; shift 2
  local fern="$BASIS/fern-$fall" ziel="$BASIS/rechner-$fall" d="$BASIS/daten-$fall"
  fern_anlegen "$fern"
  baum_hinein "$fern" "$BASIS/baum-$START" "${START#v}" "$START" ""
  baum_hinein "$fern" "$ECHT" "$NEU" "v$NEU" "$art" "${MELDUNG_ATTRAPPE:-}"
  git clone -q "$fern" "$ziel"
  git -C "$ziel" config user.email pruef@pruefstand
  git -C "$ziel" config user.name Pruefstand
  git -C "$ziel" -c advice.detachedHead=false checkout -q "$START"
  git -C "$ziel" branch -f main "$START" >/dev/null
  git -C "$ziel" checkout -q main
  git -C "$ziel" branch --set-upstream-to=origin/main main >/dev/null
  printf '{"fassung": 3, "quelle": "de", "ziele": ["en", "ru", "fa"]}\n' \
    > "$ziel/zustand.json"
  chmod 600 "$ziel/zustand.json"
  printf '{"router": false}\n' > "$ziel/netz.json"
  printf '{"ntfy": "%s/pruefstand-thema"}\n' "$NIRGENDS" > "$ziel/meldung.json"
  chmod 600 "$ziel/meldung.json"
  mkdir -p "$ziel/.venv/bin"
  ln -sf "$(command -v python3)" "$ziel/.venv/bin/python"
  mkdir -p "$d" "$BASIS/home-$fall/.config" "$BASIS/post-$fall"; chmod 711 "$d"
  # Die Ton-Nachlese (0.6.4) gilt hier als schon gelaufen: geprueft wird
  # der Bericht, und sie schickte sonst eine eigene Meldung. Dass sie
  # nach dem Update einmal laeuft, prueft update_handlauf_test.sh.
  mkdir -p "$ziel/ergebnisse"
  echo "gelaufen (Pruefstand)" > "$ziel/ergebnisse/ton_nachlese.erledigt"
  units_schreiben "$ziel" "$BASIS/units-$fall" "$(cd "$ziel" && pwd)"
  local beginn=$SECONDS
  ( cd "$ziel" && setsid env HOME="$BASIS/home-$fall" \
      XDG_CONFIG_HOME="$BASIS/home-$fall/.config" \
      DEVARENU_DATEN="$d" \
      DEVARENU_UNIT_ORDNER="$BASIS/units-$fall" \
      DEVARENU_UDEV_REGEL="$BASIS/udev-$fall.rules" \
      STUB_LOG="$BASIS/stub-$fall.log" \
      STUB_FASSUNG="$NEU" \
      STUB_ROH="$BASIS/roh-$fall.txt" \
      STUB_POST="$BASIS/post-$fall" \
      DEVARENU_CURL="$EIGEN/ntfy_curl" \
      DEVARENU_UEBER_FENSTER=1 \
      DEVARENU_KEIN_NETZ=1 \
      DEVARENU_LLAMA_OHNE_ROOT=1 \
      DEVARENU_LLAMA_OPT="$BASIS/opt-$fall" \
      DEVARENU_LLAMA_URL="$NIRGENDS" \
      DEVARENU_BERICHT_WARTEN=2 \
      DEVARENU_TON_ABSTAND=0 \
      DEVARENU_ASOUND="$ASOUND_ATTRAPPE" DEVARENU_USB_SYS="$USB_ATTRAPPE" \
      "$@" bash ./aktualisieren.sh 2>&1 ) > "$BASIS/lauf-$fall.txt" </dev/null
  echo "$?" > "$BASIS/rc-$fall"
  echo $((SECONDS - beginn)) > "$BASIS/dauer-$fall"
  farblos "$BASIS/lauf-$fall.txt" > "$BASIS/lauf-$fall.klar"
  farblos "$BASIS/roh-$fall.txt" > "$BASIS/roh-$fall.klar"
}

# Was aktualisisierung.sh ausgab, ohne die Zeile des Berichts und ohne
# das, was je Fall anders heisst (Pfade, Pruefsummen, Zeiten).
gleichgemacht() {  # $1 Fall
  grep -av 'Systembericht' "$BASIS/roh-$1.klar" \
    | sed -e "s|$BASIS/[a-z]*-$1|<ORT>|g" \
          -e 's/[0-9a-f]\{7,40\}/<SHA>/g' \
          -e 's/[0-9][0-9]*[.,][0-9][0-9]* *s\b/<ZEIT>/g' \
          -e 's/[0-9][0-9]*s\b/<ZEIT>/g'
}
letzte() { grep -a . "$BASIS/roh-$1.klar" | tail -n 1 | sed 's/^ *//'; }
zahl_uebersetzung() { grep -ac 'Übersetzung: ' "$BASIS/roh-$1.klar"; }
meldungen() { grep -a '^MELDUNG|' "$BASIS/roh-$1.klar"; }
gleich_wie_fehlt() {
  diff <(gleichgemacht fehlt) <(gleichgemacht "$1") > "$BASIS/diff-$1.txt" \
    && echo ja || echo nein
}

titel "B1) $START -> $NEU, systembericht.sh fehlt (der Vergleich)"
durchlauf fehlt weg
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-fehlt")"
pruefe "die Fassung steht auf $NEU" "$NEU" "$(tr -d '[:space:]' < "$BASIS/rechner-fehlt/VERSION")"
pruefe "der Mitschnitt von aktualisierung.sh ist da" "ja" \
  "$(ja_nein grep -q 'Gesundheitscheck' "$BASIS/roh-fehlt.klar")"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte fehlt)"
pruefe "keine Zeile vom Bericht" "nein" "$(ja_nein grep -q 'Systembericht' "$BASIS/roh-fehlt.klar")"
pruefe "nichts hinausgegangen" "" "$(cat "$BASIS/post-fehlt/zahl" 2>/dev/null)"

titel "B2) $START -> $NEU: der Bericht geht hinaus"
durchlauf normal ""
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-normal")"
pruefe "die Fassung steht auf $NEU" "$NEU" "$(tr -d '[:space:]' < "$BASIS/rechner-normal/VERSION")"
pruefe "genau eine Zeile vom Bericht" "ok    Systembericht geschickt" \
  "$(grep -a 'Systembericht' "$BASIS/roh-normal.klar" | sed 's/^ *//')"
# Dazwischen seit 0.6.4 nur die eine Zeile der Ton-Nachlese.
pruefe "  danach nur die Zeile der Ton-Nachlese, dann == Fertig" \
  "Ton-Nachlese: nicht gelaufen, schon einmal erledigt|== Fertig" \
  "$(grep -a -A3 'Systembericht' "$BASIS/roh-normal.klar" | grep -a . | sed -n '2,3p' \
     | sed -e 's/^ *//' -e 's/ (.*erledigt)$//' | paste -sd '|')"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte normal)"
pruefe "  und die einzige mit 'Übersetzung: '" 1 "$(zahl_uebersetzung normal)"
pruefe "MELDUNG-Zeilen wie ohne Bericht" "$(meldungen fehlt)" "$(meldungen normal)"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt normal)"
pruefe "der Kern zeigt die Zeile vor 'Alles bereit'" "Übersetzung: bereit über Ollama" \
  "$(grep -a -B1 'Alles bereit' "$BASIS/lauf-normal.klar" | head -n 1 | sed 's/^ *//')"
pruefe "eine Meldung hinausgegangen" 1 "$(cat "$BASIS/post-normal/zahl" 2>/dev/null)"
pruefe "die Kurzfassung steht oben" \
  "Systembericht nach dem Update (0.6.0 -> $NEU, ueber das Netz)" \
  "$(head -n 1 "$BASIS/post-normal/1.text" 2>/dev/null)"
pruefe "  mit Bereit, Startdauer, Auffaellig" "Bereit Startdauer Auffaellig" \
  "$(grep -oE '^(Bereit|Startdauer|Auffaellig):' "$BASIS/post-normal/1.text" | tr -d : | paste -sd ' ')"

titel "B3) systembericht.sh bricht ab"
durchlauf bricht "$BASIS/systembericht-bricht.sh"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-bricht")"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte bricht)"
pruefe "  und die einzige mit 'Übersetzung: '" 1 "$(zahl_uebersetzung bricht)"
pruefe "MELDUNG-Zeilen wie ohne Bericht" "$(meldungen fehlt)" "$(meldungen bricht)"
pruefe "nichts Gefaelschtes, nichts von stderr" "nein" \
  "$(ja_nein grep -qaE 'GEFAELSCHT|Fehler auf stderr|NICHT_GESETZT' "$BASIS/roh-bricht.klar")"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt bricht)"

titel "B4) systembericht.sh haengt (190 s)"
durchlauf haengt "$BASIS/systembericht-haengt.sh"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-haengt")"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte haengt)"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt haengt)"
# 160 s seit 0.6.2 (vorher 90): der Bericht wartet zuerst auf die
# Startkette. 190 s seit 0.6.3: dazu die Tonprobe.
pruefe "nach 190 s abgebrochen, nicht nach 600" "ja" \
  "$(d="$(cat "$BASIS/dauer-haengt")"; f="$(cat "$BASIS/dauer-fehlt")"
     [ $((d - f)) -ge 185 ] && [ $((d - f)) -lt 300 ] && echo ja || echo "nein ($f s / $d s)")"
pruefe "kein sleep 600 bleibt zurueck" "nein" \
  "$(ja_nein pgrep -f 'sleep 600' -u "$UID")"

titel "B5) meldung.sh scheitert"
durchlauf scheitert "" STUB_POST_RC=7
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-scheitert")"
pruefe "auf dem Bildschirm: nicht geschickt" \
  "!     Systembericht nicht geschickt: ging nicht hinaus, liegt vorgemerkt" \
  "$(grep -a 'Systembericht' "$BASIS/roh-scheitert.klar" | sed 's/^ *//')"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte scheitert)"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt scheitert)"
pruefe "der Bericht liegt vorgemerkt" "ja" \
  "$(ja_nein grep -q 'Systembericht' "$BASIS/rechner-scheitert/meldung-offen.txt")"

# Die Dauer gegen "fehlt": hoechstens 95 s mehr. Im Durchlauf wartet
# der Bericht nur 2 s auf die Startkette (DEVARENU_BERICHT_WARTEN) und
# fragt den Ton ohne Abstand ab (DEVARENU_TON_ABSTAND); die vollen 60 s
# und 30 s rechnet A9 nach.
binnen_95() {  # $1 Fall
  local d f
  d="$(cat "$BASIS/dauer-$1")"; f="$(cat "$BASIS/dauer-fehlt")"
  [ $((d - f)) -le 95 ] && echo ja || echo "nein ($f s / $d s)"
}

titel "B6) ein Enkel haengt: meldung.sh schlaeft 600 s"
MELDUNG_ATTRAPPE="$BASIS/meldung-haengt.sh" durchlauf enkel ""
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-enkel")"
pruefe "binnen 95 s mehr als ohne Bericht" "ja" "$(binnen_95 enkel)"
pruefe "auf dem Bildschirm: nicht geschickt" \
  "!     Systembericht nicht geschickt: meldung.sh kam nicht in der Zeitgrenze durch" \
  "$(grep -a 'Systembericht' "$BASIS/roh-enkel.klar" | sed 's/^ *//')"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte enkel)"
pruefe "  und die einzige mit 'Übersetzung: '" 1 "$(zahl_uebersetzung enkel)"
pruefe "MELDUNG-Zeilen wie ohne Bericht" "$(meldungen fehlt)" "$(meldungen enkel)"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt enkel)"
pruefe "kein sleep 601 bleibt zurueck" "nein" \
  "$(ja_nein pgrep -f 'sleep 601' -u "$UID")"

titel "B7) ein Enkel haengt und ueberhoert SIGTERM"
MELDUNG_ATTRAPPE="$BASIS/meldung-taub.sh" durchlauf taub ""
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-taub")"
pruefe "binnen 95 s mehr als ohne Bericht" "ja" "$(binnen_95 taub)"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte taub)"
pruefe "  und die einzige mit 'Übersetzung: '" 1 "$(zahl_uebersetzung taub)"
pruefe "MELDUNG-Zeilen wie ohne Bericht" "$(meldungen fehlt)" "$(meldungen taub)"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt taub)"
# Seit 0.6.2 timeout -k 5 in senden(): SIGKILL nach 5 s, und der
# Bericht sagt selbst, was war -- vorher half erst die Zeitgrenze von
# aktualisierung.sh, und es kam keine Zeile.
pruefe "auf dem Bildschirm: nicht geschickt (timeout -k)" \
  "!     Systembericht nicht geschickt: meldung.sh kam nicht in der Zeitgrenze durch" \
  "$(grep -a 'Systembericht' "$BASIS/roh-taub.klar" | sed 's/^ *//')"
# $UID, nicht "id -u": die Attrappe id sagt 0.
pruefe "kein sleep 602 bleibt zurueck" "nein" \
  "$(ja_nein pgrep -f 'sleep 602' -u "$UID")"
pkill -KILL -f 'sleep 602' -u "$UID" 2>/dev/null || true

if [ "$FEHLER" != 0 ]; then
  for f in normal bricht haengt scheitert enkel taub; do
    [ -s "$BASIS/diff-$f.txt" ] || continue
    printf '\n--- Unterschied "%s" zu "fehlt":\n' "$f"
    head -n 20 "$BASIS/diff-$f.txt"
  done
  for f in fehlt normal bricht haengt scheitert enkel taub; do
    [ -f "$BASIS/roh-$f.klar" ] || continue
    printf '\n--- aktualisierung.sh "%s", letzte Zeilen:\n' "$f"
    tail -n 8 "$BASIS/roh-$f.klar"
  done
fi

printf '\n--- Beispiel: der Bericht aus A1 (Attrappenwerte)\n'
for f in "$BASIS"/post-gut/*.text; do cat "$f"; printf '\n'; done 2>/dev/null

printf '\n--- Beispiel: Ton aus A12, das Bild aus Rostock (Attrappenwerte)\n'
text ton-stockt 1 | grep '^Ton:'
printf '\n'
alle_texte ton-stockt | sed -n '/^== Ton: /,$p'
printf '\n'

printf '\n'
if [ "$FEHLER" = 0 ]; then
  printf "${GRUEN}Alle Faelle wie erwartet.${AUS}\n"
else
  printf "${ROT}%d Fehler.${AUS}\n" "$FEHLER"
fi
exit "$FEHLER"
