#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Speicherwacht, das Ende des Dienstes und der Bericht (0.6.0).

    .venv/bin/python pruefstand/speicherwacht_test.py

Rostock, 12.11.2026: devarenu.service "Failed with result 'oom-kill'".
Danach wusste niemand, wie viel Arbeitsspeicher der Rechner hat und wer
ihn gefuellt hatte. Hier wird geprueft, an einem nachgebauten /proc:

  1. Der Stand: gesamt, verfuegbar, Swap, die groessten Prozesse --
     nach NAMEN zusammengezaehlt, ohne Befehlszeilen.
  2. Die Tageszeile: der knappste Augenblick, mit denen, die ihn
     ausgemacht haben.
  3. Der Stand von eben ueberlebt das Ende des Prozesses (Datei), und
     der naechste Lauf bekommt ihn, bevor er ihn ueberschreibt.
  4. Der Kern hat getoetet: ja, nein, laesst sich nicht sagen.
  5. dienst_ende.py schreibt, was systemd mitgibt, und nichts anderes.
  6. Der Fehlerbericht: Abschnitt Arbeitsspeicher, Anlass ganz oben,
     Journal bis vor den letzten Sabbat.
  7. Nichts davon haelt etwas auf, wenn /proc fehlt.
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "pruefstand"))

import dienst_ende                                      # noqa: E402
import fehlerbericht                                    # noqa: E402
import speicherwacht                                    # noqa: E402
from hilfe import wegwerfordner                         # noqa: E402

fehler = 0


def pruefe(was, erwartet, ist):
    global fehler
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        fehler += 1
        print(f"   FEHLER {was}: erwartet {erwartet!r}, ist {ist!r}")


ORDNER = wegwerfordner("devarenu-speicher-")
PROC = ORDNER / "proc"


def proc_bauen(verfuegbar_kb, prozesse, toetungen=0, swap_frei_kb=3000000,
               btime=1794500000):
    """Ein /proc mit meminfo, vmstat, stat und PID-Ordnern.
    prozesse: [(pid, name, rss_kb, befehlszeile)]."""
    import shutil
    shutil.rmtree(PROC, ignore_errors=True)
    PROC.mkdir(parents=True)
    (PROC / "meminfo").write_text(
        "MemTotal:       16000000 kB\nMemFree:          200000 kB\n"
        f"MemAvailable:   {verfuegbar_kb} kB\nSwapTotal:       4000000 kB\n"
        f"SwapFree:        {swap_frei_kb} kB\nHugePages_Total:       0\n")
    (PROC / "vmstat").write_text(f"nr_free_pages 5\noom_kill {toetungen}\n")
    (PROC / "stat").write_text(f"cpu  1 2 3\nbtime {btime}\n")
    (PROC / "self").mkdir()
    for pid, name, rss, befehl in prozesse:
        o = PROC / str(pid)
        o.mkdir()
        (o / "status").write_text(
            f"Name:\t{name}\nUmask:\t0022\nVmPeak:\t  999 kB\n"
            + (f"VmRSS:\t  {rss} kB\n" if rss else "") + "Threads:\t4\n")
        (o / "cmdline").write_text(befehl)


speicherwacht.DATEI = ORDNER / "ergebnisse" / "speicher.csv"
speicherwacht.ZULETZT = ORDNER / "update" / "speicher-zuletzt.json"
# Eine Befehlszeile mit Pfad und Benutzername -- sie darf nirgends
# auftauchen. Zusammengesetzt, damit oeffentlich_pruefen.sh sie nicht
# fuer einen Pfad vom Arbeitsrechner haelt.
BENUTZER = "kuester"
ORDNER_DES_BENUTZERS = "/" + "home/" + BENUTZER + "/Devarenu"
GEHEIM = ORDNER_DES_BENUTZERS + "/geheim.gguf"

print("\n1. Der Stand")
proc_bauen(6000000, [
    (100, "llama-server", 9000000, f"/opt/x/llama-server -m {GEHEIM}"),
    (200, "python", 2000000, ORDNER_DES_BENUTZERS + "/.venv/bin/python"),
    (201, "python", 500000, "python pruefen"),
    (300, "kwin_wayland", 300000, "kwin"),
    (400, "kthreadd", 0, ""),                # Kernfaden: kein VmRSS
])
s = speicherwacht.stand(str(PROC))
pruefe("gesamt in MB", 15625, s["gesamt_mb"])
pruefe("verfuegbar ist MemAvailable, nicht MemFree", 5859,
       s["verfuegbar_mb"])
pruefe("Swap gesamt", 3906, s["swap_gesamt_mb"])
pruefe("Swap belegt", 3906 - 2929, s["swap_belegt_mb"])
pruefe("die groessten, gleiche Namen zusammengezaehlt",
       [("llama-server", 8789), ("python", 2441), ("kwin_wayland", 292)],
       s["groesste"])
alles = json.dumps(s) + " ".join(speicherwacht.stand_als_zeilen(s))
pruefe("keine Befehlszeile, kein Pfad, kein Benutzername", False,
       "kuester" in alles or "/" in alles or "gguf" in alles)
pruefe("Zeilen fuer Bericht und pruefen.sh", True,
       "Arbeitsspeicher 15625 MB, verfuegbar 5859 MB" in alles
       and "llama-server 8789, python 2441" in alles)

print("\n2. Die Tageszeile haelt den knappsten Augenblick fest")
speicherwacht._tage.clear()
speicherwacht.einmal(proc=str(PROC))
proc_bauen(900000, [(100, "llama-server", 11000000, ""),
                    (200, "python", 3500000, "")], swap_frei_kb=100000)
speicherwacht.einmal(proc=str(PROC))
proc_bauen(7000000, [(100, "llama-server", 2000000, "")])
speicherwacht.einmal(proc=str(PROC))
z = speicherwacht.zeilen()
pruefe("eine Zeile fuer heute", 1, len(z))
pruefe("mit dem Tiefstand", True, "878 von 15625 MB verfuegbar" in z[0])
pruefe("dem hoechsten Swap", True, "Swap bis 3809 von 3906 MB" in z[0])
pruefe("und den Prozessen DIESES Augenblicks", True,
       "llama-server 10742, python 3417" in z[0])
speicherwacht._tage.clear()
pruefe("aus der Datei wieder gelesen", z, speicherwacht.zeilen())

print("\n3. Der Stand von eben ueberlebt das Ende des Prozesses")
proc_bauen(400000, [(100, "llama-server", 12000000, "")], toetungen=2)
speicherwacht.einmal(proc=str(PROC))
davor = speicherwacht.zuletzt_lesen()
pruefe("in der Datei steht der letzte Stand", 390, davor["verfuegbar_mb"])
pruefe("mit den groessten Prozessen", [("llama-server", 11718)],
       davor["groesste"])
speicherwacht.ZULETZT.write_text("{halb", encoding="utf-8")
pruefe("eine halbe Datei ist kein Stand", None, speicherwacht.zuletzt_lesen())
speicherwacht._zuletzt_schreiben(davor)
speicherwacht._faden = None
speicherwacht._vom_letzten_lauf = None
speicherwacht.anwerfen()
speicherwacht.anhalten()
pruefe("anwerfen() legt ihn beiseite, bevor es ueberschreibt", 390,
       (speicherwacht.stand_vom_letzten_lauf() or {}).get("verfuegbar_mb"))
pruefe("und hat danach den echten Stand dieses Rechners geschrieben", True,
       speicherwacht.zuletzt_lesen()["gesamt_mb"] != 15625)

print("\n4. Hat der Kern getoetet?")
proc_bauen(8000000, [], toetungen=3)
jetzt = speicherwacht.stand(str(PROC))
pruefe("Zaehler gestiegen, derselbe Lauf des Rechners", True,
       speicherwacht.kern_hat_getoetet(davor, jetzt))
proc_bauen(8000000, [], toetungen=2)
pruefe("Zaehler gleich", False,
       speicherwacht.kern_hat_getoetet(davor, speicherwacht.stand(str(PROC))))
proc_bauen(8000000, [], toetungen=5, btime=1794600000)
pruefe("neu hochgefahren: laesst sich nicht sagen", None,
       speicherwacht.kern_hat_getoetet(davor, speicherwacht.stand(str(PROC))))
pruefe("kein Stand davor: laesst sich nicht sagen", None,
       speicherwacht.kern_hat_getoetet(None, jetzt))

print("\n5. dienst_ende.py")
ende_ordner = ORDNER / "ende"
a = subprocess.run(
    [sys.executable, str(WURZEL / "dienst_ende.py")],
    env={"PATH": "/usr/bin:/bin", "DEVARENU_ENDE_ORDNER": str(ende_ordner),
         "SERVICE_RESULT": "oom-kill", "EXIT_CODE": "killed",
         "EXIT_STATUS": "KILL"},
    capture_output=True, text=True, timeout=30)
pruefe("endet mit 0", 0, a.returncode)
e = dienst_ende.lesen_und_loeschen(ende_ordner)
pruefe("schreibt, was systemd mitgibt", ("oom-kill", "killed", "KILL"),
       (e["ergebnis"], e["ausgang"], e["status"]))
pruefe("als Zeile", True,
       dienst_ende.als_zeile(e).startswith("oom-kill (killed, KILL) um 20"))
pruefe("die Datei gilt fuer genau ein Ende", None,
       dienst_ende.lesen_und_loeschen(ende_ordner))
dienst_ende.os.environ["DEVARENU_ENDE_ORDNER"] = str(ende_ordner)
e = dienst_ende.schreiben({"SERVICE_RESULT": "rm -rf /; $(x)",
                           "EXIT_CODE": "../../etc/passwd",
                           "EXIT_STATUS": "15"})
pruefe("Fremdes wird nicht uebernommen", ("", "etcpasswd", "15"),
       (e["ergebnis"], e["ausgang"], e["status"]))
a = subprocess.run(
    [sys.executable, str(WURZEL / "dienst_ende.py")],
    env={"PATH": "/usr/bin:/bin",
         "DEVARENU_ENDE_ORDNER": "/proc/gibt/es/nicht"},
    capture_output=True, text=True, timeout=30)
pruefe("laesst sich nichts schreiben: trotzdem 0", 0, a.returncode)
vorlage = (WURZEL / "system" / "devarenu.service.vorlage").read_text(encoding="utf-8")
pruefe("die Unit ruft es nach jedem Ende, mit '-'", True,
       "ExecStopPost=-@ORDNER@/.venv/bin/python @ORDNER@/dienst_ende.py"
       in vorlage)

print("\n6. Der Fehlerbericht")
fehlerbericht._journal = lambda jetzt=None: ["(im Test uebersprungen)"]
fehlerbericht._systemcheck = lambda: ["(im Test uebersprungen)"]
bericht = fehlerbericht.bauen(
    anlass_zeilen=["Der Dienst ist beendet worden, weil der "
                   "Arbeitsspeicher voll war (oom-kill).",
                   "Letzter Stand davor:"]
    + ["  " + x for x in speicherwacht.stand_als_zeilen(davor)],
    mit_pruefen=False)
kopf = bericht.split("--- Fassung")[0]
pruefe("der Anlass steht vor allem anderen", True,
       "--- Anlass" in kopf and "oom-kill" in kopf
       and "llama-server 11718" in kopf)
pruefe("Abschnitt Arbeitsspeicher mit der Tageszeile", True,
       "--- Arbeitsspeicher" in bericht
       and "MB verfuegbar" in bericht.split("--- Arbeitsspeicher")[1])
pruefe("und dem Stand von jetzt", True,
       "Jetzt:" in bericht.split("--- Arbeitsspeicher")[1])
pruefe("unter Rechner steht, wie viel der Rechner hat", True,
       "Arbeitsspeicher " in bericht.split("--- Rechner")[1]
       .split("\n--- ")[0])
pruefe("pruefen.sh lief nicht mit", True, "(uebersprungen" in bericht)
pruefe("ohne Anlass kein Abschnitt Anlass", False,
       "--- Anlass" in fehlerbericht.bauen(mit_pruefen=False))
pruefe("die Zeilen ueberstehen den Riegel gegen Mitschrift", False,
       "wurden entfernt" in bericht)
# Journal: bis vor den letzten Sabbat, mindestens acht Tage.
for tag, soll in (("2026-11-12 09:00", "2026-11-04 09:00"),   # Donnerstag
                  ("2026-11-14 12:00", "2026-11-06 00:00"),   # Sabbat
                  ("2026-11-15 08:00", "2026-11-07 08:00")):  # Sonntag
    ist = fehlerbericht.journal_beginn(
        datetime.strptime(tag, "%Y-%m-%d %H:%M")).strftime("%Y-%m-%d %H:%M")
    pruefe(f"Journal am {tag} reicht bis {soll}", soll, ist)
pruefe("llama-server gehoert zu den Diensten im Journal", True,
       "devarenu-llama" in fehlerbericht.JOURNAL_DIENSTE)

print("\n6b. Reicht der Arbeitsspeicher? (Systemcheck, pruefen.sh, Pult)")
import systemcheck                                      # noqa: E402
pruefe("der Bedarf ist die Summe der gemessenen Teile",
       sum(mb for _n, mb in speicherwacht.BEDARF_MB), speicherwacht.NOETIG_MB)
gross = {"gesamt_mb": speicherwacht.NOETIG_MB, "swap_gesamt_mb": 0}
klein = {"gesamt_mb": speicherwacht.NOETIG_MB - 1, "swap_gesamt_mb": 2048}
pruefe("genug: ok", "ok", speicherwacht.urteil(gross)[0])
stufe, text, text_en = speicherwacht.urteil(klein)
pruefe("ein MB zu wenig: knapp", "knapp", stufe)
pruefe("der Satz nennt, was da ist und was gebraucht wird", True,
       f"{klein['gesamt_mb']} MB" in text and "2048 MB Swap" in text
       and f"{speicherwacht.NOETIG_MB} MB" in text and "llama-server" in text)
pruefe("und auf Englisch", True, "memory" in text_en and "swap" in text_en)
echt_stand = speicherwacht.stand
for s, erwartet in ((klein, ["speicher_knapp"]), (gross, [])):
    speicherwacht.stand = lambda proc="/proc", _s=s: _s
    befunde = []
    systemcheck._arbeitsspeicher(befunde)
    pruefe(f"Systemcheck bei {s['gesamt_mb']} MB", erwartet,
           [b.kennung for b in befunde])
    if befunde:
        pruefe("  ein HINWEIS, kein FEHLT", systemcheck.HINWEIS,
               befunde[0].schwere)
speicherwacht.stand = echt_stand
a = subprocess.run([sys.executable, str(WURZEL / "speicherwacht.py"),
                    "--pruefen"], capture_output=True, text=True, timeout=30)
erste = (a.stdout.splitlines() or [""])[0]
pruefe("speicherwacht.py --pruefen: eine Zeile OK| oder WARN| zuerst", True,
       erste.startswith(("OK|", "WARN|")) and "Arbeitsspeicher" in erste)
pruefe("  und die groessten Prozesse, ohne Pfade", True,
       "Groesste Prozesse (MB)" in a.stdout and "/" not in a.stdout)
skript = (WURZEL / "pruefen.sh").read_text(encoding="utf-8")
pruefe("pruefen.sh ruft es auf", True,
       'speicherwacht.py" --pruefen' in skript)
speicherwacht._tage.clear()
speicherwacht.DATEI.unlink(missing_ok=True)
proc_bauen(1000000, [(100, "llama-server", 2000000, "")])
speicherwacht.einmal(proc=str(PROC))
h = speicherwacht.heute()
pruefe("heute() fuers Pult: gesamt, Tiefstand, reicht, noetig",
       (15625, 976, True, speicherwacht.NOETIG_MB),
       (h["gesamt_mb"], h["verfuegbar_min_mb"], h["reicht"], h["noetig_mb"]))

print("\n7. Ohne /proc passiert nichts")
pruefe("stand() gibt None", None,
       speicherwacht.stand(str(ORDNER / "gibtesnicht")))
pruefe("einmal() gibt None", None,
       speicherwacht.einmal(proc=str(ORDNER / "gibtesnicht")))
pruefe("die Zeilen sagen es", ["(nicht ablesbar)"],
       speicherwacht.stand_als_zeilen(None))
pruefe("groesste_prozesse() ist leer", [],
       speicherwacht.groesste_prozesse(proc=str(ORDNER / "gibtesnicht")))

print()
if fehler:
    print(f"\033[31m{fehler} Fehler.\033[0m")
    sys.exit(1)
print("\033[32mAlle Faelle wie erwartet.\033[0m")
