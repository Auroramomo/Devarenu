#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Der Dienst beendet sich auf SIGTERM sauber und schnell (0.6.0).

    .venv/bin/python pruefstand/abschalten_test.py

Rostock, 12.11.2026 19:15:55: "State 'stop-sigterm' timed out. Killing."
90 Sekunden ohne Reaktion, und beim naechsten Start "nicht sauber
beendet".

Nachgestellt wird das Handy, das etwas anfordert und nicht mehr liest
(Bildschirm aus, aus dem WLAN gegangen): eine Verbindung mit der
Segmentgroesse einer echten Strecke und winzigem Empfangspuffer. Auf lo
ohne diese Einstellung verschwindet die ganze Antwort im ersten
Sendefenster (10 x 65483 Byte), und der Fall tritt nie ein.

  1. Ohne Hoerer: weg in unter 3 s, Marke weg.
  2. Mit stummen Handys: uvicorn wartet 3 s und nicht ewig, dann der
     Abschluss -- weg in unter 8 s, Marke weg, kein Notausgang.
  3. Wartet uvicorn doch ohne Frist (DEVARENU_ABSCHALT_WARTEN=nie, das
     Verhalten bis 0.5.5): der Notausgang beendet den Dienst, schliesst
     vorher ab und sagt es als Warnung.
  4. dienst_abschliessen laeuft genau einmal, wer auch immer zuerst
     kommt, und ueberlebt ein Schliessen, das eine Ausnahme wirft.
  5. Die Unit: TimeoutStopSec liegt ueber Notausgang plus Nachfrist.
"""
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "pruefstand"))
from hilfe import (arbeitskopie, mithoeren, rufen,  # noqa: E402
                   wegwerfordner, _mitgehoert)

ROT, GRUEN, AUS = "\033[31m", "\033[32m", "\033[0m"
FEHLER = 0
PORT = 8183


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        print(f"   {ROT}FEHL{AUS}  {was}: erwartet {erwartet!r}, ist {ist!r}")
        FEHLER += 1


def stummes_handy(weg="/"):
    """Fordert die Hoererseite an (rund 140 kB) und liest nie."""
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_MAXSEG, 536)
    s.connect(("127.0.0.1", PORT))
    s.sendall(f"GET {weg} HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n".encode())
    return s


ordner = arbeitskopie(wegwerfordner("devarenu-abschalten-"))
marke = Path(ordner) / "update" / "dienst-laeuft"


def lauf(name, handys, umgebung=None, frist=40):
    """Startet, verbindet, schickt SIGTERM. (sekunden|None, ausgabe)."""
    p = mithoeren(subprocess.Popen(
        [str(Path(ordner) / ".venv/bin/python"), "server.py",
         "--port", str(PORT), "--nur-text"],
        cwd=str(ordner), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=dict(os.environ, **(umgebung or {}))), name)
    zeilen = _mitgehoert[-1][1]
    try:
        for _ in range(90):
            if rufen(PORT, "/api/sprachen")[0] == 200:
                break
            time.sleep(1)
        pruefe(f"{name}: die Marke liegt im Betrieb da", True, marke.exists())
        steckdosen = [stummes_handy() for _ in range(handys)]
        time.sleep(2)
        beginn = time.time()
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(timeout=frist)
            dauer = time.time() - beginn
        except subprocess.TimeoutExpired:
            dauer = None
            p.kill()
            p.wait()
        for s in steckdosen:
            s.close()
        time.sleep(0.5)
        return dauer, "\n".join(zeilen)
    finally:
        if p.poll() is None:
            p.kill()


print("\n\033[1m== 1. Ohne Hoerer\033[0m")
dauer, aus = lauf("ohne Hoerer", 0)
pruefe("beendet sich", True, dauer is not None)
pruefe("in unter 3 s", True, dauer is not None and dauer < 3)
pruefe("die Marke ist weg", False, marke.exists())
pruefe("sagt, dass es geschlossen hat", True,
       "Dienst beendet sich (Signal): geschlossen in" in aus)
marke.unlink(missing_ok=True)

print("\n\033[1m== 2. Mit Handys, die nicht mehr lesen\033[0m")
dauer, aus = lauf("stumme Handys", 6)
pruefe("beendet sich", True, dauer is not None)
pruefe("wartet die 3 s ab, die uvicorn den Antworten gibt", True,
       dauer is not None and dauer >= 2.5)
pruefe("und ist in unter 8 s weg", True, dauer is not None and dauer < 8)
pruefe("die Marke ist weg", False, marke.exists())
pruefe("der Abschluss lief selbst, kein Notausgang", (True, False),
       ("Dienst beendet sich (Signal)" in aus, "Notausgang" in aus))
marke.unlink(missing_ok=True)

print("\n\033[1m== 3. Der Notausgang (uvicorn wartet ohne Frist, wie bis "
      "0.5.5)\033[0m")
dauer, aus = lauf("Notausgang", 6,
                  {"DEVARENU_ABSCHALT_WARTEN": "nie",
                   "DEVARENU_ABSCHALT_NOTAUSGANG": "5"})
pruefe("beendet sich trotzdem", True, dauer is not None)
pruefe("erst nach der Frist des Notausgangs (5 s)", True,
       dauer is not None and 4.5 <= dauer < 10)
pruefe("die Marke ist weg", False, marke.exists())
pruefe("mit einer Warnung, die es sagt", True,
       "laeuft der Dienst noch" in aus and "(Notausgang)" in aus)
pruefe("und dem Abschluss aus dem Notausgang", True,
       "Dienst beendet sich (Notausgang): geschlossen in" in aus)
marke.unlink(missing_ok=True)

print("\n\033[1m== 4. dienst_abschliessen laeuft genau einmal\033[0m")
import server  # noqa: E402

gezaehlt = []
server._abschluss.update(begonnen=False, tun=lambda: gezaehlt.append(1))
server._abschluss["fertig"].clear()
pruefe("der erste schliesst", True, server.dienst_abschliessen("Signal"))
pruefe("der zweite nicht mehr", False,
       server.dienst_abschliessen("Notausgang"))
pruefe("es lief einmal", 1, len(gezaehlt))
pruefe("und ist als fertig gemeldet", True,
       server._abschluss["fertig"].is_set())


def wirft():
    raise OSError("Platte weg")


server._abschluss.update(begonnen=False, tun=wirft)
server._abschluss["fertig"].clear()
pruefe("ein Schliessen, das wirft, haelt nichts auf", True,
       server.dienst_abschliessen("Signal"))
pruefe("fertig wird trotzdem gemeldet", True,
       server._abschluss["fertig"].is_set())

print("\n\033[1m== 5. Die Unit und der Quelltext\033[0m")
vorlage = (WURZEL / "system" / "devarenu.service.vorlage").read_text(encoding="utf-8")
m = re.search(r"^TimeoutStopSec=(\d+)$", vorlage, re.M)
pruefe("TimeoutStopSec steht in der Vorlage", True, bool(m))
grenze = server.ABSCHALT_NOTAUSGANG_S + server.ABSCHALT_NACHFRIST_S
pruefe(f"und liegt ueber Notausgang plus Nachfrist ({grenze:.0f} s)", True,
       bool(m) and int(m.group(1)) > grenze)
quelle = (WURZEL / "server.py").read_text(encoding="utf-8")
pruefe("uvicorn bekommt eine Frist fuer das Herunterfahren", True,
       "timeout_graceful_shutdown=abschalt_warten_s()" in quelle)
pruefe("die Aufnahme wird im Abschluss geschlossen", True,
       'lauf.mitschnitt.beenden("dienst_beendet")' in quelle)

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
