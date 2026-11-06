#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Whisper: Wiederholung vor dem CPU-Rueckfall (0.5.4) -- ohne Karte.

    python pruefstand/whisper_laden_test.py

Anlass: Rostock, 31.10. und 06.11.2026. Whisper fiel beim Kaltstart auf
die CPU; am Pult stand kein Grund, im Journal keine Warnung.

Geprueft wird mit einer Attrappe statt WhisperModel. Sie laesst die
ersten Versuche auf "cuda" scheitern -- beim Laden oder erst bei der
Probe -- und zaehlt, wie oft sie entladen wurde. Die echte Karte wird
nicht angefasst. (Dass ein gescheiterter Versuch auf der ECHTEN Karte
nichts liegen laesst, ist einmal gemessen, siehe AENDERUNGEN.md 0.5.4.)

  1. Grund kuerzen: eine Zeile, ohne Pfade
  2. Wiederholung: bis zu 3 weitere Versuche, 15 s Abstand, je ein Grund
  3. Gescheiterte Probe: das Modell wird entladen und nicht festgehalten
  4. Werk: Rueckfall erst nach 4 Versuchen, Warnstufe <4>, Grund gemerkt
  5. Werk: Karte im 3. Versuch -> kein Rueckfall
  6. Werk: Karte ausgeblendet (CUDA_VISIBLE_DEVICES leer): ein Versuch,
     keine Wiederholung
  7. Werk: ein frischer Prozess saehe die Karte -> "Neustart hilft"
  8. karte_im_neuen_prozess mit einer ctranslate2-Attrappe
  9. Der laufende Server: /api/zustand traegt rechenwerk_grund
"""
import contextlib
import gc
import io
import json
import os
import socket
import sys
import tempfile
import weakref
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "pruefstand"))

import hilfe                                            # noqa: E402
import config                                           # noqa: E402
import whisper_laden                                    # noqa: E402
import grafikkarte                                      # noqa: E402

fehler = 0


def pruefe(was, erwartet, ist):
    global fehler
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        fehler += 1
        print(f"   FEHLER {was}: erwartet {erwartet!r}, ist {ist!r}")


# ------------------------------------------------------------- Attrappe

class Innen:
    """Steht fuer ctranslate2.models.Whisper: zaehlt unload_model."""
    entladen = 0

    def unload_model(self, to_cpu=False):
        Innen.entladen += 1


class Attrappe:
    """WhisperModel-Ersatz. plan sagt je Versuch auf cuda, was passiert:
    "laden" (wirft beim Laden), "probe" (laedt, transcribe wirft) oder
    "gut". Danach immer "gut". cpu geht immer."""
    plan = []
    versuche = 0
    lebend = []

    def __init__(self, name, device="cuda", compute_type="", download_root=""):
        self.device = device
        self.model = Innen()
        self.schlecht = False
        if device == "cuda":
            n = Attrappe.versuche
            Attrappe.versuche += 1
            was = Attrappe.plan[n] if n < len(Attrappe.plan) else "gut"
            if was == "laden":
                raise RuntimeError(
                    "CUDA failed with error no CUDA-capable device is "
                    "detected (/srv/gemeinde/Devarenu/models/model.bin)")
            self.schlecht = (was == "probe")
        Attrappe.lebend.append(weakref.ref(self))

    def transcribe(self, audio, **kw):
        if self.schlecht:
            raise RuntimeError("Library libcublas.so.12 is not found or "
                               "cannot be loaded")
        return iter([]), None


def neu(plan):
    Attrappe.plan = list(plan)
    Attrappe.versuche = 0
    Attrappe.lebend = []
    Innen.entladen = 0


# ---------------------------------------------------------------- Faelle

print("\n1. Grund kuerzen")
g = whisper_laden.grund_kuerzen(
    "Unable to open file /srv/gemeinde/Devarenu/models/snap/model.bin\n"
    "in model dir")
pruefe("Pfad weg", False, "/srv/" in g)
pruefe("eine Zeile", False, "\n" in g)
pruefe("Rest bleibt lesbar", "Unable to open file … in model dir", g)
pruefe("hoechstens ~140 Zeichen", True,
       len(whisper_laden.grund_kuerzen("Fehler " * 60)) <= 142)
pruefe("leer heisst unbekannt", "unbekannt", whisper_laden.grund_kuerzen(""))

print("\n2. Wiederholung beim Start")
schlaefe, meldungen = [], []
neu(["laden"] * 4)
m, gruende = whisper_laden.mit_wiederholung(
    lambda g_, r: Attrappe("x", g_, r), grafikkarte.probe, "cuda", "float16",
    melden=meldungen.append, schlafen=schlaefe.append)
pruefe("4 Versuche scheitern: kein Modell", None, m)
pruefe("4 Versuche auf der Karte (1 + 3 weitere)", 4, Attrappe.versuche)
pruefe("3 Pausen", 3, len(schlaefe))
pruefe("je 15 s (config)", [15.0, 15.0, 15.0], schlaefe)
pruefe("je Versuch ein Grund", 4, len(gruende))
pruefe("je Versuch eine Meldung", 4, len(meldungen))
pruefe("der Grund steht in der Meldung", True,
       all("no CUDA-capable device" in z for z in meldungen))
pruefe("ohne Pfad", False, any("/srv/" in z for z in meldungen))
pruefe("Zaehlung 'Versuch 4 von 4'", True, "Versuch 4 von 4" in meldungen[-1])

neu(["laden", "probe"])
schlaefe.clear()
m, gruende = whisper_laden.mit_wiederholung(
    lambda g_, r: Attrappe("x", g_, r), grafikkarte.probe, "cuda", "float16",
    melden=lambda s: None, schlafen=schlaefe.append)
pruefe("im 3. Versuch auf der Karte", True, m is not None)
pruefe("dann nur 2 Pausen", 2, len(schlaefe))
pruefe("zwei Gruende (Laden, Probe)", True,
       "no CUDA-capable" in gruende[0] and "libcublas" in gruende[1])
del m

print("\n3. Gescheiterte Probe gibt das Modell frei")
neu(["probe"])
m, grund = whisper_laden.einmal_versuchen(
    lambda g_, r: Attrappe("x", g_, r), grafikkarte.probe, "cuda", "float16")
gc.collect()
pruefe("kein Modell zurueck", None, m)
pruefe("unload_model gerufen", 1, Innen.entladen)
pruefe("keine Referenz bleibt (das Objekt ist weg)", True,
       all(r() is None for r in Attrappe.lebend))

# ---------------------------------------------------------- Werk selbst

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import server                                            # noqa: E402


def werk_laden(plan, karte_sichtbar=True, frischer_prozess=False):
    """Ruft Werk._whisper_laden mit der Attrappe. (werk, ausgabe)."""
    neu(plan)
    w = server.Werk.__new__(server.Werk)
    w.rueckfall_grund = ""
    w.rueckfall_neustart_hilft = False
    alt_env = os.environ.get("CUDA_VISIBLE_DEVICES")
    alt_journal = server._UNTER_SYSTEMD
    alt_frisch = whisper_laden.karte_im_neuen_prozess
    # Nicht leer: die Attrappe "rechnet", CUDA selbst sieht nichts.
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1" if karte_sichtbar else ""
    os.environ["DEVARENU_WHISPER_ABSTAND"] = "0"
    whisper_laden.karte_im_neuen_prozess = lambda: frischer_prozess
    server._UNTER_SYSTEMD = True
    aus = io.StringIO()
    try:
        with contextlib.redirect_stdout(aus):
            w.whisper, w.rechenwerk = w._whisper_laden(Attrappe)
    finally:
        os.environ["CUDA_VISIBLE_DEVICES"] = alt_env if alt_env is not None else ""
        os.environ.pop("DEVARENU_WHISPER_ABSTAND", None)
        whisper_laden.karte_im_neuen_prozess = alt_frisch
        server._UNTER_SYSTEMD = alt_journal
    return w, aus.getvalue()


print("\n4. Werk: Rueckfall erst nach 4 Versuchen, mit Grund, auf Warnstufe")
w, aus = werk_laden(["laden", "probe", "laden", "laden"])
zeilen = aus.splitlines()
pruefe("4 Versuche auf der Karte", 4, Attrappe.versuche)
pruefe("Rechenwerk", "cpu (int8), Rückfall von der Grafikkarte", w.rechenwerk)
pruefe("Grund festgehalten, ohne Pfad", True,
       "no CUDA-capable device" in w.rueckfall_grund
       and "/srv/" not in w.rueckfall_grund)
versuch_zeilen = [z for z in zeilen if "gescheitert:" in z]
pruefe("je Versuch eine Zeile", 4, len(versuch_zeilen))
pruefe("jede auf Warnstufe (<4>)", True,
       all(z.startswith("<4>") for z in versuch_zeilen))
rueck = [z for z in zeilen if "Whisper rechnet auf der CPU" in z]
pruefe("Rueckfall als EINE Warnzeile mit Grund", True,
       len(rueck) == 1 and rueck[0].startswith("<4>") and "Grund: " in rueck[0])
pruefe("  und sie sagt, dass auch ein neuer Prozess nichts saehe", True,
       bool(rueck) and "Auch ein neuer Prozess sieht keine Karte" in rueck[0])
pruefe("kein Neustart-Hinweis", False, w.rueckfall_neustart_hilft)
pruefe("der Kasten fuer Menschen bleibt", True,
       "KEINE ERKENNUNG AUF DER GRAFIKKARTE" in aus)
pruefe("gescheiterte Probe wurde entladen", True, Innen.entladen >= 1)

print("\n5. Werk: Karte im 3. Versuch -> kein Rueckfall")
w, aus = werk_laden(["laden", "laden"])
pruefe("Rechenwerk cuda", "cuda (float16)", w.rechenwerk)
pruefe("kein Rueckfallgrund", "", w.rueckfall_grund)
pruefe("gesagt, im wievielten", True, "im 3. Versuch" in aus)
pruefe("keine Rueckfall-Warnung", False, "Whisper rechnet auf der CPU" in aus)

print("\n6. Karte absichtlich ausgeblendet (Pruefstaende)")
w, aus = werk_laden(["laden"] * 9, karte_sichtbar=False)
pruefe("genau ein Versuch, keine Wiederholung", 1, Attrappe.versuche)
pruefe("Rechenwerk wie bisher", "cpu (int8), Rückfall von der Grafikkarte",
       w.rechenwerk)
pruefe("kein Warten (keine 'naechster in')", False, "naechster in" in aus)

print("\n7. Ein frischer Prozess saehe die Karte: Neustart hilft")
w, aus = werk_laden(["laden"] * 4, frischer_prozess=True)
pruefe("rueckfall_neustart_hilft", True, w.rueckfall_neustart_hilft)
rueck = [z for z in aus.splitlines() if "Whisper rechnet auf der CPU" in z]
pruefe("die Warnzeile sagt es", True,
       bool(rueck) and "Neustart des Dienstes hilft" in rueck[0])

print("\n8. karte_im_neuen_prozess (ctranslate2-Attrappe)")
attr = Path(tempfile.mkdtemp(prefix="ct2-", dir=WURZEL / ".tmp"))
alt_pp = os.environ.get("PYTHONPATH")
try:
    # Je Fall ein eigener Ordner: dieselbe Datei in derselben Sekunde
    # mit gleicher Groesse neu geschrieben, nimmt Python das alte .pyc.
    for n, erwartet in ((1, True), (0, False)):
        (attr / str(n)).mkdir()
        (attr / str(n) / "ctranslate2.py").write_text(
            f"def get_cuda_device_count():\n    return {n}\n")
        os.environ["PYTHONPATH"] = str(attr / str(n))
        pruefe(f"{n} Geraet(e) -> {erwartet}", erwartet,
               whisper_laden.karte_im_neuen_prozess())
    (attr / "kaputt").mkdir()
    (attr / "kaputt" / "ctranslate2.py").write_text(
        "raise ImportError('kaputt')\n")
    os.environ["PYTHONPATH"] = str(attr / "kaputt")
    pruefe("ctranslate2 kaputt -> None (unbekannt)", None,
           whisper_laden.karte_im_neuen_prozess())
finally:
    if alt_pp is None:
        os.environ.pop("PYTHONPATH", None)
    else:
        os.environ["PYTHONPATH"] = alt_pp
    import shutil
    shutil.rmtree(attr, ignore_errors=True)

print("\n9. Der laufende Server: /api/zustand traegt den Grund")
s = socket.socket()
s.bind(("127.0.0.1", 0))
port = s.getsockname()[1]
s.close()
kopie = hilfe.arbeitskopie(hilfe.wegwerfordner("devarenu-wl-") / "devarenu")
p = hilfe.server_starten(kopie, port, warten=180)
try:
    st, text = hilfe.rufen(port, "/api/zustand")
    pruefe("/api/zustand antwortet", 200, st)
    d = json.loads(text) if st == 200 else {}
    pruefe("rechenwerk: Rueckfall (CUDA_VISIBLE_DEVICES leer)", True,
           str(d.get("rechenwerk", "")).startswith("cpu"))
    pruefe("rechenwerk_grund steht da, ohne Pfad", True,
           bool(d.get("rechenwerk_grund"))
           and "/" not in d.get("rechenwerk_grund", "/"))
    pruefe("rechenwerk_neustart ist ein Wahrheitswert", True,
           isinstance(d.get("rechenwerk_neustart"), bool))
    print(f"      grund: {d.get('rechenwerk_grund')!r}")
finally:
    hilfe.server_stoppen(p)

print()
if fehler:
    print(f"{fehler} FEHLER")
    sys.exit(1)
print("Alles in Ordnung.")
