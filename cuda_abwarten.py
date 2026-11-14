#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wartet vor dem Start eines Dienstes, bis CUDA ein Geraet meldet (0.5.4).

    cuda_abwarten.py llama <pfad/zu/llama-server>   (devarenu-llama.service)
    cuda_abwarten.py whisper                        (devarenu.service)

Steht als ExecStartPre=- in beiden Units und endet IMMER mit 0: es
verzoegert den Start, verhindert ihn aber nie.

ANLASS (Rostock, Journal vom 06.11.2026, ebenso 31.10.)

  09:13:05.3  nvidia, nvidia_uvm, nvidia_drm geladen
  09:13:07.9  devarenu-llama startet
  09:13:08.3  "ggml_cuda_init: failed to initialize CUDA: no CUDA-capable
              device is detected" -- llama-server laeuft still auf der CPU
  09:13:11.5  devarenu startet, Whisper: "CUDA failed with error no
              CUDA-capable device is detected" -> CPU-Rueckfall

Spaeter, ohne Aenderung am System, beide Dienste neu gestartet: beide
auf der Karte. Der Treiber ist also geladen, CUDA aber einige Sekunden
noch nicht bereit. Seit 0.5.2 startet llama-server sehr frueh
(After=network.target), devarenu direkt danach; vorher verschaffte der
Start von Ollama genug Zeit.

EIN FEHLSCHLAG KLEBT AM PROZESS. Gemessen auf dem Entwicklungsrechner:
ein Prozess, der CUDA einmal ohne Geraet gesehen hat, sieht auch dann
keines, wenn es danach da waere. Darum prueft dieses Skript jedes Mal in
einem NEUEN Prozess, und darum gehoert das Warten VOR den Start.

WAS GEPRUEFT WIRD

  llama    "llama-server --list-devices" nennt ein CUDA-Geraet. Build
           b11962 schreibt dafuer auf stdout
               Available devices:
                 CUDA0: NVIDIA GeForce RTX 5080 (15899 MiB, 632 MiB free)
           und ohne Geraet "(none)" -- Rueckgabe in BEIDEN Faellen 0,
           also zaehlt nur die Zeile "CUDAn:".
  whisper  ctranslate2.get_cuda_device_count() >= 1, mit demselben
           Python wie der Server (das venv), in einem eigenen Prozess.

Alle 2 s, hoechstens 120 s. Dann eine Warnung (Stufe 4, findet
"journalctl -p warning") und trotzdem weiter: ein Rechner, dessen Karte
fehlt, soll nicht haengen, sondern auf der CPU laufen und es sagen.

Sofort weiter, ohne Warten: kein nvidia-smi (Rechner ohne NVIDIA), und
im Testmodus (Marke TESTMODUS im Projektordner, siehe testmodus.py).

Jede Wartezeit steht im Journal, auch 0 s -- damit sich in Rostock
ablesen laesst, wie lange CUDA nach dem Hochfahren braucht.

Fuer Pruefstaende: DEVARENU_CUDA_HOECHSTENS, DEVARENU_CUDA_TAKT
(Sekunden), DEVARENU_NVIDIA_SMI (Pfad, wie in llama_einrichten.py).

Nur Standardbibliothek: das Skript laeuft vor allem anderen und soll an
nichts scheitern, was der Dienst danach selbst meldet.
"""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
HOECHSTENS_S = 120
TAKT_S = 2
# Eine einzelne Pruefung darf haengen (ein Treiber mitten im Aufbau).
# Sie wird dann abgebrochen und zaehlt als "noch nicht".
PRUEFUNG_FRIST_S = 30

_GERAET = re.compile(r"^\s*(CUDA\d+:.*\S)\s*$", re.M)
_ZEITSTEMPEL = re.compile(r"^\s*\d+(?:\.\d+)+\s+[A-Z]\s+")


def _zahl(name, vorgabe):
    try:
        return float(os.environ.get(name, "") or vorgabe)
    except ValueError:
        return float(vorgabe)


# Wie warnung() in server.py: systemd liest ein vorangestelltes <4> als
# Stufe, aber nur, wenn die Ausgabe wirklich ins Journal geht.
_JOURNAL = bool(os.environ.get("JOURNAL_STREAM")) and not sys.stdout.isatty()


def sag(text):
    print(f"cuda_abwarten: {text}", flush=True)


def warne(text):
    print(f"{'<4>' if _JOURNAL else ''}cuda_abwarten: WARNUNG: {text}",
          flush=True)


def _eine_zeile(text, hoechstens=160):
    t = " ".join(str(text or "").split())
    return t[:hoechstens] or "keine Ausgabe"


# ------------------------------------------------------- Je eine Pruefung
# Zurueck (gefunden, beschreibung).

def llama_pruefen(programm):
    try:
        a = subprocess.run([programm, "--list-devices"], capture_output=True,
                           text=True, timeout=PRUEFUNG_FRIST_S)
    except subprocess.TimeoutExpired:
        return False, f"--list-devices antwortet nicht in {PRUEFUNG_FRIST_S} s"
    except OSError as f:
        return False, f"llama-server laesst sich nicht starten ({f})"
    return geraete_in(a.stdout, a.stderr)


def geraete_in(stdout, stderr=""):
    """(gefunden, beschreibung) aus der Ausgabe von --list-devices.

    Die EINE Stelle, die entscheidet, ob llama-server eine Karte sieht:
    hier vor jedem Start, in startkette.py nach einem Fehlschlag und in
    llama_einrichten.programm_pruefen beim Update (0.6.0). Es zaehlt
    nur eine Zeile "CUDAn: ..." auf stdout -- nicht das Wort CUDA
    irgendwo: das steht auch in der Meldung des Fehlschlags."""
    geraete = _GERAET.findall(stdout or "")
    if geraete:
        return True, "; ".join(geraete)
    # Der Grund steht auf stderr ("ggml_cuda_init: failed to initialize
    # CUDA: ..."), die Liste auf stdout ("(none)").
    # Ohne den Zeitstempel davor ("0.00.031.078 E "): sonst sieht
    # jede Zeile anders aus, obwohl der Grund derselbe ist.
    grund = [_ZEITSTEMPEL.sub("", z) for z in (stderr or "").splitlines()
             if "CUDA" in z]
    return False, _eine_zeile(grund[-1] if grund else stdout)


def whisper_pruefen():
    try:
        a = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                            "--zaehlen"], capture_output=True, text=True,
                           timeout=PRUEFUNG_FRIST_S)
    except subprocess.TimeoutExpired:
        return False, f"ctranslate2 antwortet nicht in {PRUEFUNG_FRIST_S} s"
    except OSError as f:
        return False, f"Python laesst sich nicht starten ({f})"
    zeilen = a.stdout.strip().splitlines()
    try:
        n = int(zeilen[-1])
    except (IndexError, ValueError):
        return False, _eine_zeile(a.stderr.strip().splitlines()[-1]
                                  if a.stderr.strip() else a.stdout)
    if n >= 1:
        return True, f"ctranslate2 sieht {n} CUDA-Geraet(e)"
    return False, "ctranslate2 sieht 0 CUDA-Geraete"


def zaehlen():
    """Im eigenen Prozess: so viele CUDA-Geraete sieht ctranslate2."""
    import ctranslate2
    print(ctranslate2.get_cuda_device_count())
    return 0


# ------------------------------------------------------------- Warten

def abwarten(pruefen, wofuer, schlafen=time.sleep, uhr=time.monotonic):
    """Prueft im Takt, bis pruefen() ein Geraet meldet oder die Zeit um
    ist. Zurueck die Wartezeit in Sekunden (None: nie gefunden)."""
    hoechstens = _zahl("DEVARENU_CUDA_HOECHSTENS", HOECHSTENS_S)
    takt = _zahl("DEVARENU_CUDA_TAKT", TAKT_S)
    beginn = uhr()
    n = 0
    erster_grund = ""
    while True:
        n += 1
        gefunden, was = pruefen()
        dauer = uhr() - beginn
        if gefunden:
            sag(f"CUDA bereit fuer {wofuer} nach {dauer:.1f} s "
                f"({n}. Pruefung): {was}")
            return dauer
        if n == 1:
            erster_grund = was
            sag(f"noch kein CUDA-Geraet fuer {wofuer} ({was}) -- "
                f"warte, alle {takt:g} s, hoechstens {hoechstens:g} s")
        if dauer >= hoechstens:
            warne(f"nach {dauer:.0f} s ({n} Pruefungen) noch immer kein "
                  f"CUDA-Geraet fuer {wofuer}. {wofuer} startet trotzdem "
                  f"und rechnet vermutlich auf der CPU -- zu langsam fuer "
                  f"den Livebetrieb. Zuletzt: {was}"
                  + (f" (zuerst: {erster_grund})"
                     if erster_grund and erster_grund != was else ""))
            return None
        # Die letzte Pause nicht ueber die Grenze hinaus.
        schlafen(min(takt, hoechstens - dauer))


def ohne_warten():
    """Grund, nicht zu warten, oder ''."""
    smi = os.environ.get("DEVARENU_NVIDIA_SMI", "nvidia-smi")
    if not shutil.which(smi):
        return "kein nvidia-smi, also keine NVIDIA-Karte"
    if (HIER / "TESTMODUS").exists():
        return "Testmodus (Marke TESTMODUS)"
    return ""


def main(argv):
    if argv[1:2] == ["--zaehlen"]:
        return zaehlen()
    if argv[1:2] == ["whisper"]:
        pruefen, wofuer = whisper_pruefen, "Whisper (devarenu)"
    elif argv[1:2] == ["llama"] and len(argv) >= 3:
        programm = argv[2]
        pruefen, wofuer = (lambda: llama_pruefen(programm)), "llama-server"
        if not os.access(programm, os.X_OK):
            # Dann scheitert gleich ExecStart und sagt es selbst.
            warne(f"{programm} fehlt oder ist nicht ausfuehrbar -- "
                  f"kein Warten auf CUDA")
            return 0
    else:
        sag("Aufruf: cuda_abwarten.py llama <llama-server> | whisper")
        return 0
    wer = "llama" if argv[1] == "llama" else "whisper"
    grund = ohne_warten()
    if grund:
        sag(f"kein Warten auf CUDA fuer {wofuer}: {grund}")
        _kette_schreiben(wer, "entfaellt", grund, 0.0)
        return 0
    _kette_schreiben(wer, "laeuft", "", None)
    try:
        dauer = abwarten(pruefen, wofuer)
        if dauer is None:
            _kette_schreiben(wer, "gescheitert",
                             "CUDA meldet kein Geraet", _zahl(
                                 "DEVARENU_CUDA_HOECHSTENS", HOECHSTENS_S))
        else:
            _kette_schreiben(wer, "ok", "", dauer)
    except Exception as f:              # noqa: BLE001 -- nie den Start aufhalten
        warne(f"Warten auf CUDA misslang ({type(f).__name__}: "
              f"{_eine_zeile(f, 100)}) -- {wofuer} startet ohne")
    return 0


def _kette_schreiben(wer, zustand, grund, dauer):
    """Der erste Schritt der Startkette (0.6.0, startkette.py): was
    dieses Warten ergeben hat. Nur aufgeschrieben -- entschieden wird
    hier weiterhin nichts, der Start geht in jedem Fall weiter. Ob der
    Dienst danach wirklich auf der Karte rechnet, beweist der naechste
    Schritt."""
    try:
        import startkette
        startkette.schreiben("karte", zustand, grund, dauer,
                             datei=f"karte-{wer}")
    except Exception:                   # noqa: BLE001
        pass


if __name__ == "__main__":
    sys.exit(main(sys.argv))
