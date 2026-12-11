#!/usr/bin/env bash
# Ein Systembericht nach dem Update, einmal, ueber meldung.sh. (0.6.1)
#
#   aktualisierung.sh ruft es ganz am Ende auf, nach Neustart und
#   Gesundheitscheck, mit einer Zeitgrenze von 190 s (0.6.2: 160, bis
#   0.6.1: 90).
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
# zweier Units, der Ton (unten). Aus zustand.json nur Geraet und Kanal,
# sonst KEIN Inhalt von zustand.json, netz.json, meldung.json,
# kein Passwort, kein WLAN-Schluessel, kein Predigttext: der Server
# schreibt keinen Predigttext ins Journal (nur Laengen und Stellen),
# und von den Diensten gehen nur Zeilen mit oom, memory oder kill
# hinaus, die von cuda_abwarten und der Startkette, je auf ZEILE_MAX
# Zeichen gekuerzt.
#
# Zum Ton (0.6.3, Abschnitt "== Ton"): aus /api/zustand nur das Alter
# von audio_quelle, die Lage der Tonquelle und "live", aus /api/pegel
# nur Pegel und Spitze; aus zustand.json nur Geraetename und Kanal,
# gelesen ueber zustand.py -- dort steht auch das WLAN-Passwort, und
# das geht nie hinaus. Vom Dienst nur Zeilen zum Ton, und ausdruecklich
# keine, die einen Abschnitt zeigen ("[ nnn]", "sammle |" und
# dergleichen): die tragen Predigttext, wenn die Mitschrift im Protokoll
# eingeschaltet ist.
#
# BIS ZU DREI MELDUNGEN, WENN ES NICHT IN EINE PASST
#
# ntfy nimmt bis 4096 Bytes als Text; was laenger ist, wird ein Anhang,
# und der verfaellt nach einigen Stunden. Also: passt alles unter
# GRENZE, eine Meldung. Sonst die Kurzfassung als erste und den Rest
# als zweite; passt auch das nicht, der Ton als dritte, je notfalls
# gekuerzt. Die Kurzfassung bleibt immer oben in der ersten.
#
# In den Ton-Journalen werden gleiche Zeilen zuerst eine (0.6.4), und
# beim Kuerzen der Ton-Meldung wird zuerst der Block "was das System
# sieht" kleiner (ohne arecord -l, von lsusb nur die Audiogeraete und
# Hubs davor), erst dann weniger Journalzeilen.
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
# "wartet" -- hoechstens KETTE_WARTEN Sekunden.
#
# DANN DIE TONPROBE (0.6.3)
#
# Sechsmal im Abstand von 5 s /api/zustand und /api/pegel, zusammen
# hoechstens TON_DAUER (30) Sekunden, auch wenn keine Abfrage antwortet.
# Erst danach gelten SAMMELN_BIS und FRIST, gerechnet ab dem Ende der
# Probe. Im schlechtesten Fall 60 + 30 + 85 s, dazu 5 s fuer timeout -k:
# 180 s, unter den 190 s von aktualisierung.sh.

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
SAMMELN_BIS=40      # Sekunden nach Warten und Tonprobe: bis hier wird
FRIST=85            # gesammelt, bis hier gesendet. Beide werden unten um
                    # Wartezeit und Probe verschoben; aktualisierung.sh
                    # bricht bei 190 ab.
ZEILE_MAX=160

# Die Tonprobe (0.6.3). DEVARENU_TON_ABSTAND nur fuer den Pruefstand.
TON_ABFRAGEN=6
TON_ABSTAND="${DEVARENU_TON_ABSTAND:-5}"
case "$TON_ABSTAND" in ''|*[!0-9]*) TON_ABSTAND=5 ;; esac
[ "$TON_ABSTAND" -gt 5 ] && TON_ABSTAND=5
TON_DAUER=$(( (TON_ABFRAGEN - 1) * TON_ABSTAND + 5 ))   # 30 s, nie mehr
TON_FRIST=10        # wie start.sh: "Dienst mit Ton", Block hoechstens so alt
TON_LAUFEND=1       # ein laufender Strom liefert alle paar Hundertstel
PORT="${DEVARENU_PORT:-8000}"
# Wo ALSA und USB stehen. Anders nur im Pruefstand.
ASOUND="${DEVARENU_ASOUND:-/proc/asound}"
USB_SYS="${DEVARENU_USB_SYS:-/sys/bus/usb/devices}"
PY="$ORDNER/.venv/bin/python"
[ -x "$PY" ] || PY=python3

gut()  { printf '   \033[32mok\033[0m    %s\n' "$*"; }
warn() { printf '   \033[33m!\033[0m     %s\n' "$*"; }

# Welche Zeilen vom Dienst und vom Kernel zum Ton gehoeren und welche
# nie hinausgehen (TON_MUSTER, ABSCHNITT_ZEILE, TON_AUDIO_MUSTER,
# TON_XHCI_MUSTER, TON_ABRISS_MUSTER), dazu mit_hubs,
# adressen_aus_journal und ton_zusammenfassen: seit 0.6.4 in
# tonjournal.sh, damit werkzeuge/ton_nachlese.sh dieselben nimmt.
# Begruendungen dort. Hier oben, weil auch die oom-Abschnitte
# ABSCHNITT_ZEILE brauchen.
. "$ORDNER/tonjournal.sh"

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

ohne_steuerzeichen() {  # Farben und Steuerzeichen weg
  sed -E -e 's/\x1b\[[0-9;]*m//g' -e 's/[[:cntrl:]]//g'
}

saeubern() {  # Farben und Steuerzeichen weg, Zeilen kuerzen
  ohne_steuerzeichen | sed -E "s/^(.{$ZEILE_MAX}).+$/\\1 [...]/"
}

ohne_rechner() {  # short-iso: "Zeit Rechner Rest" -> "Zeit Rest"
  sed -E 's/^([^ ]+) [^ ]+ /\1 /'
}

# $1 Muster (grep -E), dann die Auswahl fuer journalctl. Mit
# --ungekuerzt vorweg bleiben die Zeilen lang: fuer die Ton-Journale,
# die ton_zusammenfassen erst nach dem Entfernen von Zeit und PID kuerzt
# (0.6.4).
journal() {
  local kuerzen=saeubern
  if [ "$1" = --ungekuerzt ]; then kuerzen=ohne_steuerzeichen; shift; fi
  local muster="$1"; shift
  local rest; rest="$(rest_zeit)"
  if [ "$rest" -lt 1 ]; then
    echo "(nicht abgefragt: Zeitgrenze)"
    return 0
  fi
  timeout "$rest" journalctl -q --no-pager -o short-iso "$@" \
      2>/dev/null </dev/null \
    | ohne_rechner | grep -aE "$muster" | "$kuerzen"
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

# ------------------------------------------- Ton: laeuft der Strom? (0.6.3)
#
# Der Befund aus Rostock: der Pegel am Pult springt alle paar Sekunden
# auf einen neuen Wert und bleibt dann stehen. Der Rueckruf setzt
# audio_quelle bei jedem Block, auch bei Stille (server.py); /api/zustand
# meldet, wie alt der letzte ist. Laufend sind das Hundertstel. Sechs
# Abfragen ueber 25 s zeigen, ob Bloecke kommen, stocken oder ganz
# ausbleiben -- und ob der Aufseher die Tonquelle dazwischen neu
# geoeffnet hat.

programm_da() { command -v "$1" >/dev/null 2>&1; }

# Liest auf stdin die Antwort von /api/zustand (Zeile 1) und /api/pegel
# (Zeile 2) und gibt EINE Zeile: Alter, Lage der Tonquelle, Anzeige,
# durch Tabulatoren getrennt. Nur diese Felder -- der Rest der Antwort
# (Gemeinde, Kontakt, die letzten Saetze) bleibt hier.
TON_LESEN='
import json, sys
zeilen = sys.stdin.read().split("\n") + ["", ""]
def lesen(i):
    try:
        d = json.loads(zeilen[i])
    except Exception:
        return None
    return d if isinstance(d, dict) else None
def zahl(w):
    return isinstance(w, (int, float)) and not isinstance(w, bool)
def kurz(w, n):
    return " ".join(str(w).split())[:n]
z, p = lesen(0), lesen(1)
if z is None:
    print("keine\t-\tkeine Antwort")
    sys.exit(0)
if z.get("startet"):
    print("startet\t-\tder Server startet noch (Startanzeige)")
    sys.exit(0)
alter = z.get("audio_quelle")
ton = z.get("ton") if isinstance(z.get("ton"), dict) else {}
lage = kurz(ton.get("lage") or "-", 30)
teile = []
if zahl(alter):
    a = "%.1f" % alter
    teile.append("letzter Block vor %s s" % a)
else:
    a = "leer"
    teile.append("audio_quelle leer")
teile.append("Tonquelle " + lage)
if ton.get("name"):
    teile.append("Geraet " + kurz(ton["name"], 60))
if ton.get("einzelheit"):
    teile.append(kurz(ton["einzelheit"], 80))
teile.append("live " + ("ja" if z.get("live") is True else "nein"))
if p is not None and zahl(p.get("jetzt")) and zahl(p.get("spitze")):
    teile.append("Pegel %.4f, Spitze %.4f" % (p["jetzt"], p["spitze"]))
else:
    teile.append("Pegel ?")
print(a + "\t" + lage + "\t" + ", ".join(teile))
'

ton_abfragen() {  # -> je Abfrage "Sekunde<TAB>Alter<TAB>Lage<TAB>Anzeige"
  local beginn=$SECONDS i=0 soll rest z p
  local ende=$((SECONDS + TON_DAUER))
  while [ "$i" -lt "$TON_ABFRAGEN" ]; do
    soll=$((beginn + i * TON_ABSTAND))
    [ "$SECONDS" -lt "$soll" ] && sleep $((soll - SECONDS))
    rest=$((ende - SECONDS)); [ "$rest" -gt 2 ] && rest=2
    [ "$rest" -lt 1 ] && break
    z="$(timeout "$rest" curl -s -m "$rest" \
         "http://127.0.0.1:$PORT/api/zustand" 2>/dev/null </dev/null)"
    rest=$((ende - SECONDS)); [ "$rest" -gt 2 ] && rest=2
    p=""
    [ "$rest" -ge 1 ] && p="$(timeout "$rest" curl -s -m "$rest" \
         "http://127.0.0.1:$PORT/api/pegel" 2>/dev/null </dev/null)"
    rest=$((ende - SECONDS)); [ "$rest" -gt 2 ] && rest=2
    [ "$rest" -lt 1 ] && rest=1
    printf '+%d s\t' $((soll - beginn))
    printf '%s\n%s\n' "$(printf '%s' "$z" | head -n 1)" \
                      "$(printf '%s' "$p" | head -n 1)" \
      | timeout "$rest" "$PY" -B -c "$TON_LESEN" 2>/dev/null \
      || printf 'keine\t-\tnicht auszuwerten\n'
    i=$((i + 1))
  done
  return 0
}

ton_urteil() {  # $1 Zeilen von ton_abfragen -> was nach "Ton:" steht
  printf '%s\n' "$1" | awk -F'\t' -v laufend="$TON_LAUFEND" -v frist="$TON_FRIST" '
    NF < 4 { next }
    { n++ }
    $2 == "keine"   { keine++; next }
    $2 == "startet" { startet++; next }
    $3 == "neu_geoeffnet" { neu++ }
    $3 != "-" && $3 != "neu_geoeffnet" { lage = $3 }
    $2 == "leer" { leer++; next }
    { a = $2 + 0; m++; letzt = $2
      if (m == 1 || a > max) { max = a; maxs = $2 }
      if (a > frist) alt++
      else if (a > laufend) stockend++ }
    END {
      if (n == 0) { print "nicht abgefragt"; exit }
      if (keine == n) { printf "unbekannt, /api/zustand antwortete nicht (%d Versuche)\n", n; exit }
      if (m == 0 && leer == 0) { print "unbekannt, der Server startet noch"; exit }
      if (m == 0) s = "kein Block angekommen (audio_quelle leer)"
      else if (alt == 0 && stockend == 0) s = sprintf("Bloecke kommen (%d Abfragen, hoechstens %s s alt)", m, maxs)
      else if (alt == 0) s = sprintf("Bloecke kommen stockend (bis %s s alt, laufend waeren unter %d s)", maxs, laufend)
      else if (alt == m) s = sprintf("letzter Block vor %s s, haengt", letzt)
      else s = sprintf("stockt, %d von %d Abfragen ohne Block seit ueber %d s (bis %s s)", alt, m, frist, maxs)
      if (neu) s = s "; Aufseher hat neu geoeffnet"
      if (lage != "") s = s "; Tonquelle " lage
      if (keine) s = s sprintf("; %d von %d ohne Antwort", keine, n)
      print s
    }'
}

TON_WIE="$TON_ABFRAGEN Abfragen im Abstand von $TON_ABSTAND s (/api/zustand, /api/pegel)"
if ! programm_da curl; then
  TON_ZEILEN=""
  TON_ZEIGEN="fehlt: curl"
  TON_KURZ="unbekannt, curl fehlt"
elif ! programm_da "$PY"; then
  TON_ZEILEN=""
  TON_ZEIGEN="fehlt: python3"
  TON_KURZ="unbekannt, python3 fehlt"
else
  TON_ZEILEN="$(ton_abfragen)"
  TON_ZEIGEN="$(printf '%s\n' "$TON_ZEILEN" | awk -F'\t' 'NF >= 4 {print $1 ": " $4}' \
                | saeubern)"
  TON_KURZ="$(ton_urteil "$TON_ZEILEN")"
fi
GEPROBT=$SECONDS

SAMMELN_BIS=$((GEPROBT + SAMMELN_BIS))
FRIST=$((GEPROBT + FRIST))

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
# Auch hier nie eine Abschnittszeile (0.6.4): "memory" oder "kill"
# kann in einem Satz der Predigt stehen, und dann stuende er im Bericht.
DIENST_OOM="$(journal '[Oo][Oo][Mm]|[Mm][Ee][Mm][Oo][Rr][Yy]|[Kk][Ii][Ll][Ll]' \
              --since "$TAGE days ago" -u devarenu.service \
              -u devarenu-llama.service -u systemd-oomd.service \
              | grep -avE "$ABSCHNITT_ZEILE")"

# Wie weit das Journal zurueckreicht: ohne das sagt "leer" nichts.
BOOTS="$(begrenzt journalctl --list-boots --no-pager \
         | grep -aE '^ *-?[0-9]+ [0-9a-f]{32} ')"
BOOTS_ZAHL="$(printf '%s\n' "$BOOTS" | grep -c .)"
AELTESTER="$(printf '%s\n' "$BOOTS" | head -n 1 | awk '{print $4, $5, $6}')"

LLAMA_UNIT="$(unit_zeilen devarenu-llama.service 'cache-ram|ExecStartPost|Memory')"
DIENST_UNIT="$(unit_zeilen devarenu.service 'TimeoutStopSec|ExecStopPost|Memory|STARTKETTE')"

# ------------------------------------------------- Ton sammeln (0.6.3)

# Das gewaehlte Geraet, NUR Name und Kanal. zustand.vorgabe() und
# _uebernehmen() pruefen die Felder wie beim Start des Servers und
# schreiben nichts -- anders als laden(), das bei einer aelteren
# Fassung eine Sicherung neben die Datei legt, und hier liefe das als
# root. -B aus demselben Grund: kein __pycache__ von root im Ordner.
GERAET_LESEN='
import json, sys
sys.path.insert(0, sys.argv[1])
import zustand
daten = zustand.vorgabe()
if not zustand.DATEI.exists():
    print("zustand.json fehlt: es gilt das Vorgabegeraet des Systems")
    sys.exit(0)
try:
    roh = json.loads(zustand.DATEI.read_text(encoding="utf-8"))
except Exception:
    print("zustand.json ist unlesbar: es gilt das Vorgabegeraet des Systems")
    sys.exit(0)
if not isinstance(roh, dict):
    print("zustand.json enthaelt kein Objekt: es gilt das Vorgabegeraet")
    sys.exit(0)
zustand._uebernehmen(roh, daten)
if daten["geraet_name"]:
    name = daten["geraet_name"]
elif daten["geraet"] is not None:
    name = "ohne Namen, Nummer %d" % daten["geraet"]
else:
    name = "Vorgabegeraet des Systems"
print("Geraet:     " + " ".join(name.split())[:100])
print("Kanal:      %s (Kanal %d von %d)" % (
    zustand.kanalname(daten["geraet_kanal"], daten["geraet_kanaele"]),
    daten["geraet_kanal"] + 1, daten["geraet_kanaele"]))
print("Abtastrate: steht nicht in zustand.json; der Server waehlt sie "
      "beim Oeffnen (Journal: \"Mikrofon offen\")")
'
if programm_da "$PY"; then
  TON_GERAET="$(begrenzt "$PY" -B -c "$GERAET_LESEN" "$ORDNER" | saeubern)"
else
  TON_GERAET="fehlt: python3"
fi

offene_aufnahmen() {  # je offenem Aufnahmekanal: Zustand und Format
  local d st
  for d in "$ASOUND"/card*/pcm*c/sub*; do
    [ -r "$d/hw_params" ] || continue
    grep -q '^closed' "$d/hw_params" 2>/dev/null && continue
    st="$(sed -nE 's/^state: *//p' "$d/status" 2>/dev/null | head -n 1)"
    printf '%s: state %s, %s\n' "${d#"$ASOUND"/}" "${st:-?}" \
      "$(awk -F': *' '/^(format|channels|rate|period_size|buffer_size):/ {
           printf "%s%s %s", s, $1, $2; s = ", " }' "$d/hw_params" 2>/dev/null)"
  done
}

usb_audio_sys() {  # USB-Geraete mit einer Audio-Schnittstelle (Klasse 01)
  local i g gesehen=" "
  for i in "$USB_SYS"/*:*; do
    [ "$(cat "$i/bInterfaceClass" 2>/dev/null)" = 01 ] || continue
    g="${i%:*}"
    case "$gesehen" in *" ${g##*/} "*) continue ;; esac
    gesehen="$gesehen${g##*/} "
    printf '%s %s:%s %s %s (%s Mbit/s)\n' "${g##*/}" \
      "$(cat "$g/idVendor" 2>/dev/null)" "$(cat "$g/idProduct" 2>/dev/null)" \
      "$(cat "$g/manufacturer" 2>/dev/null)" "$(cat "$g/product" 2>/dev/null)" \
      "$(cat "$g/speed" 2>/dev/null)"
  done
}

usb_sys_liste() {  # ohne lsusb: jedes USB-Geraet mit seinem Namen
  local g
  for g in "$USB_SYS"/*; do
    [ -r "$g/product" ] || continue
    printf '%s %s\n' "${g##*/}" "$(cat "$g/product" 2>/dev/null)"
  done
}

# Jede Quelle einmal abfragen; zusammengesetzt wird zweimal: voll, und
# fuer den Fall, dass die Ton-Meldung zu lang wird, kurz (0.6.4) --
# ohne arecord -l, wenn /proc/asound/cards dasteht (dieselben Karten),
# und von lsusb nur die Audiogeraete und die Hubs davor.
SYS_CARDS_DA=nein
if [ -r "$ASOUND/cards" ]; then
  SYS_CARDS_DA=ja
  SYS_CARDS="$(oder_leer "$(begrenzt cat "$ASOUND/cards" | saeubern)" "keine Karte")"
else
  SYS_CARDS="fehlt: /proc/asound/cards (kein ALSA im Kern?)"
fi
SYS_OFFEN="$(oder_leer "$(offene_aufnahmen | saeubern)" "keiner offen")"
if programm_da arecord; then
  SYS_ARECORD="$(oder_leer "$(begrenzt arecord -l | grep -av 'Subdevice #' | saeubern)" "keine Ausgabe")"
else
  SYS_ARECORD="fehlt: arecord"
fi
SYS_USB_AUDIO_ROH="$(usb_audio_sys)"
# Die Audiogeraete und die Hubs davor, als "Bus 001 Device 006:" --
# so beginnt jede Zeile von lsusb. busnum und devnum stehen in /sys.
SYS_AUDIO_ADRESSEN="$(printf '%s\n' "$SYS_USB_AUDIO_ROH" | awk 'NF {print $1}' | mit_hubs)"
SYS_AUDIO_BUSGERAET="$(printf '%s\n' "$SYS_AUDIO_ADRESSEN" | while IFS= read -r a; do
    [ -n "$a" ] || continue
    b="$(cat "$USB_SYS/$a/busnum" 2>/dev/null)"; d="$(cat "$USB_SYS/$a/devnum" 2>/dev/null)"
    case "$b$d" in ''|*[!0-9]*) continue ;; esac
    printf 'Bus %03d Device %03d:\n' "$((10#$b))" "$((10#$d))"
  done)"
if programm_da lsusb; then
  SYS_USB_KOPF="-- lsusb"
  SYS_USB="$(begrenzt lsusb | saeubern)"
  SYS_USB_KURZ="$(printf '%s\n' "$SYS_USB" \
                  | grep -aF -f <(printf '%s\n' "$SYS_AUDIO_BUSGERAET" | grep .))"
else
  SYS_USB_KOPF="-- USB (fehlt: lsusb; die Namen aus /sys/bus/usb/devices/*/product)"
  SYS_USB="$(usb_sys_liste | saeubern)"
  SYS_USB_KURZ="$(printf '%s\n' "$SYS_USB" \
                  | grep -aE "^($(printf '%s\n' "$SYS_AUDIO_ADRESSEN" | grep . \
                                  | sed 's/\./\\./g' | paste -sd '|')) ")"
fi
[ -n "$SYS_AUDIO_ADRESSEN" ] || SYS_USB_KURZ=""

ton_system_bauen() {  # $1 voll|kurz
  echo "-- /proc/asound/cards"
  printf '%s\n' "$SYS_CARDS"
  echo "-- offene Aufnahmekanaele (/proc/asound/card*/pcm*c/sub*)"
  printf '%s\n' "$SYS_OFFEN"
  if [ "$1" = kurz ] && [ "$SYS_CARDS_DA" = ja ]; then
    echo "-- arecord -l: weggelassen (Platz), die Karten stehen oben"
  else
    echo "-- arecord -l"
    printf '%s\n' "$SYS_ARECORD"
  fi
  if [ "$1" = kurz ]; then
    printf '%s: nur Audiogeraete und Hubs davor (Platz)\n' "$SYS_USB_KOPF"
    oder_leer "$SYS_USB_KURZ" "kein USB-Audiogeraet"
  else
    echo "$SYS_USB_KOPF"
    oder_leer "$SYS_USB" "$([ "$SYS_USB_KOPF" = "-- lsusb" ] && echo "keine Ausgabe" || echo "kein USB-Geraet")"
  fi
  echo "-- USB-Audio laut /sys (Schnittstellenklasse 01)"
  oder_leer "$(printf '%s\n' "$SYS_USB_AUDIO_ROH" | saeubern)" "kein USB-Audiogeraet"
  echo "-- PipeWire/pactl: nicht abgefragt. Der Bericht laeuft als root ohne"
  echo "   Benutzersitzung, pactl braeuchte deren XDG_RUNTIME_DIR; der Dienst"
  echo "   oeffnet das Geraet ohnehin ueber ALSA, nicht ueber PipeWire."
}

# Die Muster stehen in tonjournal.sh (oben eingelesen).
#
# Abriss, Reset und Deskriptor nur fuer die USB-Adressen des
# Audiogeraets und der Hubs davor. Welche Adressen das sind: die, an
# denen /sys jetzt ein USB-Audiogeraet
# zeigt, UND die, die in den 24 Stunden Kernel-Journal in einer Zeile
# stehen, die sicher vom Ton kommt (TON_AUDIO_MUSTER). Steckt das
# Audiogeraet inzwischen an einem anderen Anschluss, bleiben so die
# Abrisse am alten im Bericht. Ist keine Adresse zu finden, alle
# Adressen, und die Ueberschrift sagt das.
#
# Beide ungekuerzt: gekuerzt wird erst in ton_zusammenfassen (0.6.4).

if programm_da journalctl; then
  TON_DIENST="$(journal --ungekuerzt "$TON_MUSTER" --since "24 hours ago" -u devarenu.service \
                | grep -avE "$ABSCHNITT_ZEILE")"
  # Einmal lesen, weit genug fuer Adressen und Auswahl; gewaehlt wird
  # unten, wenn die Adressen feststehen.
  TON_KERN_ROH="$(journal --ungekuerzt "$TON_AUDIO_MUSTER|xhci_hcd [0-9a-f:.]+: |usb [0-9]+-[0-9.]+: " \
                  _TRANSPORT=kernel --since "24 hours ago")"
else
  TON_DIENST="fehlt: journalctl"
  TON_KERN_ROH=""
fi

TON_ADRESSEN="$( { usb_audio_sys | awk '{print $1}'
                   adressen_aus_journal "$TON_KERN_ROH"; } | mit_hubs | paste -sd ' ')"
if [ -n "$TON_ADRESSEN" ]; then
  TON_ADRESSEN_RE="$(printf '%s' "$TON_ADRESSEN" | sed 's/\./\\./g; s/ /|/g')"
  TON_ADRESSEN_TEXT="nur USB $TON_ADRESSEN"
else
  TON_ADRESSEN_RE='[0-9]+-[0-9.]+'
  TON_ADRESSEN_TEXT="alle USB-Adressen, kein USB-Audiogeraet zu sehen"
fi
TON_KERN_MUSTER="$TON_AUDIO_MUSTER|$TON_XHCI_MUSTER|usb ($TON_ADRESSEN_RE): $TON_ABRISS_MUSTER"
if programm_da journalctl; then
  # "(...)" sind Hinweise von journal() selbst (Zeitgrenze), die bleiben.
  TON_KERN="$(printf '%s\n' "$TON_KERN_ROH" | grep -aE "^\(|$TON_KERN_MUSTER")"
else
  TON_KERN="fehlt: journalctl"
fi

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
Ton:         $TON_KURZ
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

# Fuer die Ton-Journale nicht nur die letzten Zeilen: der Anfang zeigt,
# wann es losging. Seit 0.6.4 werden gleiche Zeilen vorher eine
# (ton_zusammenfassen, tonjournal.sh: "erste - letzte xN Text"); erste
# und letzte zaehlen danach. Hundert gleiche urb-Zeilen sind so eine.
journal_anfang_ende() {  # $1 Titel, $2 alle Zeilen, $3 erste, $4 letzte, $5 was leer heisst
  local n m zeilen
  n="$(printf '%s\n' "$2" | grep -c .)"
  zeilen="$(printf '%s\n' "$2" | grep . | ton_zusammenfassen "$ZEILE_MAX")"
  m="$(printf '%s\n' "$zeilen" | grep -c .)"
  if [ "$m" -gt $(( $3 + $4 )) ]; then
    printf '== %s (%d Zeile(n), %d verschieden, erste %d und letzte %d)\n' \
      "$1" "$n" "$m" "$3" "$4"
    printf '%s\n' "$zeilen" | head -n "$3"
    printf '… %d Zeilen ausgelassen …\n' $(( m - $3 - $4 ))
    printf '%s\n' "$zeilen" | tail -n "$4"
  else
    printf '== %s (%d Zeile(n), %d verschieden)\n' "$1" "$n" "$m"
    oder_leer "$zeilen" "$5"
  fi
}

ton_bauen() {  # $1 $2 erste und letzte vom Dienst, $3 $4 vom Kernel, $5 voll|kurz
  printf '== Ton: Tonstrom, %s\n' "$TON_WIE"
  oder_leer "$TON_ZEIGEN" "keine Abfrage"
  echo
  printf '%s\n' "== Ton: gewaehltes Geraet (zustand.json)"
  oder_leer "$TON_GERAET" "keine Ausgabe"
  echo
  printf '%s\n' "== Ton: was das System sieht"
  ton_system_bauen "${5:-voll}"
  echo
  journal_anfang_ende "Ton: devarenu, 24 Stunden: Tonquelle, Aufseher, Tonstrom, ALSA, PortAudio, Geraet, Kanal, Mikrofon" \
    "$TON_DIENST" "$1" "$2" "keine solche Zeile in 24 Stunden"
  echo
  journal_anfang_ende "Ton: Kernel, 24 Stunden: snd-usb-audio, urb, set_interface, freq, clock, xhci; Abriss/Reset/Deskriptor $TON_ADRESSEN_TEXT" \
    "$TON_KERN" "$3" "$4" "keine solche Zeile in 24 Stunden"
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
# und den Rest samt Ton als zweite. Passt auch das nicht (0.6.3), drei:
# Kurzfassung, Rest, Ton -- jede mit weniger Journalzeilen, bis sie
# passt, und zwar immer den NEUESTEN. Abgeschnitten wird nur, wenn auch
# drei je Abschnitt zu viel sind.
REST="$(rest_bauen 15 20)"
TON="$(ton_bauen 5 20 5 15 voll)"
GANZ="$KURZ

$REST

$TON"
ZWEITE="$REST

$TON"
if [ "$(bytes "$GANZ")" -le "$GRENZE" ]; then
  MELDUNGEN=("$GANZ")
elif [ "$(bytes "$ZWEITE")" -le "$GRENZE" ]; then
  MELDUNGEN=("$KURZ" "$ZWEITE")
else
  for stufe in "15 20" "10 10" "5 5" "3 3"; do
    REST="$(rest_bauen $stufe)"
    [ "$(bytes "$REST")" -le "$GRENZE" ] && break
  done
  [ "$(bytes "$REST")" -le "$GRENZE" ] || REST="$(kappen "$REST")"
  # Zuerst der Block "was das System sieht" kurz (0.6.4), bei vollen
  # Journalen. Erst dann die Journale: der Dienst kuerzer, dann der
  # Kernel -- dort stehen Abriss und Uhr des Geraets.
  for stufe in "5 20 5 15 voll" "5 20 5 15 kurz" "5 10 5 15 kurz" \
               "3 5 5 15 kurz" "3 5 3 7 kurz" "2 3 2 3 kurz"; do
    TON="$(ton_bauen $stufe)"
    [ "$(bytes "$TON")" -le "$GRENZE" ] && break
  done
  [ "$(bytes "$TON")" -le "$GRENZE" ] || TON="$(kappen "$TON")"
  MELDUNGEN=("$KURZ" "$REST" "$TON")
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

# Zwei oder drei (0.6.3). Die erste hoechstens 40 s, die weiteren bis
# FRIST. Geht eine nicht hinaus und liegt vorgemerkt (1), kommen die
# naechsten trotzdem dran -- sie werden ebenso vorgemerkt. Bei jeder
# anderen Rueckgabe ist die Zeit um, und es bleibt dabei.
senden "$BETREFF (1/$ANZAHL)" "${MELDUNGEN[0]}" 40; RC1=$?
RC_REST=124
case "$RC1" in
  0|1)
    RC_REST=0
    for ((i = 1; i < ANZAHL; i++)); do
      senden "$BETREFF ($((i + 1))/$ANZAHL)" "${MELDUNGEN[$i]}" "$FRIST"; rc=$?
      [ "$RC_REST" = 0 ] && RC_REST=$rc
      case "$rc" in 0|1) ;; *) break ;; esac
    done ;;
esac
if [ "$RC1" = 0 ] && [ "$RC_REST" = 0 ]; then
  gut "Systembericht geschickt ($ANZAHL Meldungen)"
elif [ "$RC1" = 0 ]; then
  warn "Systembericht zum Teil nicht geschickt: Kurzfassung ja, Einzelheiten $(grund "$RC_REST")"
else
  warn "Systembericht nicht geschickt: $(grund "$RC1")"
fi
exit 0
