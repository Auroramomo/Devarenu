#!/usr/bin/env bash
# Ton-Nachlese: alles, was das Journal zum Ton noch weiss, einmal
# zusammengefasst und ueber meldung.sh geschickt. (0.6.4)
#
#   sudo bash ton_nachlese.sh --zeigen   nur auf den Bildschirm, nichts senden
#   sudo bash ton_nachlese.sh            speichern und senden
#
# Ein einmaliges Diagnosewerkzeug fuer den Gemeinderechner. Das Update
# startet es einmal von selbst (aktualisierung.sh, Marke
# ergebnisse/ton_nachlese.erledigt). Von Hand geht es auch, etwa vom
# USB-Stick: dorthin gehoeren ZWEI Dateien in denselben Ordner, diese und
# tonjournal.sh (dort stehen die Muster).
#
# WOZU
#
# Der Systembericht (systembericht.sh) zeigt vom Ton nur 24 Stunden und
# davon nur Anfang und Ende. Was davor war -- wann das Geraet zum ersten
# Mal ausstieg, an welchem Anschluss es damals steckte --, steht nur
# noch im Journal, und das verliert seine aeltesten Tage, sobald es an
# die Groessengrenze stoesst. Diese Nachlese holt es heraus, solange es
# noch da ist.
#
# WAS SIE LIEST
#
# Das GANZE vorhandene Journal, ohne --since:
#   - vom Dienst (devarenu.service) die Zeilen zum Ton, mit TON_MUSTER,
#     und nie eine mit ABSCHNITT_ZEILE (Predigttext, Zuschriften,
#     Manuskript) -- dieselben Muster wie systembericht.sh;
#   - vom Kernel TON_AUDIO_MUSTER und die Fehler des xhci-Controllers,
#     dazu Abriss, Reset und Deskriptorfehler fuer jede USB-Adresse, die
#     in einer Kernel-Zeile zum Ton vorkommt, samt den Hubs davor.
# Die Muster stehen in tonjournal.sh und werden nicht abgeschrieben.
# Gleiche Zeilen werden eine (ton_zusammenfassen, ebenda): erste und
# letzte Zeit, Anzahl, Text.
#
# WAS NICHT HINAUSGEHT
#
# Nichts aus zustand.json, netz.json, meldung.json -- keine dieser
# Dateien wird gelesen. Kein Predigttext, keine Zuschrift, keine
# Manuskriptzeile (ABSCHNITT_ZEILE, s. o.). Das Ganze prueft
# pruefstand/ton_nachlese_test.sh.
#
# WOHIN
#
# Immer der installierte Ordner, gleich, von wo das Skript startet:
# /home/devarenu/Devarenu, im Pruefstand DEVARENU_ORDNER. Dorthin unter
# ergebnisse/ton_nachlese_<Datum>_<Uhrzeit>.txt (600, dem Besitzer von
# ergebnisse/), immer zuerst; dann ueber dessen meldung.sh in Teilen unter GRENZE
# Bytes, Betreff "Devarenu <Rechner>: Ton-Nachlese (i/n)". Auf den Stick
# schreibt das Skript nichts.

set -u
export LC_ALL=C.UTF-8

HIER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ORDNER="${DEVARENU_ORDNER:-/home/devarenu/Devarenu}"
GRENZE=4000         # Bytes je Meldung, darunter (ntfy nimmt bis 4096 als Text)
ZEILE_MAX=160       # wie systembericht.sh
TEILE_MAX=20        # mehr Meldungen schickt die Nachlese nicht

gut()  { printf '   \033[32mok\033[0m    %s\n' "$*"; }
warn() { printf '   \033[33m!\033[0m     %s\n' "$*"; }
halt() { printf '   \033[31mFEHL\033[0m  %s\n' "$*"; exit 1; }

NUR_ZEIGEN=nein
case "${1:-}" in
  --zeigen) NUR_ZEIGEN=ja ;;
  "") ;;
  *) echo "Aufruf: sudo bash ton_nachlese.sh [--zeigen]" >&2; exit 2 ;;
esac

# Ohne root zeigt journalctl nur das eigene Journal -- die Nachlese waere
# leer und saehe aus wie "nichts gewesen".
[ "$(id -u)" = 0 ] || halt "bitte mit sudo starten (das Journal des Systems liest nur root)"

GEMEINSAM=""
for k in "$HIER/tonjournal.sh" "$HIER/../tonjournal.sh"; do
  [ -f "$k" ] && { GEMEINSAM="$k"; break; }
done
[ -n "$GEMEINSAM" ] || halt "tonjournal.sh fehlt: es gehoert in denselben Ordner wie ton_nachlese.sh"
. "$GEMEINSAM"

[ -d "$ORDNER" ] || halt "Devarenu nicht gefunden: $ORDNER"
cd "$ORDNER" || halt "kann nicht nach $ORDNER wechseln"
command -v journalctl >/dev/null 2>&1 || halt "journalctl fehlt"

# ------------------------------------------------------------ Lesen

# Nur Farben und Steuerzeichen weg. Gekuerzt wird erst in
# ton_zusammenfassen, nach dem Entfernen von Zeit und PID -- sonst
# schnitte dieselbe Meldung mit verschieden langen PIDs an verschiedenen
# Stellen ab und bliebe zwei Zeilen.
ohne_steuerzeichen() {
  sed -E -e 's/\x1b\[[0-9;]*m//g' -e 's/[[:cntrl:]]//g'
}

journal_lesen() {  # Auswahl fuer journalctl -> "Zeit Kennung: Text", ohne Rechnernamen
  journalctl -q --no-pager -o short-iso "$@" 2>/dev/null </dev/null \
    | sed -E 's/^([^ ]+) [^ ]+ /\1 /'
}

zahl_zeilen() { printf '%s\n' "$1" | grep -c .; }

echo "Ton-Nachlese: lese das ganze Journal ..." >&2

BOOTS="$(journalctl --list-boots --no-pager 2>/dev/null </dev/null \
         | grep -aE '^ *-?[0-9]+ [0-9a-f]{32} ')"
BOOTS_ZAHL="$(zahl_zeilen "$BOOTS")"
AELTESTER="$(printf '%s\n' "$BOOTS" | head -n 1 | awk '{print $4, $5, $6}')"

# ABSCHNITT_ZEILE an der ganzen, ungekuerzten Zeile.
DIENST="$(journal_lesen -u devarenu.service | grep -aE "$TON_MUSTER" \
          | grep -avE "$ABSCHNITT_ZEILE" | ohne_steuerzeichen)"

KERN_ROH="$(journal_lesen _TRANSPORT=kernel \
            | grep -aE "$TON_AUDIO_MUSTER|xhci_hcd [0-9a-f:.]+: |usb [0-9]+-[0-9.]+: ")"
ADRESSEN="$(adressen_aus_journal "$KERN_ROH" | mit_hubs | paste -sd ' ')"
if [ -n "$ADRESSEN" ]; then
  ADRESSEN_RE="$(printf '%s' "$ADRESSEN" | sed 's/\./\\./g; s/ /|/g')"
  KERN_MUSTER="$TON_AUDIO_MUSTER|$TON_XHCI_MUSTER|usb ($ADRESSEN_RE): $TON_ABRISS_MUSTER"
  ADRESSEN_TEXT="nur USB $ADRESSEN"
else
  KERN_MUSTER="$TON_AUDIO_MUSTER|$TON_XHCI_MUSTER"
  ADRESSEN_TEXT="keine, in keiner Ton-Zeile steht eine USB-Adresse"
fi
KERN="$(printf '%s\n' "$KERN_ROH" | grep -aE "$KERN_MUSTER" | ohne_steuerzeichen)"

DIENST_KURZ="$(printf '%s\n' "$DIENST" | grep . | ton_zusammenfassen "$ZEILE_MAX")"
KERN_KURZ="$(printf '%s\n' "$KERN" | grep . | ton_zusammenfassen "$ZEILE_MAX")"

# ------------------------------------------------------------ Bauen

RECHNER="$(hostname 2>/dev/null || cat /proc/sys/kernel/hostname 2>/dev/null)"
VERSION="$(tr -d '[:space:]' < "$ORDNER/VERSION" 2>/dev/null)"
JETZT="$(date '+%Y-%m-%d %H:%M')"

abschnitt() {  # $1 Titel, $2 alle Zeilen, $3 zusammengefasst
  local n m
  n="$(zahl_zeilen "$2")"
  m="$(zahl_zeilen "$3")"
  printf '== %s (%d Zeile(n), %d verschieden)\n' "$1" "$n" "$m"
  if [ "$n" = 0 ]; then
    echo "(keine solche Zeile im ganzen Journal)"
  else
    printf '%s\n' "$3"
  fi
}

if [ -n "$AELTESTER" ]; then
  JOURNAL_AB="Journal ab $AELTESTER ($BOOTS_ZAHL Start(s))"
else
  JOURNAL_AB="Journal ab unbekannt (journalctl --list-boots gab nichts)"
fi

NACHLESE="Ton-Nachlese ${RECHNER:-?}, Devarenu ${VERSION:-?}, $JETZT
$JOURNAL_AB
Je Zeile: erste Zeit – letzte Zeit ×Anzahl Text (Ortszeit)

== journalctl --list-boots
$(if [ -n "$BOOTS" ]; then printf '%s\n' "$BOOTS"; else echo "(keine Ausgabe)"; fi)

$(abschnitt "devarenu, ganzes Journal: Tonquelle, Aufseher, Tonstrom, ALSA, PortAudio, Geraet, Kanal, Mikrofon" \
   "$DIENST" "$DIENST_KURZ")

$(abschnitt "Kernel, ganzes Journal: snd-usb-audio, urb, set_interface, freq, clock, xhci; Abriss/Reset/Deskriptor $ADRESSEN_TEXT" \
   "$KERN" "$KERN_KURZ")"

# In Teile unter GRENZE Bytes, an Zeilengrenzen. Jede Zeile bekommt die
# Nummer ihres Teils davor. Geht ein Abschnitt ueber die Grenze, steht
# seine Ueberschrift im naechsten Teil noch einmal, mit "(Fortsetzung)";
# eine Ueberschrift mit weniger als 300 Bytes Platz dahinter beginnt
# gleich den naechsten Teil.
teilen() {
  printf '%s\n' "$1" | LC_ALL=C awk -v g="$GRENZE" '
    BEGIN { teil = 1; n = 0 }
    {
      l = length($0) + 1
      neu = (n > 0 && n + l >= g) || (n > 0 && /^== / && n + l + 300 >= g)
      if (neu) {
        teil++; n = 0
        if ($0 == "") next
        if (kopf != "" && $0 !~ /^== /) {
          f = kopf " (Fortsetzung)"
          print teil "\t" f; n += length(f) + 1
        }
      }
      if (/^== /) kopf = $0
      print teil "\t" $0; n += l
    }'
}
GETEILT="$(teilen "$NACHLESE")"
ANZAHL="$(printf '%s\n' "$GETEILT" | tail -n 1 | cut -f1)"
teil() {  # $1 Nummer -> Text des Teils, ohne Leerzeilen am Ende
  printf '%s\n' "$GETEILT" | awk -F'\t' -v i="$1" '
    $1 == i { sub(/^[^\t]*\t/, ""); z[++m] = $0 }
    END { while (m > 0 && z[m] == "") m--; for (k = 1; k <= m; k++) print z[k] }'
}

if [ "$NUR_ZEIGEN" = ja ]; then
  for ((i = 1; i <= ANZAHL; i++)); do
    t="$(teil "$i")"
    printf -- '----- Teil %d/%d, %d Bytes -----\n%s\n' "$i" "$ANZAHL" \
      "$(printf '%s' "$t" | LC_ALL=C wc -c)" "$t"
  done
  echo "-----"
  echo "Nichts gesendet, nichts gespeichert. Zum Senden ohne --zeigen starten."
  exit 0
fi

# ------------------------------------------------------- Speichern
# IMMER zuerst, dann senden: fehlt die Rueckmeldung oder geht nichts
# hinaus, liegt die Nachlese trotzdem da, und jede Meldung unten sagt,
# wo.

mkdir -p "$ORDNER/ergebnisse"
DATEI="$ORDNER/ergebnisse/ton_nachlese_$(date '+%Y-%m-%d_%H%M%S').txt"
( umask 077; printf '%s\n' "$NACHLESE" > "$DATEI" ) || halt "kann $DATEI nicht schreiben"
chmod 600 "$DATEI"
# Dem Besitzer des Ordners, nicht root: sonst kann er sie nicht lesen.
chown --reference="$ORDNER/ergebnisse" "$DATEI" 2>/dev/null || true
gut "gespeichert: $DATEI"

# ---------------------------------------------------------- Senden

nicht_gesendet() {  # $1 Grund -> Meldung mit dem Ort der Datei, Rueckgabe 1
  warn "nicht gesendet: $1"
  warn "die Nachlese liegt in $DATEI"
  exit 1
}
[ -f "$ORDNER/meldung.sh" ] || nicht_gesendet "meldung.sh fehlt in $ORDNER"
[ -f "$ORDNER/meldung.json" ] \
  || nicht_gesendet "keine Rueckmeldung eingerichtet (meldung.json fehlt)"

BETREFF="Devarenu ${RECHNER:-?}: Ton-Nachlese"
GESCHICKT=0
VORGEMERKT=0
LETZTER="$ANZAHL"
if [ "$ANZAHL" -gt "$TEILE_MAX" ]; then
  warn "$ANZAHL Teile, geschickt werden nur die ersten $TEILE_MAX; der Rest steht in der Datei"
  LETZTER="$TEILE_MAX"
fi
for ((i = 1; i <= LETZTER; i++)); do
  [ "$i" -gt 1 ] && sleep 1    # damit die Teile in der Reihenfolge ankommen
  timeout -k 5 120 bash "$ORDNER/meldung.sh" "$BETREFF ($i/$ANZAHL)" "$(teil "$i")" \
    >/dev/null 2>&1 </dev/null
  case "$?" in
    0) GESCHICKT=$((GESCHICKT + 1)); gut "Teil $i/$ANZAHL geschickt" ;;
    1) VORGEMERKT=$((VORGEMERKT + 1)); warn "Teil $i/$ANZAHL ging nicht hinaus, liegt vorgemerkt" ;;
    3) warn "Entwicklungsrechner: von hier wird nichts gesendet"; break ;;
    *) warn "Teil $i/$ANZAHL: meldung.sh kam nicht durch"; break ;;
  esac
done

if [ "$GESCHICKT" = "$ANZAHL" ]; then
  gut "Ton-Nachlese geschickt ($ANZAHL Meldung(en))"
  exit 0
fi
warn "geschickt $GESCHICKT von $ANZAHL, vorgemerkt $VORGEMERKT"
warn "die Nachlese liegt vollstaendig in $DATEI"
exit 1
