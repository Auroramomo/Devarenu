#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die Startkette: jeder Schritt beweist sich selbst. (0.6.0)

    startkette.py llama <pfad/zu/llama-server> <port>
        ExecStartPost= in devarenu-llama.service
    startkette.py --stand
        zeigt die Kette, wie sie jetzt dasteht

ANLASS

Rostock, 31.10. und 06.11.2026: nach dem Einschalten liefen llama-server
und Whisper still auf der CPU, weil CUDA beim Start noch nicht bereit
war. "Dienst laeuft" stimmte beide Male. 0.5.4 wartet seitdem vor dem
Start auf CUDA (cuda_abwarten.py) -- das ist ein Zeitpolster, kein
Beweis. Und belegt ist: ein gescheiterter CUDA-Start KLEBT am Prozess.
Wer einmal ohne Karte hochgekommen ist, bekommt sie nur durch einen
neuen Prozess.

DIE KETTE

  karte     CUDA meldet ein Geraet. cuda_abwarten.py, ExecStartPre= in
            beiden Units, schreibt hier nur auf, was es gefunden hat.
  llama     llama-server LAUSCHT (/health), RECHNET AUF DER KARTE (seine
            PID haelt Grafikspeicher laut nvidia-smi) und UEBERSETZT
            einen Probesatz in vertretbarer Zeit. Dieses Skript, als
            ExecStartPost= von devarenu-llama.service.
  whisper   Whisper ist auf der Karte geladen und hat eine Probe
            gerechnet. Der Server selbst (server.py, _whisper_laden).
  bereit    Erst wenn die drei davor stehen, zeigt der Server das Pult.
            Bis dahin antwortet eine Startanzeige (startanzeige.py).

WAS BEI EINEM FEHLSCHLAG GESCHIEHT -- UND WARUM SO

Der Server laeuft ohne root und kann keine Unit neu starten. Er muss
es auch nicht: jeder der beiden Dienste kann sich selbst scheitern
lassen, und systemd startet ihn neu.

  llama     ExecStartPost endet mit 1. systemd wertet den START als
            gescheitert, beendet llama-server und startet die Unit nach
            RestartSec neu (Restart=on-failure) -- mit einem neuen
            Prozess, also einem neuen Versuch an CUDA. ExecStartPost
            statt einer Wache im Server, weil nur so der Prozess, der
            auf der CPU gelandet ist, wirklich WEG ist, bevor irgendwer
            ihm eine Predigt gibt.
  whisper   Der Server beendet sich mit Rueckgabe 3 (Restart=always).

KEINE ENDLOSSCHLEIFE. Je Schritt zaehlt eine Datei die gescheiterten
Starts (update/startkette/<schritt>.zaehler). Beim VERSUCHE-ten bleibt
es beim Verhalten bis 0.5.5: der Dienst laeuft auf der CPU weiter, das
Pult zeigt es rot, der Systemcheck meldet FEHLT, ein Fehlerbericht mit
Schritt und Grund wird abgelegt. Der Zaehler wird dann und bei jedem
Erfolg zurueckgesetzt -- ein Neustart von Hand bekommt wieder alle
Versuche.

WANN DIE KETTE NICHT GILT: Rechner ohne nvidia-smi und der Testmodus
(dieselbe Frage wie cuda_abwarten.ohne_warten). Dort wird nichts
geprueft, nicht gewartet, nichts neu gestartet; der Schritt steht als
"entfaellt" da. Fuer den Server gilt sie ausserdem nur im Dienst
(Environment=DEVARENU_STARTKETTE=1 in der Unit): wer ihn von Hand oder
im Pruefstand startet, soll keinen Prozess bekommen, der sich beendet.

EINE QUELLE DER WAHRHEIT. llama_pruefen() hier ist dieselbe Pruefung,
die llama_einrichten.py beim Update als Probe faehrt. Ebenso
cuda_abwarten.llama_pruefen fuer "sieht das Programm eine Karte".

DATEIEN (update/startkette/, je Schritt eine, daneben geschrieben und
umbenannt): Schritt, Zustand, Grund, Dauer, Versuch, die PID dessen,
fuer den es gilt. Ein Stand, dessen PID nicht mehr lebt, gilt nicht
mehr -- so meldet der Systemcheck nichts ueber einen Dienst von gestern.

Nur Standardbibliothek, bis auf den einen Aufruf, der die Anfrage
genauso baut wie der Betrieb (sprachmodell.anfrage).
"""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import cuda_abwarten

HIER = Path(__file__).resolve().parent

# So viele Starts je Schritt. Beim dritten gescheiterten bleibt es bei
# der CPU. Drei, weil: der erste Neustart behebt den Rostocker Fall
# (CUDA war einen Augenblick zu spaet); der zweite deckt ab, was beim
# ersten noch im Aufbau war; was dreimal scheitert, scheitert nicht an
# der Zeit.
VERSUCHE = 3

SCHRITTE = ("karte", "llama", "whisper", "bereit")
OK, LAEUFT, NEUSTART, GESCHEITERT, ENTFAELLT, WARTET = (
    "ok", "laeuft", "neustart", "gescheitert", "entfaellt", "wartet")

# llama-server: so lange darf das Laden dauern, bis /health 200 sagt.
# Gemessen (RTX 5080, Modell im Dateipuffer): 2 s; von der Platte beim
# Kaltstart ein Vielfaches. cuda_abwarten davor braucht hoechstens
# 150 s (120 s und eine letzte Pruefung); zusammen mit dem Probesatz
# (60 s) sind das 360 s, unter TimeoutStartSec der Unit (420 s).
LLAMA_LAUSCHT_FRIST_S = 150
# Der Probesatz, gemessen am 14.11.2026 auf dem Entwicklungsrechner:
#   auf der Karte   0,35 s der erste, 0,27 s der zweite; 85 bis 89
#                   Token/s (RTX 5080)
#   auf der CPU     6,3 s der erste, 3,3 s der zweite; 5 bis 7 Token/s
#                   (CUDA_VISIBLE_DEVICES leer, 16 Kerne)
# Die ZEIT trennt das nicht sicher: ein schneller Prozessor schafft
# einen kurzen Satz in drei Sekunden. Die RATE trennt es -- sie haengt
# nicht an der Laenge des Satzes. Darum beides: eine Mindestrate, die
# keine CPU erreicht und jede Karte, auf die das Modell passt, und eine
# Zeitgrenze fuer alles, was sonst haengt.
LLAMA_SATZ_FRIST_S = 6.0
LLAMA_TOKEN_S_MIN = 20.0
# So lange wartet die Pruefung hoechstens auf die Antwort. Mit dem
# Warten auf CUDA (120 s) und dem Laden (150 s) bleibt das unter
# TimeoutStartSec der Unit.
LLAMA_SATZ_WARTEN_S = 60
# Ab so viel Grafikspeicher gilt die PID als "rechnet auf der Karte".
# llama-server haelt mit gemma4 12b 9,6 GB; ein Prozess, der nur einen
# CUDA-Kontext geoeffnet und nichts ausgelagert hat, liegt bei 300 MB.
LLAMA_KARTE_MIN_MIB = 2000

PROBE_SYSTEM = ("Du bist Fachuebersetzer fuer christliche Predigttexte. "
                "Uebersetze den Abschnitt von Deutsch nach Englisch.\n"
                "Regeln:\n- Gib ausschliesslich die Uebersetzung aus. "
                "Keine Erklaerung, keine Anfuehrungszeichen, kein Markdown.")
# Ein Satz ohne Bibeltext und ohne Namen -- er steht im Repo und im
# Journal.
PROBE_TEXT = ("Guten Morgen, wir beginnen jetzt mit dem Gottesdienst und "
              "freuen uns, dass ihr alle gekommen seid.")

_JOURNAL = bool(os.environ.get("JOURNAL_STREAM")) and not sys.stdout.isatty()


def sag(text):
    print(f"startkette: {text}", flush=True)


def warne(text):
    print(f"{'<4>' if _JOURNAL else ''}startkette: WARNUNG: {text}",
          flush=True)


def _zahl(name, vorgabe):
    try:
        return float(os.environ.get(name, "") or vorgabe)
    except ValueError:
        return float(vorgabe)


# ---------------------------------------------------------------- Dateien

def ordner():
    return Path(os.environ.get("DEVARENU_KETTE_ORDNER")
                or HIER / "update" / "startkette")


def _schreiben(name, daten):
    ziel = ordner() / name
    try:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        neben = ziel.with_name(ziel.name + f".{os.getpid()}.neu")
        neben.write_text(json.dumps(daten, ensure_ascii=False) + "\n",
                         encoding="utf-8")
        os.replace(neben, ziel)
    except OSError:
        pass                # eine Auskunft, kein Betriebsteil


def _lesen(name):
    try:
        d = json.loads((ordner() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def schreiben(schritt, zustand, grund="", dauer_s=None, pid=None, **mehr):
    """Haelt fest, wie ein Schritt dasteht. datei: fuer die zwei
    Aufrufer von "karte" (karte-llama, karte-whisper)."""
    datei = mehr.pop("datei", schritt)
    d = {"schritt": schritt, "zustand": zustand,
         "grund": " ".join(str(grund or "").split())[:200],
         "dauer_s": None if dauer_s is None else round(float(dauer_s), 1),
         "pid": int(pid) if pid else None,
         "zeit": time.strftime("%Y-%m-%d %H:%M:%S")}
    d.update(mehr)
    _schreiben(f"{datei}.json", d)
    return d


def pid_lebt(pid):
    try:
        return bool(pid) and Path(f"/proc/{int(pid)}").exists()
    except (TypeError, ValueError):
        return False


def lesen(datei, nur_lebend=True):
    """Der Stand eines Schritts, oder None. Mit nur_lebend gilt er nur,
    solange der Prozess lebt, fuer den er geschrieben wurde."""
    d = _lesen(f"{datei}.json")
    if d is None:
        return None
    if nur_lebend and d.get("pid") and not pid_lebt(d["pid"]):
        return None
    return d


# ---------------------------------------------------------------- Zaehler

def fehlstarts(schritt):
    d = _lesen(f"{schritt}.zaehler") or {}
    try:
        return max(0, int(d.get("fehlstarts", 0)))
    except (TypeError, ValueError):
        return 0


def fehlstart_zaehlen(schritt, grund=""):
    """Zaehlt einen gescheiterten Start und gibt die neue Zahl zurueck."""
    n = fehlstarts(schritt) + 1
    _schreiben(f"{schritt}.zaehler",
               {"fehlstarts": n, "grund": str(grund)[:200],
                "zeit": time.strftime("%Y-%m-%d %H:%M:%S")})
    return n


def zaehler_zuruecksetzen(schritt):
    try:
        (ordner() / f"{schritt}.zaehler").unlink(missing_ok=True)
    except OSError:
        pass


def nach_fehlschlag(schritt, grund, schon_gezaehlt=False):
    """Die eine Entscheidung nach einem gescheiterten Schritt.

    Zurueck (neu_starten, versuch): neu_starten heisst, der Aufrufer
    beendet sich und laesst systemd neu starten. Beim VERSUCHE-ten
    Fehlschlag False -- dann bleibt es beim Lauf auf der CPU, und der
    Zaehler beginnt von vorn.

    schon_gezaehlt: der Aufrufer hat den Versuch schon zu Beginn
    gezaehlt (llama_schritt) -- dann nicht noch einmal."""
    n = fehlstarts(schritt) if schon_gezaehlt \
        else fehlstart_zaehlen(schritt, grund)
    hoechstens = int(_zahl("DEVARENU_KETTE_VERSUCHE", VERSUCHE))
    if n < hoechstens:
        return True, n
    zaehler_zuruecksetzen(schritt)
    return False, n


# ------------------------------------------------------- Gilt die Kette?

def gilt_nicht():
    """Grund, warum hier keine Kette gilt, oder ''. Dieselbe Frage wie
    vor dem Warten auf CUDA: kein nvidia-smi, oder Testmodus."""
    return cuda_abwarten.ohne_warten()


def gilt_im_server():
    """Fuer server.py: nur im Dienst (die Unit setzt die Variable), und
    nur, wo die Kette ueberhaupt gilt."""
    return os.environ.get("DEVARENU_STARTKETTE") == "1" and not gilt_nicht()


# ------------------------------------------------- Wer haelt die Karte?

def karten_prozesse(nvidia_smi=None):
    """[(pid, pfad, MiB oder None)] der Rechenprozesse auf der Karte,
    oder None, wenn nvidia-smi fehlt oder nicht antwortet.

    None heisst "weiss nicht" und ist etwas anderes als die leere
    Liste."""
    nvidia_smi = nvidia_smi or os.environ.get("DEVARENU_NVIDIA_SMI",
                                              "nvidia-smi")
    try:
        a = subprocess.run(
            [nvidia_smi, "--query-compute-apps=pid,process_name,used_memory",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
            stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if a.returncode != 0:
        return None
    prozesse = []
    for zeile in a.stdout.splitlines():
        t = [x.strip() for x in zeile.split(",")]
        if len(t) < 3:
            continue
        try:
            pid = int(t[0])
        except ValueError:
            continue
        try:
            mib = int(float(t[2]))
        except ValueError:
            mib = None              # "[N/A]": da, Groesse unbekannt
        prozesse.append((pid, t[1], mib))
    return prozesse


def llama_auf_der_karte(pid, prozesse):
    """(MiB, gefunden) fuer llama-server.

    Mit PID: genau dieser Prozess. Ohne (das Update kennt sie nicht
    immer): jeder llama-server, der nicht zu Ollama gehoert -- Ollamas
    Laeufer heisst auch so, steht aber unter einem Pfad mit "ollama"."""
    if pid:
        eigene = [m for p, _pfad, m in prozesse if p == int(pid)]
    else:
        eigene = [m for _p, pfad, m in prozesse
                  if Path(pfad).name.startswith("llama-server")
                  and "ollama" not in pfad.lower()]
    if not eigene:
        return 0, False
    if any(m is None for m in eigene):
        return None, True
    return sum(eigene), True


# ------------------------------------------------------ llama-server

def _holen(adresse, daten=None, kopf=None, frist=5):
    """(status, geparstes JSON oder None). Status 0: keine Verbindung."""
    b = urllib.request.Request(adresse, headers=dict(kopf or {}))
    if daten is not None:
        b.data = json.dumps(daten).encode("utf-8")
        b.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(b, timeout=frist) as a:
            roh = a.read()
            status = a.status
    except urllib.error.HTTPError as f:
        return f.code, None
    except Exception:
        return 0, None
    try:
        return status, json.loads(roh)
    except ValueError:
        return status, None


def llama_pruefen(url, pid=None, mit_karte=True, lauscht_frist=None,
                  satz_frist=None, schlafen=time.sleep):
    """Lauscht llama-server, rechnet er auf der Karte, uebersetzt er?

    Zurueck ein dict. "ok" sagt, ob alles besteht; "stufe" nennt, woran
    es lag (lauscht, karte, satz); dazu die Zeiten jeder Stufe.

    DIE Pruefung: als ExecStartPost bei jedem Start und als Probe beim
    Update (llama_einrichten.py).

    mit_karte=False laesst die Frage nach der Karte aus -- fuer Rechner
    ohne NVIDIA und den Testmodus. pid: die Haupt-PID der Unit; stirbt
    sie waehrend des Wartens, wird nicht bis zur Frist gewartet."""
    import sprachmodell
    lauscht_frist = (_zahl("DEVARENU_KETTE_LAUSCHT_FRIST",
                           LLAMA_LAUSCHT_FRIST_S)
                     if lauscht_frist is None else lauscht_frist)
    satz_frist = (_zahl("DEVARENU_KETTE_SATZ_FRIST", LLAMA_SATZ_FRIST_S)
                  if satz_frist is None else satz_frist)
    url = url.rstrip("/")
    erg = {"ok": False, "grund": "", "stufe": "lauscht"}
    kopf = sprachmodell._kopf()

    # 1. Lauscht.
    beginn = time.monotonic()
    while True:
        status, _ = _holen(f"{url}/health", kopf=kopf, frist=5)
        if status == 200:
            break
        if pid and not pid_lebt(pid):
            return dict(erg, grund="llama-server hat sich beendet, bevor "
                                   "er antwortete",
                        lauscht_s=round(time.monotonic() - beginn, 1))
        if time.monotonic() - beginn > lauscht_frist:
            return dict(erg, grund=f"llama-server kam nicht hoch (kein "
                                   f"/health in {lauscht_frist:.0f} s)",
                        lauscht_s=round(time.monotonic() - beginn, 1))
        schlafen(1 if lauscht_frist < 30 else 2)
    erg["lauscht_s"] = round(time.monotonic() - beginn, 1)

    # 2. Auf der Karte. Nach /health 200 ist das Modell geladen -- was
    # dann nicht im Grafikspeicher liegt, liegt im Arbeitsspeicher.
    erg["stufe"] = "karte"
    if mit_karte:
        prozesse = karten_prozesse()
        if prozesse is None:
            return dict(erg, grund="nvidia-smi antwortet nicht -- ob "
                                   "llama-server auf der Karte rechnet, "
                                   "laesst sich nicht sagen")
        mib, gefunden = llama_auf_der_karte(pid, prozesse)
        erg["karte_mib"] = mib
        if not gefunden:
            return dict(erg, grund="llama-server rechnet nicht auf der "
                                   "Grafikkarte (laut nvidia-smi haelt er "
                                   "keinen Grafikspeicher)")
        if mib is not None and mib < LLAMA_KARTE_MIN_MIB:
            return dict(erg, grund=f"llama-server haelt nur {mib} MB "
                                   f"Grafikspeicher -- das Modell liegt "
                                   f"nicht auf der Karte")

    # 3. Uebersetzt, in vertretbarer Zeit. Die Anfrage genau so, wie der
    # Betrieb sie stellt.
    erg["stufe"] = "satz"
    adresse, rumpf, kopf = sprachmodell.anfrage(
        sprachmodell.LLAMA, PROBE_SYSTEM, PROBE_TEXT)
    # Der Weg aus der Anfrage, der Server aus dem Aufruf: die Unit nennt
    # ihren Port selbst.
    adresse = url + adresse[len(sprachmodell.llama_url()):]
    t0 = time.perf_counter()
    status, d = _holen(adresse, daten=rumpf, kopf=kopf,
                       frist=LLAMA_SATZ_WARTEN_S)
    dauer = time.perf_counter() - t0
    erg["s"] = round(dauer, 2)
    if status != 200 or not isinstance(d, dict):
        return dict(erg, grund=f"Uebersetzungsaufruf scheiterte "
                               f"(Status {status or 'keine Verbindung'})")
    m = (d.get("choices") or [{}])[0].get("message") or {}
    text = sprachmodell.bereinigen(m.get("content") or "")
    gedacht = (m.get("reasoning_content") or "").strip()
    token = (d.get("usage") or {}).get("completion_tokens")
    tempo = (d.get("timings") or {}).get("predicted_per_second")
    erg.update(text=text, token=token,
               token_s=round(tempo, 1) if tempo else None)
    if not text:
        return dict(erg, grund="die Probe kam leer zurueck")
    if gedacht or "</think>" in (m.get("content") or ""):
        return dict(erg, grund="das Modell denkt trotz abgeschaltetem "
                               "Denken")
    if token and token > 120:
        return dict(erg, grund=f"zu lange Antwort ({token} Token) -- "
                               f"nicht nur die Uebersetzung")
    if dauer > satz_frist:
        return dict(erg, grund=f"der Probesatz brauchte {dauer:.1f} s "
                               f"(Grenze {satz_frist:.0f} s) -- zu langsam "
                               f"fuer den Livebetrieb")
    rate_min = _zahl("DEVARENU_KETTE_TOKEN_S_MIN", LLAMA_TOKEN_S_MIN)
    if tempo and tempo < rate_min:
        return dict(erg, grund=f"der Probesatz kam mit {tempo:.1f} Token/s "
                               f"(mindestens {rate_min:.0f}) -- so rechnet "
                               f"eine CPU, keine Grafikkarte")
    return dict(erg, ok=True, stufe="", grund="")


def llama_schritt(programm, port, pid=None):
    """ExecStartPost von devarenu-llama.service. Rueckgabe 0 oder 1.

    1 heisst: systemd beendet llama-server und startet ihn neu."""
    pid = pid or os.environ.get("MAINPID") or None
    try:
        pid = int(pid) if pid else None
    except ValueError:
        pid = None
    beginn = time.monotonic()
    grund_ohne = gilt_nicht()
    if grund_ohne:
        schreiben("llama", ENTFAELLT, grund_ohne, 0.0, pid=pid)
        sag(f"llama-server wird nicht geprueft: {grund_ohne}")
        return 0
    # Der Versuch zaehlt GLEICH, nicht erst nach dem Fehlschlag: bricht
    # systemd den Start ab (TimeoutStartSec), ehe diese Pruefung fertig
    # ist, kaeme sie nie zum Zaehlen -- und Restart=on-failure startete
    # ohne Ende neu. Ein Erfolg setzt den Zaehler zurueck.
    versuch = fehlstart_zaehlen("llama", "Pruefung begonnen")
    schreiben("llama", LAEUFT, "", None, pid=pid, versuch=versuch)
    # Sieht das Programm ueberhaupt eine Karte? Dieselbe Frage wie vor
    # dem Start -- hier nur, um den Grund nennen zu koennen.
    erg = llama_pruefen(f"http://127.0.0.1:{port}", pid=pid)
    dauer = time.monotonic() - beginn
    zeiten = (f"lauscht nach {erg.get('lauscht_s', '-')} s"
              + (f", haelt {erg['karte_mib']} MB Grafikspeicher"
                 if erg.get("karte_mib") else "")
              + (f", Probesatz {erg['s']} s" if "s" in erg else "")
              + (f" ({erg['token_s']} Token/s)" if erg.get("token_s")
                 else ""))
    mehr = {k: erg.get(k) for k in ("lauscht_s", "karte_mib", "s", "token_s")
            if erg.get(k) is not None}
    if erg["ok"]:
        zaehler_zuruecksetzen("llama")
        schreiben("llama", OK, "", dauer, pid=pid, versuch=versuch, **mehr)
        sag(f"llama-server besteht nach {dauer:.1f} s ({versuch}. Start): "
            f"{zeiten}")
        return 0
    grund = erg["grund"]
    if erg.get("stufe") == "karte":
        _gefunden, was = cuda_abwarten.llama_pruefen(programm)
        grund += f" [--list-devices: {was}]"
    neu_starten, n = nach_fehlschlag("llama", grund, schon_gezaehlt=True)
    if neu_starten:
        schreiben("llama", NEUSTART, grund, dauer, pid=pid, versuch=n, **mehr)
        warne(f"llama-server besteht die Startpruefung nicht ({n}. von "
              f"{VERSUCHE} Starts, nach {dauer:.1f} s; {zeiten}): {grund}. "
              f"Er wird beendet und neu gestartet.")
        return 1
    schreiben("llama", GESCHEITERT, grund, dauer, pid=pid, versuch=n, **mehr)
    warne(f"llama-server besteht die Startpruefung auch beim {n}. Start "
          f"nicht ({zeiten}): {grund}. Er laeuft so weiter -- vermutlich "
          f"auf der CPU und zu langsam fuer den Livebetrieb. Das Pult "
          f"zeigt es an.")
    return 0


# --------------------------------------------------------------- Der Stand

BESCHRIFTUNG = {
    "karte": ("Grafikkarte", "Graphics card"),
    "llama": ("Sprachmodell (llama-server)", "Language model (llama-server)"),
    "whisper": ("Spracherkennung (Whisper)", "Speech recognition (Whisper)"),
    "bereit": ("Bereit", "Ready"),
}


def _karte_zusammen():
    """Der Schritt "karte" aus den beiden Aufrufen von cuda_abwarten."""
    teile = [d for d in (lesen("karte-llama", nur_lebend=False),
                         lesen("karte-whisper", nur_lebend=False)) if d]
    if not teile:
        return None
    for zustand in (GESCHEITERT, LAEUFT, OK, ENTFAELLT):
        passend = [d for d in teile if d.get("zustand") == zustand]
        if passend:
            d = dict(passend[-1])
            d["dauer_s"] = max((x.get("dauer_s") or 0) for x in teile)
            return d
    return dict(teile[-1])


def _llama_unit_datei():
    wo = Path(os.environ.get("DEVARENU_UNIT_ORDNER", "/etc/systemd/system"))
    return wo / "devarenu-llama.service"


def llama_unit_da():
    """Gibt es devarenu-llama.service auf diesem Rechner? (Dieselbe
    Frage wie teile.llama_eingerichtet, hier ohne dessen Importe.)"""
    return _llama_unit_datei().is_file()


def llama_unit_prueft_sich():
    """Ruft die installierte Unit die Startpruefung auf? Bis 0.5.5 tat
    sie es nicht -- und bis das Update sie neu schreibt, laeuft
    llama-server noch so."""
    try:
        text = _llama_unit_datei().read_text(encoding="utf-8",
                                             errors="replace")
    except OSError:
        return False
    return any(z.startswith("ExecStartPost=") and "startkette.py llama" in z
               for z in text.splitlines())


def llama_unit_zustand():
    """Was systemd ueber devarenu-llama.service sagt: active,
    activating, inactive, failed ... oder "" (nicht zu ermitteln). Das
    darf jeder Benutzer fragen, root braucht es nicht."""
    befehl = os.environ.get("DEVARENU_SYSTEMCTL", "systemctl").split()
    try:
        a = subprocess.run(befehl + ["is-active", "devarenu-llama.service"],
                           capture_output=True, text=True, timeout=10,
                           stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (a.stdout.strip().splitlines() or [""])[0]


def stand(llama_erwartet=None):
    """Die Kette, wie sie jetzt dasteht: eine Liste von dicts in der
    Reihenfolge der Schritte (ohne "bereit" -- das setzt der Server,
    der weiss, ob er selbst so weit ist).

    llama_erwartet: gibt es devarenu-llama.service auf diesem Rechner?
    Ohne (Ollama uebersetzt, oder ein Arbeitsrechner) entfaellt der
    Schritt. None: nachsehen."""
    if llama_erwartet is None:
        llama_erwartet = llama_unit_da()

    def leer(schritt, zustand=WARTET, grund=""):
        return {"schritt": schritt, "zustand": zustand, "grund": grund,
                "dauer_s": None}
    aus = [_karte_zusammen() or leer("karte", ENTFAELLT if gilt_nicht()
                                     else WARTET, gilt_nicht())]
    if llama_erwartet is False:
        aus.append(leer("llama", ENTFAELLT,
                        "devarenu-llama.service ist nicht eingerichtet"))
    else:
        aus.append(lesen("llama") or leer("llama"))
    aus.append(lesen("whisper") or leer("whisper"))
    return [{k: d.get(k) for k in ("schritt", "zustand", "grund", "dauer_s",
                                   "versuch") if k in d}
            for d in aus]


def gescheiterte(schritte):
    return [s for s in schritte if s.get("zustand") == GESCHEITERT]


def als_zeilen(schritte):
    """Fuer Journal, Bericht und --stand."""
    aus = []
    for s in schritte:
        name = BESCHRIFTUNG.get(s["schritt"], (s["schritt"],))[0]
        zeile = f"{name:28} {s.get('zustand', '?')}"
        if s.get("dauer_s") is not None:
            zeile += f", {s['dauer_s']} s"
        if s.get("versuch") and s.get("versuch") > 1:
            zeile += f", {s['versuch']}. Start"
        if s.get("grund"):
            zeile += f" -- {s['grund']}"
        aus.append(zeile)
    return aus


def main(argv):
    if argv[1:2] == ["llama"] and len(argv) >= 4:
        try:
            return llama_schritt(argv[2], argv[3])
        except Exception as f:          # noqa: BLE001
            # Ein Fehler in der PRUEFUNG ist kein Befund ueber
            # llama-server: dann laeuft er, wie er bis 0.5.5 lief.
            warne(f"Startpruefung von llama-server misslang selbst "
                  f"({type(f).__name__}: {str(f)[:100]}) -- llama-server "
                  f"laeuft ungeprueft weiter")
            return 0
    if argv[1:2] == ["--stand"]:
        for z in als_zeilen(stand()):
            print(z)
        return 0
    print("Aufruf: startkette.py llama <llama-server> <port> | --stand")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
