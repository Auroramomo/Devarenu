#!/usr/bin/env bash
# Private Adressen in oeffentlich_pruefen.sh (0.6.4).
#
#   bash pruefstand/oeffentlich_pruefen_test.sh
#
# WAS GEPRUEFT WIRD
#
# O1. Das Muster allein (PRIVAT_IPV4): echte private IPv4-Adressen ja,
#     auch mitten in einer Zeile, auch das Saalnetz 10.0.0.1; Daten wie
#     10.12.2026 und 10.01.2027, Versionsnummern und Unmoegliches nein.
# O2. Der Schritt danach (ohne_saalnetz): 10.0.0.x faellt heraus, 10.0.1.x
#     und 10.1.0.x nicht, und eine fremde Adresse neben dem Saalnetz
#     bleibt ein Fund.
# O3. Der ganze Lauf in einem kleinen Repo: die gruenen Zeilen gehen
#     durch (Rueckgabe 0), jede rote ist ein Fund, keine gruene.
#
# Die Adressen stehen hier nie am Stueck (ip 192 168 1 10): sonst faende
# oeffentlich_pruefen.sh diese Datei.

set -u
ECHT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ECHT/.tmp"
BASIS="$(mktemp -d "$ECHT/.tmp/oeffentlich-XXXXXX")"
trap 'rm -rf "$BASIS"' EXIT INT TERM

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
ip() { local IFS=.; printf '%s' "$*"; }

# Muster und Helfer, ohne dass gesucht wird (eingelesen, nicht gestartet).
# shellcheck source=/dev/null
. "$ECHT/oeffentlich_pruefen.sh"
cd "$ECHT" || exit 1

GRUENE=(
  "Eintrag vom 10.12.2026"
  "Eintrag vom 10.01.2027, mitten in der Zeile"
  "Devarenu 0.6.4, Python 3.10.12, Version 10.2.1"
  "vier Teile, aber nicht privat: 1.10.20.30"
  "fuenf Teile $(ip 10 20 30 40 50)"
  "zu gross $(ip 10 256 0 1), nicht privat $(ip 172 32 0 1) und $(ip 192 169 1 1)"
  "eine Ziffer davor $(ip 110 20 30 40)"
  "fuehrende Null $(ip 10 01 2 3)"
)
ROTE_MUSTER=(
  "$(ip 10 0 0 1)"
  "$(ip 10 20 30 40)"
  "$(ip 192 168 1 10)"
  "$(ip 172 16 5 4)"
  "Router unter $(ip 192 168 1 10):8080 erreichbar"
  "am Satzende $(ip 10 20 30 40)."
  "in Klammern ($(ip 172 16 5 4)) mitten im Text"
  "http://$(ip 10 1 0 1)/pult"
  "Pult unter http://$(ip 10 0 0 1):8000/pult"
)

titel "O1) Das Muster allein"
for z in "${GRUENE[@]}"; do
  pruefe "gruen: $z" nein "$(printf '%s\n' "$z" | grep -qE "$PRIVAT_IPV4" && echo ja || echo nein)"
done
for z in "${ROTE_MUSTER[@]}"; do
  pruefe "rot:   $z" ja "$(printf '%s\n' "$z" | grep -qE "$PRIVAT_IPV4" && echo ja || echo nein)"
done

titel "O2) Der Schritt danach: das Saalnetz 10.0.0.x"
nach_saalnetz() {  # $1 Zeile -> ja, wenn nach dem Schritt noch eine Adresse uebrig ist
  ohne_saalnetz "$1" | grep -qE "$PRIVAT_IPV4" && echo ja || echo nein
}
SAAL_GRUEN=(
  "$(ip 10 0 0 1)"
  "Pult unter http://$(ip 10 0 0 1):8000/pult"
  "zwei im Saal: $(ip 10 0 0 1) $(ip 10 0 0 254)"
  "dicht an dicht $(ip 10 0 0 1),$(ip 10 0 0 2)"
)
SAAL_ROT=(
  "$(ip 10 0 1 1)"
  "$(ip 10 1 0 1)"
  "Saal $(ip 10 0 0 1) und fremd $(ip 192 168 1 10)"
  "fremd zuerst $(ip 172 16 5 4), dann $(ip 10 0 0 1)"
  "$(ip 10 20 30 40)"
)
for z in "${SAAL_GRUEN[@]}"; do pruefe "gruen: $z" nein "$(nach_saalnetz "$z")"; done
for z in "${SAAL_ROT[@]}"; do pruefe "rot:   $z" ja "$(nach_saalnetz "$z")"; done

titel "O3) Der ganze Lauf in einem kleinen Repo"
REPO="$BASIS/repo"
mkdir -p "$REPO"
git -C "$REPO" init -q
cp "$ECHT/oeffentlich_pruefen.sh" "$REPO/"
{ printf '%s\n' "${GRUENE[@]}" "${SAAL_GRUEN[@]}"; } > "$REPO/gruen.txt"
( cd "$REPO" && bash oeffentlich_pruefen.sh ) > "$BASIS/gruen.aus" 2>&1
pruefe "nur gruene Zeilen: Rueckgabe 0" 0 "$?"
{ printf '%s\n' "${SAAL_ROT[@]}"
  printf 'mitten in einer Zeile: %s\n' "${ROTE_MUSTER[@]:1:7}"; } > "$REPO/rot.txt"
( cd "$REPO" && bash oeffentlich_pruefen.sh ) > "$BASIS/rot.aus" 2>&1
pruefe "mit roten Zeilen: Rueckgabe 1" 1 "$?"
FUNDE="$(sed 's/\x1b\[[0-9;]*m//g' "$BASIS/rot.aus" | sed -n '/keine fremden privaten Adressen/,/Private Adressen verraten/p' \
         | grep -E '^ +[a-z]+\.txt:[0-9]+:')"
pruefe "  jede rote Zeile ein Fund" "$(grep -c . "$REPO/rot.txt")" \
  "$(printf '%s\n' "$FUNDE" | grep -c '^ *rot\.txt:')"
pruefe "  keine gruene" 0 "$(printf '%s\n' "$FUNDE" | grep -c '^ *gruen\.txt:')"

printf '\n'
if [ "$FEHLER" = 0 ]; then
  printf "${GRUEN}Alle Faelle wie erwartet.${AUS}\n"
else
  printf "${ROT}%d Fehler.${AUS}\n" "$FEHLER"
fi
exit "$FEHLER"
