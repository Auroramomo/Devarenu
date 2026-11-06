#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Whisper auf die Grafikkarte bringen, mit Wiederholung (0.5.4).

ANLASS

Rostock, 31.10. und 06.11.2026: beim Kaltstart fiel Whisper auf die CPU
("CUDA failed with error no CUDA-capable device is detected"), die
Uebersetzung kam viel zu spaet. Bis 0.5.3 versuchte der Server die Karte
genau EINMAL; der Grund stand nur als gewoehnliche Zeile im Journal.

Seit 0.5.4:

  * Scheitert die Karte (Laden oder Probe), wird es bis zu dreimal
    wiederholt, je 15 Sekunden Abstand (config.WHISPER_KARTE_*), jeder
    Grund als Warnung im Journal. Erst danach die CPU.
  * Ein gescheiterter Versuch gibt sein Modell frei (freigeben):
    unload_model, dann die letzte Referenz weg. Was bleibt, ist der
    CUDA-Kontext des Prozesses -- den legt der erste Versuch an, und er
    lebt bis zum Prozessende. Gemessen: siehe AENDERUNGEN.md, 0.5.4.

GRENZE, GEMESSEN: Hat CUDA in diesem Prozess einmal "kein Geraet"
gesagt, bleibt es dabei, auch wenn die Karte danach bereit ist. Die
Wiederholung hilft also bei voruebergehenden Fehlern AUF der Karte
(Speicher, Bibliotheken), nicht beim Rostocker Fall. Gegen den steht
cuda_abwarten.py VOR dem Start in der Unit. Bleibt es trotzdem beim
Rueckfall, fragt karte_im_neuen_prozess(), ob ein frischer Prozess die
Karte sieht -- dann hilft ein Neustart des Dienstes, und das Pult sagt
es.

KEINE WIEDERHOLUNG, WENN DIE KARTE ABSICHTLICH FEHLT

CUDA_VISIBLE_DEVICES leer heisst: hier soll keine Karte benutzt werden.
So laufen die Pruefstaende, damit sie die Karte des Entwicklers nicht
belegen. Dort waere jede Wiederholung 45 Sekunden Warten auf etwas, das
nicht kommen soll. Ein Gemeinderechner setzt die Variable nie.
"""

import gc
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import config

HIER = Path(__file__).resolve().parent


def _zahl(name, vorgabe):
    try:
        return float(os.environ.get(name, "") or vorgabe)
    except ValueError:
        return float(vorgabe)


def weitere_versuche():
    return int(getattr(config, "WHISPER_KARTE_VERSUCHE", 3))


def abstand_s():
    # Fuer Pruefstaende verkuerzbar.
    return _zahl("DEVARENU_WHISPER_ABSTAND",
                 getattr(config, "WHISPER_KARTE_ABSTAND_S", 15))


def karte_ausgeblendet():
    """CUDA_VISIBLE_DEVICES gesetzt und leer: absichtlich ohne Karte."""
    return os.environ.get("CUDA_VISIBLE_DEVICES", None) == ""


# Pfade fallen weg: sie verraten Benutzernamen und Ordner, und am Pult
# hilft ".../Devarenu/.venv/lib/python3.14/site-packages/..." niemandem.
_PFAD = re.compile(r"(?:[A-Za-z]:)?(?:[~.]?/[^\s/:'\"]+)+/?|\S+\\\S+")


def grund_kuerzen(text, hoechstens=140):
    """Ein Grund fuer Pult und Journal: eine Zeile, ohne Pfade,
    hoechstens etwa 140 Zeichen."""
    t = " ".join(str(text or "").split())
    t = _PFAD.sub("…", t)
    t = re.sub(r"(…\s*)+", "… ", t).strip()
    if len(t) > hoechstens:
        t = t[:hoechstens].rsplit(" ", 1)[0].rstrip(" ,;:") + " …"
    return t or "unbekannt"


def freigeben(modell):
    """Gibt den Speicher eines Modells frei, das nicht gebraucht wird.

    Erst ausdruecklich entladen (ctranslate2: unload_model), dann die
    letzte Referenz weg. Auf das Aufraeumen von Python allein zu warten
    hiesse: der Grafikspeicher bleibt belegt, bis irgendwann ein gc
    vorbeikommt -- und der naechste Versuch 15 s spaeter scheitert dann
    an genau dem Speicher, den der vorige liegen liess."""
    if modell is None:
        return
    innen = getattr(modell, "model", None)
    entladen = getattr(innen, "unload_model", None)
    if callable(entladen):
        try:
            entladen()
        except Exception:
            pass
    del innen, entladen, modell
    gc.collect()


def einmal_versuchen(laden, probe, geraet, rechenart):
    """(modell, "") wenn es rechnet, sonst (None, grund).

    Ein Modell, das laedt, aber die Probe nicht besteht, wird hier
    freigegeben -- es kommt nie beim Aufrufer an."""
    try:
        modell = laden(geraet, rechenart)
    except Exception as e:
        return None, str(e)
    geht, fehler = probe(modell)
    if geht:
        return modell, ""
    freigeben(modell)
    del modell
    gc.collect()
    return None, fehler


def mit_wiederholung(laden, probe, geraet, rechenart, melden=print,
                     schlafen=time.sleep, versuche=None, abstand=None):
    """Die Karte, bis zu (1 + versuche) Mal. (modell, gruende).

    modell ist None, wenn kein Versuch gelang; gruende enthaelt dann je
    Versuch einen gekuerzten Grund. melden bekommt jede gescheiterte
    Runde als eine Zeile."""
    versuche = weitere_versuche() if versuche is None else versuche
    abstand = abstand_s() if abstand is None else abstand
    gruende = []
    for n in range(1, versuche + 2):
        modell, grund = einmal_versuchen(laden, probe, geraet, rechenart)
        if modell is not None:
            return modell, gruende
        gruende.append(grund_kuerzen(grund))
        weiter = n <= versuche
        melden(f"Whisper auf {geraet}, Versuch {n} von {versuche + 1} "
               f"gescheitert: {gruende[-1]}"
               + (f" -- naechster in {abstand:.0f} s" if weiter else ""))
        if weiter:
            schlafen(abstand)
    return None, gruende


def karte_im_neuen_prozess(frist=60):
    """Sieht ein FRISCHER Prozess eine CUDA-Karte? True, False oder None
    (unbekannt). Dieselbe Pruefung wie cuda_abwarten.py vor dem Start.

    True nach einem Rueckfall heisst: der Fehlschlag klebt an diesem
    Prozess, die Karte selbst ist inzwischen bereit -- ein Neustart des
    Dienstes holt sie."""
    try:
        a = subprocess.run([sys.executable, str(HIER / "cuda_abwarten.py"),
                            "--zaehlen"], capture_output=True, text=True,
                           timeout=frist)
        return int(a.stdout.strip().splitlines()[-1]) >= 1
    except Exception:
        return None
