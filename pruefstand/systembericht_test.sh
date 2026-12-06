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
#    (A7 bis A9), und nur echte oom-Ereignisse zaehlt (A1).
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
# Echt: systembericht.sh, meldung.sh, startkette.py, aktualisieren.sh
# aus v0.6.0, aktualisierung.sh und gesundheit.sh dieses Stands. Wie in
# update_handlauf_test.sh sind sudo, systemctl, curl, nvidia-smi
# Attrappen, dazu hier journalctl, free, swapon und der ntfy-Aufruf von
# meldung.sh (DEVARENU_CURL). tee schreibt zusaetzlich mit, was
# aktualisierung.sh ausgibt -- der Kern wirft seinen Mitschnitt weg.
# Hinaus geht nichts.
#
# Die Faelle "enkel" und "taub" dauern mit Absicht je etwa 90 Sekunden,
# "haengt" etwa 160 und A9 etwa 150: die Zeitgrenzen in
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
# Viel Journal: ergibt zwei Meldungen.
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
for f in systembericht.sh meldung.sh startkette.py cuda_abwarten.py \
         entwicklung.py VERSION; do
  cp "$ECHT/$f" "$KOPIE/$f"
done
ln -sf "$(command -v python3)" "$KOPIE/.venv/bin/python"
printf '{"ntfy": "%s/pruefstand-thema-GEHEIM-NTFY"}\n' "$NIRGENDS" > "$KOPIE/meldung.json"
chmod 600 "$KOPIE/meldung.json"
printf '{"fassung": 3, "wlan_passwort": "GEHEIM-ZUSTAND", "predigt": "GEHEIM-PREDIGT"}\n' \
  > "$KOPIE/zustand.json"
printf '{"router": false, "schluessel": "GEHEIM-NETZ"}\n' > "$KOPIE/netz.json"
# Die Startkette, wie sie nach einem guten Start dasteht -- fuer einen
# Prozess, der lebt (dieses Skript).
for s in karte-llama:karte llama:llama whisper:whisper; do
  printf '{"schritt": "%s", "zustand": "ok", "grund": "", "dauer_s": 4.0, "pid": %d}\n' \
    "${s#*:}" "$$" > "$KOPIE/update/startkette/${s%%:*}.json"
done
printf 'Datei steht nur da\n' > "$KOPIE/devarenu-llama.service"

bericht() {  # $1 Fall, $2 Journaldaten, dann Umgebung -> Ausgabe in $BASIS/a-$1.*
  local fall="$1" daten="$2"; shift 2
  rm -rf "$BASIS/post-$fall"; mkdir -p "$BASIS/post-$fall"
  local beginn=$SECONDS
  ( cd "$KOPIE" && env STUB_BERICHT="$daten" STUB_POST="$BASIS/post-$fall" \
      DEVARENU_CURL="$EIGEN/ntfy_curl" DEVARENU_UNIT_ORDNER="$KOPIE" \
      DEV_VERSION="$NEU" DEV_HIER=0.6.0 DEV_REF="refs/online/v$NEU" \
      "$@" bash ./systembericht.sh </dev/null ) > "$BASIS/a-$fall.aus" 2>&1
  echo "$?" > "$BASIS/a-$fall.rc"
  echo $((SECONDS - beginn)) > "$BASIS/a-$fall.dauer"
  farblos "$BASIS/a-$fall.aus" > "$BASIS/a-$fall.klar"
}
text() { cat "$BASIS/post-$1/$2.text" 2>/dev/null; }

titel "A1) Ein Bericht, alles gut"
bericht gut "$DATEN"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-gut.rc")"
pruefe "genau eine Zeile auf dem Bildschirm" 1 "$(grep -c . "$BASIS/a-gut.klar")"
pruefe "  und die sagt geschickt" "ok    Systembericht geschickt" \
  "$(sed 's/^ *//' "$BASIS/a-gut.klar")"
pruefe "eine Meldung hinausgegangen" 1 "$(cat "$BASIS/post-gut/zahl" 2>/dev/null)"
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
  "$(for w in 'status=15/TERM' 'memory peak'; do ja_nein grep -q "$w" "$BASIS/post-gut/1.text"; done | paste -sd ' ')"
pruefe "  gewartet: 0 s (die Kette war fertig)" "0 s auf die Startkette" \
  "$(text gut 1 | sed -n 's/^Gewartet: *//p')"
pruefe "  sonst nichts auffaellig (Startkette ok, Units vollstaendig)" 2 \
  "$(text gut 1 | grep -c '^- ')"
for abschnitt in "startkette.py --stand" "free -h" "swapon --show" \
                 "systemctl is-active systemd-oomd" \
                 "Kernel, 14 Tage" "devarenu, devarenu-llama, systemd-oomd, 14 Tage" \
                 "systemctl cat devarenu-llama" "systemctl cat devarenu:"; do
  pruefe "Abschnitt: $abschnitt" "ja" \
    "$(ja_nein grep -qF "== $abschnitt" "$BASIS/post-gut/1.text")"
done
pruefe "Startkette nach Schritt" "ja" \
  "$(ja_nein grep -qE '^Spracherkennung \(Whisper\) +ok, 4.0 s$' "$BASIS/post-gut/1.text")"
pruefe "die Kernel-Zeile ohne USB, ohne Rechnernamen" \
  "2026-11-12T09:14:03+0100 kernel: Out of memory: Killed process 4242 (python3) total-vm:23456789kB, anon-rss:9876543kB" \
  "$(text gut 1 | grep 'Killed process 4242')"
pruefe "die Dienstzeilen ohne 'Aufnahme beendet'" "nein" \
  "$(ja_nein grep -q 'Aufnahme beendet' "$BASIS/post-gut/1.text")"
pruefe "die Startkette ohne die Pult-Zeile" "nein" \
  "$(ja_nein grep -q 'Pult unter' "$BASIS/post-gut/1.text")"
pruefe "Unit-Zeilen: nur die genannten, kein Kommentar" \
  "ExecStart=/opt/devarenu-llama/llama-server -m /opt/m.gguf --port 8081 --cache-ram 0|MemoryHigh=9G|MemoryMax=10G" \
  "$(text gut 1 | grep -E '^(ExecStart=|Memory)' | grep -v 7G | grep -v 5G | paste -sd '|')"
pruefe "aus devarenu.service nicht die WLAN-Zeile" "nein" \
  "$(ja_nein grep -q 'DEVARENU_WLAN' "$BASIS/post-gut/1.text")"
pruefe "nichts aus zustand.json, netz.json, meldung.json" "" \
  "$(cat "$BASIS"/post-gut/*.text "$BASIS"/post-gut/*.kopf | grep -o 'GEHEIM-[A-Z]*' | sort -u | paste -sd ' ')"
pruefe "kein festes Datum in systembericht.sh" "" \
  "$(grep -v '^ *#' "$ECHT/systembericht.sh" | grep -oE '20[0-9]{2}-[0-9]{2}-[0-9]{2}|[0-9]{1,2}\.[0-9]{1,2}\.20[0-9]{2}' | paste -sd ' ')"
pruefe "die Meldung ist unter 4096 Bytes" "ja" \
  "$([ "$(wc -c < "$BASIS/post-gut/1.text")" -le 4096 ] && echo ja || echo nein)"
pruefe "Betreff" "Title: Devarenu $(hostname): Systembericht $NEU" \
  "$(grep '^Title:' "$BASIS/post-gut/1.kopf")"

titel "A2) Viel Journal: zwei Meldungen, Kurzfassung zuerst"
bericht viel "$VIEL"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-viel.rc")"
pruefe "die Zeile" "ok    Systembericht geschickt (2 Meldungen)" \
  "$(sed 's/^ *//' "$BASIS/a-viel.klar")"
pruefe "zwei Meldungen" 2 "$(cat "$BASIS/post-viel/zahl" 2>/dev/null)"
pruefe "die erste ist die Kurzfassung" "Systembericht nach dem Update (0.6.0 -> $NEU, ueber das Netz)" \
  "$(text viel 1 | head -n 1)"
pruefe "  und nur sie" "nein" "$(ja_nein grep -q '^== ' "$BASIS/post-viel/1.text")"
pruefe "die zweite beginnt mit der Startkette" "== startkette.py --stand" \
  "$(text viel 2 | head -n 1)"
pruefe "die Betreffe (1/2) und (2/2)" "(1/2) (2/2)" \
  "$(grep -ho '([12]/2)$' "$BASIS/post-viel/1.kopf" "$BASIS/post-viel/2.kopf" | paste -sd ' ')"
pruefe "beide unter 4096 Bytes" "ja ja" \
  "$(for n in 1 2; do [ "$(wc -c < "$BASIS/post-viel/$n.text")" -le 4096 ] && echo ja || echo nein; done | paste -sd ' ')"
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
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 ok    Systembericht geschickt" \
  "$(cat "$BASIS/a-warten.rc") $(sed 's/^ *//' "$BASIS/a-warten.klar")"
pruefe "gewartet, bis Whisper fertig war (4 bis 12 s)" "ja" \
  "$([ -n "$GEW" ] && [ "$GEW" -ge 4 ] && [ "$GEW" -le 12 ] && echo ja || echo "nein (${GEW:-?})")"
pruefe "im Bericht steht Whisper fertig, nicht mitten im Laden" "ja" \
  "$(ja_nein grep -qE '^Spracherkennung \(Whisper\) +ok, 4.0 s$' "$BASIS/post-warten/1.text")"
pruefe "nichts zur Startkette auffaellig" "nein" \
  "$(ja_nein grep -q '^- Startkette' "$BASIS/post-warten/1.text")"

titel "A8) Die Startkette wird nicht fertig: hoechstens so lange, dann sagen"
whisper_stand laeuft
bericht nicht-fertig "$DATEN" DEVARENU_BERICHT_WARTEN=4
GEW="$(text nicht-fertig 1 | sed -nE 's/^Gewartet: *([0-9]+) s auf die Startkette$/\1/p')"
pruefe "Rueckgabe 0, eine Zeile, geschickt" "0 ok    Systembericht geschickt" \
  "$(cat "$BASIS/a-nicht-fertig.rc") $(sed 's/^ *//' "$BASIS/a-nicht-fertig.klar")"
pruefe "nicht laenger als die Grenze gewartet (4 bis 6 s)" "ja" \
  "$([ -n "$GEW" ] && [ "$GEW" -ge 4 ] && [ "$GEW" -le 6 ] && echo ja || echo "nein (${GEW:-?})")"
pruefe "auffaellig: noch nicht fertig, mit der Zeit" "ja" \
  "$(ja_nein grep -q "^- Startkette nach $GEW s Warten noch nicht fertig$" "$BASIS/post-nicht-fertig/1.text")"
pruefe "  und welcher Schritt" "ja" \
  "$(ja_nein grep -qE '^- Startkette: Spracherkennung \(Whisper\) laeuft' "$BASIS/post-nicht-fertig/1.text")"

titel "A9) Schlechtester Fall: 60 s gewartet, meldung.sh ueberhoert SIGTERM"
# Die Rechnung hinter den 160 s in aktualisierung.sh: 60 s Warten, dann
# senden() bis FRIST (85 s nach dem Warten), dann 5 s bis SIGKILL.
cp "$KOPIE/meldung.sh" "$BASIS/meldung-a9-echt.sh"
printf '%s\n' '#!/usr/bin/env bash' \
  "# Attrappe (systembericht_test.sh A9): taub beim Systembericht" \
  "trap '' TERM; sleep 603; exit 0" > "$KOPIE/meldung.sh"
bericht schlimm "$DATEN"
cp "$BASIS/meldung-a9-echt.sh" "$KOPIE/meldung.sh"
whisper_stand ok
D9="$(cat "$BASIS/a-schlimm.dauer")"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/a-schlimm.rc")"
pruefe "die Zeile" "!     Systembericht nicht geschickt: meldung.sh kam nicht in der Zeitgrenze durch" \
  "$(sed 's/^ *//' "$BASIS/a-schlimm.klar")"
pruefe "fertig binnen 155 s, unter den 160 von aktualisierung.sh" "ja" \
  "$([ "$D9" -ge 140 ] && [ "$D9" -le 155 ] && echo ja || echo "nein ($D9 s)")"
pruefe "kein sleep 603 bleibt zurueck (timeout -k 5)" "nein" \
  "$(ja_nein pgrep -f 'sleep 603' -u "$UID")"
pkill -KILL -f 'sleep 603' -u "$UID" 2>/dev/null || true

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
pruefe "  direkt vor == Fertig" "== Fertig" \
  "$(grep -a -A2 'Systembericht' "$BASIS/roh-normal.klar" | grep -a . | sed -n 2p)"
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

titel "B4) systembericht.sh haengt (160 s)"
durchlauf haengt "$BASIS/systembericht-haengt.sh"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rc-haengt")"
pruefe "die letzte Zeile ist die Uebersetzungslage" "Übersetzung: bereit über Ollama" "$(letzte haengt)"
pruefe "sonst alles wie ohne Bericht" "ja" "$(gleich_wie_fehlt haengt)"
# 160 s seit 0.6.2 (vorher 90): der Bericht wartet zuerst auf die
# Startkette.
pruefe "nach 160 s abgebrochen, nicht nach 600" "ja" \
  "$(d="$(cat "$BASIS/dauer-haengt")"; f="$(cat "$BASIS/dauer-fehlt")"
     [ $((d - f)) -ge 155 ] && [ $((d - f)) -lt 270 ] && echo ja || echo "nein ($f s / $d s)")"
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
# der Bericht nur 2 s auf die Startkette (DEVARENU_BERICHT_WARTEN); die
# vollen 60 s rechnet A9 nach.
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
cat "$BASIS/post-gut/1.text" 2>/dev/null
printf '\n'

printf '\n'
if [ "$FEHLER" = 0 ]; then
  printf "${GRUEN}Alle Faelle wie erwartet.${AUS}\n"
else
  printf "${ROT}%d Fehler.${AUS}\n" "$FEHLER"
fi
exit "$FEHLER"
