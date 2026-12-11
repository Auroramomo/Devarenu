#!/usr/bin/env bash
# Die Ton-Nachlese (werkzeuge/ton_nachlese.sh, 0.6.4).
#
#   bash pruefstand/ton_nachlese_test.sh > .tmp/ton_nachlese.txt 2>&1
#
# WAS GEPRUEFT WIRD
#
# N1. Das Bild aus Rostock: eine UMC202HD heute frueh an 1-2, abends an
#     1-10.4 hinter dem Hub 1-10. 115 gleiche clock-source-Zeilen werden
#     EINE mit x115, die acht von 1-2 eine eigene; Abriss und Reset fuer
#     1-2, 1-10 und 1-10.4 ja, fremde USB-Geraete (Tastatur, Nachbar am
#     selben Hub) nein; vom Dienst gleiche Zeilen trotz anderer PID
#     zusammen, Abschnittszeilen, Zuschriften, Manuskript nie. Das ganze
#     Journal (kein --since), Startliste und "Journal ab" oben. Datei mit
#     600 in ergebnisse/ des Ordners, nicht auf dem Stick; gestartet aus
#     einem fremden Ordner, der Stick schreibgeschuetzt.
# N2. Viele verschiedene Zeilen: mehrere Teile, jeder unter 4000 Bytes,
#     Betreff (i/n), keine Zeile verloren, Ueberschrift fortgesetzt.
# N3. --zeigen: alles auf dem Bildschirm, nichts gesendet, nichts
#     gespeichert.
# N4. Ohne root, ohne tonjournal.sh neben dem Skript: abbrechen, nichts
#     senden. Ohne meldung.json und wenn das Senden scheitert: die Datei
#     ist trotzdem geschrieben, und die Ausgabe sagt, wo sie liegt.
# N5. Die Muster stehen nur in tonjournal.sh, systembericht.sh liest sie
#     von dort.
# N6. Dieselbe Meldung ueber 160 Zeichen mit python[812] und
#     python[34974] wird EINE Zeile mit x2: gekuerzt wird erst nach dem
#     Entfernen von Zeit und PID.
# Ueberall: nichts aus zustand.json, netz.json, meldung.json, kein
# Predigttext, keine Zuschrift, keine Manuskriptzeile (GEHEIM-...).
#
# WAS ECHT IST UND WAS NICHT
#
# Echt: ton_nachlese.sh, tonjournal.sh, meldung.sh, entwicklung.py.
# Attrappen: journalctl (aus $STUB_NACHLESE), "id -u" (sagt 0) und der
# ntfy-Aufruf von meldung.sh (DEVARENU_CURL). Hinaus geht nichts.

set -u
ECHT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ECHT/.tmp"
BASIS="$(mktemp -d "$ECHT/.tmp/ton_nachlese-XXXXXX")"
GEMEINSAM="$ECHT/pruefstand/attrappen"

GRUEN="\033[32m"; ROT="\033[31m"; AUS="\033[0m"
FEHLER=0
aufraeumen() { chmod -R u+w "$BASIS" 2>/dev/null; rm -rf "$BASIS"; }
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
RECHNER="$(hostname 2>/dev/null || cat /proc/sys/kernel/hostname 2>/dev/null)"

# ------------------------------------------------------- Attrappen
EIGEN="$BASIS/attrappen"
mkdir -p "$EIGEN"
printf '%s\n' \
  '#!/usr/bin/env bash' \
  '# journalctl: aus $STUB_NACHLESE, jeder Aufruf nach $STUB_LOG.' \
  'echo "journalctl $*" >> "${STUB_LOG:-/dev/null}"' \
  'd="${STUB_NACHLESE:-}"' \
  '[ -n "$d" ] || exit 0' \
  'case " $* " in' \
  '  *" --list-boots "*)        cat "$d/boots.txt" 2>/dev/null ;;' \
  '  *" -u devarenu.service "*) cat "$d/dienst.txt" 2>/dev/null ;;' \
  '  *" _TRANSPORT=kernel "*)   cat "$d/kern.txt" 2>/dev/null ;;' \
  'esac' \
  'exit 0' > "$EIGEN/journalctl"
# Der ntfy-Aufruf von meldung.sh: je Meldung <n>.kopf und <n>.text.
# Mit STUB_CURL_FEHLER=1 scheitert er wie curl ohne Netz (Rueckgabe 7).
printf '%s\n' \
  '#!/usr/bin/env bash' \
  '[ -z "${STUB_CURL_FEHLER:-}" ] || exit 7' \
  'n=$(( $(cat "$STUB_POST/zahl" 2>/dev/null || echo 0) + 1 ))' \
  'f="$STUB_POST/$n"' \
  'while [ $# -gt 0 ]; do' \
  '  case "$1" in' \
  '    -H) printf "%s\n" "$2" >> "$f.kopf"; shift 2 ;;' \
  '    -d) printf "%s" "$2" > "$f.text"; shift 2 ;;' \
  '    -m) shift 2 ;;' \
  '    *) printf "%s\n" "$1" > "$f.ziel"; shift ;;' \
  '  esac' \
  'done' \
  'echo "$n" > "$STUB_POST/zahl"' > "$EIGEN/ntfy_curl"
chmod 755 "$EIGEN"/*
PFAD="$EIGEN:$GEMEINSAM:$PATH"        # mit "id -u" = 0
PFAD_OHNE_ROOT="$EIGEN:$PATH"         # das echte id

# ------------------------------------------------- Der Gemeinderechner
ORDNER="$BASIS/devarenu/Devarenu"
mkdir -p "$ORDNER/.venv/bin" "$ORDNER/ergebnisse"
for f in meldung.sh entwicklung.py VERSION; do cp "$ECHT/$f" "$ORDNER/$f"; done
ln -sf "$(command -v python3)" "$ORDNER/.venv/bin/python"
printf '{"ntfy": "http://127.0.0.1:9/pruefstand-thema-GEHEIM-NTFY"}\n' > "$ORDNER/meldung.json"
chmod 600 "$ORDNER/meldung.json"
printf '{"fassung": 3, "geraet_name": "UMC202HD 192k", "wlan": {"ssid": "GEHEIM-SSID", "passwort": "GEHEIM-WLAN"}, "pult_passwort": "GEHEIM-HASH", "predigt": "GEHEIM-PREDIGT"}\n' \
  > "$ORDNER/zustand.json"
printf '{"router": false, "schluessel": "GEHEIM-NETZ"}\n' > "$ORDNER/netz.json"
VERSION_HIER="$(tr -d '[:space:]' < "$ECHT/VERSION")"

# Der Stick: beide Dateien flach in einem Ordner, schreibgeschuetzt.
STICK="$BASIS/stick"
mkdir -p "$STICK"
cp "$ECHT/werkzeuge/ton_nachlese.sh" "$ECHT/tonjournal.sh" "$STICK/"
chmod 555 "$STICK"; chmod 444 "$STICK"/*
stick_stand() { find "$STICK" -printf '%P %m %s %T@\n' | sort | sha256sum; }
STICK_VORHER="$(stick_stand)"
ANDERSWO="$BASIS/anderswo"
mkdir -p "$ANDERSWO"

# ------------------------------------------------------ Testdaten
ROSTOCK="$BASIS/journal-rostock"
mkdir -p "$ROSTOCK"
printf '%s\n' \
  'IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY' \
  ' -1 0123456789abcdef0123456789abcdef Sat 2026-12-05 10:03:12 CET Sat 2026-12-05 13:40:00 CET' \
  '  0 fedcba9876543210fedcba9876543210 Thu 2026-12-10 06:40:05 CET Thu 2026-12-10 21:02:44 CET' \
  > "$ROSTOCK/boots.txt"
{
  printf '%s\n' \
    '2026-12-10T06:41:00+0100 gemeinde kernel: usb 1-2: new high-speed USB device number 3 using xhci_hcd' \
    '2026-12-10T06:41:00+0100 gemeinde kernel: usb 1-2: New USB device found, idVendor=1397, idProduct=0507' \
    '2026-12-10T06:41:01+0100 gemeinde kernel: snd_hda_codec_realtek hdaudioC0D0: autoconfig for ALC897' \
    '2026-12-10T06:41:01+0100 gemeinde kernel: xhci_hcd 0000:00:14.0: xHCI Host Controller'
  for i in $(seq 1 8); do
    printf '2026-12-10T06:5%d:00+0100 gemeinde kernel: usb 1-2: clock source 41 is not valid, cannot use\n' "$i"
  done
  printf '%s\n' \
    '2026-12-10T07:02:00+0100 gemeinde kernel: usb 1-2: 1:1: cannot set freq 48000 to ep 0x82' \
    '2026-12-10T07:03:00+0100 gemeinde kernel: usb 1-2: USB disconnect, device number 3' \
    '2026-12-10T07:03:30+0100 gemeinde kernel: usb 1-5: USB disconnect, device number 2' \
    '2026-12-10T07:03:31+0100 gemeinde kernel: usb 1-5: reset low-speed USB device number 2 using xhci_hcd' \
    '2026-12-10T07:03:32+0100 gemeinde kernel: usb 1-3: device descriptor read/64, error -71' \
    '2026-12-10T18:30:00+0100 gemeinde kernel: usb 1-10: new high-speed USB device number 4 using xhci_hcd' \
    '2026-12-10T18:30:01+0100 gemeinde kernel: usb 1-10.4: new high-speed USB device number 5 using xhci_hcd'
  for i in $(seq 1 115); do
    printf '2026-12-10T%02d:%02d:%02d+0100 gemeinde kernel: usb 1-10.4: clock source 41 is not valid, cannot use\n' \
      $((18 + (30 * 60 + 10 + i * 20) / 3600)) $(( ((30 * 60 + 10 + i * 20) % 3600) / 60 )) $(( (10 + i * 20) % 60 ))
  done
  printf '%s\n' \
    '2026-12-10T19:20:00+0100 gemeinde kernel: xhci_hcd 0000:04:00.0: WARN Event TRB for slot 5 ep 2 with no TDs queued?' \
    '2026-12-10T19:20:01+0100 gemeinde kernel: usb 1-10: reset high-speed USB device number 4 using xhci_hcd' \
    '2026-12-10T19:20:02+0100 gemeinde kernel: usb 1-10.3: USB disconnect, device number 6' \
    '2026-12-10T19:20:03+0100 gemeinde kernel: usb 1-10.4: USB disconnect, device number 5' \
    '2026-12-10T19:20:04+0100 gemeinde kernel: EXT4-fs (sda2): mounted filesystem with ordered data mode'
} > "$ROSTOCK/kern.txt"
# Vom Dienst. GEHEIM-... darf nie hinaus, auch wenn "Kanal", "Geraet"
# oder "Tonstrom" in der Zeile steht.
printf '%s\n' \
  '2026-12-10T06:42:01+0100 gemeinde python[811]: Mikrofon offen: 48000 Hz -> 16000 Hz, Kanal L.' \
  '2026-12-10T06:55:15+0100 gemeinde python[811]: Tonstrom tot (seit ueber 9 s kein Block), oeffne UMC202HD 192k neu.' \
  '2026-12-10T06:58:15+0100 gemeinde python[811]: Tonstrom tot (seit ueber 9 s kein Block), oeffne UMC202HD 192k neu.' \
  '2026-12-10T07:00:02+0100 gemeinde python[811]: [  12] 4.2s Ton, STT 0.81s, gesamt 1.20s | GEHEIM-PREDIGT Kanal Geraet Tonquelle' \
  '2026-12-10T07:00:05+0100 gemeinde python[811]: [   .] 2.1s Ton, sammle | GEHEIM-PREDIGT Tonstrom Mikrofon' \
  '2026-12-10T07:00:06+0100 gemeinde python[811]: [   !] Notbremse nach 30s | GEHEIM-PREDIGT Kanal' \
  '2026-12-10T07:00:07+0100 gemeinde python[811]: Nachricht aus dem Saal (de): GEHEIM-ZUSCHRIFT am Geraet' \
  '2026-12-10T07:00:08+0100 gemeinde python[811]: Manuskript: GEHEIM-MANUSKRIPT, Kanal und Geraet' \
  '2026-12-10T07:00:09+0100 gemeinde python[811]: Pult-Passwort gesetzt.' \
  '2026-12-10T07:00:10+0100 gemeinde python[811]: Whisper laedt das Modell' \
  '2026-12-10T07:03:01+0100 gemeinde systemd[1]: devarenu.service: Main process exited, code=killed, status=15/TERM' \
  '2026-12-10T18:31:01+0100 gemeinde python[1290]: Mikrofon offen: 48000 Hz -> 16000 Hz, Kanal L.' \
  '2026-12-10T19:21:15+0100 gemeinde python[1290]: Tonstrom tot (seit ueber 9 s kein Block), oeffne UMC202HD 192k neu.' \
  '2026-12-10T19:21:16+0100 gemeinde python[1290]: Tonstrom wieder offen.' \
  > "$ROSTOCK/dienst.txt"

# Viele verschiedene Zeilen, lang: das gibt mehrere Teile.
VIEL="$BASIS/journal-viel"
cp -r "$ROSTOCK" "$VIEL"
for i in $(seq 1 120); do
  printf '2026-12-10T20:%02d:%02d+0100 gemeinde kernel: xhci_hcd 0000:04:00.0: WARN Event TRB for slot %d ep %d with no TDs queued, und noch Text bis an die Grenze, Nr. %03d\n' \
    $((i / 60)) $((i % 60)) "$i" $((i % 7)) "$i" >> "$VIEL/kern.txt"
done
for i in $(seq 1 30); do
  printf '2026-12-10T20:%02d:%02d+0100 gemeinde python[1290]: Tonquelle neu geoeffnet, Versuch %03d, und noch Text, damit die Zeile lang wird\n' \
    $((10 + i / 60)) $((i % 60)) "$i" >> "$VIEL/dienst.txt"
done

# ------------------------------------------------------- Ablauf
lauf() {  # $1 Fall, $2 Journaldaten, $3 Skript, dann Argumente -> $BASIS/<fall>.*
  local fall="$1" daten="$2" skript="$3"; shift 3
  rm -rf "$BASIS/post-$fall"; mkdir -p "$BASIS/post-$fall"
  ( cd "$ANDERSWO" && env PATH="${LAUF_PFAD:-$PFAD}" STUB_NACHLESE="$daten" \
      STUB_LOG="$BASIS/$fall.log" STUB_POST="$BASIS/post-$fall" \
      DEVARENU_CURL="$EIGEN/ntfy_curl" DEVARENU_ORDNER="$ORDNER" \
      bash "$skript" "$@" </dev/null ) > "$BASIS/$fall.aus" 2>&1
  echo "$?" > "$BASIS/$fall.rc"
  farblos "$BASIS/$fall.aus" > "$BASIS/$fall.klar"
  local f
  for f in "$BASIS/post-$fall"/[0-9]*.text; do
    [ -f "$f" ] && { cat "$f"; echo; }
  done > "$BASIS/post-$fall/alle.txt"
}
text() { cat "$BASIS/post-$1/$2.text" 2>/dev/null; }
alle() { cat "$BASIS/post-$1/alle.txt" 2>/dev/null; }
alle_hat() { if alle "$1" | grep -qE -- "$2"; then echo ja; else echo nein; fi; }
abschnitt() {  # $1 Fall, $2 Anfang der Ueberschrift -> Zeilen bis zur Leerzeile
  alle "$1" | sed -n "/^== $2/,/^\$/p" | grep -v '^== ' | grep .
}
neue_dateien() { find "$ORDNER/ergebnisse" -name 'ton_nachlese_*.txt' | sort; }

titel "N1) Rostock: UMC202HD an 1-2, dann an 1-10.4 hinter dem Hub 1-10"
rm -f "$ORDNER"/ergebnisse/ton_nachlese_*
lauf rostock "$ROSTOCK" "$STICK/ton_nachlese.sh"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/rostock.rc")"
pruefe "die letzte Zeile sagt geschickt" "ok    Ton-Nachlese geschickt (1 Meldung(en))" \
  "$(tail -n 1 "$BASIS/rostock.klar" | sed 's/^ *//')"
pruefe "eine Meldung" 1 "$(cat "$BASIS/post-rostock/zahl" 2>/dev/null)"
pruefe "Betreff" "Title: Devarenu $RECHNER: Ton-Nachlese (1/1)" \
  "$(grep '^Title:' "$BASIS/post-rostock/1.kopf")"
pruefe "oben: Rechner und Fassung" "Ton-Nachlese $RECHNER, Devarenu $VERSION_HIER" \
  "$(text rostock 1 | head -n 1 | sed 's/, [0-9-]* [0-9:]*$//')"
pruefe "  Journal ab" "Journal ab 2026-12-05 10:03:12 CET (2 Start(s))" "$(text rostock 1 | sed -n 2p)"
pruefe "  die Startliste: Nummer, ID, Zeiten, ohne Kopfzeile" "ja ja nein" \
  "$(alle_hat rostock '^ -1 0123456789abcdef0123456789abcdef Sat 2026-12-05 10:03:12 CET Sat 2026-12-05 13:40:00 CET$') $(alle_hat rostock '^  0 fedcba98') $(alle_hat rostock '^IDX BOOT')"
pruefe "das ganze Journal: kein --since, kein -b" "" \
  "$(grep -E -- '--since|-b( |$)|-k( |$)' "$BASIS/rostock.log")"
pruefe "  gelesen: Dienst und Kernel" "ja ja" \
  "$(ja_nein grep -q -- '-u devarenu.service' "$BASIS/rostock.log") $(ja_nein grep -q '_TRANSPORT=kernel' "$BASIS/rostock.log")"

KERN_TITEL='Kernel, ganzes Journal'
pruefe "Kernel: die Ueberschrift nennt 1-10, 1-10.4 und 1-2, und die Zahlen" "ja" \
  "$(alle_hat rostock "^== $KERN_TITEL: .*Abriss/Reset/Deskriptor nur USB 1-10 1-10\.4 1-2 \(128 Zeile\(n\), 7 verschieden\)$")"
pruefe "  115 gleiche clock-source-Zeilen sind eine, mit x115" \
  "2026-12-10T18:30:30 – 2026-12-10T19:08:30 ×115 kernel: usb 1-10.4: clock source 41 is not valid, cannot use" \
  "$(abschnitt rostock "$KERN_TITEL" | grep 'usb 1-10.4: clock source')"
pruefe "  die acht von heute frueh an 1-2 eine eigene" \
  "2026-12-10T06:51:00 – 2026-12-10T06:58:00 ×8 kernel: usb 1-2: clock source 41 is not valid, cannot use" \
  "$(abschnitt rostock "$KERN_TITEL" | grep 'usb 1-2: clock source')"
pruefe "  einmal: eine Zeit, x1" "2026-12-10T07:03:00 ×1 kernel: usb 1-2: USB disconnect, device number 3" \
  "$(abschnitt rostock "$KERN_TITEL" | grep 'usb 1-2: USB disconnect')"
pruefe "  in der Reihenfolge des ersten Auftretens" \
  "usb 1-2: clock|usb 1-2: 1:1: cannot set freq|usb 1-2: USB disconnect|usb 1-10.4: clock|xhci_hcd 0000:04:00.0: WARN|usb 1-10: reset|usb 1-10.4: USB disconnect" \
  "$(abschnitt rostock "$KERN_TITEL" | sed -E 's/.* kernel: ((usb [0-9.-]+: (1:1: cannot set freq|clock|USB disconnect|reset))|xhci_hcd [0-9a-f:.]+: WARN).*/\1/' | paste -sd '|')"
pruefe "  nicht: Tastatur 1-5, 1-3, Nachbar 1-10.3, Anmeldungen, Onboard-Karte, EXT4" "" \
  "$(abschnitt rostock "$KERN_TITEL" | grep -oE 'usb 1-(5|3|10\.3):|new high-speed|New USB device|snd_hda|xHCI Host Controller|EXT4' | sort -u | paste -sd ' ')"

DIENST_TITEL='devarenu, ganzes Journal'
pruefe "Dienst: die Ueberschrift mit Zahlen" "ja" \
  "$(alle_hat rostock "^== $DIENST_TITEL: .* \(6 Zeile\(n\), 3 verschieden\)$")"
pruefe "  gleiche Zeilen trotz anderer PID zusammen" \
  "2026-12-10T06:42:01 – 2026-12-10T18:31:01 ×2 python: Mikrofon offen: 48000 Hz -> 16000 Hz, Kanal L.|2026-12-10T06:55:15 – 2026-12-10T19:21:15 ×3 python: Tonstrom tot (seit ueber 9 s kein Block), oeffne UMC202HD 192k neu.|2026-12-10T19:21:16 ×1 python: Tonstrom wieder offen." \
  "$(abschnitt rostock "$DIENST_TITEL" | paste -sd '|')"
pruefe "  keine PID mehr" "" "$(abschnitt rostock "$DIENST_TITEL" | grep -oE '\[[0-9]+\]:' | sort -u)"
pruefe "  keine Abschnittszeile, keine Zuschrift, kein Manuskript" "" \
  "$(alle rostock | grep -oE 'sammle|STT [0-9]|Notbremse|Nachricht aus dem Saal|Manuskript' | sort -u | paste -sd ' ')"
pruefe "  nichts, was nicht zum Ton gehoert" "" \
  "$(alle rostock | grep -oE 'Whisper laedt|Pult-Passwort|status=15/TERM' | sort -u | paste -sd ' ')"

DATEI="$(neue_dateien | head -n 1)"
pruefe "eine Datei in ergebnisse/ des Ordners" 1 "$(neue_dateien | grep -c .)"
pruefe "  Name ton_nachlese_<Datum>_<Uhrzeit>.txt" "ja" \
  "$(ja_nein test -n "$(printf '%s' "${DATEI##*/}" | grep -xE 'ton_nachlese_20[0-9]{2}-[0-9]{2}-[0-9]{2}_[0-9]{6}\.txt')")"
pruefe "  Rechte 600" 600 "$(stat -c %a "$DATEI" 2>/dev/null)"
pruefe "  dieselben Zeilen wie gesendet" "gleich" \
  "$(diff <(grep . "$DATEI") <(grep . "$BASIS/post-rostock/alle.txt") >/dev/null && echo gleich || echo anders)"
pruefe "der Stick ist unveraendert" "ja" \
  "$([ "$(stick_stand)" = "$STICK_VORHER" ] && echo ja || echo nein)"
pruefe "  im fremden Startordner liegt nichts" "" "$(ls -A "$ANDERSWO")"

titel "N2) Viele verschiedene Zeilen: Teile unter 4000 Bytes"
rm -f "$ORDNER"/ergebnisse/ton_nachlese_*
lauf viel "$VIEL" "$STICK/ton_nachlese.sh"
N="$(cat "$BASIS/post-viel/zahl" 2>/dev/null || echo 0)"
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/viel.rc")"
pruefe "mehrere Teile (3 bis 8)" ja "$([ "$N" -ge 3 ] && [ "$N" -le 8 ] && echo ja || echo "nein ($N)")"
pruefe "  jeder unter 4000 Bytes" "" \
  "$(for f in "$BASIS"/post-viel/[0-9]*.text; do [ "$(wc -c < "$f")" -lt 4000 ] || echo "${f##*/}:$(wc -c < "$f")"; done)"
pruefe "  die Betreffe (1/$N) bis ($N/$N)" "$(seq 1 "$N" | sed "s|.*|(&/$N)|" | paste -sd ' ')" \
  "$(for i in $(seq 1 "$N"); do grep -ho '([0-9]*/[0-9]*)$' "$BASIS/post-viel/$i.kopf"; done | paste -sd ' ')"
pruefe "  keine Zeile verloren: 121 xhci-Zeilen, 33 vom Dienst" "121 33" \
  "$(alle viel | grep -c 'xhci_hcd 0000:04:00.0: WARN') $(alle viel | grep -cE '^[0-9-]+T[0-9:]+( – [0-9-]+T[0-9:]+)? ×[0-9]+ python: ')"
pruefe "  in der Reihenfolge: Nr. 001 bis 120" "$(seq -f '%03g' 1 120 | paste -sd ' ')" \
  "$(alle viel | sed -nE 's/.*, Nr\. ([0-9]{3})$/\1/p' | paste -sd ' ')"
pruefe "  wo ein Abschnitt weitergeht, steht die Ueberschrift mit (Fortsetzung)" "ja" \
  "$(for i in $(seq 2 "$N"); do head -n 1 "$BASIS/post-viel/$i.text"; echo; done | grep -q '^== .*(Fortsetzung)$' && echo ja || echo nein)"
pruefe "  kein Teil beginnt mit einer Zeile ohne Ueberschrift" "" \
  "$(for i in $(seq 1 "$N"); do head -n 1 "$BASIS/post-viel/$i.text" | grep -vE '^(== |Ton-Nachlese )'; echo; done | grep .)"
printf '         (Groessen: %s Bytes)\n' \
  "$(for i in $(seq 1 "$N"); do wc -c < "$BASIS/post-viel/$i.text"; done | paste -sd ' ')"

titel "N3) --zeigen: nur auf den Bildschirm"
rm -f "$ORDNER"/ergebnisse/ton_nachlese_*
lauf zeigen "$ROSTOCK" "$STICK/ton_nachlese.sh" --zeigen
pruefe "Rueckgabe 0" 0 "$(cat "$BASIS/zeigen.rc")"
pruefe "nichts gesendet" "" "$(cat "$BASIS/post-zeigen/zahl" 2>/dev/null)"
pruefe "nichts gespeichert" 0 "$(neue_dateien | grep -c .)"
pruefe "auf dem Bildschirm: Teil, die x115-Zeile, der Hinweis" "ja ja ja" \
  "$(ja_nein grep -q '^----- Teil 1/1, [0-9]* Bytes -----$' "$BASIS/zeigen.klar") $(ja_nein grep -q '×115 kernel: usb 1-10.4: clock source' "$BASIS/zeigen.klar") $(ja_nein grep -q '^Nichts gesendet, nichts gespeichert' "$BASIS/zeigen.klar")"
pruefe "  dasselbe wie in N1 gesendet" "gleich" \
  "$(diff <(sed -n '/^----- Teil 1\/1/,/^-----$/p' "$BASIS/zeigen.klar" | sed '1d;$d' | sed 1d) \
          <( { text rostock 1; echo; } | sed 1d) >/dev/null && echo gleich || echo anders)"

titel "N4) Was nicht geht: ohne root, ohne tonjournal.sh, ohne meldung.json"
LAUF_PFAD="$PFAD_OHNE_ROOT" lauf nicht-root "$ROSTOCK" "$STICK/ton_nachlese.sh"
pruefe "ohne root: Rueckgabe 1, nichts gesendet" "1 " \
  "$(cat "$BASIS/nicht-root.rc") $(cat "$BASIS/post-nicht-root/zahl" 2>/dev/null)"
pruefe "  und warum" "ja" "$(ja_nein grep -q 'bitte mit sudo starten' "$BASIS/nicht-root.klar")"
STICK2="$BASIS/stick-halb"
mkdir -p "$STICK2"; cp "$ECHT/werkzeuge/ton_nachlese.sh" "$STICK2/"
lauf halb "$ROSTOCK" "$STICK2/ton_nachlese.sh"
pruefe "ohne tonjournal.sh daneben: Rueckgabe 1, nichts gesendet, Hinweis" "1  ja" \
  "$(cat "$BASIS/halb.rc") $(cat "$BASIS/post-halb/zahl" 2>/dev/null) $(ja_nein grep -q 'tonjournal.sh fehlt' "$BASIS/halb.klar")"
rm -f "$ORDNER"/ergebnisse/ton_nachlese_*
mv "$ORDNER/meldung.json" "$ORDNER/meldung.json.weg"
lauf ohne-meldung "$ROSTOCK" "$STICK/ton_nachlese.sh"
mv "$ORDNER/meldung.json.weg" "$ORDNER/meldung.json"
DATEI="$(neue_dateien | head -n 1)"
pruefe "ohne meldung.json: Rueckgabe 1, nichts gesendet, nichts vorgemerkt" "1  nein" \
  "$(cat "$BASIS/ohne-meldung.rc") $(cat "$BASIS/post-ohne-meldung/zahl" 2>/dev/null) $(ja_nein test -e "$ORDNER/meldung-offen.txt")"
pruefe "  die Datei ist trotzdem geschrieben, Rechte 600, mit der x115-Zeile" "1 600 ja" \
  "$(neue_dateien | grep -c .) $(stat -c %a "$DATEI" 2>/dev/null) $(ja_nein grep -q '×115 kernel: usb 1-10.4: clock source' "$DATEI")"
pruefe "  die Ausgabe sagt warum und wo die Datei liegt" "ja ja" \
  "$(ja_nein grep -q 'nicht gesendet: keine Rueckmeldung eingerichtet (meldung.json fehlt)' "$BASIS/ohne-meldung.klar") $(ja_nein grep -qF "die Nachlese liegt in $DATEI" "$BASIS/ohne-meldung.klar")"
pruefe "  das steht am Ende" "ja" \
  "$(tail -n 1 "$BASIS/ohne-meldung.klar" | grep -qF "$DATEI" && echo ja || echo nein)"

rm -f "$ORDNER"/ergebnisse/ton_nachlese_* "$ORDNER/meldung-offen.txt"
STUB_CURL_FEHLER=1 lauf kein-netz "$ROSTOCK" "$STICK/ton_nachlese.sh"
DATEI="$(neue_dateien | head -n 1)"
pruefe "Senden scheitert (kein Netz): Rueckgabe 1, nichts angekommen, vorgemerkt" "1  ja" \
  "$(cat "$BASIS/kein-netz.rc") $(cat "$BASIS/post-kein-netz/zahl" 2>/dev/null) $(ja_nein test -s "$ORDNER/meldung-offen.txt")"
pruefe "  die Datei ist geschrieben, Rechte 600" "1 600" \
  "$(neue_dateien | grep -c .) $(stat -c %a "$DATEI" 2>/dev/null)"
pruefe "  die letzte Zeile sagt, wo die Datei liegt" "ja" \
  "$(tail -n 1 "$BASIS/kein-netz.klar" | grep -qF "die Nachlese liegt vollstaendig in $DATEI" && echo ja || echo nein)"
rm -f "$ORDNER/meldung-offen.txt"
lauf repo "$ROSTOCK" "$ECHT/werkzeuge/ton_nachlese.sh"
pruefe "aus dem Repo gestartet (tonjournal.sh eine Ebene hoeher): geschickt" "0 1" \
  "$(cat "$BASIS/repo.rc") $(cat "$BASIS/post-repo/zahl" 2>/dev/null)"

titel "N5) Die Muster stehen nur in tonjournal.sh"
for m in TON_MUSTER ABSCHNITT_ZEILE TON_AUDIO_MUSTER TON_XHCI_MUSTER TON_ABRISS_MUSTER; do
  pruefe "$m: festgelegt in tonjournal.sh, nicht in systembericht.sh und ton_nachlese.sh" "1 0 0" \
    "$(grep -c "^$m=" "$ECHT/tonjournal.sh") $(grep -c "^ *$m=" "$ECHT/systembericht.sh") $(grep -c "^ *$m=" "$ECHT/werkzeuge/ton_nachlese.sh")"
done
pruefe "systembericht.sh liest tonjournal.sh" "ja" \
  "$(ja_nein grep -qx '\. "\$ORDNER/tonjournal.sh"' "$ECHT/systembericht.sh")"

titel "N6) Lange Zeile, verschieden lange PIDs: trotzdem eine Zeile"
# Ueber 160 Zeichen; die Stelle des Schnitts haengt, wenn VOR dem
# Entfernen der PID gekuerzt wird, an deren Laenge.
LANG_TEXT="Tonstrom tot (seit ueber 9 s kein Block), oeffne UMC202HD 192k neu; Puffer leer, Abtastrate 48000 Hz, Kanal L, Blockgroesse 4800, Versuch 1 von 3, danach Neustart des Lesers, Warten 2 s"
LANG="$BASIS/journal-lang"
cp -r "$ROSTOCK" "$LANG"
printf '2026-12-10T20:00:00+0100 gemeinde python[812]: %s\n2026-12-10T20:30:00+0100 gemeinde python[34974]: %s\n' \
  "$LANG_TEXT" "$LANG_TEXT" >> "$LANG/dienst.txt"
lauf lang "$LANG" "$STICK/ton_nachlese.sh" --zeigen
pruefe "der Text allein ist laenger als 160 Zeichen" "ja" \
  "$([ "${#LANG_TEXT}" -gt 160 ] && echo ja || echo "nein (${#LANG_TEXT})")"
pruefe "eine Zeile, x2, beide Zeiten, auf 160 Zeichen Text gekuerzt" \
  "2026-12-10T20:00:00 – 2026-12-10T20:30:00 ×2 python: $(printf '%s' "python: $LANG_TEXT" | cut -c1-160 | sed 's/^python: //') [...]" \
  "$(grep 'Blockgroesse 4800' "$BASIS/lang.klar")"
pruefe "  Kopf: 8 Zeile(n), 4 verschieden" "ja" \
  "$(ja_nein grep -qE "^== $DIENST_TITEL: .* \(8 Zeile\(n\), 4 verschieden\)$" "$BASIS/lang.klar")"
# Dasselbe unmittelbar an ton_zusammenfassen, wie systembericht.sh es ruft.
pruefe "  ton_zusammenfassen 160 direkt: eine Zeile, x2" "1 ×2" \
  "$( ( . "$ECHT/tonjournal.sh"
       printf '2026-12-10T20:00:00+0100 python[812]: %s\n2026-12-10T20:30:00+0100 python[34974]: %s\n' \
         "$LANG_TEXT" "$LANG_TEXT" | ton_zusammenfassen 160 ) \
     | awk '{n++; x=$4} END {print n, x}')"
pruefe "  ohne Zahl wird nicht gekuerzt" "nein" \
  "$( ( . "$ECHT/tonjournal.sh"
       printf '2026-12-10T20:00:00+0100 python[812]: %s\n' "$LANG_TEXT" | ton_zusammenfassen ) \
     | grep -qF '[...]' && echo ja || echo nein)"

titel "Ueberall"
pruefe "kein GEHEIM- in Meldungen, Betreffen, Dateien, Bildschirm" "" \
  "$(cat "$BASIS"/post-*/*.text "$BASIS"/post-*/*.kopf "$BASIS"/*.aus "$ORDNER"/ergebnisse/* 2>/dev/null \
     | grep -o 'GEHEIM-[A-Z]*' | sort -u | paste -sd ' ')"

printf '\n\033[1m== Beispiel: was aus Rostock hinausginge (N1)\033[0m\n'
text rostock 1 | sed 's/^/   | /'
printf '\n'
if [ "$FEHLER" = 0 ]; then
  printf "${GRUEN}Alle Faelle wie erwartet.${AUS}\n"
else
  printf "${ROT}%d Fehler.${AUS}\n" "$FEHLER"
fi
exit "$FEHLER"
