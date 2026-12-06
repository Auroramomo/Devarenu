#!/usr/bin/env bash
# Ein Systembericht nach dem Update, einmal, ueber meldung.sh. (0.6.1)
#
#   aktualisierung.sh ruft es ganz am Ende auf, nach Neustart und
#   Gesundheitscheck, mit einer Zeitgrenze von 160 s (bis 0.6.1: 90).
#   sudo bash systembericht.sh --zeigen    nur zeigen, nichts senden
#
# WOZU
#
# Was am Gemeinderechner zu klaeren ist -- Arbeitsspeicher und Swap,
# ob der Kern oder systemd-oomd einen Dienst beendet hat, wie die
# Startkette beim Einschalten lief --, steht im Journal und in den
# Units. Bisher sah das nur, wer davorsass. Ein Update kommt aber oft
# im Wartungsfenster, und der alte Fensterlauf (0.5.5) faehrt danach
# sofort herunter. Diese Datei kommt mit dem NEUEN Stand und laeuft im
# neuen aktualisierung.sh, also noch vor dem Herunterfahren.
#
# AUF DEN BILDSCHIRM GENAU EINE ZEILE
#
# "Systembericht geschickt" oder "... nicht geschickt: <Grund>". Der
# Kern wertet zwei Arten von Zeilen aus (aktualisieren.sh): solche mit
# "Übersetzung: " und solche, die mit "MELDUNG|" beginnen. Keine davon
# darf von hier kommen; aktualisierung.sh filtert sie zur Sicherheit
# noch einmal heraus.
#
# WAS HINAUSGEHT UND WAS NICHT
#
# Startkette, Speicher, Swap, oom-Zeilen aus dem Journal, einige Zeilen
# zweier Units. KEIN Inhalt von zustand.json, netz.json, meldung.json,
# kein Passwort, kein WLAN-Schluessel, kein Predigttext: der Server
# schreibt keinen Predigttext ins Journal (nur Laengen und Stellen),
# und von den Diensten gehen nur Zeilen mit oom, memory oder kill
# hinaus, die von cuda_abwarten und der Startkette, je auf ZEILE_MAX
# Zeichen gekuerzt.
#
# ZWEI MELDUNGEN, WENN ES NICHT IN EINE PASST
#
# ntfy nimmt bis 4096 Bytes als Text; was laenger ist, wird ein Anhang,
# und der verfaellt nach einigen Stunden. Also: passt alles unter
# GRENZE, eine Meldung. Sonst die Kurzfassung als erste und den Rest,
# notfalls gekuerzt, als zweite.
#
# KEIN WARTEN AUF NETZ
#
# Weder auf dem Stick-Weg (refs/stick/*) noch sonst. Ueber das Netz hat
# der Rechner das Update eben geholt; vom Stick steht oft kein Netz,
# und dann merkt meldung.sh die Meldung vor wie jede andere.
#
# ABER AUF DIE STARTKETTE (0.6.2)
#
# Nach dem Sprung von 0.5.x stand im Bericht Whisper mitten im Laden:
# der Dienst war eben neu gestartet. Darum wird zuerst gewartet, bis
# kein Schritt von startkette.py --stand mehr "laeuft", "neustart" oder
# "wartet" -- hoechstens KETTE_WARTEN Sekunden. Danach erst gelten
# SAMMELN_BIS und FRIST, gerechnet ab dem Ende des Wartens. Im
# schlechtesten Fall 60 + 85 s, dazu 5 s fuer timeout -k: unter den
# 160 s von aktualisierung.sh.

set -u
ORDNER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ORDNER" || exit 0
export LC_ALL=C.UTF-8

REF="${DEV_REF:-}"
VERSION="${DEV_VERSION:-$(tr -d '[:space:]' < "$ORDNER/VERSION" 2>/dev/null)}"
HIER="${DEV_HIER:-unbekannt}"
TAGE=14
GRENZE=4000         # Bytes je Meldung
# Hoechstens so lange auf die Startkette warten. DEVARENU_BERICHT_WARTEN
# nur fuer den Pruefstand.
KETTE_WARTEN="${DEVARENU_BERICHT_WARTEN:-60}"
case "$KETTE_WARTEN" in ''|*[!0-9]*) KETTE_WARTEN=60 ;; esac
SAMMELN_BIS=40      # Sekunden nach dem Warten: bis hier wird gesammelt ...
FRIST=85            # ... bis hier gesendet. Beide werden unten um die
                    # Wartezeit verschoben; aktualisierung.sh bricht bei
                    # 160 ab.
ZEILE_MAX=160
PY="$ORDNER/.venv/bin/python"
[ -x "$PY" ] || PY=python3

gut()  { printf '   \033[32mok\033[0m    %s\n' "$*"; }
warn() { printf '   \033[33m!\033[0m     %s\n' "$*"; }

NUR_ZEIGEN=nein
[ "${1:-}" = --zeigen ] && NUR_ZEIGEN=ja

if [ "$NUR_ZEIGEN" = nein ]; then
  if [ ! -f "$ORDNER/meldung.sh" ]; then
    warn "Systembericht nicht geschickt: meldung.sh fehlt"
    exit 0
  fi
  if [ ! -f "$ORDNER/meldung.json" ]; then
    warn "Systembericht nicht geschickt: keine Rueckmeldung eingerichtet (meldung.json fehlt)"
    exit 0
  fi
fi

# ------------------------------------------------------------ Helfer

rest_zeit() {  # Sekunden fuer den naechsten Befehl beim Sammeln
  local rest=$((SAMMELN_BIS - SECONDS))
  [ "$rest" -gt 10 ] && rest=10
  echo "$rest"
}

begrenzt() {  # ein Befehl, hoechstens 10 s und nie ueber SAMMELN_BIS
  local rest; rest="$(rest_zeit)"
  if [ "$rest" -lt 1 ]; then
    echo "(nicht abgefragt: Zeitgrenze)"
    return 0
  fi
  timeout "$rest" "$@" 2>/dev/null </dev/null
  [ "$?" = 124 ] && echo "(keine Antwort binnen $rest s)"
  return 0
}

saeubern() {  # Farben und Steuerzeichen weg, Zeilen kuerzen
  sed -E -e 's/\x1b\[[0-9;]*m//g' \
         -e 's/[[:cntrl:]]//g' \
         -e "s/^(.{$ZEILE_MAX}).+$/\\1 [...]/"
}

ohne_rechner() {  # short-iso: "Zeit Rechner Rest" -> "Zeit Rest"
  sed -E 's/^([^ ]+) [^ ]+ /\1 /'
}

journal() {  # $1 Muster (grep -E), dann die Auswahl fuer journalctl
  local muster="$1"; shift
  local rest; rest="$(rest_zeit)"
  if [ "$rest" -lt 1 ]; then
    echo "(nicht abgefragt: Zeitgrenze)"
    return 0
  fi
  timeout "$rest" journalctl -q --no-pager -o short-iso "$@" \
      2>/dev/null </dev/null \
    | ohne_rechner | grep -aE "$muster" | saeubern
  [ "${PIPESTATUS[0]}" = 124 ] \
    && echo "(Journal nicht ganz gelesen: keine Antwort binnen $rest s)"
  return 0
}

zaehlen() {  # $1 Text, $2 Muster -> Anzahl Zeilen (ohne "(...)"-Hinweise)
  printf '%s\n' "$1" | grep -v '^(' | grep -caiE "$2"
}

oder_leer() {  # $1 Text, $2 was "leer" heisst
  if [ -n "$(printf '%s' "$1" | tr -d '[:space:]')" ]; then
    printf '%s\n' "$1"
  else
    printf '(leer: %s)\n' "$2"
  fi
}

unit_zeilen() {  # $1 Unit, $2 Muster -> Kopfzeilen und passende Zeilen
  begrenzt systemctl cat "$1" | grep -aE '^# /|^[^#]' | grep -aE "^# /|$2"
}

# ------------------------------------------------- Auf die Startkette

kette_unfertig() {  # $1 Zeilen von --stand -> 0, wenn ein Schritt noch nicht fertig ist
  # Der Zustand steht ab Spalte 30 (startkette.als_zeilen: Name auf 28).
  printf '%s\n' "$1" | cut -c30- | sed -E 's/[ ,].*//' \
    | grep -qxE 'laeuft|neustart|wartet'
}

KETTE_FERTIG=ja
while :; do
  rest=$((KETTE_WARTEN - SECONDS))
  [ "$rest" -gt 10 ] && rest=10
  if [ "$rest" -lt 1 ]; then
    KETTE_FERTIG=nein
    break
  fi
  STAND="$(timeout "$rest" "$PY" "$ORDNER/startkette.py" --stand \
           2>/dev/null </dev/null)"
  kette_unfertig "$STAND" || break
  if [ $((SECONDS + 2)) -gt "$KETTE_WARTEN" ]; then
    KETTE_FERTIG=nein
    break
  fi
  sleep 2
done
GEWARTET=$SECONDS
SAMMELN_BIS=$((GEWARTET + SAMMELN_BIS))
FRIST=$((GEWARTET + FRIST))

# ------------------------------------------------------------ Sammeln

KETTE="$(begrenzt "$PY" "$ORDNER/startkette.py" --stand | saeubern)"

START_ALLE="$(journal 'cuda_abwarten|startkette|Startkette' \
              -b -u devarenu.service -u devarenu-llama.service)"

FREI="$(begrenzt free -h)"
SWAP="$(begrenzt swapon --show)"
OOMD="$(begrenzt systemctl is-active systemd-oomd)"

# Kernel: _TRANSPORT=kernel statt -k. -k heisst "nur dieser Start" und
# saehe einen oom-kill von vor drei Tagen nie.
KERN_OOM="$(journal '[Oo]ut of memory|[Oo][Oo][Mm]|[Kk]illed process' \
            _TRANSPORT=kernel --since "$TAGE days ago")"
DIENST_OOM="$(journal '[Oo][Oo][Mm]|[Mm][Ee][Mm][Oo][Rr][Yy]|[Kk][Ii][Ll][Ll]' \
              --since "$TAGE days ago" -u devarenu.service \
              -u devarenu-llama.service -u systemd-oomd.service)"

# Wie weit das Journal zurueckreicht: ohne das sagt "leer" nichts.
BOOTS="$(begrenzt journalctl --list-boots --no-pager \
         | grep -aE '^ *-?[0-9]+ [0-9a-f]{32} ')"
BOOTS_ZAHL="$(printf '%s\n' "$BOOTS" | grep -c .)"
AELTESTER="$(printf '%s\n' "$BOOTS" | head -n 1 | awk '{print $4, $5, $6}')"

LLAMA_UNIT="$(unit_zeilen devarenu-llama.service 'cache-ram|ExecStartPost|Memory')"
DIENST_UNIT="$(unit_zeilen devarenu.service 'TimeoutStopSec|ExecStopPost|Memory|STARTKETTE')"

# ------------------------------------------------------ Kurzfassung

case "$REF" in
  refs/stick/*) WEG="vom Stick" ;;
  refs/online/*) WEG="ueber das Netz" ;;
  "") WEG="von Hand" ;;
  *) WEG="$REF" ;;
esac

ENDE_ZEILE="$(printf '%s\n' "$START_ALLE" \
              | grep -aE 'Startkette: bereit nach|Startkette GESCHEITERT nach' \
              | tail -n 1)"
ENDE_ZEIT="${ENDE_ZEILE%% *}"
case "$ENDE_ZEILE" in
  *"Startkette: bereit nach"*)
    BEREIT="ja"
    STARTDAUER="$(printf '%s' "$ENDE_ZEILE" \
                  | sed -nE 's/.*bereit nach ([0-9.]+) s.*/\1 s/p') (Journal $ENDE_ZEIT)" ;;
  *"Startkette GESCHEITERT nach"*)
    BEREIT="nein, die Startkette ist gescheitert"
    STARTDAUER="$(printf '%s' "$ENDE_ZEILE" \
                  | sed -nE 's/.*GESCHEITERT nach ([0-9.]+) s.*/\1 s/p') (Journal $ENDE_ZEIT)" ;;
  *)
    BEREIT="unbekannt: keine Zeile der Startkette seit dem Einschalten"
    STARTDAUER="unbekannt" ;;
esac

SPEICHER="$(printf '%s\n' "$FREI" \
            | awk '/^Mem:/ {printf "%s gesamt, %s verfuegbar", $2, $7}')"
SWAP_GESAMT="$(printf '%s\n' "$FREI" | awk '/^Swap:/ {print $2}')"
[ -n "$SPEICHER" ] || SPEICHER="unbekannt"

AUFFAELLIG=""
dazu() { AUFFAELLIG="$AUFFAELLIG
- $*"; }

# Startkette: jeder Schritt, der nicht ok ist oder entfaellt. Die
# Spalte steht fest (startkette.als_zeilen: Name auf 28 Zeichen).
while IFS= read -r z; do
  [ -n "$z" ] || continue
  case "$z" in "("*) dazu "Startkette: $z"; continue ;; esac
  zustand="$(printf '%s' "$z" | cut -c30- | sed -E 's/[ ,].*//')"
  case "$zustand" in
    ok|entfaellt) ;;
    *) dazu "Startkette: $(printf '%s' "$z" | tr -s ' ')" ;;
  esac
done <<< "$KETTE"
case "$BEREIT" in ja) ;; *) dazu "Bereit: $BEREIT" ;; esac
[ "$KETTE_FERTIG" = ja ] \
  || dazu "Startkette nach $GEWARTET s Warten noch nicht fertig"

N="$(zaehlen "$KERN_OOM" 'out of memory|oom|killed process')"
[ "$N" -gt 0 ] && dazu "Kernel-Journal: $N Zeile(n) zu oom in $TAGE Tagen"
# Gezaehlt werden nur echte Ereignisse (0.6.2): oom-kill (auch
# SERVICE_RESULT und "Failed with result 'oom-kill'"), "OOM killer"
# (systemd: "killed by the OOM killer"), Out of memory, Killed process.
# Bis 0.6.1 zaehlte jedes normale Beenden ("code=killed, status=15/TERM")
# und jede Zeile "memory peak" mit -- in Rostock 2072. Die Auflistung
# weiter unten bleibt breiter.
N="$(zaehlen "$DIENST_OOM" 'oom-kill|oom killer|out of memory|killed process')"
[ "$N" -gt 0 ] && dazu "Dienste: $N Zeile(n) zu oom-Ereignissen in $TAGE Tagen"
case "$SWAP_GESAMT" in
  0|0B) dazu "kein Swap" ;;
esac
if [ -n "$LLAMA_UNIT" ]; then
  for w in cache-ram ExecStartPost MemoryMax; do
    printf '%s\n' "$LLAMA_UNIT" | grep -q -- "$w" \
      || dazu "devarenu-llama.service ohne $w"
  done
fi
if [ -n "$DIENST_UNIT" ]; then
  for w in TimeoutStopSec ExecStopPost MemoryMax DEVARENU_STARTKETTE; do
    printf '%s\n' "$DIENST_UNIT" | grep -q -- "$w" \
      || dazu "devarenu.service ohne $w"
  done
else
  dazu "systemctl kennt devarenu.service nicht"
fi
[ -n "$AUFFAELLIG" ] || AUFFAELLIG=" nichts"

JOURNAL_AB="ab $AELTESTER ($BOOTS_ZAHL Start(s) im Journal)"
[ -n "$AELTESTER" ] || JOURNAL_AB="unbekannt (journalctl --list-boots gab nichts)"

KURZ="Systembericht nach dem Update ($HIER -> $VERSION, $WEG)
Bereit:      $BEREIT
Startdauer:  $STARTDAUER
Gewartet:    $GEWARTET s auf die Startkette
Speicher:    $SPEICHER, Swap ${SWAP_GESAMT:-keiner}
systemd-oomd: ${OOMD:-unbekannt}
Journal:     $JOURNAL_AB
Auffaellig:$AUFFAELLIG"

journal_abschnitt() {  # $1 Titel, $2 alle Zeilen, $3 hoechstens, $4 was leer heisst
  local n zeige
  n="$(printf '%s\n' "$2" | grep -c .)"
  zeige="$n"; [ "$zeige" -gt "$3" ] && zeige="$3"
  if [ "$n" -gt "$zeige" ]; then
    printf '== %s (letzte %d von %d)\n' "$1" "$zeige" "$n"
  else
    printf '== %s (letzte %d)\n' "$1" "$3"
  fi
  oder_leer "$(printf '%s\n' "$2" | grep . | tail -n "$zeige")" "$4"
}

rest_bauen() {  # $1 Zeilen der Startkette, $2 Zeilen je oom-Abschnitt
  printf '%s\n' "== startkette.py --stand"
  oder_leer "$KETTE" "kein Stand"
  echo
  journal_abschnitt "Journal seit dem Einschalten: cuda_abwarten, Startkette" \
    "$START_ALLE" "$1" "keine solche Zeile seit dem Einschalten"
  echo
  printf '%s\n' "== free -h"
  oder_leer "$FREI" "keine Ausgabe"
  printf '%s\n' "== swapon --show"
  oder_leer "$SWAP" "kein Swap eingerichtet"
  printf '%s\n' "== systemctl is-active systemd-oomd"
  oder_leer "$OOMD" "keine Ausgabe"
  echo
  journal_abschnitt "Kernel, $TAGE Tage: out of memory, oom, killed process" \
    "$KERN_OOM" "$2" "keine Zeile in $TAGE Tagen, Journal $JOURNAL_AB"
  echo
  journal_abschnitt "devarenu, devarenu-llama, systemd-oomd, $TAGE Tage: oom, memory, kill" \
    "$DIENST_OOM" "$2" "keine Zeile in $TAGE Tagen, Journal $JOURNAL_AB"
  echo
  printf '%s\n' "== systemctl cat devarenu-llama: cache-ram, ExecStartPost, Memory"
  oder_leer "$LLAMA_UNIT" "keine Unit devarenu-llama.service"
  echo
  printf '%s\n' "== systemctl cat devarenu: TimeoutStopSec, ExecStopPost, Memory, STARTKETTE"
  oder_leer "$DIENST_UNIT" "keine Unit devarenu.service"
}

bytes() { printf '%s' "$1" | LC_ALL=C wc -c; }

kappen() {  # $1 Text -> hoechstens GRENZE Bytes, an Zeilengrenzen
  printf '%s\n' "$1" | LC_ALL=C awk -v g="$((GRENZE - 60))" '
    { n += length($0) + 1
      if (n > g) { weg++; next }
      print }
    END { if (weg) printf "[... %d Zeile(n) gekuerzt, die Meldung waere zu lang]\n", weg }'
}

# Erst alles in eine Meldung. Passt es nicht, die Kurzfassung fuer sich
# und den Rest als zweite -- mit weniger Journalzeilen, bis er passt,
# und zwar immer den NEUESTEN. Abgeschnitten wird nur, wenn auch drei
# je Abschnitt zu viel sind.
REST="$(rest_bauen 15 20)"
GANZ="$KURZ

$REST"
if [ "$(bytes "$GANZ")" -le "$GRENZE" ]; then
  MELDUNGEN=("$GANZ")
else
  for stufe in "15 20" "10 10" "5 5" "3 3"; do
    REST="$(rest_bauen $stufe)"
    [ "$(bytes "$REST")" -le "$GRENZE" ] && break
  done
  [ "$(bytes "$REST")" -le "$GRENZE" ] || REST="$(kappen "$REST")"
  MELDUNGEN=("$KURZ" "$REST")
fi

if [ "$NUR_ZEIGEN" = ja ]; then
  for m in "${MELDUNGEN[@]}"; do printf '%s\n\n' "$m"; done
  exit 0
fi

# ------------------------------------------------------------ Senden

RECHNER="$(hostname 2>/dev/null || cat /proc/sys/kernel/hostname 2>/dev/null)"
BETREFF="Devarenu ${RECHNER:-?}: Systembericht $VERSION"

senden() {  # $1 Betreff, $2 Text, $3 hoechstens so viele Sekunden
  local frist=$((FRIST - SECONDS))
  [ "$frist" -gt "$3" ] && frist="$3"
  [ "$frist" -lt 5 ] && return 124
  # -k 5 (0.6.2): wer SIGTERM ueberhoert, bekommt nach 5 s SIGKILL --
  # sonst wartete dieses timeout ewig, und erst die Zeitgrenze von
  # aktualisierung.sh half. Rueckgabe dann 137. Das SIGKILL geht an die
  # ganze Gruppe, timeout eingeschlossen, und bash meldet das mit einer
  # Zeile "Killed" -- die Klammer mit 2>/dev/null schluckt sie, damit es
  # bei genau einer Zeile auf dem Bildschirm bleibt.
  { timeout -k 5 "$frist" bash "$ORDNER/meldung.sh" "$1" "$2" \
      >/dev/null 2>&1 </dev/null; } 2>/dev/null
}

grund() {
  case "$1" in
    1)   echo "ging nicht hinaus, liegt vorgemerkt" ;;
    3)   echo "Entwicklungsrechner, hier wird nichts gesendet" ;;
    124|137) echo "meldung.sh kam nicht in der Zeitgrenze durch" ;;
    *)   echo "meldung.sh endete mit Rueckgabe $1" ;;
  esac
}

ANZAHL="${#MELDUNGEN[@]}"
if [ "$ANZAHL" = 1 ]; then
  senden "$BETREFF" "${MELDUNGEN[0]}" "$FRIST"; RC=$?
  if [ "$RC" = 0 ]; then
    gut "Systembericht geschickt"
  else
    warn "Systembericht nicht geschickt: $(grund "$RC")"
  fi
  exit 0
fi

senden "$BETREFF (1/2)" "${MELDUNGEN[0]}" 40; RC1=$?
RC2=124
case "$RC1" in
  0|1) senden "$BETREFF (2/2)" "${MELDUNGEN[1]}" "$FRIST"; RC2=$? ;;
esac
if [ "$RC1" = 0 ] && [ "$RC2" = 0 ]; then
  gut "Systembericht geschickt (2 Meldungen)"
elif [ "$RC1" = 0 ]; then
  warn "Systembericht zum Teil nicht geschickt: Kurzfassung ja, Einzelheiten $(grund "$RC2")"
else
  warn "Systembericht nicht geschickt: $(grund "$RC1")"
fi
exit 0
