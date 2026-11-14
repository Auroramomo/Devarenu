#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ein Bericht, den man dem Betreuer schicken kann.

    python fehlerbericht.py            auf die Standardausgabe
    python fehlerbericht.py > b.txt    zum Anhaengen an eine Mail

ERLAUBNISLISTE, KEIN FILTER
---------------------------
Aufgenommen wird nur, was hier ausdruecklich steht. Der Unterschied
ist wesentlich: ein Filter muss alles kennen, was nicht hinein darf,
und wird beim naechsten neuen Feld zur Luecke. Eine Erlaubnisliste
faengt mit nichts an, und jedes Feld muss einzeln dazu.

WAS NIE HINEINKOMMT
-------------------
Mitschriften, Uebersetzungen, Zuschriften aus dem Saal,
Glossarinhalte, Namen aus dem Predigtmanuskript, WLAN-Name,
WLAN-Passwort, zustand.json im Ganzen.

Nichts davon wird eingesammelt und dann entfernt -- es wird gar nicht
erst geholt. Dazu kommt ein zweiter Riegel am Ende: der fertige Text
wird gegen die Muster der Segmentzeilen geprueft. Schlaegt er an, wird
die Zeile verworfen und vermerkt, DASS etwas entfernt wurde. Der Riegel
ist fuer den Tag gedacht, an dem jemand eine Quelle ergaenzt und nicht
daran denkt.

DAS JOURNAL NUR AB WARNSTUFE
----------------------------
Und das ist kein Geschmack: systemd legt alles, was auf stdout und
stderr geht, auf Stufe 6 (info) -- gemessen. Damit der Unterschied
ueberhaupt entsteht, stellt server.py seinen Warnungen "<4>" und
seinen Fehlern "<3>" voran. Die Segmentzeilen bekommen das NICHT.
Mitschrift kann so nicht auf Warnstufe erscheinen.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import config

# Der zweite Riegel: Zeilen, die Inhalt tragen KOENNTEN.
#
# Eine fuer jede Stelle, an der server.py je Text ins Protokoll
# geschrieben hat. Sie schreiben ihn heute nicht mehr -- schutz() haelt
# ihn zurueck --, aber der Riegel gilt dem Tag, an dem jemand eine
# Quelle ergaenzt und nicht daran denkt.
#
# Die Liste ist beim Bauen gewachsen: der Test hat die Zuschrift aus
# dem Saal durchgelassen, weil sie nicht wie ein Segment aussieht.
VERDAECHTIG = [
    # [  42] 3.4s Ton, STT 0.31s, gesamt 1.02s | Der Herr ist mein ...
    # [   .] 3.4s Ton, sammle | ...      [   !] Notbremse nach 4s | ...
    re.compile(r"\[\s*[0-9.!]+\]\s+.*\|"),
    # Nachricht aus dem Saal (de): ...
    re.compile(r"Nachricht aus dem Saal"),
    # Manuskript: ..., 12 Namen (Anna, Bert, ...), Stellen: ...
    re.compile(r"Manuskript:.*Namen\s*\("),
    # Eingemessen: ... -- enthaelt keinen Text, aber die Zeile hat
    # schon einmal einen Satz gefuehrt; lieber gefangen als vergessen.
    re.compile(r"Eingemessen:.*[A-Za-z]{20,}"),
    # Der Hash des Pult-Passworts. Er steht in zustand.json, und der
    # Bericht liest von dort nur benannte Felder -- er kaeme also gar
    # nicht hierher. Das Muster steht trotzdem da: ein Hash ist kein
    # Passwort, aber er laedt zum Durchprobieren ein, und die Regel
    # dieses Riegels ist "lieber gefangen als vergessen".
    re.compile(r"pbkdf2_sha256\$"),
]


def verdaechtig(zeile):
    return any(m.search(zeile) for m in VERDAECHTIG)


# Der alte Name, damit Tests und Aufrufer ihn weiter finden.
SEGMENTZEILE = VERDAECHTIG[0]


def _lauf(befehl, zeit=20):
    try:
        a = subprocess.run(befehl, capture_output=True, text=True,
                           timeout=zeit)
        return (a.stdout or "").strip()
    except Exception as e:
        return f"(nicht zu ermitteln: {type(e).__name__})"


def _abschnitt(titel, zeilen):
    if not zeilen:
        return ""
    return f"\n--- {titel} " + "-" * max(0, 58 - len(titel)) + "\n" \
        + "\n".join(zeilen) + "\n"


def _fassung():
    zeilen = [f"Fassung        {config.VERSION}"]
    stand = _lauf(["git", "-C", str(config.BASIS), "log", "-1",
                   "--format=%h %ad", "--date=short"])
    zeilen.append(f"Stand          {stand}")
    schmutzig = _lauf(["git", "-C", str(config.BASIS), "status",
                       "--porcelain", "--untracked-files=no"])
    zeilen.append("Ordner         "
                  + ("VERAENDERT" if schmutzig else "unveraendert"))
    return zeilen


def _system():
    zeilen = []
    try:
        for z in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if z.startswith("PRETTY_NAME="):
                zeilen.append("System         " + z.split("=", 1)[1].strip('"'))
    except OSError:
        pass
    zeilen.append("Kern           " + _lauf(["uname", "-r"]))
    zeilen.append("Python         " + sys.version.split()[0])
    karte = _lauf(["nvidia-smi", "--query-gpu=name,driver_version",
                   "--format=csv,noheader"])
    zeilen.append("Grafik         " + (karte.split("\n")[0] if karte
                                       else "keine NVIDIA erkannt"))
    # Seit 0.6.0: wie viel Arbeitsspeicher der Rechner hat. Nach dem
    # oom-kill in Rostock (12.11.2026) wusste das niemand.
    try:
        import speicherwacht
        s = speicherwacht.stand()
        zeilen.append(f"Arbeitsspeicher {s['gesamt_mb']} MB, Swap "
                      f"{s['swap_gesamt_mb']} MB")
    except Exception:
        pass
    return zeilen


def _systemcheck():
    try:
        import systemcheck
        befunde = systemcheck.pruefen()
    except Exception as e:
        return [f"(Systemcheck fehlgeschlagen: {type(e).__name__})"]
    if not befunde:
        return ["ohne Befund"]
    # Nur Kennung, Schwere und der feste Text -- keine gesammelten
    # Inhalte. Die Texte stehen in systemcheck.py und sind bekannt.
    return [f"{b.schwere:8} {b.kennung:22} {b.was}" for b in befunde]


def _pruefen_zusammen():
    """Nur die Zusammenzaehlung von pruefen.sh, nicht seine Ausgabe.

    Die ganze Ausgabe waere lang und enthielte Geraetenamen und
    Netzadressen. Die drei Zahlen sagen, ob es sich lohnt
    nachzusehen."""
    pfad = config.BASIS / "pruefen.sh"
    if not pfad.exists():
        return []
    aus = _lauf(["bash", str(pfad)], zeit=240)
    for z in aus.split("\n"):
        nackt = re.sub(r"\x1b\[[0-9;]*m", "", z).strip()
        if "in Ordnung" in nackt:
            return [nackt]
    return ["(pruefen.sh lieferte keine Zusammenzaehlung)"]


STAENDE = ("stand.json", "stand-online.json")


def juengerer_stand(ordner=None):
    """Der juengere von zwei Update-Staenden, oder {}.

    ZWEI DATEIEN, NICHT EINE. stand.json schreibt der Stick-Kern
    (stick_update.sh), stand-online.json schreibt aktualisierung.sh
    auf dem Netzweg und bei einer Ueberbrueckung.

    Diese Funktion steht hier und wird von server.py mitbenutzt --
    frueher stand sie zweimal da, und beim zweiten Mal war sie nicht
    mitgewachsen: der Fehlerbericht nahm seit 0.3.5 die juengere,
    das Pult las bis 0.3.7 nur stand.json und zeigte darum auf einem
    Rechner, der ueber das Netz aktualisiert wird, dauerhaft den
    letzten Stick-Versuch.

    Verglichen wird das Feld "zeit" (Format "%Y-%m-%d %H:%M:%S",
    beide Seiten schreiben es so und es sortiert sich als Text
    richtig). Fehlt es, gilt der Stand als der aeltere: eine Datei
    ohne Zeitstempel darf eine mit nicht verdraengen."""
    ordner = Path(ordner) if ordner else config.BASIS / "update"
    gefunden = []
    for name in STAENDE:
        try:
            d = json.loads((ordner / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict):
            gefunden.append((str(d.get("zeit", "")), name, d))
    return max(gefunden)[2] if gefunden else {}


def _update():
    ordner = config.BASIS / "update"
    for name in STAENDE:
        pfad = ordner / name
        if not pfad.exists():
            continue
        try:
            json.loads(pfad.read_text(encoding="utf-8"))
        except Exception:
            return [f"({name} unlesbar)"]
    d = juengerer_stand(ordner)
    if not d:
        return ["noch kein Update gelaufen"]
    # Ausdruecklich diese vier Felder, nicht die ganze Datei.
    return [f"{k:14} {d.get(k, '-')}"
            for k in ("was", "version", "vorher", "zeit") if k in d]


# Die Dienste, deren Warnungen in den Bericht duerfen. devarenu-llama seit
# 0.6.0: der Sprachmodell-Server, der seit 0.5.2 uebersetzt.
JOURNAL_DIENSTE = ("devarenu", "devarenu-llama", "dnsmasq", "devarenu-update")
JOURNAL_MINDESTENS_TAGE = 8


def journal_beginn(jetzt=None):
    """Ab wann das Journal gelesen wird: bis vor den letzten Sabbat.

    Bis 0.5.5 waren es "-2 days". Ein Bericht, der donnerstags im Fenster
    hinausgeht, kam damit nie bis zum Gottesdienst zurueck -- also genau
    nicht dorthin, wo es schiefging (Rostock, 31.10.2026).

    Gemeint ist der LETZTE Sabbat vor heute: der Samstag, der nicht heute
    ist, und davon der Freitag 0 Uhr, weil der Sabbat am Freitagabend
    beginnt. Mindestens aber JOURNAL_MINDESTENS_TAGE zurueck -- der
    fruehere der beiden Zeitpunkte gilt."""
    from datetime import timedelta
    jetzt = jetzt or datetime.now()
    heute = jetzt.replace(hour=0, minute=0, second=0, microsecond=0)
    zurueck = (heute.weekday() - 5) % 7 or 7     # Sa = 5
    freitag = heute - timedelta(days=zurueck + 1)
    return min(freitag, jetzt - timedelta(days=JOURNAL_MINDESTENS_TAGE))


def _journal(jetzt=None):
    """Nur ab Warnstufe, nur diese Dienste, bis vor den letzten Sabbat."""
    seit = journal_beginn(jetzt).strftime("%Y-%m-%d %H:%M:%S")
    zeilen = []
    for dienst in JOURNAL_DIENSTE:
        aus = _lauf(["journalctl", "-u", dienst, "-p", "warning",
                     "--since", seit, "--no-pager", "-n", "40"], zeit=30)
        if not aus or "No entries" in aus or "-- Keine" in aus:
            continue
        zeilen.append(f"[{dienst}]")
        zeilen += ["  " + z for z in aus.split("\n")[-40:]]
    return zeilen or [f"keine Warnungen oder Fehler seit {seit}"]


def _speicher():
    """Wie voll der Arbeitsspeicher in den letzten Tagen wurde (0.6.0).

    Der Zeitraum der Grafikkarte, eine Zeile je Tag: der knappste
    Augenblick, mit den groessten Prozessen in diesem Augenblick --
    Name und Groesse, keine Befehlszeilen. Darunter der Stand von
    jetzt."""
    try:
        import speicherwacht
        zeilen = speicherwacht.zeilen(7) or ["(noch nichts gemessen)"]
        zeilen.append("Jetzt:")
        zeilen += ["  " + z for z in speicherwacht.stand_als_zeilen(
            speicherwacht.einmal(schreiben=False))]
    except Exception:
        return ["(nicht verfuegbar)"]
    return zeilen


def _grafik():
    """Wie voll die Karte in den letzten Tagen wurde.

    Steht hier, weil es die Frage beantwortet, die der Betreuer sonst
    raten muss: reicht die Karte noch? Darin steht nichts ueber
    Menschen, sondern ueber eine Grafikkarte."""
    try:
        import grafikwacht
        zeilen = grafikwacht.zeilen(7)
    except Exception:
        return ["(nicht verfuegbar)"]
    return zeilen or ["(noch nichts gemessen)"]


def _rueckmeldung():
    """Zwei Zahlen je Sprache und Tag. Keine Adresse, keine Uhrzeit."""
    try:
        import rueckmeldung
        zeilen = rueckmeldung.zeilen()[-14:]
    except Exception:
        return ["(nicht verfuegbar)"]
    if not zeilen:
        return ["(noch keine)"]
    return ["Datum;Sprache;verstaendlich;schwer"] + zeilen


def bauen(anlass_zeilen=None, mit_pruefen=True):
    """Der Bericht als Text.

    anlass_zeilen: was den Bericht ausgeloest hat, etwa der Speicherstand
    vor einem oom-kill oder der gescheiterte Schritt der Startkette
    (0.6.0). Feste Texte des Servers und Zahlen, keine Inhalte; der
    Riegel unten laeuft auch ueber sie.

    mit_pruefen=False laesst pruefen.sh weg (es dauert Minuten). Bis
    0.5.5 tauschten die Aufrufer dafuer _pruefen_zusammen im Modul aus --
    zwei gleichzeitige Abrufe im Server sahen dann den Tausch des
    anderen."""
    jetzt = datetime.now().strftime("%d.%m.%Y %H:%M")
    kopf = [
        "Devarenu -- Fehlerbericht",
        "=" * 62,
        f"Erstellt       {jetzt}",
        "",
        "Dieser Bericht enthaelt nur technische Angaben. Keine",
        "Mitschriften, keine Uebersetzungen, keine Zuschriften aus dem",
        "Saal, keine Namen aus dem Manuskript, kein WLAN-Passwort.",
    ]
    teile = [
        _abschnitt("Anlass", list(anlass_zeilen or [])),
        _abschnitt("Fassung", _fassung()),
        _abschnitt("Rechner", _system()),
        _abschnitt("Systemcheck", _systemcheck()),
        _abschnitt("Durchsicht (pruefen.sh)",
                   _pruefen_zusammen() if mit_pruefen
                   else ["(uebersprungen, siehe pruefen.sh)"]),
        _abschnitt("Letztes Update", _update()),
        _abschnitt("Grafikkarte", _grafik()),
        _abschnitt("Arbeitsspeicher", _speicher()),
        _abschnitt("Rueckmeldung der Zuhoerer", _rueckmeldung()),
        _abschnitt("Meldungen ab Warnstufe", _journal()),
    ]
    text = "\n".join(kopf) + "\n" + "".join(teile)

    # Der zweite Riegel. Er soll nie anschlagen -- wenn doch, ist eine
    # Quelle dazugekommen, die jemand nicht bedacht hat.
    behalten, entfernt = [], 0
    for z in text.split("\n"):
        if verdaechtig(z):
            entfernt += 1
            continue
        behalten.append(z)
    if entfernt:
        behalten.append("")
        behalten.append(f"HINWEIS: {entfernt} Zeile(n) wurden entfernt, "
                        f"weil sie wie Mitschrift aussahen.")
    return "\n".join(behalten) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--schnell", action="store_true",
                   help="ohne pruefen.sh, das dauert am laengsten")
    a = p.parse_args()
    sys.stdout.write(bauen(mit_pruefen=not a.schnell))
    return 0


if __name__ == "__main__":
    sys.exit(main())
