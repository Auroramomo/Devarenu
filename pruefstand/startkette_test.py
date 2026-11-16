#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Startkette: jeder Schritt beweist sich selbst. (0.6.0)

    .venv/bin/python pruefstand/startkette_test.py

Was zugesagt ist (startkette.py, server.py, die beiden Units):

  * llama-server muss lauschen, auf der Karte rechnen und einen
    Probesatz in vertretbarer Zeit uebersetzen. Sonst endet
    ExecStartPost mit 1 (systemd startet ihn neu) -- zweimal. Beim
    dritten gescheiterten Start endet sie mit 0: er laeuft weiter, und
    der Stand heisst "gescheitert".
  * Whisper: kommt es nicht auf die Karte, beendet sich der Server mit
    Rueckgabe 3 -- zweimal. Beim dritten Mal faellt er auf die CPU
    zurueck und laeuft.
  * Ein Erfolg setzt den Zaehler zurueck, das endgueltige Scheitern
    auch.
  * Ohne nvidia-smi, im Testmodus und ohne DEVARENU_STARTKETTE=1 wird
    nichts geprueft, nicht gewartet und nichts neu gestartet.
  * Waehrend des Starts antwortet die Startanzeige: die Seite mit 200,
    /api/zustand mit 503 und dem Stand der Kette.
  * Danach traegt /api/zustand die Kette (Schritt, Zustand, Grund,
    Dauer); ein gescheiterter Schritt ist ein Befund FEHLT.
  * Die Probe beim Update und die Pruefung beim Start sind dieselbe
    Funktion; "failed to initialize CUDA" zaehlt nirgends als Karte.

Mit Attrappen: llama-server ist ein kleiner Webserver, nvidia-smi ein
Skript, das ausgibt, was der Fall vorgibt. Kein Zugriff auf die Karte.
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "pruefstand"))
from hilfe import (arbeitskopie, mithoeren, rufen,  # noqa: E402
                   wegwerfordner, _mitgehoert)

ROT, GRUEN, AUS = "\033[31m", "\033[32m", "\033[0m"
FEHLER = 0
PORT = 8187
NVSMI = str(WURZEL / "pruefstand/attrappen/nvidia-smi")


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        print(f"   {ROT}FEHL{AUS}  {was}: erwartet {erwartet!r}, ist {ist!r}")
        FEHLER += 1


def titel(t):
    print(f"\n\033[1m== {t}\033[0m")


# ------------------------------------------------- llama-server, nachgebaut

class Llama(BaseHTTPRequestHandler):
    """Antwortet wie llama-server. Was er tut, steht in art:
    gut, denkt, langsam, leer."""
    art = "gut"
    anfragen = []

    def _json(self, daten, status=200):
        roh = json.dumps(daten).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def do_GET(self):
        if self.path == "/health":
            self._json({"status": "ok"})
        else:
            self._json({"data": [{"id": "gemma4-12b"}]})

    def do_POST(self):
        rumpf = json.loads(self.rfile.read(
            int(self.headers.get("Content-Length") or 0)) or b"{}")
        Llama.anfragen.append(rumpf)
        if Llama.art == "langsam":
            time.sleep(1.6)
        nachricht = {"role": "assistant",
                     "content": "" if Llama.art == "leer"
                     else "Good morning, we now begin the service."}
        if Llama.art == "denkt":
            nachricht["reasoning_content"] = "(gedacht)"
        self._json({"choices": [{"message": nachricht}],
                    "usage": {"completion_tokens": 12},
                    "timings": {"predicted_per_second":
                                6.7 if Llama.art == "cpu" else 104.2}})

    def log_message(self, *a):
        pass


llama = ThreadingHTTPServer(("127.0.0.1", 0), Llama)
threading.Thread(target=llama.serve_forever, daemon=True).start()
LLAMA_PORT = llama.server_address[1]

ordner = arbeitskopie(wegwerfordner("devarenu-kette-"))
KETTE = Path(ordner) / "update" / "startkette"
EIGENE_PID = os.getpid()


def stand(name):
    try:
        return json.loads((KETTE / f"{name}.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def zaehler(name):
    try:
        return json.loads((KETTE / f"{name}.zaehler").read_text("utf-8"))[
            "fehlstarts"]
    except (OSError, ValueError, KeyError):
        return 0


def llama_schritt(karte="gut", port=None, pid=None, **umgebung):
    """Ruft startkette.py llama wie ExecStartPost. (rc, ausgabe)"""
    pid = pid or EIGENE_PID
    ausgabe = {"gut": f"{pid}, /opt/x/llama-server, 9628\\n",
               "fremd": "4711, /usr/bin/python3, 2400\\n",
               "leer": "",
               "wenig": f"{pid}, /opt/x/llama-server, 310\\n"}[karte]
    env = dict(os.environ, MAINPID=str(pid), DEVARENU_NVIDIA_SMI=NVSMI,
               NVSMI_AUSGABE=ausgabe,
               DEVARENU_LLAMA_URL=f"http://127.0.0.1:{LLAMA_PORT}",
               JOURNAL_STREAM="8:1")
    env.pop("DEVARENU_KETTE_ORDNER", None)
    env.update({k: str(v) for k, v in umgebung.items()})
    a = subprocess.run(
        [str(Path(ordner) / ".venv/bin/python"), "-u", "startkette.py",
         "llama", "/opt/x/llama-server", str(port or LLAMA_PORT)],
        cwd=str(ordner), env=env, capture_output=True, text=True, timeout=120)
    return a.returncode, a.stdout + a.stderr


def aufraeumen():
    for d in KETTE.glob("*"):
        d.unlink()


titel("1) llama-server: der gute Fall")
Llama.art = "gut"
rc, aus = llama_schritt()
s = stand("llama")
pruefe("ExecStartPost endet mit 0", 0, rc)
pruefe("Stand: ok, 1. Start, mit PID", ("ok", 1, EIGENE_PID),
       (s.get("zustand"), s.get("versuch"), s.get("pid")))
pruefe("jede Stufe mit ihrer Zeit", True,
       s.get("lauscht_s") is not None and s.get("karte_mib") == 9628
       and s.get("s") is not None and s.get("dauer_s") is not None)
pruefe("eine Zeile im Journal mit den Dauern", True,
       "llama-server besteht nach" in aus and "lauscht nach" in aus
       and "haelt 9628 MB Grafikspeicher" in aus and "Probesatz" in aus
       and "104.2 Token/s" in aus)
pruefe("keine Warnung", False, "<4>" in aus)
pruefe("die Anfrage ist die des Betriebs (Denken aus)", False,
       Llama.anfragen[-1]["chat_template_kwargs"]["enable_thinking"])
pruefe("der Probesatz ist kein Bibeltext", True,
       "Gottesdienst" in Llama.anfragen[-1]["messages"][1]["content"])

titel("2) Nicht auf der Karte: zweimal neu, beim dritten Mal bleibt es")
aufraeumen()
rc1, aus1 = llama_schritt(karte="fremd")
pruefe("1. Start: Rueckgabe 1 -- systemd startet neu", 1, rc1)
pruefe("  Stand neustart, Zaehler 1", ("neustart", 1),
       (stand("llama").get("zustand"), zaehler("llama")))
pruefe("  als Warnung, mit Grund", True,
       "<4>" in aus1 and "rechnet nicht auf der Grafikkarte" in aus1
       and "1. von 3 Starts" in aus1 and "neu gestartet" in aus1)
rc2, aus2 = llama_schritt(karte="fremd")
pruefe("2. Start: Rueckgabe 1, Zaehler 2", (1, 2), (rc2, zaehler("llama")))
rc3, aus3 = llama_schritt(karte="fremd")
s = stand("llama")
pruefe("3. Start: Rueckgabe 0 -- keine Endlosschleife", 0, rc3)
pruefe("  Stand gescheitert, mit Grund", ("gescheitert", True),
       (s.get("zustand"), "Grafikkarte" in s.get("grund", "")))
pruefe("  Warnung: laeuft so weiter", True,
       "<4>" in aus3 and "Er laeuft so weiter" in aus3)
pruefe("  der Zaehler beginnt von vorn", 0, zaehler("llama"))
rc4, _ = llama_schritt(karte="fremd")
pruefe("ein Neustart von Hand bekommt wieder alle Versuche", (1, 1),
       (rc4, zaehler("llama")))

titel("3) Einmal gescheitert, dann bestanden: der Zaehler ist weg")
aufraeumen()
pruefe("1. Start scheitert", 1, llama_schritt(karte="leer")[0])
rc, aus = llama_schritt(karte="gut")
s = stand("llama")
pruefe("2. Start besteht", (0, "ok", 2),
       (rc, s.get("zustand"), s.get("versuch")))
pruefe("im Journal steht, dass es der 2. Start war", True,
       "(2. Start)" in aus)
pruefe("Zaehler zurueckgesetzt", 0, zaehler("llama"))

titel("4) Jede Stufe kann scheitern")
aufraeumen()
rc, aus = llama_schritt(karte="wenig")
pruefe("haelt nur 310 MB: das Modell liegt nicht auf der Karte", (1, True),
       (rc, "haelt nur 310 MB" in aus))
aufraeumen()
rc, aus = llama_schritt(port=9, DEVARENU_KETTE_LAUSCHT_FRIST=2)
pruefe("lauscht nicht", (1, True), (rc, "kam nicht hoch" in aus))
aufraeumen()
tot = subprocess.Popen(["true"])
tot.wait()
rc, aus = llama_schritt(port=9, pid=tot.pid,
                        DEVARENU_KETTE_LAUSCHT_FRIST=30)
pruefe("der Prozess ist weg: nicht bis zur Frist gewartet", (1, True),
       (rc, "hat sich beendet" in aus))
for art, wort in (("denkt", "denkt trotz"), ("leer", "kam leer zurueck")):
    aufraeumen()
    Llama.art = art
    rc, aus = llama_schritt()
    pruefe(f"Probesatz: {wort}", (1, True), (rc, wort in aus))
aufraeumen()
Llama.art = "langsam"
rc, aus = llama_schritt(DEVARENU_KETTE_SATZ_FRIST=1)
pruefe("Probesatz zu langsam", (1, True),
       (rc, "zu langsam fuer den Livebetrieb" in aus))
aufraeumen()
Llama.art = "cpu"
rc, aus = llama_schritt()
pruefe("Probesatz schnell genug, aber mit 6,7 Token/s (gemessen auf der "
       "CPU)", (1, True), (rc, "so rechnet eine CPU" in aus))
Llama.art = "gut"

titel("5) Ohne NVIDIA und im Testmodus: nichts pruefen, nichts neu starten")
aufraeumen()
n = len(Llama.anfragen)
rc, aus = llama_schritt(karte="leer", DEVARENU_NVIDIA_SMI="/gibt/es/nicht")
pruefe("ohne nvidia-smi: Rueckgabe 0, Stand entfaellt", (0, "entfaellt"),
       (rc, stand("llama").get("zustand")))
pruefe("  kein Aufruf an llama-server, kein Zaehler", (n, 0),
       (len(Llama.anfragen), zaehler("llama")))
(Path(ordner) / "TESTMODUS").write_text("Pruefstand\n")
rc, aus = llama_schritt(karte="leer")
pruefe("Testmodus: Rueckgabe 0, Stand entfaellt", (0, "entfaellt", True),
       (rc, stand("llama").get("zustand"), "Testmodus" in aus))
(Path(ordner) / "TESTMODUS").unlink()

titel("6) Die Pruefung selbst scheitert: llama-server laeuft weiter")
import startkette as _kette  # noqa: E402


def _wirft(*a, **k):
    raise RuntimeError("Fehler in der Pruefung, nicht in llama-server")


_echt = _kette.llama_schritt
_kette.llama_schritt = _wirft
try:
    pruefe("Rueckgabe 0: ein Fehler der Pruefung beendet llama-server nicht",
           0, _kette.main(["startkette.py", "llama", "/x/llama-server", "1"]))
finally:
    _kette.llama_schritt = _echt

titel("7) Der erste Schritt: cuda_abwarten schreibt auf, was es fand")
aufraeumen()
a = subprocess.run(
    [str(Path(ordner) / ".venv/bin/python"), "cuda_abwarten.py", "whisper"],
    cwd=str(ordner), capture_output=True, text=True, timeout=60,
    env=dict(os.environ, DEVARENU_NVIDIA_SMI="/gibt/es/nicht"))
pruefe("ohne nvidia-smi: entfaellt, Rueckgabe 0", (0, "entfaellt", "karte"),
       (a.returncode, stand("karte-whisper").get("zustand"),
        stand("karte-whisper").get("schritt")))
a = subprocess.run(
    [str(Path(ordner) / ".venv/bin/python"), "cuda_abwarten.py", "whisper"],
    cwd=str(ordner), capture_output=True, text=True, timeout=60,
    env=dict(os.environ, DEVARENU_NVIDIA_SMI=NVSMI,
             DEVARENU_CUDA_HOECHSTENS="1", DEVARENU_CUDA_TAKT="0.5"))
pruefe("mit nvidia-smi, aber CUDA sieht nichts: gescheitert, Rueckgabe 0",
       (0, "gescheitert"),
       (a.returncode, stand("karte-whisper").get("zustand")))

titel("8) Eine Quelle der Wahrheit")
import cuda_abwarten  # noqa: E402
import startkette  # noqa: E402
import systemcheck  # noqa: E402
pruefe("eine Geraetezeile zaehlt", (True, "CUDA0: Karte (16000 MiB)"),
       cuda_abwarten.geraete_in(
           "Available devices:\n  CUDA0: Karte (16000 MiB)\n"))
gefunden, was = cuda_abwarten.geraete_in(
    "Available devices:\n  (none)\n",
    "0.00.031.078 E ggml_cuda_init: failed to initialize CUDA: no "
    "CUDA-capable device is detected\n")
pruefe('"failed to initialize CUDA" ist KEINE Karte', False, gefunden)
pruefe("und der Grund kommt mit, ohne Zeitstempel", True,
       was.startswith("ggml_cuda_init: failed to initialize CUDA"))
quelle = (WURZEL / "llama_einrichten.py").read_text(encoding="utf-8")
pruefe("programm_pruefen fragt geraete_in, nicht das Wort CUDA",
       (True, False),
       ("cuda_abwarten.geraete_in(g.stdout, g.stderr)" in quelle,
        'if "CUDA" not in' in quelle))
pruefe("die Probe beim Update ruft startkette.llama_pruefen", True,
       "startkette.llama_pruefen(" in quelle)
pruefe("llama_einrichten hat keinen eigenen Probesatz mehr", False,
       "PROBE_TEXT =" in quelle)

titel("9) Der Stand und der Systemcheck")
os.environ["DEVARENU_KETTE_ORDNER"] = str(KETTE)
aufraeumen()
startkette.schreiben("karte", "ok", "", 0.4, datei="karte-whisper")
startkette.schreiben("karte", "ok", "", 2.1, datei="karte-llama")
startkette.schreiben("llama", "gescheitert",
                     "llama-server rechnet nicht auf der Grafikkarte", 14.2,
                     pid=EIGENE_PID, versuch=3)
startkette.schreiben("whisper", "ok", "", 6.3, pid=EIGENE_PID)
kette = startkette.stand(llama_erwartet=True)
pruefe("drei Schritte in der Reihenfolge", ["karte", "llama", "whisper"],
       [s["schritt"] for s in kette])
pruefe("Karte: die laengere der beiden Wartezeiten", ("ok", 2.1),
       (kette[0]["zustand"], kette[0]["dauer_s"]))
pruefe("je Schritt Zustand, Grund, Dauer", True,
       all({"schritt", "zustand", "grund", "dauer_s"} <= set(s)
           for s in kette))
befunde = systemcheck.startkette_befunde(kette)
pruefe("ein Befund FEHLT fuer den gescheiterten Schritt",
       [("startkette_llama", systemcheck.FEHLT)],
       [(b.kennung, b.schwere) for b in befunde])
pruefe("mit dem Grund, deutsch und englisch", (True, True),
       ("rechnet nicht auf der Grafikkarte" in befunde[0].was,
        "Reason: llama-server rechnet nicht" in befunde[0].was_en))
pruefe("ohne die Unit entfaellt der Schritt", "entfaellt",
       startkette.stand(llama_erwartet=False)[1]["zustand"])
startkette.schreiben("llama", "gescheitert", "alt", 1.0, pid=tot.pid)
pruefe("ein Stand, dessen Prozess nicht mehr lebt, gilt nicht", "wartet",
       startkette.stand(llama_erwartet=True)[1]["zustand"])
pruefe("dann auch kein Befund", [],
       systemcheck.startkette_befunde(startkette.stand(llama_erwartet=True)))

titel("10) Whisper im Dienst: zweimal beendet sich der Prozess")
import grafikkarte  # noqa: E402
import server  # noqa: E402

aufraeumen()
os.environ.update(DEVARENU_STARTKETTE="1", DEVARENU_NVIDIA_SMI=NVSMI)
geladen = []


class KarteFehlt:
    """Wie WhisperModel, nur dass die Karte nie da ist."""
    def __init__(self, name, device=None, compute_type=None,
                 download_root=None):
        geladen.append(device)
        if device == "cuda":
            raise RuntimeError("CUDA failed with error no CUDA-capable "
                               "device is detected")


class KarteDa(KarteFehlt):
    def __init__(self, name, device=None, compute_type=None,
                 download_root=None):
        geladen.append(device)


echte_probe = grafikkarte.probe
grafikkarte.probe = lambda modell: (True, "")


def whisper_laden(klasse):
    """(rueckgabe oder None, rechenwerk oder None)"""
    w = server.Werk.__new__(server.Werk)
    w.rueckfall_grund, w.rueckfall_neustart_hilft = "", False
    try:
        _modell, rechenwerk = w._whisper_laden(klasse)
        return None, rechenwerk
    except SystemExit as e:
        return e.code, None


for n in (1, 2):
    geladen.clear()
    rc, rechenwerk = whisper_laden(KarteFehlt)
    pruefe(f"{n}. Start: der Server beendet sich mit Rueckgabe 3",
           (server.STARTKETTE_RUECKGABE, None), (rc, rechenwerk))
    pruefe("  ohne die CPU zu laden, ein Versuch", ["cuda"], geladen)
    pruefe(f"  Stand neustart, Zaehler {n}", ("neustart", n),
           (stand("whisper").get("zustand"), zaehler("whisper")))
geladen.clear()
rc, rechenwerk = whisper_laden(KarteFehlt)
pruefe("3. Start: kein Ende mehr, Rueckfall auf die CPU",
       (None, "cpu (int8), Rückfall von der Grafikkarte"), (rc, rechenwerk))
pruefe("  Stand gescheitert, mit Grund, 3. Start", ("gescheitert", True, 3),
       (stand("whisper").get("zustand"),
        "no CUDA-capable" in stand("whisper").get("grund", ""),
        stand("whisper").get("versuch")))
pruefe("  der Zaehler beginnt von vorn", 0, zaehler("whisper"))

titel("11) Whisper: einmal gescheitert, dann auf der Karte")
aufraeumen()
pruefe("1. Start scheitert", 3, whisper_laden(KarteFehlt)[0])
rc, rechenwerk = whisper_laden(KarteDa)
pruefe("2. Start: auf der Karte", (None, True),
       (rc, str(rechenwerk).startswith("cuda")))
pruefe("  Stand ok, 2. Start, Zaehler weg", ("ok", 2, 0),
       (stand("whisper").get("zustand"), stand("whisper").get("versuch"),
        zaehler("whisper")))

titel("12) Ohne die Kette beendet sich nichts")
aufraeumen()
os.environ.pop("DEVARENU_STARTKETTE")
rc, rechenwerk = whisper_laden(KarteFehlt)
pruefe("von Hand gestartet: Rueckfall wie bisher, kein Ende",
       (None, "cpu (int8), Rückfall von der Grafikkarte"), (rc, rechenwerk))
pruefe("  die Karte ist im Pruefstand ausgeblendet: entfaellt", "entfaellt",
       stand("whisper").get("zustand"))
pruefe("  kein Zaehler", 0, zaehler("whisper"))
os.environ.update(DEVARENU_STARTKETTE="1",
                  DEVARENU_NVIDIA_SMI="/gibt/es/nicht")
rc, rechenwerk = whisper_laden(KarteFehlt)
pruefe("im Dienst, aber ohne nvidia-smi: kein Ende, kein Zaehler",
       (None, 0), (rc, zaehler("whisper")))
os.environ["DEVARENU_NVIDIA_SMI"] = NVSMI
grafikkarte.probe = echte_probe

titel("13) Der Server wartet auf die Pruefung von llama-server")
aufraeumen()
units = wegwerfordner("devarenu-kette-units-")
os.environ["DEVARENU_UNIT_ORDNER"] = str(units)
t0 = time.monotonic()
pruefe("ohne die Unit: sofort weiter", (None, True),
       (server.llama_schritt_abwarten(), time.monotonic() - t0 < 1))
# Was systemd ueber devarenu-llama.service sagt, gibt eine Attrappe aus
# (DEVARENU_SYSTEMCTL, wie in llama_einrichten.py).
attrappe = units / "systemctl"
attrappe.write_text('#!/bin/sh\necho "$LLAMA_LAGE"\n')
attrappe.chmod(0o755)
os.environ["DEVARENU_SYSTEMCTL"] = str(attrappe)
MIT_PRUEFUNG = ("[Service]\nExecStartPost=/x/.venv/bin/python -u "
                "/x/startkette.py llama /opt/x/llama-server 8091\n")
(units / "devarenu-llama.service").write_text(MIT_PRUEFUNG)
os.environ["LLAMA_LAGE"] = "activating"
startkette.schreiben("llama", "laeuft", "", None, pid=EIGENE_PID)
threading.Timer(1.5, lambda: startkette.schreiben(
    "llama", "ok", "", 5.0, pid=EIGENE_PID)).start()
t0 = time.monotonic()
d = server.llama_schritt_abwarten()
pruefe("die Unit prueft sich und startet gerade: wartet auf das Ergebnis",
       ("ok", True), ((d or {}).get("zustand"),
                      1.0 < time.monotonic() - t0 < 5))

# Rostock, Update 0.5.5 -> 0.6.0: aktualisierung.sh startet devarenu
# neu und prueft die Gesundheit, BEVOR llama_einrichten.py die Unit von
# llama-server neu schreibt. llama-server laeuft dann mit der Unit von
# 0.5.5, ohne Pruefung, und es gibt kein Ergebnis fuer ihn.
aufraeumen()
(units / "devarenu-llama.service").write_text(
    subprocess.run(["git", "-C", str(WURZEL), "show",
                    "v0.5.5:devarenu-llama.service.vorlage"],
                   capture_output=True, text=True).stdout)
os.environ["LLAMA_LAGE"] = "active"
t0 = time.monotonic()
d = server.llama_schritt_abwarten()
pruefe("Unit von 0.5.5: kein Warten", True, time.monotonic() - t0 < 2)
pruefe("  der Schritt entfaellt, mit Grund -- kein 'gescheitert'",
       ("entfaellt", True), ((d or {}).get("zustand"),
                             "vor 0.6.0" in (d or {}).get("grund", "")))
pruefe("  also kein Befund, der das Update zurueckrollte", [],
       [b.kennung for b in systemcheck.startkette_befunde(
           startkette.stand(llama_erwartet=True))])

aufraeumen()
(units / "devarenu-llama.service").write_text(MIT_PRUEFUNG)
os.environ["LLAMA_LAGE"] = "active"
t0 = time.monotonic()
d = server.llama_schritt_abwarten()
pruefe("Unit prueft sich, llama-server laeuft aber ohne Ergebnis fuer "
       "seinen Prozess: kein Warten, entfaellt",
       ("entfaellt", True), ((d or {}).get("zustand"),
                             time.monotonic() - t0 < 2))
aufraeumen()
os.environ["LLAMA_LAGE"] = "inactive"
d = server.llama_schritt_abwarten()
pruefe("llama-server laeuft gar nicht: kein Warten, entfaellt", "entfaellt",
       (d or {}).get("zustand"))
aufraeumen()
os.environ["LLAMA_LAGE"] = "active"
startkette.schreiben("llama", "laeuft", "", None, pid=EIGENE_PID)
threading.Timer(1.5, lambda: startkette.schreiben(
    "llama", "gescheitert", "keine Karte", 5.0, pid=EIGENE_PID)).start()
d = server.llama_schritt_abwarten()
pruefe("aktiv, aber die Pruefung seines Prozesses laeuft noch: wartet",
       "gescheitert", (d or {}).get("zustand"))

os.environ["LLAMA_LAGE"] = "activating"
startkette.schreiben("llama", "neustart", "x", 1.0, pid=EIGENE_PID)
os.environ["DEVARENU_KETTE_LLAMA_FRIST"] = "2"
server.llama_schritt_abwarten()
pruefe("nie entschieden: nach der Frist weiter, Stand gescheitert",
       ("gescheitert", True),
       (stand("llama").get("zustand"),
        "nicht entschieden" in stand("llama").get("grund", "")))
fehl = server.kette_abschliessen()
pruefe("der letzte Schritt heisst dann gescheitert, mit dem Schritt davor",
       ("gescheitert", True),
       (server.KETTE["bereit"]["zustand"],
        "Sprachmodell" in server.KETTE["bereit"]["grund"]))
pruefe("kette_stand() endet mit 'bereit'", "bereit",
       server.kette_stand()[-1]["schritt"])
for k in ("DEVARENU_STARTKETTE", "DEVARENU_UNIT_ORDNER",
          "DEVARENU_KETTE_LLAMA_FRIST", "DEVARENU_KETTE_ORDNER",
          "DEVARENU_SYSTEMCTL", "LLAMA_LAGE"):
    os.environ.pop(k, None)

titel("14) Ein echter Server im Dienst: zweimal Rueckgabe 3, dann laeuft er")
aufraeumen()


def server_lauf(warten):
    """Startet die Kopie wie die Unit. Zurueck (p, was waehrend des
    Starts zu sehen war)."""
    p = mithoeren(subprocess.Popen(
        [str(Path(ordner) / ".venv/bin/python"), "server.py",
         "--port", str(PORT), "--nur-text"],
        cwd=str(ordner), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=dict(os.environ, DEVARENU_STARTKETTE="1",
                 DEVARENU_NVIDIA_SMI=NVSMI, NVSMI_AUSGABE="")),
        "Server im Dienst")
    gesehen = {}
    ende = time.time() + warten
    while time.time() < ende and p.poll() is None:
        code, text = rufen(PORT, "/api/zustand")
        if code == 503 and "startet" not in gesehen:
            try:
                gesehen["startet"] = json.loads(text)
            except ValueError:
                gesehen["startet"] = {"roh": text[:80]}
            gesehen["seite"] = rufen(PORT, "/pult")
            # Was ein Handy bekommt, das den QR-Code scannt
            # (hoereradresse: "/") oder die Seite mit Sprache aufruft.
            gesehen["hoerer"] = rufen(PORT, "/")
            gesehen["hoerer_sprache"] = rufen(PORT, "/?sprache=fa")[0]
            gesehen["sprachen"] = rufen(PORT, "/api/sprachen")[0]
            gesehen["probe"] = rufen(PORT, "/generate_204")[0]
        if code == 200:
            gesehen["laeuft"] = json.loads(text)
            break
        time.sleep(0.2)
    return p, gesehen


for n in (1, 2):
    p, gesehen = server_lauf(60)
    try:
        rc = p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        rc = "laeuft noch"
        p.kill()
    pruefe(f"{n}. Start: beendet sich mit Rueckgabe 3", 3, rc)
    pruefe("  als Warnung im Journal", True, any(
        "Startkette: Whisper kommt nicht auf die Grafikkarte" in z
        and f"{n}. von 3 Starts" in z for z in _mitgehoert[-1][1]))
p, gesehen = server_lauf(240)
try:
    pruefe("3. Start: der Server laeuft", True, "laeuft" in gesehen)
    start = gesehen.get("startet") or {}
    pruefe("waehrend des Starts: /api/zustand 503 mit startet und Kette",
           (True, ["karte", "llama", "whisper", "bereit"]),
           (start.get("startet"),
            [s.get("schritt") for s in start.get("kette") or []]))
    seite = gesehen.get("seite") or (0, "")
    pruefe("  /pult zeigt die Startanzeige, deutsch und englisch",
           (200, True, True),
           (seite[0], "Devarenu startet" in seite[1],
            "Devarenu is starting" in seite[1]))
    pruefe("  alles andere bleibt 503, auch die Pruefadressen der Handys",
           (503, 503), (gesehen.get("sprachen"), gesehen.get("probe")))
    hoerer = gesehen.get("hoerer") or (0, "")
    pruefe("  ein Handy auf '/' (QR-Code) bekommt die Startanzeige, auch "
           "mit ?sprache=", (200, True, 200),
           (hoerer[0], "Devarenu startet" in hoerer[1],
            gesehen.get("hoerer_sprache")))
    pruefe("  sie fragt zuerst /api/sprachen, ob der Server da ist", True,
           'fetch("/api/sprachen"' in hoerer[1]
           and hoerer[1].index('fetch("/api/sprachen"')
           < hoerer[1].index('fetch("/api/zustand"')
           and "location.reload()" in hoerer[1])
    import pultschutz  # noqa: E402
    pruefe("  /api/sprachen ist auch mit Pult-Passwort offen, /api/zustand "
           "nicht", (True, False), (pultschutz.oeffentlich("/api/sprachen"),
                                    pultschutz.oeffentlich("/api/zustand")))
    pruefe("  danach antwortet /api/sprachen mit 200 -- das loest das "
           "Neuladen aus", 200, rufen(PORT, "/api/sprachen")[0])
    code, seite = rufen(PORT, "/")
    pruefe("  und '/' ist die Hoererseite", (200, False),
           (code, "Devarenu startet" in seite))
    d = gesehen.get("laeuft") or {}
    kette = {s["schritt"]: s for s in d.get("kette") or []}
    pruefe("danach: /api/zustand traegt die Kette",
           ["karte", "llama", "whisper", "bereit"], list(kette))
    pruefe("  Whisper gescheitert, 3. Start, mit Grund",
           ("gescheitert", 3, True),
           (kette.get("whisper", {}).get("zustand"),
            kette.get("whisper", {}).get("versuch"),
            bool(kette.get("whisper", {}).get("grund"))))
    pruefe("  bereit: gescheitert, mit Dauer", ("gescheitert", True),
           (kette.get("bereit", {}).get("zustand"),
            kette.get("bereit", {}).get("dauer_s") is not None))
    pruefe("  llama entfaellt (keine Unit auf diesem Rechner)", "entfaellt",
           kette.get("llama", {}).get("zustand"))
    code, text = rufen(PORT, "/api/zustand")
    befunde = [b.get("kennung") for b in
               (json.loads(text).get("befunde") or [])] if code == 200 else []
    pruefe("  der Befund startkette_whisper steht am Pult", True,
           "startkette_whisper" in befunde)
    zeilen = "\n".join(_mitgehoert[-1][1])
    pruefe("  im Journal: Startkette GESCHEITERT, als Warnung", True,
           "Startkette GESCHEITERT" in zeilen)
    pruefe("  der Zaehler ist zurueckgesetzt", 0, zaehler("whisper"))
finally:
    p.send_signal(signal.SIGTERM)
    try:
        p.wait(timeout=20)
    except subprocess.TimeoutExpired:
        p.kill()

titel("15) Derselbe Server ohne die Kette: startet wie bisher")
aufraeumen()
p = mithoeren(subprocess.Popen(
    [str(Path(ordner) / ".venv/bin/python"), "server.py",
     "--port", str(PORT), "--nur-text"],
    cwd=str(ordner), stdout=subprocess.PIPE, stderr=subprocess.STDOUT),
    "Server von Hand")
try:
    for _ in range(240):
        code, text = rufen(PORT, "/api/zustand")
        if code == 200 or p.poll() is not None:
            break
        time.sleep(0.5)
    pruefe("laeuft beim ersten Start", (200, None), (code, p.poll()))
    kette = {s["schritt"]: s for s in json.loads(text).get("kette") or []} \
        if code == 200 else {}
    pruefe("Whisper entfaellt, bereit ok", ("entfaellt", "ok"),
           (kette.get("whisper", {}).get("zustand"),
            kette.get("bereit", {}).get("zustand")))
    pruefe("kein Zaehler", 0, zaehler("whisper"))
finally:
    p.send_signal(signal.SIGTERM)
    try:
        p.wait(timeout=20)
    except subprocess.TimeoutExpired:
        p.kill()

titel("16) Die Units")
dienst = (WURZEL / "system" / "devarenu.service.vorlage").read_text(encoding="utf-8")
modell = (WURZEL / "system" / "devarenu-llama.service.vorlage").read_text(
    encoding="utf-8")


def zeilen_ohne_kommentar(text):
    return [z for z in text.splitlines() if z and not z.startswith("#")]


pruefe("devarenu.service schaltet die Kette ein", True,
       "Environment=DEVARENU_STARTKETTE=1" in zeilen_ohne_kommentar(dienst))
pruefe("  und wartet nicht mehr auf die Unit von llama-server (After=)",
       ["After=network-online.target ollama.service"],
       [z for z in zeilen_ohne_kommentar(dienst) if z.startswith("After=")])
pruefe("  zieht sie aber weiter mit hoch (Wants=)", True, any(
    z.startswith("Wants=") and "devarenu-llama.service" in z
    for z in zeilen_ohne_kommentar(dienst)))
pruefe("  Restart=always startet nach Rueckgabe 3 neu", True,
       "Restart=always" in zeilen_ohne_kommentar(dienst))
post = [z for z in zeilen_ohne_kommentar(modell)
        if z.startswith("ExecStartPost=")]
pruefe("devarenu-llama.service: ExecStartPost ohne '-'",
       ["ExecStartPost=@ORDNER@/.venv/bin/python -u @ORDNER@/startkette.py "
        "llama @LLAMA_SERVER@ @LLAMA_PORT@"], post)
pruefe("  Restart=on-failure, kein Before=", (True, False),
       ("Restart=on-failure" in zeilen_ohne_kommentar(modell),
        any(z.startswith("Before=") for z in zeilen_ohne_kommentar(modell))))
frist = int(next(z.split("=")[1] for z in zeilen_ohne_kommentar(modell)
                 if z.startswith("TimeoutStartSec=")))
schlimmst = (cuda_abwarten.HOECHSTENS_S + cuda_abwarten.PRUEFUNG_FRIST_S
             + startkette.LLAMA_LAUSCHT_FRIST_S + startkette.LLAMA_SATZ_WARTEN_S)
pruefe(f"  TimeoutStartSec liegt ueber Warten + Laden + Probesatz "
       f"({schlimmst} s), mit Luft", True, frist >= schlimmst + 30)

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
