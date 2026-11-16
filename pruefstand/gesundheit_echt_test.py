#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gesundheit.sh gegen einen ECHTEN Server (0.6.1).

    .venv/bin/python pruefstand/gesundheit_echt_test.py

gesundheit_hoererseite_test.sh prueft die Faelle mit einer curl-
Attrappe. Hier laeuft eine Kopie mit --nur-text, und die echte
gesundheit.sh fragt sie ab: liefert / die Hoererseite, und hat der
Server Namensindex und Zaehlung geladen? Damit faellt auf, wenn eine
der drei Dateien nach einem Umzug nicht mehr dort liegt, wo der Server
sucht -- der Server startet dann trotzdem.

Nicht geprueft wird hier der Teil "neue Befunde": statt des
Systemchecks steht ein python, das nichts meldet. Den Teil pruefen
gesundheit_pult_test.sh und die Updater-Pruefstaende.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hilfe import (WURZEL, arbeitskopie, mithoeren, rufen,  # noqa: E402
                   server_stoppen, wegwerfordner)

ROT, GRUEN, AUS = "\033[31m", "\033[32m", "\033[0m"
FEHLER = 0
PORT = 8211


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        print(f"   {ROT}FEHL{AUS}  {was}: erwartet {erwartet!r}, ist {ist!r}")
        FEHLER += 1


def titel(t):
    print(f"\n\033[1m== {t}\033[0m")


ordner = arbeitskopie(wegwerfordner("devarenu-gesundheit-echt-"))
shutil.copy2(WURZEL / "gesundheit.sh", ordner / "gesundheit.sh")
# Die Zaehlung bringt die Arbeitskopie nicht in jeder Fassung mit; hier
# gehoert sie dazu, an dem Ort, an dem sie im Repo liegt.
for rel in ("daten/zaehlung.json", "zaehlung.json"):
    if (WURZEL / rel).exists() and not (ordner / rel).exists():
        (ordner / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(WURZEL / rel, ordner / rel)

# Der Server laeuft mit dem echten venv. Unter ordner/.venv steht fuer
# gesundheit.sh ein python, das keine Befunde meldet.
(ordner / ".venv").unlink()
(ordner / ".venv" / "bin").mkdir(parents=True)
(ordner / ".venv" / "bin" / "python").write_text(
    "#!/bin/sh\ncat >/dev/null\n", encoding="utf-8")
os.chmod(ordner / ".venv" / "bin" / "python", 0o755)

# Nur systemctl als Attrappe, curl ist das echte.
bin_ = ordner.parent / (ordner.name + "-bin")
bin_.mkdir()
(bin_ / "systemctl").symlink_to(WURZEL / "pruefstand" / "attrappen" / "systemctl")
sicherung = ordner.parent / (ordner.name + "-sich")
sicherung.mkdir()
fassung = (WURZEL / "VERSION").read_text(encoding="utf-8").strip()


def gesundheit(*arg, **mehr):
    umgebung = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}",
                    DEVARENU_PORT=str(PORT), DEV_SICHERUNG=str(sicherung),
                    DEV_VERSION=fassung, **mehr)
    r = subprocess.run(["bash", str(ordner / "gesundheit.sh"), *arg],
                       cwd=str(ordner), env=umgebung, capture_output=True,
                       text=True, timeout=300)
    aus = (r.stdout + r.stderr).replace("\033[32m", "").replace(
        "\033[31m", "").replace("\033[0m", "")
    return r.returncode, aus


p = mithoeren(subprocess.Popen(
    [str(WURZEL / ".venv/bin/python"), "server.py",
     "--port", str(PORT), "--nur-text"],
    cwd=str(ordner), stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT), f"Server :{PORT}")
try:
    for _ in range(180):
        if rufen(PORT, "/api/zustand")[0] == 200:
            break
        time.sleep(1)

    titel("1) Was der Server selbst sagt")
    code, text = rufen(PORT, "/api/zustand")
    pruefe("/api/zustand antwortet", 200, code)
    daten = (json.loads(text) if code == 200 else {}).get("geladene_daten") or {}
    pruefe("geladene_daten nennt beide und sonst nichts",
           ["namensindex", "zaehlung"], sorted(daten))
    pruefe("Namensindex geladen", True, (daten.get("namensindex") or 0) > 0)
    pruefe("Zaehlung geladen", True, daten.get("zaehlung"))

    titel("2) gesundheit.sh gegen diesen Server")
    gesundheit("--vorher")
    rc, aus = gesundheit()
    pruefe("gesund (Rueckgabe 0)", 0, rc)
    pruefe("   Hoererseite antwortet", True, "ok    Hoererseite antwortet" in aus)
    pruefe("   Namensindex geladen", True,
           f"ok    Namensindex geladen ({daten.get('namensindex')} Namen)" in aus)
    pruefe("   Zaehlung geladen", True, "ok    Zaehlung geladen" in aus)
    if rc != 0:
        print(aus)

    titel("3) Ohne Hoererseite")
    # Der Server liest die Seite bei jedem Aufruf, ein Neustart braucht
    # es nicht.
    seite = next(s for s in (ordner / "web" / "client.html",
                             ordner / "client.html") if s.exists())
    seite.unlink()
    rc, aus = gesundheit(GESUNDHEIT_HOERER_S="4")
    pruefe("nicht gesund (Rueckgabe 1)", 1, rc)
    pruefe("   mit dem Grund aus der Fehlerseite des Servers", True,
           "Die Hoererseite kommt nicht: client.html fehlt." in aus)
finally:
    server_stoppen(p)
    for o in (bin_, sicherung):
        shutil.rmtree(o, ignore_errors=True)

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
