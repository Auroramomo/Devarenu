#!/usr/bin/env bash
# Prueft gesundheit.sh nach einem Update auch das Pult? (0.5.2)
#
#   bash pruefstand/gesundheit_pult_test.sh
#
# Seit 0.5.2 liegt das Pult in web/pult.html und wird bei jedem Aufruf
# gelesen. Fehlt die Datei, liefert /pult eine Fehlerseite -- und bis
# hierher sah der Gesundheitscheck das nicht: er fragte /api/zustand
# und den Systemcheck, nie das Pult. Ein Update ohne Pult waere als
# gesund durchgegangen, und am Sonntag kaeme niemand an die Bedienung.
#
# Die ECHTE gesundheit.sh in einem Wegwerfordner; systemctl ist die
# Attrappe aus pruefstand/attrappen, curl eine eigene, die je Weg
# antwortet, wie dieser Lauf es vorgibt.

set -u
ECHT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASIS="$(mktemp -d)"
trap 'rm -rf "$BASIS"' EXIT
FEHLER=0
pruefe() {
  if [ "$2" = "$3" ]; then printf '   ok    %s\n' "$1"
  else printf '   \033[31mFEHL\033[0m  %s: erwartet %s, ist %s\n' "$1" "$2" "$3"
       FEHLER=$((FEHLER+1)); fi
}
titel() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

ORDNER="$BASIS/devarenu"
mkdir -p "$ORDNER" "$BASIS/bin"
cp "$ECHT/gesundheit.sh" "$ORDNER/"
# Kein venv: befunde_jetzt liefert dann nichts, und "neue Befunde"
# spielt in diesem Lauf keine Rolle.

# curl: /api/zustand mit Fassung, /pult je nach PULT_ART. Versteht -w
# mit %{http_code} so, wie curl es tut: der Status hinter dem Inhalt.
cat > "$BASIS/bin/curl" <<'CURL'
#!/usr/bin/env bash
url="" code=""
for a in "$@"; do
  case "$a" in http://*) url="$a" ;; esac
done
case "$url" in
  */api/zustand)
    # ZUSTAND_START=n: die ersten n Abrufe antwortet die Startanzeige
    # (0.6.0) mit 503; "immer": sie hoert nie auf.
    n=0; [ -f "$ZAEHLER" ] && n="$(cat "$ZAEHLER")"; n=$((n+1))
    echo "$n" > "$ZAEHLER"
    # ZUSTAND_STILL=n: die ersten n Abrufe antwortet niemand (der Dienst
    # wartet vor dem Start auf CUDA).
    [ "$n" -le "${ZUSTAND_STILL:-0}" ] && exit 7
    if [ "${ZUSTAND_START:-0}" = immer ] || [ "$n" -le "${ZUSTAND_START:-0}" ]; then
      body='{"startet": true, "fassung": "0.5.2", "kette": [{"schritt": "karte", "zustand": "ok", "grund": "", "dauer_s": 0.3}, {"schritt": "llama", "zustand": "neustart", "grund": "x", "dauer_s": 4.0}]}'
      code=503
    else
      body='{"live": false, "fassung": "0.5.2", "geladene_daten": {"namensindex": 1, "zaehlung": true}, "gesamt": 0}'; code=200
    fi ;;
  */)
    # Die Hoererseite (seit 0.6.1). Geprueft wird sie in
    # gesundheit_hoererseite_test.sh; hier ist sie einfach da.
    body='<!doctype html><title>Hoerer</title><div id="sprachwahl"></div>'; code=200 ;;
  */pult)
    case "${PULT_ART:-gut}" in
      gut)         body='<!doctype html><html lang=de><title>Pult</title>'; code=200 ;;
      fehlt)       body="<h1>pult.html fehlt</h1><p>$ORDNER/web/pult.html</p>"; code=500 ;;
      fehlt_200)   body="<h1>pult.html fehlt</h1><p>x</p>"; code=200 ;;
      gesperrt)    body='<!doctype html><title>Pult</title><form>'; code=401 ;;
      still)       exit 7 ;;
    esac ;;
  *) exit 7 ;;
esac
printf '%s' "$body"
for a in "$@"; do
  case "$a" in *http_code*) printf '\n%s' "$code" ;; esac
done
CURL
chmod +x "$BASIS/bin/curl"

lauf() {  # $1 PULT_ART -> "rc|letzte Zeilen"
  local aus rc=0
  rm -f "$BASIS/zaehler"
  aus="$(PATH="$BASIS/bin:$ECHT/pruefstand/attrappen:$PATH" PULT_ART="$1" \
         ORDNER="$ORDNER" DEV_VERSION=0.5.2 DEV_SICHERUNG="$BASIS/sich" \
         ZAEHLER="$BASIS/zaehler" \
         bash "$ORDNER/gesundheit.sh" 2>&1)" || rc=$?
  printf '%s\n' "$aus" | sed 's/\x1b\[[0-9;]*m//g' > "$BASIS/aus-$1.txt"
  echo "$rc"
}

titel "1) Das Pult kommt"
pruefe "gesund (Rueckgabe 0)" 0 "$(lauf gut)"
pruefe "und es steht dabei" ja \
  "$(grep -q 'ok *Pult antwortet' "$BASIS/aus-gut.txt" && echo ja || echo nein)"

titel "2) Das Pult kommt nicht"
pruefe "web/pult.html fehlt (500): nicht gesund" 1 "$(lauf fehlt)"
pruefe "   und er sagt, was fehlt" ja \
  "$(grep -q 'FEHLT.*Pult' "$BASIS/aus-fehlt.txt" && echo ja || echo nein)"
pruefe "Fehlerseite mit 200: nicht gesund" 1 "$(lauf fehlt_200)"
pruefe "401 statt Pult: nicht gesund" 1 "$(lauf gesperrt)"
pruefe "keine Antwort auf /pult: nicht gesund" 1 "$(lauf still)"

titel "2b) Die Startanzeige ist noch nicht der Server (0.6.0)"
# Seit 0.6.0 antwortet der Server waehrend des Starts mit 503 und dem
# Stand der Startkette. Bis 0.5.5 haette hier jede Antwort genuegt.
pruefe "erst dreimal Startanzeige, dann der Server: gesund" 0 \
  "$(ZUSTAND_START=3 lauf gut)"
pruefe "   und /api/zustand wurde bis zur 200 gefragt" 4 "$(cat "$BASIS/zaehler")"
cp "$BASIS/aus-gut.txt" "$BASIS/aus-startet.txt"
pruefe "die Startanzeige hoert nicht auf: nicht gesund" 1 \
  "$(GESUNDHEIT_START_S=3 ZUSTAND_START=immer lauf gut)"
pruefe "   mit dem Satz, dass er noch startet" ja \
  "$(grep -q 'startet nach 3 Sekunden noch immer' "$BASIS/aus-gut.txt" \
     && echo ja || echo nein)"
pruefe "   und dem Stand der Kette" ja \
  "$(grep -q 'llama neustart' "$BASIS/aus-gut.txt" && echo ja || echo nein)"
pruefe "   das Pult wurde gar nicht erst gefragt" nein \
  "$(grep -q 'Pult antwortet' "$BASIS/aus-gut.txt" && echo ja || echo nein)"

# Waehrend des Wartens auf CUDA (ExecStartPre) lauscht niemand, und
# systemd sagt "activating". Mit verkuerzter Grundfrist (2 s) und drei
# stillen Abrufen (~6 s):
pruefe "activating, niemand lauscht: es wird laenger gewartet, gesund" 0 \
  "$(GESUNDHEIT_FRIST_S=2 GESUNDHEIT_START_S=20 ZUSTAND_STILL=3 \
     STUB_IST_AKTIV=activating lauf gut)"
pruefe "dasselbe ohne activating: nach der Grundfrist nicht gesund" 1 \
  "$(GESUNDHEIT_FRIST_S=2 ZUSTAND_STILL=3 lauf gut)"
pruefe "der Dienst startet gerade neu (activating): kein 'laeuft nicht'" 0 \
  "$(STUB_DIENST_LAEUFT=nein STUB_IST_AKTIV=activating lauf gut)"
pruefe "inactive bleibt 'laeuft nicht'" 1 \
  "$(STUB_DIENST_LAEUFT=nein STUB_IST_AKTIV=inactive lauf gut)"

titel "3) Umbenannte Befunde sind keine neuen (28.10.2026)"
# Die Grundlinie (--vorher) schreibt beim Sprung auf 0.5.2 noch die
# alte Fassung: "dienst_ollama_tot". Der neue Systemcheck nennt dasselbe
# "sprachmodell_dienst_tot". Hing Ollama schon vorher, darf das Update
# deshalb nicht zurueckrollen. Ein python, das feste Kennungen ausgibt,
# steht fuer den Systemcheck.
mkdir -p "$ORDNER/.venv/bin" "$BASIS/sich"
printf '#!/bin/sh\ncat >/dev/null\nprintf "%%b" "$BEFUNDE_JETZT"\n' \
  > "$ORDNER/.venv/bin/python"
chmod +x "$ORDNER/.venv/bin/python"
printf 'dienst_ollama_tot\n' > "$BASIS/sich/befunde-vorher"
pruefe "dienst_ollama_tot vorher, sprachmodell_dienst_tot nachher: gesund" 0 \
  "$(BEFUNDE_JETZT='sprachmodell_dienst_tot\n' lauf gut)"
printf 'dienst_ollama\n' > "$BASIS/sich/befunde-vorher"
pruefe "dienst_ollama vorher, sprachmodell_dienst nachher: gesund" 0 \
  "$(BEFUNDE_JETZT='sprachmodell_dienst\n' lauf gut)"
pruefe "ein wirklich neuer Befund bleibt neu" 1 \
  "$(BEFUNDE_JETZT='sprachmodell_dienst\nzwei_sprachmodelle\n' lauf gut)"

titel "3b) Die Startkette und das Zurueckrollen (0.6.0)"
printf 'autologin\n' > "$BASIS/sich/befunde-vorher"
pruefe "Karte meldet sich nicht: kein Zurueckrollen" 0 \
  "$(BEFUNDE_JETZT='autologin\nstartkette_karte\nstartkette_whisper\nstartkette_llama\n' lauf gut)"
pruefe "   und er sagt warum" ja \
  "$(grep -q 'liegt nicht am' "$BASIS/aus-gut.txt" && echo ja || echo nein)"
pruefe "Karte da, Whisper trotzdem auf der CPU: zurueck (kann am Update liegen)" 1 \
  "$(BEFUNDE_JETZT='autologin\nstartkette_whisper\n' lauf gut)"
pruefe "Karte fehlt, dazu ein anderer neuer Fehler: der zaehlt" 1 \
  "$(BEFUNDE_JETZT='startkette_karte\nzwei_sprachmodelle\n' lauf gut)"
rm -rf "$ORDNER/.venv" "$BASIS/sich"

printf '\n'
[ "$FEHLER" = 0 ] || { printf '\033[31m%s Fehler.\033[0m\n' "$FEHLER"; exit 1; }
printf '\033[32mAlle Faelle wie erwartet.\033[0m\n'
