# Muster und Helfer fuer die Ton-Zeilen aus dem Journal. (0.6.4)
#
# Wird eingelesen ("."), nicht gestartet:
#
#   systembericht.sh            . "$ORDNER/tonjournal.sh"
#   werkzeuge/ton_nachlese.sh   neben sich oder eine Ebene hoeher
#
# Hier steht nur, was beide brauchen: welche Zeilen vom Dienst und vom
# Kernel zum Ton gehoeren, welche nie hinausgehen, wie aus Adressen die
# Hubs davor werden, und wie gleiche Zeilen zu einer werden. Keine
# Befehle, die etwas tun; beim Einlesen wird nur festgelegt.

# Vom Dienst nur Zeilen zum Ton -- und nie eine, die einen Abschnitt
# zeigt: "[ 123]", "[   .] ... sammle |", "[   !] Notbremse". Dahinter
# steht Predigttext, wenn die Mitschrift im Protokoll eingeschaltet ist.
# Ebenso nie Zuschriften aus dem Saal und die Namen aus dem Manuskript.
TON_MUSTER='[Tt]onquelle|Aufseher|Tonstrom|ALSA|PortAudio|sounddevice|xrun|[Oo]verflow|[Uu]nderrun|Ger(ä|ae)t|Kanal|Abtastrate|Mikrofon|MIKROFON|Audio: '
# Nach der Klammer ein Leerzeichen: so steht der Abschnitt da ("[  12]
# 4.2s"), die Prozesskennung dagegen mit Doppelpunkt ("python[811]:").
# [|] und nicht \|: GNU grep -E liest \| als Alternative mit leerem
# Zweig, und der passt auf jede Zeile.
ABSCHNITT_ZEILE='\[ *([0-9]+|[.!])\] |sammle [|]|Nachricht aus dem Saal|Manuskript:'

# Vom Kernel zwei Sorten. Was nur von USB-Audio kommen kann
# (snd-usb-audio, die Uhr des Geraets) und was der xhci-Controller
# selbst meldet, immer -- "xhci_hcd <PCI-Adresse>:", nicht das "using
# xhci_hcd", mit dem sich jedes Geraet anmeldet. Die eingebaute
# Soundkarte (snd_hda_*) nicht: sie meldet sich bei jedem Start mit
# einem Dutzend Zeilen und ist nicht der Ton des Dienstes. Abriss,
# Reset und Fehler beim Lesen des Deskriptors dagegen nur fuer die
# USB-Adressen des Audiogeraets und der Hubs davor: sonst fluten
# Tastatur, Stick und Ladegeraet den Abschnitt.
TON_AUDIO_MUSTER='snd-usb-audio|snd_usb_audio|retire_capture_urb|cannot submit urb|usb_set_interface failed|cannot set freq|clock source'
TON_XHCI_MUSTER='xhci_hcd [0-9a-f:.]+: .*(ERROR|[Ee]rror|WARN|[Ff]ail|died|[Tt]imeout|[Hh]alt)'
# Hinter "usb <Adresse>: ", die Adressen setzt der Aufrufer davor.
TON_ABRISS_MUSTER='(USB disconnect|device descriptor read|reset [a-zA-Z-]+ USB device)'

mit_hubs() {  # Adressen auf stdin -> dazu die Hubs davor (1-4.2 -> 1-4), ohne Doppelte
  local a
  while IFS= read -r a; do
    [ -n "$a" ] || continue
    while :; do
      printf '%s\n' "$a"
      case "$a" in *.*) a="${a%.*}" ;; *) break ;; esac
    done
  done | sort -u
}

adressen_aus_journal() {  # $1 Kernel-Zeilen -> USB-Adressen aus Zeilen, die vom Ton kommen
  printf '%s\n' "$1" | grep -aE "$TON_AUDIO_MUSTER" \
    | grep -aoE '(usb|snd[-_]usb[-_]audio) [0-9]+-[0-9.]*[0-9]:' \
    | sed -E 's/^[^ ]+ //; s/:$//'
}

# Gleiche Zeilen zu einer (0.6.4). Auf stdin Journalzeilen, wie
# journalctl -o short-iso sie gibt, ohne den Rechnernamen:
#
#   2026-12-10T07:12:01+0100 kernel: usb 1-2: clock source 41 is not valid, cannot use
#   2026-12-10T07:12:15+0100 python[811]: Tonstrom tot ...
#
# Zeitstempel und Prozesskennung kommen weg; was dann gleich ist, wird
# EINE Zeile:
#
#   erste Zeit – letzte Zeit ×N Text
#
# in der Reihenfolge des ersten Auftretens. Die Zeiten ohne Zonenangabe
# (Ortszeit des Rechners); kam ein Text nur einmal oder immer in
# derselben Sekunde, steht die Zeit einmal da. Eine Zeile, die nicht mit
# einer Zeit beginnt -- etwa ein Hinweis "(...)" des Aufrufers --, bleibt
# wie sie ist an ihrem Platz.
#
# $1, wenn angegeben: so viele Zeichen Text hoechstens, dahinter " [...]".
# Gekuerzt wird HIER, nach dem Entfernen von Zeit und Kennung, und nicht
# vorher: sonst schnitte dieselbe Meldung mit python[812] an einer
# anderen Stelle ab als mit python[34974], und es blieben zwei Zeilen.
# Die Aufrufer geben die Zeilen darum ungekuerzt herein (nur ohne
# Farben und Steuerzeichen).
ton_zusammenfassen() {
  LC_ALL=C.UTF-8 awk -v max="${1:-0}" '
    function zeit(z) {
      sub(/[+-][0-9][0-9]:?[0-9][0-9]$/, "", z)
      return z
    }
    !/^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9:]+/ {
      reihe[++m] = "\001" $0
      next
    }
    {
      z = zeit($1)
      text = $0
      sub(/^[^ ]+ /, "", text)
      # "python[811]: " -> "python: ", nur die Kennung vorn
      if (match(text, /^[^ \[]+\[[0-9]+\]: /)) {
        kopf = substr(text, 1, RLENGTH)
        sub(/\[[0-9]+\]: $/, ": ", kopf)
        text = kopf substr(text, RLENGTH + 1)
      }
      if (max > 0 && length(text) > max)
        text = substr(text, 1, max) " [...]"
      if (!(text in anzahl)) {
        reihe[++m] = text
        erste[text] = z
      }
      anzahl[text]++
      letzte[text] = z
    }
    END {
      for (i = 1; i <= m; i++) {
        t = reihe[i]
        if (substr(t, 1, 1) == "\001") { print substr(t, 2); continue }
        if (erste[t] == letzte[t])
          printf "%s ×%d %s\n", erste[t], anzahl[t], t
        else
          printf "%s – %s ×%d %s\n", erste[t], letzte[t], anzahl[t], t
      }
    }'
}
