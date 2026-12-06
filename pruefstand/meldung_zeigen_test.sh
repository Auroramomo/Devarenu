#!/usr/bin/env bash
# meldung.sh --zeigen gibt nichts vom ntfy-Thema aus. (0.6.2)
#
#   bash pruefstand/meldung_zeigen_test.sh
#
# Bis 0.6.1 stand dort "${U##*/devarenu-}" -- gerade der geheime Teil
# des Themas, und ohne "devarenu-" im Thema die ganze Adresse. Wer das
# Thema kennt, liest jede Meldung mit. Die Ausgabe geht auf den
# Bildschirm, auch ueber wartungsfenster.sh (--zeigen, --autoupdate ja,
# --einschalten) und dienst.sh.
#
# Jetzt: "Meldekanal gesetzt (<Server>)" -- ohne Schema, Benutzer,
# Passwort, Pfad, Abfrage. Geprueft in einer Kopie mit ausgedachten
# Themen; hinaus geht nichts (--zeigen sendet nicht).

set -u
ECHT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ECHT/.tmp"
BASIS="$(mktemp -d "$ECHT/.tmp/meldung-zeigen-XXXXXX")"
trap 'rm -rf "$BASIS"' EXIT

ROT=$'\033[31m'; GRUEN=$'\033[32m'; AUS=$'\033[0m'
FEHLER=0
pruefe() {  # $1 was, $2 erwartet, $3 ist
  if [ "$2" = "$3" ]; then
    printf '   ok    %s\n' "$1"
  else
    printf '   %sFEHL%s  %s: erwartet "%s", ist "%s"\n' "$ROT" "$AUS" "$1" "$2" "$3"
    FEHLER=$((FEHLER + 1))
  fi
}
titel() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

KOPIE="$BASIS/kopie"
mkdir -p "$KOPIE/.venv/bin"
cp "$ECHT/meldung.sh" "$ECHT/entwicklung.py" "$KOPIE/"
ln -sf "$(command -v python3)" "$KOPIE/.venv/bin/python"

zeigen() {  # $1 Adresse -> Ausgabe von --zeigen
  printf '{"ntfy": "%s"}\n' "$1" > "$KOPIE/meldung.json"
  chmod 600 "$KOPIE/meldung.json"
  ( cd "$KOPIE" && bash ./meldung.sh --zeigen 2>&1 )
}

titel "1) Was --zeigen sagt"
# Ausgedachte Themen auf ausgedachten Servern (example.org/.net -- keine
# echte Themenadresse im Repo, oeffentlich_pruefen.sh). GEHEIM steht in
# jedem, damit sich pruefen laesst, dass davon nichts erscheint. <AT>
# wird erst hier zum Klammeraffen: so steht keine Adresse mit
# Benutzerteil wortwoertlich in der Datei.
while IFS='|' read -r adresse server; do
  [ -n "$adresse" ] || continue
  adresse="${adresse//<AT>/@}"
  aus="$(zeigen "$adresse")"
  pruefe "$server: der Servername" "Meldekanal gesetzt ($server)" \
    "$(printf '%s\n' "$aus" | head -n 1)"
  # Ohne das Wort "Meldekanal" selbst: es enthaelt "kanal".
  pruefe "$server: nichts vom Thema" "" \
    "$(printf '%s\n' "$aus" | sed 's/^Meldekanal gesetzt//' \
       | grep -oiE 'GEHEIM|devarenu-|pruefstand-thema|kanal|melder' | paste -sd ' ')"
  pruefe "$server: die Zeile Liegengeblieben bleibt" "Liegengeblieben: 0" \
    "$(printf '%s\n' "$aus" | sed -n 2p)"
done <<'LISTE'
https://ntfy.example.net/devarenu-GEHEIM-abc123|ntfy.example.net
https://ntfy.example.net/pruefstand-thema-GEHEIM|ntfy.example.net
https://ntfy.example.org/kanal/devarenu-GEHEIM|ntfy.example.org
http://melder:GEHEIM<AT>ntfy.example.org:8080/devarenu-GEHEIM|ntfy.example.org:8080
https://ntfy.example.org?auth=GEHEIM|ntfy.example.org
LISTE

titel "2) Liegengebliebenes wird gezaehlt, nicht gezeigt"
printf 'Betreff GEHEIM-OFFEN\tText\n' > "$KOPIE/meldung-offen.txt"
aus="$(zeigen "https://ntfy.example.net/devarenu-GEHEIM")"
pruefe "die Zahl" "Liegengeblieben: 1" "$(printf '%s\n' "$aus" | sed -n 2p)"
pruefe "kein Inhalt" "" "$(printf '%s\n' "$aus" | grep -o 'GEHEIM[-A-Z]*' | paste -sd ' ')"
rm -f "$KOPIE/meldung-offen.txt"

titel "3) Ohne und mit kaputter meldung.json wie bisher"
rm -f "$KOPIE/meldung.json"
pruefe "keine meldung.json" "Keine Rueckmeldung eingerichtet ($KOPIE/meldung.json fehlt)." \
  "$( (cd "$KOPIE" && bash ./meldung.sh --zeigen 2>&1) | head -n 1)"
printf '{"ntfy": "ftp://GEHEIM"}\n' > "$KOPIE/meldung.json"
aus="$( (cd "$KOPIE" && bash ./meldung.sh --zeigen 2>&1) | head -n 1)"
pruefe "unbrauchbares ntfy: gesagt, ohne den Inhalt" "nein" \
  "$(printf '%s' "$aus" | grep -q GEHEIM && echo ja || echo nein)"

titel "4) Im Quelltext"
pruefe "meldung.sh gibt keinen Teil von \$U aus" "" \
  "$(grep -nE 'echo .*\$\{?U' "$ECHT/meldung.sh" | paste -sd ' ')"

printf '\n'
if [ "$FEHLER" = 0 ]; then
  printf '%sAlle Faelle wie erwartet.%s\n' "$GRUEN" "$AUS"
else
  printf '%s%d Fehler.%s\n' "$ROT" "$FEHLER" "$AUS"
fi
exit "$FEHLER"
