#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Laeuft der Abschnitt "Saalnetz" in pruefen.sh ueberhaupt?

    .venv/bin/python pruefstand/pruefen_saalnetz_test.py

Bis 0.5.4 lief er auf keinem Rechner. pruefen.sh fragte dafuer
config.NETZ_ROUTER ab, und das gibt es seit 0.2.12 nicht mehr -- ob ein
Rechner Router ist, steht seither in netz.json. Die Abfrage hatte eine
Vorgabe ("nein"), also gab es keinen Fehler und keine Zeile: dnsmasq,
DNS, Pruefadressen und der zweite DHCP-Server blieben einfach
ungeprueft. Dazu suchte der Abschnitt die dnsmasq-Konfiguration am Ort
von vor 0.2.12.

Geprueft wird das ECHTE pruefen.sh in einer Wegwerfkopie:

  1) Der Abschnitt erscheint genau dann, wenn netz.json "Router" sagt.
  2) Die dnsmasq-Konfiguration wird dort gesucht, wo netz_einrichten.sh
     sie hinlegt -- und am alten Ort nur noch, wenn sie am neuen fehlt.
  3) Was pruefen.sh aus config.py liest, gibt es dort auch. Das ist die
     Pruefung, die den Fehler von vornherein gefangen haette.

Nichts davon fasst das System an: systemctl, curl, sudo, nmcli,
journalctl und nvidia-smi sind die Attrappen, die Orte unter /etc
zeigen in der Kopie in den Wegwerfordner, und die Netzadresse der Kopie
ist 127.0.0.1 -- kein Paket verlaesst den Rechner.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hilfe import arbeitskopie, wegwerfordner  # noqa: E402

GRUEN, ROT, AUS = "\033[32m", "\033[31m", "\033[0m"
FEHLER = 0


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        print(f"   {ROT}FEHL{AUS}  {was}: erwartet {erwartet!r}, ist {ist!r}")
        FEHLER += 1


def zeile_ersetzen(datei, alt, neu):
    """Genau eine Zeile der KOPIE. Fehlt sie, ist der Pruefstand selbst
    veraltet -- und das soll er sagen, statt am Echten vorbeizupruefen."""
    text = datei.read_text(encoding="utf-8")
    if text.count(alt) != 1:
        raise SystemExit(f"{datei.name}: die Zeile {alt!r} fehlt")
    datei.write_text(text.replace(alt, neu), encoding="utf-8")


ARBEIT = arbeitskopie(wegwerfordner("devarenu-pruefen-saalnetz-"))
for name in ("pruefen.sh", "firewall.sh"):
    shutil.copy2(WURZEL / name, ARBEIT / name)

KONF_NEU = ARBEIT / "etc" / "devarenu" / "dnsmasq.conf"
KONF_ALT = ARBEIT / "etc" / "dnsmasq.d" / "devarenu.conf"
zeile_ersetzen(ARBEIT / "netzzustand.py",
               'DNSMASQ_KONF = Path("/etc/devarenu/dnsmasq.conf")',
               f'DNSMASQ_KONF = Path("{KONF_NEU}")')
zeile_ersetzen(ARBEIT / "netzzustand.py",
               'DNSMASQ_KONF_ALT = Path("/etc/dnsmasq.d/devarenu.conf")',
               f'DNSMASQ_KONF_ALT = Path("{KONF_ALT}")')
zeile_ersetzen(ARBEIT / "config.py",
               'NETZ_ADRESSE = "10.0.0.1"', 'NETZ_ADRESSE = "127.0.0.1"')

# Die Attrappen einzeln, nicht der ganze Ordner: "id" gaebe sich dort
# als Wurzel aus, und dann liefe der DHCP-Rundruf an.
ATTRAPPEN = ARBEIT / "attrappen"
ATTRAPPEN.mkdir()
for name in ("systemctl", "curl", "sudo", "nmcli", "journalctl",
             "nvidia-smi"):
    (ATTRAPPEN / name).symlink_to(WURZEL / "pruefstand" / "attrappen" / name)

NETZ_JSON = ARBEIT / "netz.json"
ROUTER = {"router": True, "adresse": "127.0.0.1", "maske": 24,
          "schnittstelle": "lo"}


def konf_legen(neu=None, alt=None):
    """Legt die dnsmasq-Konfiguration an den neuen und/oder alten Ort.
    None heisst: dort liegt keine."""
    for datei, inhalt in ((KONF_NEU, neu), (KONF_ALT, alt)):
        if datei.exists():
            datei.unlink()
        if inhalt is not None:
            datei.parent.mkdir(parents=True, exist_ok=True)
            datei.write_text(inhalt, encoding="utf-8")


def pruefen_laufen(netz):
    """Laesst pruefen.sh der Kopie laufen. netz: der Inhalt von
    netz.json als dict, als roher Text, oder None fuer "keine Datei".
    Zurueck: die Ausgabe ohne Farben."""
    if NETZ_JSON.exists():
        NETZ_JSON.unlink()
    if netz is not None:
        NETZ_JSON.write_text(netz if isinstance(netz, str)
                             else json.dumps(netz), encoding="utf-8")
    umgebung = dict(os.environ,
                    PATH=f"{ATTRAPPEN}:{os.environ['PATH']}",
                    # Port 9 ("discard"): dort antwortet niemand, auch
                    # kein Devarenu, das auf diesem Rechner gerade laeuft.
                    DEVARENU_PORT="9")
    lauf = subprocess.run(["bash", str(ARBEIT / "pruefen.sh")],
                          cwd=ARBEIT, env=umgebung, capture_output=True,
                          text=True, timeout=600)
    return re.sub(r"\x1b\[[0-9;]*m", "", lauf.stdout + lauf.stderr)


def abschnitt_saalnetz(ausgabe):
    """Die Zeilen zwischen "== Saalnetz" und der naechsten Ueberschrift,
    oder None, wenn der Abschnitt nicht gelaufen ist."""
    m = re.search(r"^== Saalnetz\n(.*?)(?=^== )", ausgabe, re.S | re.M)
    return m.group(1) if m else None


MIT_114 = "interface=lo\ndhcp-option=114,http://127.0.0.1/captive-api\n"
OHNE_114 = "interface=lo\n#dhcp-option=114,http://127.0.0.1/captive-api\n"

print("\n\033[1m== 1) Der Abschnitt laeuft, wenn netz.json Router sagt\033[0m")
konf_legen(neu=MIT_114)
aus = pruefen_laufen(ROUTER)
saal = abschnitt_saalnetz(aus)
pruefe("pruefen.sh lief bis zum Ende durch", True, "== Zusammen" in aus)
pruefe("Router in netz.json: der Abschnitt Saalnetz erscheint", True,
       saal is not None)
saal = saal or ""
# Jede Pruefung des Abschnitts hinterlaesst eine Zeile -- gruen oder rot
# ist hier gleich, es geht darum, dass gefragt wurde.
for was, muster in (
        ("dnsmasq wird nachgesehen", r"dnsmasq laeuft"),
        ("die Adresse auf der Karte", r"Adresse 127\.0\.0\.1 liegt auf"),
        ("die Weiterleitung", r"ip_forward"),
        ("der DNS", r"DNS"),
        ("die Pruefadressen auf Port 80", r"Pruefadressen|Port 80|\(Android\)"),
        ("der zweite DHCP-Server", r"zweiter DHCP-Server|fremde[rn]? Adresse")):
    pruefe(f"   {was}", True, bool(re.search(muster, saal)))

print("\n\033[1m== 2) ... und sonst nicht\033[0m")
aus = pruefen_laufen(dict(ROUTER, router=False))
pruefe("kein Router: kein Abschnitt Saalnetz", None, abschnitt_saalnetz(aus))
pruefe("   pruefen.sh lief trotzdem durch", True, "== Zusammen" in aus)
konf_legen()
aus = pruefen_laufen(None)
pruefe("keine netz.json, keine Spur am System: kein Abschnitt", None,
       abschnitt_saalnetz(aus))
aus = pruefen_laufen("{ das ist kein JSON")
pruefe("netz.json unlesbar, keine Spur am System: kein Abschnitt", None,
       abschnitt_saalnetz(aus))
pruefe("   pruefen.sh lief trotzdem durch", True, "== Zusammen" in aus)

print("\n\033[1m== 3) Wo die dnsmasq-Konfiguration gesucht wird\033[0m")
konf_legen(neu=MIT_114)
saal = abschnitt_saalnetz(pruefen_laufen(ROUTER)) or ""
pruefe("am neuen Ort, mit Option 114: gefunden", True,
       "ok    DHCP-Option 114 gesetzt (http://127.0.0.1/captive-api)" in saal)
konf_legen(neu=OHNE_114)
saal = abschnitt_saalnetz(pruefen_laufen(ROUTER)) or ""
pruefe("am neuen Ort, ohne Option 114: gemeldet, mit dem Ort", True,
       f"Keine DHCP-Option 114 in {KONF_NEU}." in saal)
konf_legen(alt=MIT_114)
saal = abschnitt_saalnetz(pruefen_laufen(ROUTER)) or ""
pruefe("nur am alten Ort (vor 0.2.12): dort gelesen", True,
       "ok    DHCP-Option 114 gesetzt" in saal)
konf_legen(neu=OHNE_114, alt=MIT_114)
saal = abschnitt_saalnetz(pruefen_laufen(ROUTER)) or ""
pruefe("an beiden Orten: es gilt der neue", True,
       f"Keine DHCP-Option 114 in {KONF_NEU}." in saal)
konf_legen()
saal = abschnitt_saalnetz(pruefen_laufen(ROUTER)) or ""
pruefe("an keinem Ort: FEHLT, und genannt wird der neue", True,
       f"FEHLT {KONF_NEU} fehlt." in saal)

print("\n\033[1m== 4) Was pruefen.sh aus config.py liest, gibt es dort\033[0m")
# Am Repo selbst, nicht an der Kopie: deren config.py ist umgelenkt.
sys.path.insert(0, str(WURZEL))
import config  # noqa: E402

quelltext = (WURZEL / "pruefen.sh").read_text(encoding="utf-8")
# Nur Code, keine Kommentare: dort darf ein alter Name erklaert werden.
code = "\n".join(z for z in quelltext.splitlines()
                 if not z.lstrip().startswith("#"))
gelesen = set(re.findall(r"\bconfig\.([A-Z][A-Z0-9_]+)", code))
gelesen |= set(re.findall(r"getattr\(\s*config\s*,\s*['\"]([A-Z][A-Z0-9_]+)",
                          code))
# Wonach pruefen.sh mit hasattr() fragt, darf fehlen -- das ist dort die
# Frage selbst: "steht der abgeloeste Name LIVE_TEMPO noch in einer von
# Hand gepflegten config.py?"
gelesen -= set(re.findall(r"hasattr\(\s*config\s*,\s*['\"]([A-Z][A-Z0-9_]+)",
                          code))
pruefe("pruefen.sh liest ueberhaupt etwas aus config.py", True,
       len(gelesen) > 3)
# Auch die Abfragen mit Vorgabe: getattr(config, "X", False) auf einen
# Namen, den es nicht gibt, ist genau der Fehler von oben -- er sagt
# fuer immer "nein" und sieht dabei wie eine Auskunft aus.
pruefe("jeder dieser Namen steht in config.py", [],
       sorted(n for n in gelesen if not hasattr(config, n)))
pruefe("NETZ_ROUTER ist nicht darunter", False, "NETZ_ROUTER" in gelesen)

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
