#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Schreibt mit, wie voll der Arbeitsspeicher im Betrieb wird. (0.6.0)

    python speicherwacht.py --jetzt      einmal nachsehen, nichts schreiben

WOFUER

Rostock, 12.11.2026, 22:07:44: devarenu.service "Failed with result
'oom-kill'", eine Viertelstunde nach einem Neustart. Der Arbeitsspeicher
war voll, nicht die Grafikkarte -- und niemand konnte danach sagen, wie
viel der Rechner hat, wer ihn gefuellt hatte und wie schnell. Im
Fehlerbericht stand die Grafikkarte der letzten Tage (grafikwacht.py),
ueber den Arbeitsspeicher kein Wort.

WAS GEMESSEN WIRD

Alle 30 Sekunden, solange der Dienst laeuft (nicht nur waehrend der
Uebersetzung: der Speicher fuellt sich auch in einer Pause):

    /proc/meminfo    gesamt, verfuegbar, Swap gesamt und belegt
    /proc/*/status   die groessten Prozesse -- NUR Name und Groesse

"Name" ist der Kurzname des Programms ("llama-server", "python",
"firefox"), wie ihn der Kern fuehrt. KEINE Befehlszeilen: darin stehen
Pfade, und in Pfaden stehen Benutzernamen. Mehrere Prozesse desselben
Namens werden zusammengezaehlt.

ZWEI DATEIEN

    ergebnisse/speicher.csv        eine Zeile je Tag: der knappste
                                   Augenblick des Tages, mit den
                                   groessten Prozessen in diesem
                                   Augenblick. Fuer den Fehlerbericht.
    update/speicher-zuletzt.json   der Stand von eben, alle 30 s
                                   ueberschrieben. Nach einem oom-kill
                                   liegt hier, wie es hoechstens 30 s
                                   davor aussah -- der Server legt ihn
                                   beim naechsten Start in den Bericht.

WAS NICHT PASSIERT

Eine Messung, die scheitert, faellt still aus. Sie ist eine Auskunft,
kein Betriebsteil. In keiner der beiden Dateien steht etwas ueber
Menschen.
"""

import csv
import json
import os
import threading
import time
from datetime import date
from pathlib import Path

import config

DATEI = config.ERGEBNIS_ORDNER / "speicher.csv"
ZULETZT = config.BASIS / "update" / "speicher-zuletzt.json"
SPALTEN = ["datum", "gesamt_mb", "verfuegbar_min_mb", "swap_gesamt_mb",
           "swap_belegt_hoechst_mb", "groesste", "um", "messungen"]
TAKT = 30.0
# So viele Prozessnamen stehen in einer Zeile.
GROESSTE = 5

# WAS DER BETRIEB BRAUCHT (MB Arbeitsspeicher). Gemessen am 13. und
# 14.11.2026 auf dem Entwicklungsrechner, Build b11962, gemma4 12b,
# Whisper large-v3-turbo, vier Zielsprachen mit Stimme, sechs Hoerer,
# Aufnahme und Testprotokoll (Zahlen und Verlauf: AENDERUNGEN.md, 0.6.0):
#
#   llama-server   2,2 GB nach 45 min, flach -- mit "--cache-ram 0".
#                  OHNE den Schalter (bis 0.5.5) 10,3 GB nach zwei
#                  Minuten: llama-server legt die Zwischenstaende der
#                  Anfragen im Arbeitsspeicher ab, bis 8192 MiB.
#   devarenu       1,3 GB nach dem Laden, 2,2 GB nach zehn Minuten,
#                  2,5 GB nach 45 Minuten, zuletzt fast flach (30 MB in
#                  25 Minuten). Whisper auf der CPU (Rueckfall): 2,8 GB.
#   Desktop        Plasma mit dem Pult im Browser. NICHT gemessen (der
#                  Entwicklungsrechner ist dafuer kein Massstab),
#                  geschaetzt.
#   Kern           Kern, Treiber, Dateipuffer. Geschaetzt.
#
# Die einzige Stelle fuer diese Zahlen: Systemcheck, pruefen.sh und das
# Pult fragen hier.
BEDARF_MB = (("llama-server", 2300), ("devarenu", 3000),
             ("Desktop mit Pult", 2000), ("Kern", 700))
NOETIG_MB = sum(mb for _name, mb in BEDARF_MB)

_schloss = threading.Lock()
_tage = {}
_faden = None
_aus = threading.Event()
_vom_letzten_lauf = None


# ------------------------------------------------------- Ablesen

def _meminfo(pfad="/proc/meminfo"):
    werte = {}
    with open(pfad, encoding="ascii", errors="replace") as f:
        for zeile in f:
            name, _, rest = zeile.partition(":")
            teile = rest.split()
            if teile and teile[0].isdigit():
                werte[name] = int(teile[0])          # kB
    return werte


def _kern_toetungen(proc="/proc"):
    """Wie oft der Kern seit dem Hochfahren einen Prozess getoetet hat,
    weil der Speicher voll war (/proc/vmstat, oom_kill). None, wenn es
    dort nicht steht.

    Der zweite Beleg neben dem, was systemd ueber das Ende des Dienstes
    sagt (dienst_ende.py): steigt die Zahl zwischen dem letzten Stand
    und dem naechsten Start, hat der Kern dazwischen getoetet -- wen
    auch immer."""
    try:
        with open(f"{proc}/vmstat", encoding="ascii", errors="replace") as f:
            for zeile in f:
                if zeile.startswith("oom_kill "):
                    return int(zeile.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return None


def _hochgefahren(proc="/proc"):
    """Wann der Rechner hochgefahren ist, auf die Minute (aus btime).
    Damit sich zwei Staende demselben Lauf des Rechners zuordnen
    lassen: der Zaehler der Toetungen beginnt bei jedem Hochfahren neu."""
    try:
        with open(f"{proc}/stat", encoding="ascii", errors="replace") as f:
            for zeile in f:
                if zeile.startswith("btime "):
                    return time.strftime("%Y-%m-%d %H:%M",
                                         time.localtime(int(zeile.split()[1])))
    except (OSError, ValueError, IndexError):
        pass
    return ""


def kern_hat_getoetet(vorher, jetzt):
    """Hat der Kern zwischen zwei Staenden wegen Speichermangel
    getoetet? True, False oder None (laesst sich nicht sagen: anderer
    Lauf des Rechners, oder der Zaehler fehlt)."""
    if not vorher or not jetzt:
        return None
    a, b = vorher.get("kern_toetungen"), jetzt.get("kern_toetungen")
    if a is None or b is None or not vorher.get("hochgefahren") \
            or vorher.get("hochgefahren") != jetzt.get("hochgefahren"):
        return None
    return b > a


def groesste_prozesse(anzahl=GROESSTE, proc="/proc"):
    """[(name, mb), ...] -- die groessten Prozesse, nach Namen
    zusammengezaehlt. Nur der Kurzname aus /proc/PID/status, nie die
    Befehlszeile."""
    summe = {}
    try:
        eintraege = os.listdir(proc)
    except OSError:
        return []
    for pid in eintraege:
        if not pid.isdigit():
            continue
        name, rss = "", 0
        try:
            with open(f"{proc}/{pid}/status", encoding="utf-8",
                      errors="replace") as f:
                for zeile in f:
                    if zeile.startswith("Name:"):
                        name = zeile[5:].strip()
                    elif zeile.startswith("VmRSS:"):
                        rss = int(zeile.split()[1])
                        break
        except (OSError, ValueError, IndexError):
            continue                    # der Prozess ist eben gegangen
        if name and rss:
            summe[name] = summe.get(name, 0) + rss
    reihe = sorted(summe.items(), key=lambda x: -x[1])[:anzahl]
    return [(name, kb // 1024) for name, kb in reihe]


def stand(proc="/proc"):
    """Der Speicher JETZT, oder None, wenn er sich nicht ablesen laesst.

    verfuegbar_mb ist MemAvailable: was der Kern hergeben kann, ohne
    auszulagern -- nicht MemFree, das auf jedem Linux nach einer Stunde
    fast null ist und nichts heisst."""
    try:
        m = _meminfo(f"{proc}/meminfo")
        gesamt = m["MemTotal"] // 1024
    except (OSError, KeyError):
        return None
    swap_gesamt = m.get("SwapTotal", 0) // 1024
    return {
        "zeit": time.strftime("%Y-%m-%d %H:%M:%S"),
        "hochgefahren": _hochgefahren(proc),
        "kern_toetungen": _kern_toetungen(proc),
        "gesamt_mb": gesamt,
        "verfuegbar_mb": m.get("MemAvailable", m.get("MemFree", 0)) // 1024,
        "swap_gesamt_mb": swap_gesamt,
        "swap_belegt_mb": max(0, swap_gesamt - m.get("SwapFree", 0) // 1024),
        "groesste": groesste_prozesse(proc=proc),
    }


def groesste_als_text(groesste):
    """ "llama-server 9840, python 2010, kwin_wayland 310" (MB)."""
    return ", ".join(f"{name} {mb}" for name, mb in groesste or [])


def stand_als_zeilen(s):
    """Der Stand als Textzeilen -- fuer Bericht, Systemcheck, --jetzt."""
    if not s:
        return ["(nicht ablesbar)"]
    swap = (f"Swap {s['swap_belegt_mb']} von {s['swap_gesamt_mb']} MB belegt"
            if s["swap_gesamt_mb"] else "kein Swap")
    return [f"{s.get('zeit', '')}  Arbeitsspeicher {s['gesamt_mb']} MB, "
            f"verfuegbar {s['verfuegbar_mb']} MB, {swap}".strip(),
            f"Groesste Prozesse (MB): "
            f"{groesste_als_text(s.get('groesste')) or '(keine Auskunft)'}"]


# ------------------------------------------------------- Die Tage

def _laden():
    if _tage or not DATEI.exists():
        return
    try:
        with open(DATEI, encoding="utf-8", newline="") as f:
            for z in csv.DictReader(f, delimiter=";"):
                _tage[z["datum"]] = {
                    "gesamt_mb": int(z["gesamt_mb"] or 0),
                    "verfuegbar_min_mb": int(z["verfuegbar_min_mb"] or 0),
                    "swap_gesamt_mb": int(z["swap_gesamt_mb"] or 0),
                    "swap_belegt_hoechst_mb":
                        int(z["swap_belegt_hoechst_mb"] or 0),
                    "groesste": z.get("groesste") or "",
                    "um": z.get("um") or "",
                    "messungen": int(z["messungen"] or 0)}
    except Exception:
        _tage.clear()


def _speichern():
    try:
        DATEI.parent.mkdir(parents=True, exist_ok=True)
        with open(DATEI, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";", lineterminator="\n")
            w.writerow(SPALTEN)
            for tag, d in sorted(_tage.items()):
                w.writerow([tag] + [d[s] for s in SPALTEN[1:]])
    except OSError:
        pass


def _zuletzt_schreiben(s):
    """Daneben schreiben, dann umbenennen: nach einem oom-kill mitten im
    Schreiben soll hier nie eine halbe Datei liegen."""
    try:
        ZULETZT.parent.mkdir(parents=True, exist_ok=True)
        neben = ZULETZT.with_name(ZULETZT.name + ".neu")
        neben.write_text(json.dumps(s, ensure_ascii=False) + "\n",
                         encoding="utf-8")
        os.replace(neben, ZULETZT)
    except OSError:
        pass


def zuletzt_lesen():
    """Der Stand aus update/speicher-zuletzt.json, oder None."""
    try:
        s = json.loads(ZULETZT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(s, dict) or "gesamt_mb" not in s:
        return None
    s["groesste"] = [tuple(x) for x in s.get("groesste") or []
                     if isinstance(x, (list, tuple)) and len(x) == 2]
    return s


def einmal(schreiben=True, proc="/proc"):
    """Eine Messung. Gibt den Stand zurueck."""
    s = stand(proc)
    if s is None:
        return None
    if not schreiben:
        return s
    _zuletzt_schreiben(s)
    tag = date.today().isoformat()
    with _schloss:
        _laden()
        d = _tage.setdefault(tag, {
            "gesamt_mb": s["gesamt_mb"], "verfuegbar_min_mb": None,
            "swap_gesamt_mb": s["swap_gesamt_mb"],
            "swap_belegt_hoechst_mb": 0, "groesste": "", "um": "",
            "messungen": 0})
        d["gesamt_mb"] = s["gesamt_mb"]
        d["swap_gesamt_mb"] = s["swap_gesamt_mb"]
        d["swap_belegt_hoechst_mb"] = max(d["swap_belegt_hoechst_mb"],
                                          s["swap_belegt_mb"])
        # Der knappste Augenblick des Tages, mit denen, die ihn
        # ausgemacht haben.
        if d["verfuegbar_min_mb"] is None \
                or s["verfuegbar_mb"] < d["verfuegbar_min_mb"]:
            d["verfuegbar_min_mb"] = s["verfuegbar_mb"]
            d["groesste"] = groesste_als_text(s["groesste"])
            d["um"] = s["zeit"][11:16]
        d["messungen"] += 1
        _speichern()
    return s


def _schleife():
    while not _aus.wait(TAKT):
        try:
            einmal()
        except Exception:
            pass        # eine Messung, die stirbt, nimmt nichts mit


def anwerfen():
    """Startet den Faden und misst gleich einmal.

    Vorher wird beiseitegelegt, was vom letzten Lauf des Dienstes in
    update/speicher-zuletzt.json steht (stand_vom_letzten_lauf): die
    erste Messung ueberschreibt die Datei."""
    global _faden, _vom_letzten_lauf
    if _faden is not None:
        return
    _vom_letzten_lauf = zuletzt_lesen()
    if stand() is None:
        return                      # kein /proc: still weglassen
    _aus.clear()
    try:
        einmal()
    except Exception:
        pass
    _faden = threading.Thread(target=_schleife, daemon=True)
    _faden.start()


def anhalten():
    _aus.set()


def stand_vom_letzten_lauf():
    """Der letzte Stand, den der VORIGE Lauf des Dienstes geschrieben
    hat -- hoechstens 30 s vor seinem Ende. None, wenn es keinen gibt
    oder anwerfen() noch nicht lief."""
    return _vom_letzten_lauf


def heute():
    """Die Zeile von heute fuers Pult, oder None."""
    with _schloss:
        _laden()
        d = _tage.get(date.today().isoformat())
        if not d or d["verfuegbar_min_mb"] is None:
            return None
        return {"gesamt_mb": d["gesamt_mb"],
                "verfuegbar_min_mb": d["verfuegbar_min_mb"],
                "um": d["um"],
                "swap_gesamt_mb": d["swap_gesamt_mb"],
                "swap_belegt_hoechst_mb": d["swap_belegt_hoechst_mb"],
                "reicht": d["gesamt_mb"] >= NOETIG_MB,
                "noetig_mb": NOETIG_MB}


def urteil(s):
    """(stufe, text, text_en) ueber einen Stand: "ok" oder "knapp".

    Knapp heisst: der Rechner hat weniger Arbeitsspeicher, als der
    Betrieb nach der Messung braucht (NOETIG_MB). Das ist eine Aussage
    ueber den RECHNER, nicht ueber den Augenblick -- wie voll er gerade
    ist, steht in der Tageszeile."""
    if not s:
        return "ok", "", ""
    swap = (f"{s['swap_gesamt_mb']} MB Swap" if s["swap_gesamt_mb"]
            else "kein Swap")
    swap_en = (f"{s['swap_gesamt_mb']} MB swap" if s["swap_gesamt_mb"]
               else "no swap")
    if s["gesamt_mb"] >= NOETIG_MB:
        return ("ok",
                f"{s['gesamt_mb']} MB Arbeitsspeicher, {swap} -- der "
                f"Betrieb braucht rund {NOETIG_MB} MB",
                f"{s['gesamt_mb']} MB of memory, {swap_en} -- operation "
                f"needs about {NOETIG_MB} MB")
    return ("knapp",
            f"Der Rechner hat {s['gesamt_mb']} MB Arbeitsspeicher "
            f"({swap}). Der Betrieb braucht rund {NOETIG_MB} MB "
            f"({bedarf_als_text()}). Wird der Speicher voll, beendet der "
            f"Kern den Dienst mitten im Gottesdienst.",
            f"This computer has {s['gesamt_mb']} MB of memory ({swap_en}). "
            f"Operation needs about {NOETIG_MB} MB. When memory runs out, "
            f"the kernel kills the service in the middle of the service.")


def bedarf_als_text():
    return ", ".join(f"{name} {mb}" for name, mb in BEDARF_MB)


def zeilen(hoechstens=7):
    """Die letzten Tage als Textzeilen -- fuer den Fehlerbericht."""
    with _schloss:
        _laden()
        tage = sorted(_tage.items())[-hoechstens:]
    aus = []
    for tag, d in tage:
        swap = (f"Swap bis {d['swap_belegt_hoechst_mb']} von "
                f"{d['swap_gesamt_mb']} MB"
                if d["swap_gesamt_mb"] else "kein Swap")
        aus.append(
            f"{tag}  am knappsten {d['um']}: {d['verfuegbar_min_mb']} von "
            f"{d['gesamt_mb']} MB verfuegbar, {swap} | {d['groesste']}")
    return aus


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--jetzt", action="store_true",
                   help="einmal nachsehen, nichts schreiben")
    p.add_argument("--pruefen", action="store_true",
                   help="fuer pruefen.sh: Zeilen der Form OK|Text")
    a = p.parse_args()
    jetzt = einmal(schreiben=False)
    if a.pruefen:
        if jetzt is None:
            print("WARN|Der Arbeitsspeicher laesst sich nicht ablesen.")
        else:
            stufe, text, _en = urteil(jetzt)
            print(("OK|" if stufe == "ok" else "WARN|") + text)
            print(f"|jetzt verfuegbar {jetzt['verfuegbar_mb']} MB"
                  + (f", Swap belegt {jetzt['swap_belegt_mb']} MB"
                     if jetzt["swap_gesamt_mb"] else ""))
            print("|Groesste Prozesse (MB): "
                  + (groesste_als_text(jetzt["groesste"]) or "-"))
            for z in zeilen(3):
                print("|" + z)
    else:
        for z in stand_als_zeilen(jetzt):
            print(z)
