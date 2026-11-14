#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Schreibt auf, wie der Dienst geendet hat. (0.6.0)

Steht als ExecStopPost=- in devarenu.service. systemd ruft es nach JEDEM
Ende des Dienstes und gibt ihm mit, was es selbst weiss:

    SERVICE_RESULT   success, exit-code, signal, timeout, oom-kill, ...
    EXIT_CODE        exited, killed, dumped
    EXIT_STATUS      die Rueckgabe oder der Name des Signals

Das landet als eine Zeile JSON in update/dienst-ende. Der Server liest
die Datei beim naechsten Start (server.py, bericht_beim_start) und
loescht sie.

WOFUER

Rostock, 12.11.2026, 22:07:44: "Failed with result 'oom-kill'". Das
stand im Journal, und nur dort -- der Dienst selbst konnte es beim
naechsten Start nicht wissen. Er sah nur die liegengebliebene Marke und
schrieb "nicht sauber beendet", denselben Satz wie nach einem
Stromausfall. Jetzt steht der Grund im Bericht: Anlass "speicher" nach
einem oom-kill, mit dem Speicherstand von hoechstens 30 s davor
(speicherwacht.py).

Nur Standardbibliothek, endet immer mit 0, schreibt nichts ausser
dieser einen Datei. Der Ordner laesst sich fuer Pruefstaende mit
DEVARENU_ENDE_ORDNER umlenken.
"""

import json
import os
import sys
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
DATEI = "dienst-ende"
# Was systemd in SERVICE_RESULT schreibt (systemd.exec(5)). Etwas anderes
# wird nicht uebernommen: die Datei soll nichts enthalten, was nicht von
# systemd stammt.
ERGEBNISSE = ("success", "protocol", "timeout", "exit-code", "signal",
              "core-dump", "watchdog", "start-limit-hit", "resources",
              "oom-kill")


def ordner():
    return Path(os.environ.get("DEVARENU_ENDE_ORDNER") or HIER / "update")


def _kurz(wert, hoechstens=24):
    return "".join(z for z in str(wert or "")[:hoechstens]
                   if z.isalnum() or z in "-_")


def schreiben(umgebung=None):
    u = os.environ if umgebung is None else umgebung
    ergebnis = u.get("SERVICE_RESULT", "")
    ende = {"zeit": time.strftime("%Y-%m-%d %H:%M:%S"),
            "ergebnis": ergebnis if ergebnis in ERGEBNISSE else "",
            "ausgang": _kurz(u.get("EXIT_CODE")),
            "status": _kurz(u.get("EXIT_STATUS"))}
    ziel = ordner() / DATEI
    ziel.parent.mkdir(parents=True, exist_ok=True)
    neben = ziel.with_name(ziel.name + ".neu")
    neben.write_text(json.dumps(ende) + "\n", encoding="utf-8")
    os.replace(neben, ziel)
    return ende


def lesen_und_loeschen(wo=None):
    """Was beim letzten Ende geschrieben wurde, oder None. Die Datei ist
    danach weg: sie gilt fuer genau ein Ende."""
    ziel = Path(wo) / DATEI if wo else ordner() / DATEI
    try:
        ende = json.loads(ziel.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ende = None
    try:
        ziel.unlink(missing_ok=True)
    except OSError:
        pass
    return ende if isinstance(ende, dict) else None


def als_zeile(ende):
    """ "oom-kill (killed, KILL) um 2026-11-12 22:07:44" """
    if not ende:
        return ""
    wie = ", ".join(x for x in (ende.get("ausgang"), ende.get("status")) if x)
    return (f"{ende.get('ergebnis') or 'unbekannt'}"
            + (f" ({wie})" if wie else "")
            + (f" um {ende['zeit']}" if ende.get("zeit") else ""))


if __name__ == "__main__":
    try:
        e = schreiben()
        print(f"dienst_ende: {als_zeile(e)}", flush=True)
    except Exception as f:              # noqa: BLE001 -- nie den Stopp stoeren
        print(f"dienst_ende: nicht geschrieben ({type(f).__name__})",
              flush=True)
    sys.exit(0)
