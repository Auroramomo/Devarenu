#!/usr/bin/env bash
# Laeuft der Rechner nach einem Update noch?
#
#   bash gesundheit.sh              pruefen, Rueckgabe 0 wenn gesund
#   bash gesundheit.sh --vorher     Befunde merken, ohne zu urteilen
#
# Gebraucht vom Updater. Absichtlich klein und schnell: es geht um die
# Frage "ist das hier kaputt", nicht um eine Durchsicht. Dafuer gibt es
# pruefen.sh.
#
# Gesund heisst:
#   - der Dienst laeuft
#   - /api/zustand antwortet binnen 120 Sekunden
#   - er meldet die erwartete Fassung, falls eine vorgegeben ist
#   - /pult kommt mit 200 und ist nicht die Fehlerseite (seit 0.5.2)
#   - / liefert die Hoererseite, nicht die Startanzeige (seit 0.6.1)
#   - der laufende Server hat Namensindex und Zaehlung geladen (0.6.1)
#   - der Systemcheck hat keinen NEUEN Fehler, den es vorher nicht gab
#
# Der letzte Punkt ist der Grund fuer --vorher: ein Rechner, bei dem
# schon vor dem Update etwas im Argen lag, soll nicht deshalb ein
# Update zurueckrollen.

set -u
ORDNER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ORDNER"

PORT="${DEVARENU_PORT:-8000}"
ERWARTET="${DEV_VERSION:-}"
MERKDATEI="${DEV_SICHERUNG:-/tmp}/befunde-vorher"
PY="$ORDNER/.venv/bin/python"

gut()  { printf '   \033[32mok\033[0m    %s\n' "$*"; }
fehl() { printf '   \033[31mFEHLT\033[0m %s\n' "$*"; }
info() { printf '         %s\n' "$*"; }

befunde_jetzt() {
  [ -x "$PY" ] || return 1
  "$PY" - <<'PYCODE' 2>/dev/null
import sys
sys.path.insert(0, ".")
try:
    import systemcheck
    for b in systemcheck.pruefen():
        if b.schwere == systemcheck.FEHLT:
            print(b.kennung)
except Exception:
    pass
PYCODE
}

if [ "${1:-}" = "--vorher" ]; then
  # "Gemerkt" wird nur gemeldet, wenn wirklich etwas dasteht.
  #
  # Vorher lief das durch, egal was passierte: mkdir und die
  # Umleitung scheiterten mit "Keine Berechtigung" -- die Ablage
  # gehoerte root und war nicht durchgehbar --, und die naechste
  # Zeile meldete trotzdem "Befunde vor dem Update gemerkt". Der
  # Aufrufer haengt ein "|| true" an, also fiel auch dort nichts auf.
  #
  # Es ist der schlimmere der beiden Fehler gewesen. Ohne Grundlinie
  # zaehlt hinterher JEDER vorhandene Befund als neu, und ein
  # tadelloses Update waere zurueckgerollt worden -- auf einem
  # Rechner, auf dem nichts kaputt war.
  ORDNER_MERK="$(dirname "$MERKDATEI")"
  if ! mkdir -p "$ORDNER_MERK" 2>/dev/null; then
    fehl "$ORDNER_MERK laesst sich nicht anlegen."
    info "Ohne Grundlinie gilt hinterher jeder Befund als neu."
    exit 1
  fi
  if ! befunde_jetzt | sort > "$MERKDATEI" 2>/dev/null; then
    fehl "$MERKDATEI laesst sich nicht schreiben."
    info "$(ls -ld "$ORDNER_MERK" 2>/dev/null)"
    info "Ohne Grundlinie gilt hinterher jeder Befund als neu."
    exit 1
  fi
  if [ ! -f "$MERKDATEI" ]; then
    fehl "$MERKDATEI ist nach dem Schreiben nicht da."
    exit 1
  fi
  info "$(wc -l < "$MERKDATEI") Befunde vor dem Update gemerkt"
  exit 0
fi

# ------------------------------------------------------------ Dienst
# "activating" zaehlt mit (0.6.0): die Startkette laesst systemd den
# Dienst neu starten, wenn Whisper nicht auf die Karte kam, und
# dazwischen wartet er auf CUDA. Das ist kein Abbruch.
if ! systemctl is-active --quiet devarenu \
   && [ "$(systemctl is-active devarenu 2>/dev/null)" != activating ]; then
  fehl "Der Dienst laeuft nicht."
  exit 1
fi
gut "Dienst laeuft"

# --------------------------------------------------------- Antwortet er?
# 120 Sekunden: Whisper und die Stimmen brauchen beim ersten Start
# Zeit. Weniger waere eine Fehlmeldung, mehr eine Geduldsprobe.
#
# Seit 0.6.0 antwortet der Server schon WAEHREND des Starts: die
# Startanzeige sagt auf /api/zustand 503 mit {"startet": true, ...}
# (startanzeige.py). Das ist noch nicht der Server -- gezaehlt wird nur
# 200. Bis 0.5.5 genuegte hier jede Antwort; mit der Startanzeige haette
# das einen Server fuer gesund erklaert, der noch gar nicht geladen
# hatte, und ein Update, das erst danach scheitert, nie zurueckgerollt.
#
# Steht die Startkette (startkette.py), darf es laenger dauern: ein Teil,
# der auf dem Prozessor gelandet ist, wird bis zu zweimal neu gestartet,
# jeweils mit bis zu 150 Sekunden Warten auf CUDA. Der schlimmste Fall
# fuer devarenu: drei Starts zu je hoechstens 150 s Warten und wenigen
# Sekunden bis zum Ende, dazwischen zweimal 10 s -- rund 500 s; der
# Server wartet ausserdem bis zu 600 s auf die Pruefung von
# llama-server. Darum, sobald die Startanzeige antwortet ODER systemd
# den Dienst gerade startet ("activating" -- waehrend des Wartens auf
# CUDA lauscht noch niemand): bis zu GESUNDHEIT_START_S (720 s). Was
# dann noch startet, gilt als nicht gesund.
ANTWORT=""
STARTET=""
BEGINN=$(date +%s)
# GESUNDHEIT_FRIST_S nur fuer Pruefstaende.
FRIST="${GESUNDHEIT_FRIST_S:-120}"
while :; do
  ROH="$(curl -s -m 3 -w '\n%{http_code}' \
         "http://127.0.0.1:$PORT/api/zustand" 2>/dev/null)"
  STATUS="$(printf '%s' "$ROH" | tail -n 1)"
  if [ "$STATUS" = 200 ]; then
    ANTWORT="$(printf '%s' "$ROH" | sed '$d')"
    break
  fi
  if [ "$STATUS" = 503 ] && printf '%s' "$ROH" | grep -q '"startet"'; then
    STARTET="$(printf '%s' "$ROH" | sed '$d')"
    FRIST="${GESUNDHEIT_START_S:-720}"
  elif [ "$(systemctl is-active devarenu 2>/dev/null)" = activating ]; then
    FRIST="${GESUNDHEIT_START_S:-720}"
  fi
  [ $(( $(date +%s) - BEGINN )) -ge "$FRIST" ] && break
  sleep 2
done
if [ -z "$ANTWORT" ]; then
  if [ -n "$STARTET" ]; then
    fehl "Der Dienst startet nach $FRIST Sekunden noch immer."
    # Der Stand der Kette, so wie die Startanzeige ihn meldet: je
    # Schritt Name und Zustand.
    printf '%s' "$STARTET" | grep -o '"schritt": *"[a-z]*", *"zustand": *"[a-z]*"' \
      | sed -e 's/"schritt": *"\([a-z]*\)", *"zustand": *"\([a-z]*\)"/\1 \2/' \
      | sed 's/^/           /'
  else
    fehl "Der Dienst antwortet nach zwei Minuten nicht."
  fi
  exit 1
fi
gut "antwortet"

if [ -n "$ERWARTET" ]; then
  GEMELDET="$(printf '%s' "$ANTWORT" \
    | sed -n 's/.*"fassung"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p')"
  if [ "$GEMELDET" != "$ERWARTET" ]; then
    fehl "Er meldet Fassung ${GEMELDET:-nichts}, erwartet war $ERWARTET."
    exit 1
  fi
  gut "meldet Fassung $ERWARTET"
fi

# ------------------------------------------------------------- Das Pult
# Seit 0.5.2 liegt es in web/pult.html und wird bei jedem Aufruf
# gelesen. Fehlt die Datei, antwortet der Dienst trotzdem auf
# /api/zustand -- nur das Pult ist eine Fehlerseite, und niemand kommt
# an die Bedienung. Gefragt wird ueber 127.0.0.1: von dort gilt der
# Aufruf als "am Rechner", ein Pult-Passwort steht nicht im Weg.
#
# 200 UND nicht die Fehlerseite. Die kommt heute mit 500, aber darauf
# allein soll sich dieser Check nicht verlassen.
PULT_ANTWORT="$(curl -s -m 10 -w '\n%{http_code}' \
                "http://127.0.0.1:$PORT/pult" 2>/dev/null)"
PULT_STATUS="$(printf '%s' "$PULT_ANTWORT" | tail -n 1)"
if [ "$PULT_STATUS" != 200 ]; then
  fehl "Das Pult kommt nicht (HTTP ${PULT_STATUS:-keine Antwort})."
  exit 1
fi
if printf '%s' "$PULT_ANTWORT" | grep -q 'pult.html fehlt'; then
  fehl "Das Pult kommt nicht: web/pult.html fehlt."
  exit 1
fi
gut "Pult antwortet"

# ------------------------------------------------------ Die Hoererseite
# Seit 0.6.1. / ist die Seite, die jedes Handy im Saal laedt. Fehlt
# client.html, antwortet der Server weiter auf /api/zustand und /pult --
# nur die Handys bekaemen eine Fehlerseite, und das Update galt als
# gesund.
#
# 200 allein reicht nicht: waehrend des Starts antwortet auf / die
# Startanzeige, ebenfalls mit 200. Gezaehlt wird darum nur eine Seite
# mit der Sprachwahl (id="sprachwahl"), die steht allein in client.html.
# Hierher kommt der Check erst, wenn /api/zustand 200 gesagt hat, die
# Startanzeige also durch ist. Trotzdem wird bis zu
# GESUNDHEIT_HOERER_S (30 s) wiederholt: ein einzelner Aussetzer soll
# kein gutes Update zurueckrollen.
HOERER_FRIST="${GESUNDHEIT_HOERER_S:-30}"
HOERER_BEGINN=$(date +%s)
HOERER_GRUND=""
while :; do
  HOERER_ANTWORT="$(curl -s -m 10 -w '\n%{http_code}' \
                    "http://127.0.0.1:$PORT/" 2>/dev/null)"
  HOERER_STATUS="$(printf '%s' "$HOERER_ANTWORT" | tail -n 1)"
  if [ "$HOERER_STATUS" = 200 ] \
     && printf '%s' "$HOERER_ANTWORT" | grep -q 'id="sprachwahl"'; then
    HOERER_GRUND=""
    break
  fi
  if printf '%s' "$HOERER_ANTWORT" | grep -q 'client.html fehlt'; then
    HOERER_GRUND="client.html fehlt."
  elif [ "$HOERER_STATUS" != 200 ]; then
    HOERER_GRUND="HTTP ${HOERER_STATUS:-keine Antwort}."
  else
    HOERER_GRUND="unter / steht nicht die Hoererseite (noch die Startanzeige?)."
  fi
  [ $(( $(date +%s) - HOERER_BEGINN )) -ge "$HOERER_FRIST" ] && break
  sleep 2
done
if [ -n "$HOERER_GRUND" ]; then
  fehl "Die Hoererseite kommt nicht: $HOERER_GRUND"
  exit 1
fi
gut "Hoererseite antwortet"

# ---------------------------------------------- Namensindex und Zaehlung
# Seit 0.6.1. Fehlt namen_block_b.csv oder zaehlung.json, startet der
# Server trotzdem: ohne Namensindex hoert Whisper die Bibelnamen
# schlechter, ohne Zaehlung kommen Bibelstellen in der Zaehlung der
# Schlachter an. Das sagt nur eine Zeile der Startausgabe.
#
# Gefragt wird, was der LAUFENDE Server geladen hat, nicht ob Dateien
# daliegen: /api/zustand traegt dafuer "geladene_daten". Die Werte
# stehen ab dem Start fest -- die Antwort von oben genuegt.
GELADEN="$(printf '%s' "$ANTWORT" \
  | grep -o '"geladene_daten"[[:space:]]*:[[:space:]]*{[^}]*}' | head -n 1)"
if [ -z "$GELADEN" ]; then
  fehl "Der Server sagt nicht, ob Namensindex und Zaehlung geladen sind."
  info "In /api/zustand fehlt \"geladene_daten\" -- laeuft die neue Fassung?"
  exit 1
fi
NAMEN="$(printf '%s' "$GELADEN" \
  | sed -n 's/.*"namensindex"[[:space:]]*:[[:space:]]*\([0-9]*\).*/\1/p')"
ZAEHLUNG="$(printf '%s' "$GELADEN" \
  | sed -n 's/.*"zaehlung"[[:space:]]*:[[:space:]]*\(true\|false\).*/\1/p')"
if [ -z "$NAMEN" ] || [ "$NAMEN" = 0 ]; then
  fehl "Der Server hat keinen Namensindex geladen (namen_block_b.csv)."
  exit 1
fi
gut "Namensindex geladen ($NAMEN Namen)"
if [ "$ZAEHLUNG" != true ]; then
  fehl "Der Server hat keine Zaehlung geladen (zaehlung.json)."
  exit 1
fi
gut "Zaehlung geladen"

# -------------------------------------------------------- Neue Befunde
# Nur NEUE zaehlen. Ein Rechner ohne Reparaturvorrat war vorher schon
# ohne Reparaturvorrat -- das ist kein Grund, ein Update zurueckzurollen.
#
# Umbenannte Befunde zaehlen als dieselben (0.5.2, 28.10.2026): der
# Systemcheck sagt "sprachmodell_dienst" statt "dienst_ollama". Die
# Grundlinie schreibt beim Sprung auf 0.5.2 noch die ALTE Fassung --
# ohne diese Abbildung haette ein Rechner, auf dem Ollama schon vorher
# hing, das Update zurueckgerollt.
if [ -s "$MERKDATEI" ]; then
  NEU="$(befunde_jetzt | sort | comm -13 <(sed \
           -e 's/^dienst_ollama_tot$/sprachmodell_dienst_tot/' \
           -e 's/^dienst_ollama$/sprachmodell_dienst/' "$MERKDATEI" | sort) \
         - 2>/dev/null)"
else
  NEU="$(befunde_jetzt | sort)"
fi
# Meldet sich die Grafikkarte nicht bei CUDA (startkette_karte), liegt
# das nicht am Update: die alte Fassung saehe sie genauso wenig, und ein
# Zurueckrollen holte nur den alten Stand auf denselben Prozessor
# zurueck. Dann zaehlen die Befunde der Startkette nicht als neu --
# rot am Pult und im Bericht stehen sie trotzdem. Meldet sich die Karte,
# und llama-server oder Whisper kommen trotzdem nicht auf sie, kann es
# am Update liegen; das bleibt ein neuer Fehler.
if printf '%s\n' "$NEU" | grep -qx 'startkette_karte'; then
  info "Die Grafikkarte meldet sich nicht bei CUDA -- das liegt nicht am"
  info "Update und rollt es nicht zurueck. Am Pult steht es rot."
  NEU="$(printf '%s\n' "$NEU" | grep -v '^startkette_')"
fi
if [ -n "$NEU" ]; then
  fehl "Neue Fehler seit dem Update:"
  printf '%s\n' "$NEU" | sed 's/^/           /'
  exit 1
fi
gut "keine neuen Fehler"
exit 0
