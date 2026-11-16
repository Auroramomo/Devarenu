#!/usr/bin/env bash
# Prueft gesundheit.sh nach einem Update auch die Hoererseite, den
# Namensindex und die Zaehlung? (0.6.1)
#
#   bash pruefstand/gesundheit_hoererseite_test.sh
#
# Fehlt client.html, namen_block_b.csv oder zaehlung.json, laeuft der
# Server weiter: /api/zustand und /pult antworten, nur die Handys
# bekommen eine Fehlerseite, oder Bibelnamen und Bibelstellen kommen
# schlechter an. Bis 0.6.0 galt ein solches Update als gesund und wurde
# nicht zurueckgerollt.
#
# Die ECHTE gesundheit.sh in einem Wegwerfordner; systemctl ist die
# Attrappe aus pruefstand/attrappen, curl eine eigene. Sie liefert fuer
# / die ECHTE client.html und die ECHTE Seite der Startanzeige -- damit
# steht hier auch, dass das Merkmal, auf das der Check sieht, nur in der
# Hoererseite steht.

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

# Die echten Seiten. client.html liegt bis 0.6.0 oben, danach in web/.
CLIENT="$ECHT/web/client.html"
[ -f "$CLIENT" ] || CLIENT="$ECHT/client.html"
cp "$CLIENT" "$BASIS/hoererseite.html"
( cd "$ECHT" && python3 -c 'import startanzeige; print(startanzeige.SEITE)' ) \
  > "$BASIS/startanzeige.html"

# curl: /api/zustand je nach DATEN_ART, /pult ist da, / je nach
# HOERER_ART. Versteht -w mit %{http_code} so, wie curl es tut.
cat > "$BASIS/bin/curl" <<'CURL'
#!/usr/bin/env bash
url="" code=""
for a in "$@"; do
  case "$a" in http://*) url="$a" ;; esac
done
case "$url" in
  */api/zustand)
    case "${DATEN_ART:-gut}" in
      gut)           body='{"live": false, "fassung": "0.6.1", "geladene_daten": {"namensindex": 1234, "zaehlung": true}, "gesamt": 0}' ;;
      # So schreibt der echte Server: ohne Leerzeichen.
      kompakt)       body='{"live":false,"fassung":"0.6.1","geladene_daten":{"namensindex":1234,"zaehlung":true},"gesamt":0}' ;;
      ohne_namen)    body='{"live": false, "fassung": "0.6.1", "geladene_daten": {"namensindex": 0, "zaehlung": true}, "gesamt": 0}' ;;
      ohne_zaehlung) body='{"live": false, "fassung": "0.6.1", "geladene_daten": {"namensindex": 1234, "zaehlung": false}, "gesamt": 0}' ;;
      ohne_feld)     body='{"live": false, "fassung": "0.6.1", "gesamt": 0}' ;;
    esac
    code=200 ;;
  */pult)
    body='<!doctype html><html lang=de><title>Pult</title>'; code=200 ;;
  */)
    n=0; [ -f "$ZAEHLER" ] && n="$(cat "$ZAEHLER")"; n=$((n+1))
    echo "$n" > "$ZAEHLER"
    case "${HOERER_ART:-gut}" in
      gut)     body="$(cat "$BASIS/hoererseite.html")"; code=200 ;;
      fehlt)   body="<h1>client.html fehlt</h1><p>$BASIS/client.html</p>"; code=500 ;;
      fremd)   body='<!doctype html><title>Irgendwas</title>'; code=200 ;;
      start)   body="$(cat "$BASIS/startanzeige.html")"; code=200 ;;
      # Die ersten zwei Abrufe noch die Startanzeige, dann die Seite.
      start_dann_gut)
        if [ "$n" -le 2 ]; then body="$(cat "$BASIS/startanzeige.html")"
        else body="$(cat "$BASIS/hoererseite.html")"; fi
        code=200 ;;
      still)   exit 7 ;;
    esac ;;
  *) exit 7 ;;
esac
printf '%s' "$body"
for a in "$@"; do
  case "$a" in *http_code*) printf '\n%s' "$code" ;; esac
done
CURL
chmod +x "$BASIS/bin/curl"

lauf() {  # $1 Name des Falls -> Rueckgabe; Ausgabe in aus-$1.txt
  local aus rc=0
  rm -f "$BASIS/zaehler"
  aus="$(PATH="$BASIS/bin:$ECHT/pruefstand/attrappen:$PATH" \
         BASIS="$BASIS" ORDNER="$ORDNER" DEV_VERSION=0.6.1 \
         DEV_SICHERUNG="$BASIS/sich" ZAEHLER="$BASIS/zaehler" \
         GESUNDHEIT_HOERER_S="${GESUNDHEIT_HOERER_S:-3}" \
         bash "$ORDNER/gesundheit.sh" 2>&1)" || rc=$?
  printf '%s\n' "$aus" | sed 's/\x1b\[[0-9;]*m//g' > "$BASIS/aus-$1.txt"
  echo "$rc"
}
steht() {  # $1 Fall, $2 Muster -> ja/nein
  grep -q "$2" "$BASIS/aus-$1.txt" && echo ja || echo nein
}

titel "0) Das Merkmal steht nur in der Hoererseite"
pruefe "client.html hat die Sprachwahl" ja \
  "$(grep -q 'id="sprachwahl"' "$BASIS/hoererseite.html" && echo ja || echo nein)"
pruefe "die Startanzeige hat sie nicht" nein \
  "$(grep -q 'id="sprachwahl"' "$BASIS/startanzeige.html" && echo ja || echo nein)"
pruefe "die Startanzeige ist gelesen (nicht leer)" ja \
  "$(grep -q '<title>' "$BASIS/startanzeige.html" && echo ja || echo nein)"

titel "1) Alles da"
pruefe "gesund (Rueckgabe 0)" 0 "$(lauf alles_da)"
pruefe "   Hoererseite antwortet" ja "$(steht alles_da 'ok *Hoererseite antwortet')"
pruefe "   Namensindex geladen, mit Zahl" ja \
  "$(steht alles_da 'ok *Namensindex geladen (1234 Namen)')"
pruefe "   Zaehlung geladen" ja "$(steht alles_da 'ok *Zaehlung geladen')"
pruefe "dieselbe Antwort ohne Leerzeichen, wie der Server sie schreibt: gesund" 0 \
  "$(DATEN_ART=kompakt lauf kompakt)"

titel "2) Die Hoererseite fehlt"
pruefe "client.html fehlt (500): nicht gesund" 1 "$(HOERER_ART=fehlt lauf fehlt)"
pruefe "   und er sagt, was fehlt" ja \
  "$(steht fehlt 'FEHLT Die Hoererseite kommt nicht: client.html fehlt')"
pruefe "eine fremde Seite mit 200: nicht gesund" 1 "$(HOERER_ART=fremd lauf fremd)"
pruefe "keine Antwort auf /: nicht gesund" 1 "$(HOERER_ART=still lauf still)"
pruefe "   mit dem Grund" ja "$(steht still 'Hoererseite kommt nicht: HTTP keine Antwort')"

titel "3) Die Startanzeige ist noch aktiv"
pruefe "sie hoert nicht auf: nicht gesund" 1 "$(HOERER_ART=start lauf start)"
pruefe "   mit dem Satz, dass dort nicht die Hoererseite steht" ja \
  "$(steht start 'nicht die Hoererseite (noch die Startanzeige?)')"
pruefe "   es wurde wiederholt, nicht nur einmal gefragt" ja \
  "$([ "$(cat "$BASIS/zaehler")" -ge 2 ] && echo ja || echo nein)"
pruefe "erst zweimal Startanzeige, dann die Seite: gesund" 0 \
  "$(GESUNDHEIT_HOERER_S=20 HOERER_ART=start_dann_gut lauf start_dann_gut)"
pruefe "   / wurde bis zur Hoererseite gefragt" 3 "$(cat "$BASIS/zaehler")"

titel "4) Der Namensindex fehlt"
pruefe "namensindex 0: nicht gesund" 1 "$(DATEN_ART=ohne_namen lauf ohne_namen)"
pruefe "   und er sagt es" ja \
  "$(steht ohne_namen 'FEHLT Der Server hat keinen Namensindex geladen')"

titel "5) Die Zaehlung fehlt"
pruefe "zaehlung false: nicht gesund" 1 "$(DATEN_ART=ohne_zaehlung lauf ohne_zaehlung)"
pruefe "   und er sagt es" ja \
  "$(steht ohne_zaehlung 'FEHLT Der Server hat keine Zaehlung geladen')"

titel "6) Der Server sagt nichts darueber"
pruefe "kein Feld geladene_daten: nicht gesund" 1 "$(DATEN_ART=ohne_feld lauf ohne_feld)"
pruefe "   und er sagt es" ja \
  "$(steht ohne_feld 'sagt nicht, ob Namensindex und Zaehlung geladen sind')"

printf '\n'
[ "$FEHLER" = 0 ] || { printf '\033[31m%s Fehler.\033[0m\n' "$FEHLER"; exit 1; }
printf '\033[32mAlle Faelle wie erwartet.\033[0m\n'
