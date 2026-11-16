#!/usr/bin/env bash
# Welche Pfade nicht umziehen duerfen -- und ob die Unit-Vorlagen noch
# wortgleich mit v0.6.0 sind.
#
#   bash pruefstand/wurzelpfade_test.sh
#
# Ein Update spielt der Updater der INSTALLIERTEN Fassung ein, und die
# Units unter /etc/systemd/system nennen feste Pfade. Was hier steht, hat
# ausserhalb des Repos jemand im Griff: eine Unit, der alte Kern, das
# Schreibtischsymbol, ein Haken. Zieht eine dieser Dateien um, bricht
# nichts sofort -- es geschieht nur etwas nie wieder.
#
# Die Vorlagen duerfen den Ordner wechseln, nicht den Text: jede
# Abweichung laesst das Update Units neu schreiben, und bei der Unit von
# llama-server heisst das Neustart und Probe mitten im Update.
#
# Bis 1.0. Wer eine Vorlage mit Absicht aendert, aendert hier das Tag.
set -u
ECHT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GLEICH_MIT=v0.6.0
GRUEN="\033[32m"; ROT="\033[31m"; AUS="\033[0m"
FEHLER=0
pruefe() {  # was erwartet ist
  if [ "$2" = "$3" ]; then
    printf "   ${GRUEN}ok${AUS}    %s\n" "$1"
  else
    printf "   ${ROT}FEHL${AUS}  %s: erwartet %s, ist %s\n" "$1" "$2" "$3"
    FEHLER=$((FEHLER + 1))
  fi
}
titel() { printf "\n\033[1m== %s\033[0m\n" "$*"; }

if ! git -C "$ECHT" rev-parse -q --verify "refs/tags/$GLEICH_MIT" >/dev/null; then
  printf "   ${ROT}!${AUS}     Das Tag %s gibt es hier nicht -- nichts geprueft.\n" "$GLEICH_MIT"
  exit 1
fi

titel "1) Feste Pfade im Wurzelverzeichnis"
# Units:            server.py cuda_abwarten.py startkette.py dienst_ende.py
#                   wartungsfenster.sh stick_update.sh
# alter Kern:       aktualisierung.sh VERSION schluessel.erlaubt
# alter Fensterlauf nach dem Update: meldung.sh vorrat_bauen.sh wartungsfenster.py
# Symbol:           start.sh logo.png
# Hinweise, bootstrap: gesundheit.sh aktualisieren.sh dienst.sh pruefen.sh
# pre-push-Haken:   oeffentlich_pruefen.sh
# aktualisierung.sh vergleicht sie am festen Ort: requirements.txt pakete.sperre teile.json
for f in server.py cuda_abwarten.py startkette.py dienst_ende.py \
         wartungsfenster.sh stick_update.sh \
         aktualisierung.sh VERSION schluessel.erlaubt \
         meldung.sh vorrat_bauen.sh wartungsfenster.py \
         start.sh logo.png \
         gesundheit.sh aktualisieren.sh dienst.sh pruefen.sh \
         oeffentlich_pruefen.sh \
         requirements.txt pakete.sperre teile.json; do
  pruefe "$f liegt oben und ist verfolgt" "ja" \
    "$(git -C "$ECHT" ls-files --error-unmatch "$f" >/dev/null 2>&1 \
       && echo ja || echo nein)"
done

titel "2) Vorlagen wortgleich mit $GLEICH_MIT"
for v in devarenu.service devarenu-llama.service devarenu-stick@.service \
         devarenu-update.service devarenu-update.timer \
         devarenu-fenster.service devarenu-fenster.timer \
         devarenu-fenster-wecker.service devarenu-onlineupdate.service \
         devarenu-onlineupdate.timer stick.udev; do
  hier="$ECHT/system/$v.vorlage"
  [ -f "$hier" ] || hier="$ECHT/$v.vorlage"
  pruefe "$v.vorlage" "gleich" \
    "$(git -C "$ECHT" show "$GLEICH_MIT:$v.vorlage" 2>/dev/null \
       | cmp -s - "$hier" && echo gleich || echo anders)"
done

titel "3) Paketlisten und Teile wortgleich mit $GLEICH_MIT"
for f in requirements.txt pakete.sperre teile.json; do
  pruefe "$f" "gleich" \
    "$(git -C "$ECHT" show "$GLEICH_MIT:$f" 2>/dev/null \
       | cmp -s - "$ECHT/$f" && echo gleich || echo anders)"
done

titel "4) Kein verfolgter Pfad unter einem Laufzeitordner"
pruefe "update/, models/, voices/, sprachmodell/, ergebnisse/ sind leer im Index" "" \
  "$(git -C "$ECHT" ls-files update models voices sprachmodell ergebnisse | head -3)"

printf '\n'
if [ "$FEHLER" = 0 ]; then
  printf "${GRUEN}Alle Faelle wie erwartet.${AUS}\n"
else
  printf "${ROT}%d Fehler.${AUS}\n" "$FEHLER"
fi
exit "$FEHLER"
