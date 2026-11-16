#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Warten auf CUDA vor dem Start (0.5.4) -- ohne Karte, mit Attrappen.

    python pruefstand/cuda_abwarten_test.py

Anlass: Rostock, 31.10. und 06.11.2026. Treiber geladen, CUDA einige
Sekunden noch nicht bereit; llama-server und Whisper starteten zu frueh
und blieben auf der CPU. cuda_abwarten.py steht seitdem als
ExecStartPre in beiden Units.

Die Attrappen:
  llama-server  ein Skript, das bei --list-devices "(none)" und die
                Fehlerzeile von b11962 schreibt, bis ein Zeitpunkt
                erreicht ist; danach "  CUDA0: ..." wie b11962
  ctranslate2   ein Modul im PYTHONPATH, dessen get_cuda_device_count
                bis zu diesem Zeitpunkt 0 sagt, danach 1
  nvidia-smi    pruefstand/attrappen/nvidia-smi (oder ein Pfad, den es
                nicht gibt)

Faelle:
  1. Geraet kommt nach ~1 s (llama und whisper): gewartet, Dauer im Journal
  2. Geraet kommt nie: Warnung auf Stufe 4 nach der Hoechstzeit, Rueckgabe 0
  3. kein nvidia-smi: sofort weiter
  4. Testmodus (Marke TESTMODUS): sofort weiter
  5. llama-server fehlt / Attrappe kaputt: Rueckgabe 0, Start nicht blockiert
  6. sofort bereit: eine Zeile mit 0.x s
  7. Units: beide Vorlagen gerendert wie im Update, ExecStartPre und
     Startfrist stimmen, keine Platzhalter uebrig, systemd-analyze verify
  8. aktualisierung.sh schreibt devarenu.service neu und laedt systemd
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SKRIPT = WURZEL / "cuda_abwarten.py"
SMI = WURZEL / "pruefstand" / "attrappen" / "nvidia-smi"
FEHLER = 0


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        FEHLER += 1
        print(f"   FEHL  {was}: erwartet {erwartet!r}, ist {ist!r}")


def titel(t):
    print(f"\n\033[1m== {t}\033[0m")


ORT = Path(tempfile.mkdtemp(prefix="cuda-abwarten-", dir=WURZEL / ".tmp"))
AB = ORT / "geraet_ab"          # Zeitpunkt (epoch), ab dem es ein Geraet gibt

LLAMA = ORT / "llama-server"
LLAMA.write_text(f"""#!{sys.executable}
import sys, time
ab = float(open({str(AB)!r}).read())
if sys.argv[1:2] == ["--list-devices"]:
    if time.time() >= ab:
        print("Available devices:")
        print("  CUDA0: NVIDIA GeForce RTX 5080 (15899 MiB, 15000 MiB free)")
    else:
        print("0.00.034.496 E ggml_cuda_init: failed to initialize CUDA: "
              "no CUDA-capable device is detected", file=sys.stderr)
        print("Available devices:")
        print("  (none)")
""")
os.chmod(LLAMA, 0o755)

CT2 = ORT / "ct2"
CT2.mkdir()
(CT2 / "ctranslate2.py").write_text(f"""import time
def get_cuda_device_count():
    return 1 if time.time() >= float(open({str(AB)!r}).read()) else 0
""")


def geraet_ab(sekunden):
    AB.write_text(str(time.time() + sekunden))


def lauf(*argv, smi=SMI, hoechstens="3", takt="0.2", skript=SKRIPT,
         journal=True):
    env = dict(os.environ,
               DEVARENU_NVIDIA_SMI=str(smi),
               DEVARENU_CUDA_HOECHSTENS=hoechstens,
               DEVARENU_CUDA_TAKT=takt,
               PYTHONPATH=str(CT2))
    env.pop("CUDA_VISIBLE_DEVICES", None)
    if journal:
        env["JOURNAL_STREAM"] = "8:1234"    # wie unter systemd
    else:
        env.pop("JOURNAL_STREAM", None)
    t0 = time.monotonic()
    a = subprocess.run([sys.executable, str(skript), *argv], env=env,
                       capture_output=True, text=True, timeout=60)
    return a.returncode, a.stdout + a.stderr, time.monotonic() - t0


try:
    for art, argv in (("llama", ("llama", str(LLAMA))),
                      ("whisper", ("whisper",))):
        titel(f"1) {art}: das Geraet kommt nach 1 s")
        geraet_ab(1.0)
        rc, aus, dauer = lauf(*argv)
        print("      " + aus.strip().replace("\n", "\n      "))
        pruefe("Rueckgabe 0", 0, rc)
        pruefe("hat gewartet (>= 1 s, < Hoechstzeit)", True, 1.0 <= dauer < 3.0)
        pruefe("sagt, dass es wartet, mit Grund", True,
               "noch kein CUDA-Geraet" in aus
               and ("no CUDA-capable device" in aus if art == "llama"
                    else "0 CUDA-Geraete" in aus))
        pruefe("die Wartezeit steht im Journal", True,
               "CUDA bereit fuer" in aus and " s (" in aus)
        pruefe("keine Warnung", False, "<4>" in aus or "WARNUNG" in aus)
        if art == "llama":
            pruefe("nennt das Geraet wie b11962", True,
                   "CUDA0: NVIDIA GeForce RTX 5080" in aus)

        titel(f"2) {art}: das Geraet kommt nie")
        geraet_ab(10**9)
        rc, aus, dauer = lauf(*argv, hoechstens="1.5")
        print("      " + aus.strip().replace("\n", "\n      "))
        pruefe("Rueckgabe 0 -- der Dienst startet trotzdem", 0, rc)
        pruefe("nach der Hoechstzeit, nicht viel spaeter", True,
               1.5 <= dauer < 6)
        warn = [z for z in aus.splitlines() if "WARNUNG" in z]
        pruefe("genau eine Warnung", 1, len(warn))
        pruefe("auf Stufe 4 (<4>, journalctl -p warning)", True,
               bool(warn) and warn[0].startswith("<4>"))
        pruefe("sie sagt: startet trotzdem, CPU", True,
               bool(warn) and "startet trotzdem" in warn[0]
               and "CPU" in warn[0])
        rc, aus, _ = lauf(*argv, hoechstens="0.5", journal=False)
        pruefe("am Terminal ohne <4>", False, "<4>" in aus)

    titel("3) kein nvidia-smi: sofort weiter")
    geraet_ab(10**9)
    for argv in (("llama", str(LLAMA)), ("whisper",)):
        rc, aus, dauer = lauf(*argv, smi=ORT / "gibt-es-nicht",
                              hoechstens="30")
        pruefe(f"{argv[0]}: Rueckgabe 0, ohne Warten", (0, True),
               (rc, dauer < 3))
        pruefe(f"{argv[0]}: sagt warum", True, "kein nvidia-smi" in aus)

    titel("4) Testmodus: sofort weiter")
    kopie = ORT / "mit_testmodus"
    kopie.mkdir()
    shutil.copy2(SKRIPT, kopie / "cuda_abwarten.py")
    (kopie / "TESTMODUS").touch()
    rc, aus, dauer = lauf("whisper", skript=kopie / "cuda_abwarten.py",
                          hoechstens="30")
    pruefe("Rueckgabe 0, ohne Warten", (0, True), (rc, dauer < 3))
    pruefe("sagt warum", True, "Testmodus" in aus)

    titel("5) Kaputtes blockiert nicht")
    rc, aus, dauer = lauf("llama", str(ORT / "kein-llama-server"),
                          hoechstens="30")
    pruefe("llama-server fehlt: Rueckgabe 0, sofort", (0, True),
           (rc, dauer < 3))
    pruefe("  und eine Warnung", True, "WARNUNG" in aus)
    rc, aus, _ = lauf()
    pruefe("ohne Argumente: Rueckgabe 0", 0, rc)
    kaputt = ORT / "ct2_kaputt"
    kaputt.mkdir()
    (kaputt / "ctranslate2.py").write_text("raise ImportError('libcudart fehlt')\n")
    env = dict(os.environ, DEVARENU_NVIDIA_SMI=str(SMI),
               DEVARENU_CUDA_HOECHSTENS="0.5", DEVARENU_CUDA_TAKT="0.2",
               PYTHONPATH=str(kaputt))
    a = subprocess.run([sys.executable, str(SKRIPT), "whisper"], env=env,
                       capture_output=True, text=True, timeout=60)
    pruefe("ctranslate2 laesst sich nicht laden: Rueckgabe 0", 0, a.returncode)
    pruefe("  der Grund steht da", True, "libcudart fehlt" in a.stdout)

    titel("6) Sofort bereit")
    geraet_ab(-1)
    rc, aus, dauer = lauf("llama", str(LLAMA))
    print("      " + aus.strip())
    pruefe("eine Zeile, 1. Pruefung", (1, True),
           (len(aus.strip().splitlines()), "(1. Pruefung)" in aus))

    # ------------------------------------------------------------ Units
    titel("7) Die Units, gerendert wie beim Update")
    ordner, benutzer, port = "/srv/gemeinde/Devarenu", "gemeinde", "80"
    # Genau der sed-Aufruf aus aktualisierung.sh (und dienst.sh).
    devarenu = subprocess.run(
        ["sed", "-e", f"s|@ORDNER@|{ordner}|g", "-e",
         f"s|@BENUTZER@|{benutzer}|g", "-e", f"s|@PORT@|{port}|g",
         str(WURZEL / "system" / "devarenu.service.vorlage")],
        capture_output=True, text=True, check=True).stdout
    pruefe("devarenu: ExecStartPre wartet auf Whisper-CUDA",
           f"ExecStartPre=-{ordner}/.venv/bin/python -u {ordner}/"
           f"cuda_abwarten.py whisper", next(
               (z for z in devarenu.splitlines()
                if z.startswith("ExecStartPre=")), ""))
    pruefe("devarenu: ExecStartPre steht vor ExecStart", True,
           devarenu.index("ExecStartPre=") < devarenu.index("\nExecStart="))
    pruefe("devarenu: keine Platzhalter uebrig", False, "@" in "".join(
        z for z in devarenu.splitlines() if not z.startswith("#")))

    # llama: ueber llama_einrichten.unit_text(), wie im Update.
    env = dict(os.environ, DEVARENU_LLAMA_OPT="/opt/devarenu-llama",
               PYTHONPATH="")
    a = subprocess.run(
        [sys.executable, "-c",
         "import llama_einrichten as l; print(l.unit_text(), end='')"],
        cwd=WURZEL, env=env, capture_output=True, text=True, timeout=60)
    llama = a.stdout
    pruefe("llama: unit_text laeuft", "", a.stderr.strip()[-200:])
    pruefe("llama: ExecStartPre wartet auf llama-server --list-devices",
           f"ExecStartPre=-{WURZEL}/.venv/bin/python -u {WURZEL}/"
           f"cuda_abwarten.py llama /opt/devarenu-llama/aktuell/llama-server",
           next((z for z in llama.splitlines()
                 if z.startswith("ExecStartPre=")), ""))
    pruefe("llama: keine Platzhalter uebrig", False, "@" in "".join(
        z for z in llama.splitlines() if not z.startswith("#")))
    for name, text in (("devarenu", devarenu), ("llama", llama)):
        frist = next((z.split("=", 1)[1] for z in text.splitlines()
                      if z.startswith("TimeoutStartSec=")), "")
        pruefe(f"{name}: Startfrist > 120 s Warten (+ Pruefzeit)", True,
               frist.isdigit() and int(frist) >= 120 + 30 + 60)
        pruefe(f"{name}: ExecStartPre mit '-' (Fehler blockiert nicht)", True,
               "ExecStartPre=-" in text)

    # systemd selbst fragen, ob es die Dateien versteht. Die Pfade
    # zeigen auf den Projektordner hier, damit verify sie findet.
    verify = shutil.which("systemd-analyze")
    if verify:
        uo = ORT / "units"
        uo.mkdir()
        hier = subprocess.run(
            ["sed", "-e", f"s|@ORDNER@|{WURZEL}|g", "-e",
             f"s|@BENUTZER@|{os.environ.get('USER', 'root')}|g",
             "-e", "s|@PORT@|8000|g",
             str(WURZEL / "system" / "devarenu.service.vorlage")],
            capture_output=True, text=True, check=True).stdout
        (uo / "devarenu.service").write_text(hier)
        (uo / "devarenu-llama.service").write_text(
            llama.replace("/opt/devarenu-llama/aktuell/llama-server",
                          str(LLAMA)))
        for u in ("devarenu.service", "devarenu-llama.service"):
            v = subprocess.run([verify, "verify", str(uo / u)],
                               capture_output=True, text=True, timeout=60)
            # Nur Meldungen ueber DIESE Datei zaehlen; verify meckert
            # sonst auch ueber fremde Units des Rechners.
            eigene = [z for z in (v.stdout + v.stderr).splitlines()
                      if u in z and "ollama" not in z]
            pruefe(f"systemd-analyze verify {u}: ohne Einwand", [], eigene)
    else:
        print("   i     systemd-analyze fehlt, verify uebersprungen")

    titel("8) aktualisierung.sh schreibt devarenu.service neu")
    text = (WURZEL / "aktualisierung.sh").read_text(encoding="utf-8")
    units = text.split('blau "Dienste"')[1].split('blau "Sprachmodell"')[0]
    pruefe("devarenu.service steht in der Liste", True,
           '"devarenu.service:devarenu.service.vorlage"' in units)
    pruefe("danach daemon-reload", True, "systemctl daemon-reload" in units)
    pruefe("und die Units vor dem Neustart des Dienstes", True,
           text.index('blau "Dienste"') < text.index('blau "Neustart"'))
finally:
    shutil.rmtree(ORT, ignore_errors=True)

print()
if FEHLER:
    print(f"{FEHLER} FEHLER")
    sys.exit(1)
print("Alles in Ordnung.")
