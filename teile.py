#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Die grossen Teile: Sprachmodell, Spracherkennung, Stimmen, Torch.

Sie liegen nicht im Repo -- zusammen sind es rund vierzehn Gigabyte,
und ein git-Bundle damit ginge auf keinen Stick. Im Repo steht nur
teile.json: welche Datei wohin gehoert, wie gross sie ist und welche
Pruefsumme sie hat.

    python teile.py --erfassen      teile.json aus dieser Platte bauen
    python teile.py --pruefen       liegt alles da, und stimmt es?
    python teile.py --einspielen    Fehlendes aus einem Ordner holen
    python teile.py --aufraeumen    Ersetztes wegraeumen

WARUM UEBERHAUPT
----------------
Bis 0.2.12 konnte ein Update alles ausser den grossen Teilen. Ein
Wechsel des Sprachmodells war damit ein Besuch vor Ort. Modelle
aendern sich selten -- aber sie KOENNEN sich aendern, und dann soll
ein Stick genuegen.

WAS HIER NICHT GERATEN WIRD
---------------------------
Der Ort der Ollama-Ablage. Drei Rechner, drei Orte: /usr/share/ollama
beim Installierskript, /var/lib/ollama beim Arch-Paket, und anderswo,
wenn jemand OLLAMA_MODELS gesetzt hat. Gefragt wird
systemcheck.ollama_ablage().

ERST PRUEFEN, DANN ANFASSEN
---------------------------
--einspielen sieht ZUERST nach, ob alles Noetige da ist und ob der
Platz reicht. Fehlt etwas, wird gar nichts geaendert. Ein halb
eingespieltes Modell ist schlimmer als ein altes.
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import config

DATEI = config.BASIS / "teile.json"

# Pruefsummen von acht Gigabyte zu rechnen dauert. Gemerkt wird, was
# schon einmal gerechnet wurde -- erkannt an Groesse und Aenderungszeit.
# Aendert sich eine davon, wird neu gerechnet.
PUFFER = config.BASIS / ".teile-pruefsummen.json"


def ollama_ort():
    """Die Ollama-Ablage, oder None."""
    try:
        import systemcheck
        return systemcheck.ollama_ablage()
    except Exception:
        return None


def orte():
    """Wo die grossen Teile liegen. Schluessel ist die Art."""
    o = {
        "whisper": config.BASIS / "models",
        "stimmen": config.BASIS / "voices",
        # llama-server (0.5.2): Archiv, CUDA-Laufzeit und Modell.
        # Eingerichtet von llama_einrichten.py, das sie hier findet.
        "llama": Path(getattr(config, "LLAMA_ORDNER",
                              config.BASIS / "sprachmodell")),
    }
    ablage = ollama_ort()
    if ablage:
        o["ollama"] = Path(ablage)
    return o


# ------------------------------------------------- Was dazugehoert
#
# Bis 0.4.1 nahm --erfassen schlicht ALLES, was unter voices/, models/
# und in der Ollama-Ablage lag. Das ist der Grund, warum teile.json nie
# im Repo stand, obwohl dieses Modul behauptet, sie stehe dort:
#
#   * voices/ traegt auf einem Entwicklungsrechner auch Stimmen, die
#     gar nicht eingestellt sind -- die Kandidaten aus den Messungen
#     von 0.4.0 zum Beispiel. Die haetten jeden Stick mitgeschleppt.
#   * Die Ollama-Ablage ist ein gemeinsamer Ordner. Auf dem Rechner,
#     auf dem erfasst wurde, lagen darin neun fremde Modelle mit rund
#     150 GB. Eine teile.json daraus haette jedem, der ins Repo sieht,
#     die Modellsammlung dieses Rechners aufgezaehlt.
#
# Darum wird jetzt nicht aufgesammelt, sondern aufgezaehlt: was in
# config.STIMMEN steht, das Whisper-Modell aus config.WHISPER_MODELL
# und genau das eine Sprachmodell aus config.LIVE_MODELL.


def stimmdateien():
    """Die Dateien der eingestellten Stimmen, relativ zu voices/.

    Je Stimme zwei: das Netz und seine Beschreibung. Ohne die
    Beschreibung laesst Piper sich nicht laden -- sie zu vergessen
    ergibt eine Sprache, die am Pult waehlbar ist und stumm bleibt."""
    namen = []
    for sprache, pfad in sorted(config.STIMMEN.items()):
        if not pfad:
            continue
        name = Path(pfad).name
        namen.append((sprache, f"{name}.onnx"))
        namen.append((sprache, f"{name}.onnx.json"))
    return namen


def ollama_dateien():
    """Manifest und Blobs genau des Live-Modells, relativ zur Ablage.

    Das Manifest nennt seine Blobs selbst. Es auszulesen ist der
    einzige Weg, der nicht raet: Blobs tragen den Namen ihrer
    Pruefsumme, und welche zu welchem Modell gehoeren, steht nirgends
    sonst."""
    ablage = ollama_ort()
    if not ablage:
        return []
    ablage = Path(ablage)
    name = config.LIVE_MODELL
    if ":" in name:
        modell, marke = name.split(":", 1)
    else:
        modell, marke = name, "latest"
    # Ollama legt Manifeste unter registry/<ns>/<modell>/<marke> ab.
    treffer = list(ablage.glob(f"manifests/*/*/{modell}/{marke}"))
    if not treffer:
        return []
    manifest = treffer[0]
    dateien = [str(manifest.relative_to(ablage))]
    try:
        d = json.loads(manifest.read_text(encoding="utf-8"))
    except Exception:
        return dateien
    schichten = list(d.get("layers") or [])
    if d.get("config"):
        schichten.append(d["config"])
    for s in schichten:
        verdauung = str(s.get("digest", ""))
        if not verdauung:
            continue
        # sha256:abcd... heisst als Datei sha256-abcd...
        blob = ablage / "blobs" / verdauung.replace(":", "-")
        if blob.is_file():
            dateien.append(str(blob.relative_to(ablage)))
    return dateien


def sollteile():
    """Was dazugehoert: (art, relativer Pfad). Ohne Platte zu lesen."""
    soll = []
    for _sprache, datei in stimmdateien():
        soll.append(("stimmen", datei))
    wurzel = orte()["whisper"]
    if wurzel.is_dir():
        for pfad in sorted(wurzel.rglob("*")):
            if pfad.is_file() and not pfad.is_symlink():
                soll.append(("whisper", str(pfad.relative_to(wurzel))))
    for datei in ollama_dateien():
        soll.append(("ollama", datei))
    for name in llama_dateien():
        soll.append(("llama", name))
    return soll


def llama_dateien():
    """Was llama-server braucht: Archiv, CUDA-Laufzeit, Modell."""
    return [n for n in (getattr(config, "LLAMA_ARCHIV", ""),
                        getattr(config, "LLAMA_CUDART", ""),
                        getattr(config, "LLAMA_GGUF_NAME", "")) if n]


def _puffer_laden():
    try:
        return json.loads(PUFFER.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _puffer_speichern(p):
    try:
        PUFFER.write_text(json.dumps(p, indent=1) + "\n", encoding="utf-8")
    except OSError:
        pass


def summe(pfad, puffer=None):
    """sha256 einer Datei, mit Zwischenspeicher."""
    pfad = Path(pfad)
    st = pfad.stat()
    kennung = f"{st.st_size}:{int(st.st_mtime)}"
    schluessel = str(pfad)
    if puffer is not None:
        eintrag = puffer.get(schluessel)
        if eintrag and eintrag.get("kennung") == kennung:
            return eintrag["sha256"]
    h = hashlib.sha256()
    with open(pfad, "rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    wert = h.hexdigest()
    if puffer is not None:
        puffer[schluessel] = {"kennung": kennung, "sha256": wert}
    return wert


def erfassen():
    """Baut teile.json aus dem, was dazugehoert.

    Aufgezaehlt, nicht aufgesammelt: siehe sollteile(). Fehlt etwas,
    bricht es ab -- eine teile.json mit einer Luecke verspricht einer
    Gemeinde eine Sprache, die auf ihrem Rechner stumm bleibt."""
    puffer = _puffer_laden()
    o = orte()
    eintraege = []
    fehlt = []
    for art, rel in sollteile():
        wurzel = o.get(art)
        if wurzel is None:
            fehlt.append(f"{art}/{rel} (kein Ablageort)")
            continue
        pfad = wurzel / rel
        if not pfad.is_file():
            fehlt.append(f"{art}/{rel}")
            continue
        eintraege.append({
            "art": art,
            "pfad": rel,
            "bytes": pfad.stat().st_size,
            "sha256": summe(pfad, puffer),
        })
    _puffer_speichern(puffer)
    if fehlt:
        print("  Es fehlt auf dieser Platte:")
        for x in fehlt[:12]:
            print(f"    {x}")
        if len(fehlt) > 12:
            print(f"    ... und {len(fehlt) - 12} weitere")
        print("  teile.json NICHT geschrieben. Erst: bash einrichten.sh")
        return 1
    nach_art = {}
    for e in eintraege:
        nach_art[e["art"]] = nach_art.get(e["art"], 0) + 1
    for art, n in sorted(nach_art.items()):
        print(f"  {art}: {n} Dateien")
    gesamt = sum(e["bytes"] for e in eintraege)
    DATEI.write_text(json.dumps({
        "fassung": config.VERSION,
        "hinweis": "Erzeugt von teile.py --erfassen. Nur Metadaten -- die "
                   "Dateien selbst liegen nicht im Repo.",
        "stimmen": sorted(sp for sp, p in config.STIMMEN.items() if p),
        "whisper": config.WHISPER_MODELL,
        "sprachmodell": config.LIVE_MODELL,
        "bytes": gesamt,
        "teile": eintraege,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n{len(eintraege)} Teile, {gesamt / 1e9:.1f} GB -> {DATEI.name}")
    return 0


def laden():
    if not DATEI.exists():
        return None
    return json.loads(DATEI.read_text(encoding="utf-8"))


def lage():
    """(fehlend, abweichend, vorhanden) gegenueber teile.json."""
    d = laden()
    if d is None:
        return None
    puffer = _puffer_laden()
    o = orte()
    fehlend, abweichend, da = [], [], []
    for e in d["teile"]:
        wurzel = o.get(e["art"])
        if wurzel is None:
            fehlend.append(e)
            continue
        ziel = wurzel / e["pfad"]
        if not ziel.is_file():
            fehlend.append(e)
        elif ziel.stat().st_size != e["bytes"] or \
                summe(ziel, puffer) != e["sha256"]:
            abweichend.append(e)
        else:
            da.append(e)
    _puffer_speichern(puffer)
    return fehlend, abweichend, da


# ----------------------------------------------------- Stueckeln
#
# FAT32 kann keine Datei ueber 4 GB. Das Sprachmodell allein ist
# groesser. Bis 0.3.0 hiess die Antwort darauf: FAT32 ablehnen und den
# Stick neu formatieren lassen. Das ist eine Zumutung fuer jemanden,
# der nur einen Stick bringen soll -- und Sticks kommen nun einmal
# formatiert an.
#
# Also stueckeln. Die Grenze liegt bei 3,5 GB und nicht bei 4: FAT32
# kann 4 GiB minus ein Byte, und ein Rest von einer halben Milliarde
# Byte kostet nichts ausser einer weiteren Datei.
#
# Zusammengesetzt wird gegen die sha256 aus teile.json geprueft. Passt
# sie nicht, wird NICHTS angefasst -- weder das alte Modell noch das
# halbe neue. Ein halb eingespieltes Modell ist schlimmer als ein
# altes, und das galt hier schon vorher.
STUECK = 3_500_000_000


def stueckname(pfad, nummer):
    return Path(f"{pfad}.teil{nummer:02d}")


def stueckeln(quelle, zielpfad, groesse=STUECK):
    """Schreibt quelle in Stuecke. Gibt die Anzahl zurueck.

    Bleibt die Datei unter der Grenze, wird sie schlicht kopiert und 0
    zurueckgegeben -- der Normalfall soll nicht teurer werden, nur
    weil der Ausnahmefall abgedeckt ist.

    Der Lesepuffer ist hoechstens so gross wie ein Stueck. Der erste
    Anlauf las feste 1 MiB und zaehlte danach: bei einer Stueckgrenze
    unter 1 MiB landete damit die ganze Datei in einem Stueck. Im
    Betrieb waere das nie aufgefallen -- dort ist die Grenze 3,5 GB --,
    im Pruefstand mit kleinen Attrappen sofort."""
    quelle = Path(quelle)
    zielpfad = Path(zielpfad)
    if quelle.stat().st_size <= groesse:
        shutil.copy2(quelle, zielpfad)
        return 0

    puffer = min(1 << 20, groesse)
    n = 0
    with open(quelle, "rb") as ein:
        while True:
            erstes = ein.read(puffer)
            if not erstes:
                break
            geschrieben = 0
            with open(stueckname(zielpfad, n), "wb") as aus:
                aus.write(erstes)
                geschrieben += len(erstes)
                while geschrieben < groesse:
                    weiter = ein.read(min(puffer, groesse - geschrieben))
                    if not weiter:
                        break
                    aus.write(weiter)
                    geschrieben += len(weiter)
            n += 1
    return n


def stuecke_von(pfad):
    """Alle Stuecke einer Datei, in der richtigen Reihenfolge."""
    pfad = Path(pfad)
    gefunden = sorted(pfad.parent.glob(pfad.name + ".teil[0-9][0-9]"))
    return gefunden


def zusammensetzen(quellpfad, zielpfad, erwartet_sha, erwartet_bytes):
    """Setzt Stuecke zusammen und prueft. (gelungen, grund).

    Geschrieben wird zuerst NEBEN das Ziel und erst nach bestandener
    Pruefung umbenannt. Bricht der Strom mittendrin aus, liegt ein
    Bruchstueck mit fremdem Namen da -- und nicht ein halbes Modell an
    der Stelle, an der der Dienst eines erwartet."""
    stuecke = stuecke_von(quellpfad)
    if not stuecke:
        return False, "keine Stuecke"
    zielpfad = Path(zielpfad)
    zwischen = zielpfad.with_name(zielpfad.name + ".halb")
    h = hashlib.sha256()
    gesamt = 0
    try:
        with open(zwischen, "wb") as aus:
            for st in stuecke:
                with open(st, "rb") as ein:
                    while True:
                        b = ein.read(1 << 20)
                        if not b:
                            break
                        aus.write(b)
                        h.update(b)
                        gesamt += len(b)
    except OSError as e:
        zwischen.unlink(missing_ok=True)
        return False, f"nicht schreibbar: {str(e)[:70]}"

    if gesamt != erwartet_bytes:
        zwischen.unlink(missing_ok=True)
        return False, (f"Laenge {gesamt} statt {erwartet_bytes} -- "
                       f"ein Stueck fehlt oder ist abgeschnitten")
    if h.hexdigest() != erwartet_sha:
        zwischen.unlink(missing_ok=True)
        return False, "sha256 stimmt nicht"
    zwischen.replace(zielpfad)
    return True, ""


# Woher Stimmen notfalls nachkommen. Dieselbe Quelle wie in
# einrichten.sh -- eine zweite Adresse waere eine zweite Stelle, an der
# jemand sie aendern muesste.
PIPER_BASIS = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def _stimmpfad(dateiname):
    """Der Pfad im Piper-Vorrat zu einer Datei aus voices/.

    voices/ ist flach, der Vorrat ist nach Sprache geschachtelt.
    Umgerechnet wird ueber config.STIMMEN -- dort steht beides."""
    stamm = dateiname.removesuffix(".json").removesuffix(".onnx")
    for pfad in config.STIMMEN.values():
        if pfad and Path(pfad).name == stamm:
            return pfad + dateiname[len(stamm):]
    return None


# Die Piper-Beschreibungen der Stimmen aus config.STIMM_QUELLE.
STIMMEN_REPO = config.BASIS / "stimmen"


def stimm_herkunft(dateiname):
    """Woher eine Datei aus voices/ nachkommt.

    ("netz", Adresse)    herunterladen
    ("repo", Pfad)       liegt im Repo unter stimmen/
    ("stick", None)      gibt es nirgends zum Herunterladen
    (None, None)         unbekannt -- steht nicht in config.STIMMEN

    Seit 0.5.0 liegen nicht mehr alle Stimmen im Piper-Vorrat (Twi,
    Arabisch). Ohne diese Unterscheidung fragte --aus-dem-netz dort nach
    einer Datei, die es nicht gibt, und meldete einen Fehler, der keiner
    ist: die Stimme kommt auf diesem Weg schlicht nicht."""
    stamm = dateiname.removesuffix(".json").removesuffix(".onnx")
    sonder = getattr(config, "STIMM_QUELLE", {}).get(stamm)
    if sonder is not None:
        if dateiname.endswith(".json"):
            return "repo", STIMMEN_REPO / dateiname
        adresse = sonder.get("onnx")
        return ("netz", adresse) if adresse else ("stick", None)
    rel = _stimmpfad(dateiname)
    return ("netz", f"{PIPER_BASIS}/{rel}") if rel else (None, None)


def ausser_stimmen_beschreiben(andere, o=None):
    """Saetze ueber fehlende oder abweichende Teile, die keine Stimmen
    sind -- je Art, mit dem Grund, soweit er sich feststellen laesst.

    Bis zum 28.10.2026 stand hier "N Teile ausser Stimmen fehlen
    (Sprachmodell oder Spracherkennung)". In Rostock waren es die sechs
    Dateien von gemma4:12b, und Ollama hatte das Modell: teile.py fand
    nur die Ablage nicht. Der Satz riet und lag daneben."""
    o = orte() if o is None else o
    saetze = []
    nach_art = {}
    for e in andere:
        nach_art.setdefault(e["art"], []).append(e)
    for art, liste in sorted(nach_art.items()):
        n = len(liste)
        if art == "llama":
            saetze.append(
                f"{n} Teile fuer llama-server fehlen noch "
                f"({', '.join(e['pfad'] for e in liste)}). Sie holt "
                f"llama_einrichten.py beim Update -- aus dem Netz, von "
                f"einem Stick oder aus der Ollama-Ablage. Kein Fehler.")
            continue
        if art == "ollama":
            was = f"{n} Dateien des Sprachmodells {config.LIVE_MODELL}"
            if "ollama" not in o:
                saetze.append(
                    f"{was} lassen sich nicht pruefen: die Ablage von Ollama "
                    f"ist fuer diesen Benutzer nicht auffindbar oder nicht "
                    f"lesbar. Ob Ollama das Modell hat, sagt pruefen.sh.")
                continue
            ort = o["ollama"]
        elif art == "whisper":
            was = f"{n} Dateien der Spracherkennung {config.WHISPER_MODELL}"
            ort = o.get("whisper")
        else:
            was, ort = f"{n} Teile der Art {art}", o.get(art)
        fehlt = sum(1 for e in liste
                    if not (ort and (Path(ort) / e["pfad"]).is_file()))
        if fehlt == n:
            saetze.append(f"{was} fehlen unter {ort}.")
        elif fehlt == 0:
            saetze.append(f"{was} weichen von teile.json ab (anderer Stand).")
        else:
            saetze.append(f"{was}: {fehlt} fehlen, {n - fehlt} weichen ab "
                          f"(unter {ort}).")
    return saetze


def llama_eingerichtet():
    """Steht die Unit von devarenu-llama da? Dann uebersetzt llama-server,
    und die Dateien von Ollama braucht dieser Rechner nicht mehr."""
    import os
    ordner = Path(os.environ.get("DEVARENU_UNIT_ORDNER", "/etc/systemd/system"))
    return (ordner / "devarenu-llama.service").is_file()


def wirklich_fehlend(fehlend, abweichend, o=None, llama=None):
    """Was davon diesem Rechner WIRKLICH fehlt, ausser Stimmen (0.6.0).

    In Rostock meldeten drei Updates hintereinander (29.10., 06.11.,
    13.11.2026) "Nach dem Update fehlen grosse Teile (Stimmen oder
    Modell)", obwohl alles da war. Gezaehlt wurde jede Zeile aus
    teile.json, die hier nicht als Datei zu sehen war -- auch wenn das
    nichts heisst. teile.json fuehrt sechs Dateien von Ollama (Manifest
    und Blobs von gemma4:12b); in Rostock uebersetzt seit 0.5.2
    llama-server, und die Ablage von Ollama kann der Dienstbenutzer nicht
    lesen. orte() kennt dann keinen Ort "ollama", lage() zaehlt die
    sechs als fehlend, und --aus-dem-netz gab deshalb 1 zurueck.

      llama    holt llama_einrichten.py am Ende desselben Updates.
      ollama   wenn die Ablage fuer diesen Benutzer nicht lesbar ist
               (unter /usr/share/ollama ist sie es oft nicht), gilt
               nichts als fehlend: pruefen laesst sich nichts, also wird
               auch nichts behauptet. Und wenn llama-server eingerichtet
               ist, braucht dieser Rechner die Dateien von Ollama gar
               nicht mehr.

    Was bleibt, fehlt wirklich: die Spracherkennung, oder das Modell
    von Ollama auf einem Rechner, der noch mit Ollama uebersetzt und
    dessen Ablage lesbar ist."""
    o = orte() if o is None else o
    llama = llama_eingerichtet() if llama is None else llama
    rest = []
    for e in fehlend + abweichend:
        if e["art"] in ("stimmen", "llama"):
            continue
        if e["art"] == "ollama" and ("ollama" not in o or llama):
            continue
        rest.append(e)
    return rest


def eingeschaltete_sprachen():
    """Die Sprachen, die dieser Rechner anbietet (0.6.2): Ausgangssprache
    und Zielsprachen aus zustand.json -- dieselbe Auswahl wie der Befund
    "stimme_fehlt" am Pult (systemcheck._stimmen). None, wenn sich das
    nicht lesen laesst: dann zaehlt jede Stimme, wie bis 0.6.1."""
    try:
        import zustand as zustandsdatei
        stand = zustandsdatei.laden()[0]
    except Exception:
        return None
    return {stand.get("quelle") or config.AUSGANGSSPRACHE,
            *(stand.get("ziele") or [])}


def sprachen_der_stimme(dateiname):
    """Welche Sprachen aus config.STIMMEN diese Datei aus voices/ nutzen."""
    return {sp for sp, d in stimmdateien() if d == dateiname}


def stimme_gebraucht(dateiname, sprachen):
    """Braucht dieser Rechner diese Stimmdatei? (0.6.2) Ja, wenn eine
    eingeschaltete Sprache sie nutzt -- und auch dann, wenn sich das
    nicht sagen laesst: sprachen None, oder die Datei gehoert zu keiner
    Sprache in config.STIMMEN."""
    if sprachen is None:
        return True
    nutzer = sprachen_der_stimme(dateiname)
    return not nutzer or bool(nutzer & sprachen)


def teil_benennen(e, grund=""):
    """Ein Teil, wie es in der Meldung nach dem Update steht."""
    if e["art"] == "stimmen":
        nutzer = ", ".join(sorted(sprachen_der_stimme(e["pfad"])))
        name = f"Stimme {nutzer + ': ' if nutzer else ''}{e['pfad']}"
    elif e["art"] == "whisper":
        name = f"Spracherkennung {config.WHISPER_MODELL}: {e['pfad']}"
    elif e["art"] == "ollama":
        name = f"Sprachmodell {config.LIVE_MODELL} (Ollama): {e['pfad']}"
    else:
        name = f"{e['art']}/{e['pfad']}"
    return f"{name} ({grund})" if grund else name


def fehlt_zeile(namen, hoechstens=4):
    """Die letzte Zeile fuer aktualisierung.sh: FEHLT|<was fehlt>. (0.6.2)

    Bis 0.6.1 hiess die Meldung nur "fehlen grosse Teile (Stimmen oder
    Modell)", und am Pult stand danach oft kein Befund -- niemand wusste,
    welches Teil gemeint war. Eine Zeile, ohne Anfuehrungszeichen und
    Backslashes: sie wandert in eine MELDUNG."""
    teile_ = list(namen[:hoechstens])
    if len(namen) > hoechstens:
        teile_.append(f"und {len(namen) - hoechstens} weitere")
    zeile = "; ".join(teile_)
    return "FEHLT|" + " ".join(zeile.replace('"', "'")
                               .replace("\\", "/").split())


def _ende(namen):
    """Rueckgabe von aus_dem_netz: 0 ohne fehlendes Teil, sonst 1 und
    davor die Zeile FEHLT|..."""
    if not namen:
        return 0
    print(fehlt_zeile(namen))
    return 1


def aus_dem_netz(nur_stimmen=True):
    """Holt fehlende Stimmen aus dem Netz und prueft sie gegen teile.json.

    Nur Stimmen. Das Sprachmodell und die Spracherkennung kommen ueber
    den Stick: sie sind zusammen zehn Gigabyte, und ein Rechner, der
    sie im Wartungsfenster zieht, haengt am naechsten Sonntag
    womoeglich noch daran.

    Geprueft wird gegen die sha256 aus teile.json, BEVOR die Datei an
    ihren Platz kommt. Eine Stimme, die anders klingt als die
    gemessene, ist keine Verbesserung, sondern eine Ueberraschung.

    Was als fehlend ZAEHLT (0.6.2): nur, was dieser Rechner fuer seine
    eingeschalteten Sprachen braucht (eingeschaltete_sprachen). Fehlende
    Stimmen anderer Sprachen werden geholt, wenn es geht -- schaltet
    jemand die Sprache spaeter ein, ist sie da --, aber ihr Fehlen gibt
    keine 1 und keine Meldung. Die Rueckgabe 1 kommt mit einer letzten
    Zeile FEHLT|<Teile>, die aktualisierung.sh in die Meldung setzt."""
    erg = lage()
    if erg is None:
        print("  Keine teile.json -- nichts nachzuholen.")
        return 0
    fehlend, abweichend, _da = erg
    sprachen = eingeschaltete_sprachen()
    noetig = [e for e in fehlend + abweichend
              if e["art"] == "stimmen" or not nur_stimmen]
    andere = [e for e in fehlend + abweichend if e["art"] != "stimmen"]
    gebraucht = [e for e in noetig if e["art"] != "stimmen"
                 or stimme_gebraucht(e["pfad"], sprachen)]
    nebenbei = [e for e in noetig if e not in gebraucht]
    if nebenbei:
        sp = sorted({s for e in nebenbei for s in sprachen_der_stimme(e["pfad"])})
        print(f"  {len(nebenbei)} Stimmdateien fehlen fuer Sprachen, die "
              f"hier nicht eingeschaltet sind ({', '.join(sp)}). Sie "
              f"werden geholt, wenn es geht; ihr Fehlen zaehlt nicht.")
    # Was davon zaehlt, entscheidet wirklich_fehlend (0.6.0): die Teile
    # fuer llama-server holt llama_einrichten.py, und Ollama-Dateien
    # zaehlen nur, wo Ollama noch uebersetzt und sich pruefen laesst.
    o = orte()
    pflicht = wirklich_fehlend(fehlend, abweichend, o)
    if andere:
        if llama_eingerichtet() and any(e["art"] == "ollama" for e in andere):
            print("  llama-server ist eingerichtet -- die Dateien von "
                  "Ollama braucht dieser Rechner nicht mehr.")
            andere = [e for e in andere if e["art"] != "ollama"]
        for satz in ausser_stimmen_beschreiben(andere, o):
            print(f"  {satz}")
    if pflicht:
        print("  Sprachmodell und Spracherkennung kommen nicht aus dem "
              "Netz, nur ueber einen vollstaendigen Stick.")
    pflicht_namen = [teil_benennen(e) for e in pflicht]
    if not noetig:
        return _ende(pflicht_namen)

    # Kein Netz? Dann gar nicht erst anfangen. 21 Stimmen mal zwei
    # Minuten Zeitgrenze sind fast eine Stunde, in der ein Rechner
    # ohne Leitung nichts tut als warten -- und das im
    # Wartungsfenster, in dem er danach wieder schlafen soll.
    #
    # DEVARENU_KEIN_NETZ=1 schaltet es ausdruecklich ab. Der
    # Pruefstand setzt es: er soll beweisen, dass ein Update OHNE
    # Netz durchlaeuft, und nicht zehn Gigabyte ziehen.
    import os
    import urllib.request
    if os.environ.get("DEVARENU_KEIN_NETZ"):
        print("  Kein Netz (DEVARENU_KEIN_NETZ). Es wird nichts geholt.")
        return _ende([teil_benennen(e, "kein Netz") for e in gebraucht]
                     + pflicht_namen)
    # Gefragt wird nach einer DATEI, die es im Vorrat gibt. Bis zum
    # 28.10.2026 stand hier PIPER_BASIS allein -- ".../resolve/main"
    # ohne Datei. Darauf antwortet Hugging Face 404, urllib wirft
    # HTTPError, und die Probe scheiterte bei jedem Versuch, auch mit
    # bestem Netz. In Rostock kam so keine Stimme.
    #
    # Und: Jede HTTP-Antwort heisst "erreichbar". Nur wer gar keine
    # Antwort bekommt (kein Netz, kein Name, Zeitueberschreitung), hat
    # kein Netz. Ob die einzelne Datei da ist, sagt der Abruf unten.
    import urllib.error
    try:
        urllib.request.urlopen(f"{PIPER_BASIS}/voices.json", timeout=8).close()
    except urllib.error.HTTPError:
        pass
    except Exception as fehler:
        grund = getattr(fehler, "reason", None) or fehler
        print(f"  Der Piper-Vorrat ist nicht erreichbar ({str(grund)[:80]}). "
              f"Es wird nichts geholt.")
        return _ende([teil_benennen(e, "Piper-Vorrat nicht erreichbar")
                      for e in gebraucht] + pflicht_namen)
    wurzel = orte()["stimmen"]
    wurzel.mkdir(parents=True, exist_ok=True)
    geholt, misslungen = 0, []      # misslungen: (Eintrag, Grund)
    for e in noetig:
        art, woher = stimm_herkunft(e["pfad"])
        if art is None:
            misslungen.append((e, "steht nicht in config.STIMMEN"))
            continue
        if art == "stick":
            misslungen.append((e, "kommt nur ueber Stick oder Vorrat, "
                                  "nicht aus dem Netz"))
            continue
        ziel = wurzel / e["pfad"]
        zwischen = ziel.with_name(ziel.name + ".halb")
        try:
            if art == "repo":
                ein = open(woher, "rb")
            else:
                ein = urllib.request.urlopen(woher, timeout=120)
            with ein, open(zwischen, "wb") as aus:
                h = hashlib.sha256()
                gesamt = 0
                while True:
                    b = ein.read(1 << 20)
                    if not b:
                        break
                    aus.write(b)
                    h.update(b)
                    gesamt += len(b)
        except Exception as fehler:
            zwischen.unlink(missing_ok=True)
            # Der Status gehoert dazu: "HTTPError" allein sagt nicht, ob
            # die Datei fehlt (404) oder der Anbieter sperrt (403, 429).
            code = getattr(fehler, "code", None)
            misslungen.append((e, f"{type(fehler).__name__}"
                                  f"{f' {code}' if code else ''}"))
            continue
        if gesamt != e["bytes"] or h.hexdigest() != e["sha256"]:
            zwischen.unlink(missing_ok=True)
            misslungen.append((e, "Pruefsumme stimmt nicht"))
            continue
        zwischen.replace(ziel)
        geholt += 1
        print(f"    {e['pfad']}: geholt, sha256 stimmt")
    puffer = _puffer_laden()
    for e in noetig:
        puffer.pop(str(wurzel / e["pfad"]), None)
    _puffer_speichern(puffer)
    if misslungen:
        if geholt:
            print(f"  {geholt} Stimmen nachgeholt")
        print(f"  {len(misslungen)} Stimmen kamen nicht:")
        for e, grund in misslungen:
            dazu = ("" if e in gebraucht
                    else " -- Sprache nicht eingeschaltet, zaehlt nicht")
            print(f"    {e['pfad']} ({grund}){dazu}")
    else:
        print(f"  {geholt} Stimmen nachgeholt")
    return _ende([teil_benennen(e, grund) for e, grund in misslungen
                  if e in gebraucht] + pflicht_namen)


def _auf_stick_finden(quelle, e, alle):
    """Wo auf dem Stick der Inhalt von e liegt: als Datei, in Stuecken,
    oder -- seit 0.5.2 -- unter einem ANDEREN Eintrag mit derselben
    sha256. Das Modell fuer llama-server ist Byte fuer Byte Ollamas Blob;
    auf dem Stick liegt es nur einmal (auf_stick). None, wenn nirgends."""
    for k in [e] + [x for x in alle if x["sha256"] == e["sha256"]
                    and (x["art"], x["pfad"]) != (e["art"], e["pfad"])]:
        p = Path(quelle) / k["art"] / k["pfad"]
        if p.is_file() and p.stat().st_size == e["bytes"]:
            return p
        # Nicht als ganze Datei da? Dann vielleicht in Stuecken -- ein
        # Stick mit FAT32 kann nichts ueber 4 GB tragen.
        stuecke = stuecke_von(p)
        if stuecke and sum(st.stat().st_size for st in stuecke) == e["bytes"]:
            return p
    return None


def einspielen(quelle, sicherung):
    """Holt Fehlendes und Abweichendes aus quelle. Erst pruefen, dann tun."""
    erg = lage()
    if erg is None:
        print("Keine teile.json -- nichts einzuspielen.")
        return 0
    d = laden()
    fehlend, abweichend, da = erg
    noetig = fehlend + abweichend
    if not noetig:
        print(f"  alle {len(da)} Teile sind da und stimmen")
        return 0

    quelle = Path(quelle)
    print(f"  {len(noetig)} Teile fehlen oder weichen ab")

    # ---- erst pruefen: ist alles da, und passt es auf die Platte?
    nicht_auf_stick = []
    braucht = 0
    herkunft_von = {}
    for e in list(noetig):
        herkunft = _auf_stick_finden(quelle, e, d["teile"])
        if herkunft is not None:
            herkunft_von[(e["art"], e["pfad"])] = herkunft
            braucht += e["bytes"]
            continue
        # llama-server (0.5.2) ist WAHLWEISE: fehlen seine Teile auf
        # dem Stick, holt sie llama_einrichten.py beim Update aus dem
        # Netz -- oder meldet, dass sie fehlen. Ein Update deswegen
        # abzubrechen hiesse, einen Code-Stick wegen eines Modells
        # zurueckzurollen, das hier noch gar nicht gebraucht wird.
        if e["art"] == "llama":
            noetig.remove(e)
            print(f"    llama/{e['pfad']}: nicht auf dem Stick -- "
                  f"llama_einrichten.py holt es oder meldet es")
            continue
        stuecke = stuecke_von(quelle / e["art"] / e["pfad"])
        nicht_auf_stick.append(f"{e['art']}/{e['pfad']}"
                               + (f" ({len(stuecke)} Stuecke, Laenge "
                                  f"stimmt nicht)" if stuecke else ""))
    if not noetig:
        return 0
    if nicht_auf_stick:
        print("  FEHLT auf dem Stick:")
        for x in nicht_auf_stick[:8]:
            print(f"    {x}")
        if len(nicht_auf_stick) > 8:
            print(f"    ... und {len(nicht_auf_stick) - 8} weitere")
        return 1

    o = orte()
    for art in {e["art"] for e in noetig}:
        wurzel = o.get(art)
        if wurzel is None:
            print(f"  Kein Ablageort fuer {art} gefunden.")
            return 1
        frei = shutil.disk_usage(wurzel).free
        # Mit Luft: das Alte bleibt liegen, bis der Gesundheitscheck
        # steht. Es liegt also beides gleichzeitig da.
        if frei < braucht * 1.2 + 500e6:
            print(f"  Zu wenig Platz unter {wurzel}: "
                  f"{frei / 1e9:.1f} GB frei, gebraucht "
                  f"{braucht * 1.2 / 1e9:.1f} GB.")
            return 1

    # ---- jetzt erst anfassen
    sicherung = Path(sicherung)
    sicherung.mkdir(parents=True, exist_ok=True)
    ersetzt = []
    for e in noetig:
        wurzel = o[e["art"]]
        ziel = wurzel / e["pfad"]
        ziel.parent.mkdir(parents=True, exist_ok=True)
        # Eine Datei, die es schon gibt, wird nicht ueberschrieben,
        # sondern beiseitegelegt. Ollama-Manifeste tragen denselben
        # Namen bei anderem Inhalt -- ohne das waere der Rueckweg weg.
        if ziel.is_file():
            beiseite = sicherung / e["art"] / e["pfad"]
            beiseite.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(ziel), str(beiseite))
            ersetzt.append(f"{e['art']}/{e['pfad']}")
        herkunft = herkunft_von[(e["art"], e["pfad"])]
        if herkunft.is_file():
            shutil.copy2(herkunft, ziel)
        else:
            # In Stuecken vom Stick. Zusammengesetzt wird gegen die
            # sha256 aus teile.json geprueft; stimmt sie nicht, bleibt
            # das Alte liegen, wo es liegt.
            gelungen, grund = zusammensetzen(herkunft, ziel, e["sha256"],
                                             e["bytes"])
            if not gelungen:
                print(f"  {e['art']}/{e['pfad']}: {grund}")
                print("  ABGEBROCHEN. Das Beiseitegelegte liegt unter "
                      f"{sicherung} und wird NICHT aufgeraeumt.")
                return 1
            print(f"    {e['art']}/{e['pfad']}: aus "
                  f"{len(stuecke_von(herkunft))} Stuecken, sha256 stimmt")
    if ersetzt:
        (sicherung / "ersetzt.txt").write_text(
            "\n".join(ersetzt) + "\n", encoding="utf-8")
    print(f"  {len(noetig)} Teile eingespielt, {len(ersetzt)} ersetzt")

    # Den Zwischenspeicher fuer die frisch geschriebenen Dateien
    # vergessen. copy2 uebernimmt die Aenderungszeit der Quelle -- bei
    # gleicher Groesse sieht der Eintrag dann unveraendert aus, und die
    # Nachrechnung bekaeme die Pruefsumme der ALTEN Datei zurueck. Beim
    # Test mit zwei gleich langen Ollama-Manifesten ist genau das
    # passiert: eingespielt war richtig, nachgerechnet falsch.
    puffer = _puffer_laden()
    for e in noetig:
        puffer.pop(str(o[e["art"]] / e["pfad"]), None)
    _puffer_speichern(puffer)

    # ---- nachrechnen
    fehlend, abweichend, da = lage()
    if fehlend or abweichend:
        print(f"  Nach dem Einspielen stimmen {len(fehlend + abweichend)} "
              f"Teile immer noch nicht.")
        return 1
    print(f"  nachgerechnet: alle {len(da)} Teile stimmen")
    return 0


def auf_stick(ziel, von="", voll=False):
    """Legt die grossen Teile fuer einen Stick bereit.

    --von vX.Y.Z nimmt nur, was sich gegenueber der teile.json JENER
    Fassung geaendert hat. Der Vergleich laeuft ueber git: die alte
    Datei wird aus dem Tag gelesen, ohne den Arbeitsbaum anzufassen.

    Ohne --von und ohne --voll passiert hier gar nichts -- das
    entscheidet der Aufrufer."""
    import subprocess
    d = laden()
    if d is None:
        print("Keine teile.json. Erst: python teile.py --erfassen")
        return 1
    noetig = d["teile"]

    if von and not voll:
        try:
            roh = subprocess.run(
                ["git", "show", f"{von}:teile.json"],
                cwd=config.BASIS, capture_output=True, text=True, timeout=30)
            if roh.returncode != 0:
                print(f"  {von} bringt keine teile.json mit -- es kommt alles mit.")
            else:
                alt = json.loads(roh.stdout)
                vorher = {(e["art"], e["pfad"]): e["sha256"]
                          for e in alt.get("teile", [])}
                noetig = [e for e in d["teile"]
                          if vorher.get((e["art"], e["pfad"])) != e["sha256"]]
                print(f"  gegenueber {von}: {len(noetig)} von "
                      f"{len(d['teile'])} Teilen geaendert")
        except Exception as e:
            print(f"  Vergleich mit {von} misslang ({type(e).__name__}) "
                  f"-- es kommt alles mit.")

    if not noetig:
        print("  Nichts geaendert. Der Stick braucht keine grossen Teile.")
        return 0

    o = orte()
    ziel = Path(ziel)
    gesamt = 0
    gestueckelt = 0
    geschrieben = {}
    for e in noetig:
        # Derselbe Inhalt nur einmal (0.5.2): das Modell fuer
        # llama-server IST Ollamas Blob. 7,4 GB zweimal auf einem Stick
        # waeren reine Verschwendung; einspielen() findet es ueber die
        # sha256 (_auf_stick_finden).
        if e["sha256"] in geschrieben:
            print(f"    {e['art']}/{e['pfad']}: gleich wie "
                  f"{geschrieben[e['sha256']]}, nicht doppelt")
            continue
        wurzel = o.get(e["art"])
        if wurzel is None:
            print(f"  Kein Ablageort fuer {e['art']} -- abgebrochen.")
            return 1
        quelle = wurzel / e["pfad"]
        if not quelle.is_file():
            # Liegt derselbe Inhalt unter einem anderen Eintrag hier?
            gleich = [x for x in d["teile"] if x["sha256"] == e["sha256"]
                      and o.get(x["art"])
                      and (o[x["art"]] / x["pfad"]).is_file()]
            if gleich:
                print(f"    {e['art']}/{e['pfad']}: gleich wie "
                      f"{gleich[0]['art']}/{gleich[0]['pfad']}, nicht doppelt")
                continue
        if not quelle.is_file():
            print(f"  Fehlt auf dieser Platte: {e['art']}/{e['pfad']}")
            return 1
        zielpfad = ziel / e["art"] / e["pfad"]
        zielpfad.parent.mkdir(parents=True, exist_ok=True)
        # Alte Stuecke aus einem frueheren Lauf zuerst weg: sonst
        # haengen sie an das neue an, und zusammengesetzt kommt
        # Unsinn heraus -- mit richtiger Laenge, falls die Fassungen
        # zufaellig gleich gross sind.
        for st in stuecke_von(zielpfad):
            st.unlink()
        n = stueckeln(quelle, zielpfad)
        if n:
            gestueckelt += 1
            print(f"    {e['art']}/{e['pfad']}: {n} Stuecke "
                  f"(zu gross fuer FAT32)")
        gesamt += e["bytes"]
        geschrieben[e["sha256"]] = f"{e['art']}/{e['pfad']}"
    print(f"  {len(noetig)} Teile, {gesamt / 1e9:.2f} GB"
          + (f", davon {gestueckelt} gestueckelt" if gestueckelt else ""))
    return 0


def aufraeumen(sicherung):
    """Das Beiseitegelegte endgueltig weg -- erst nach bestandenem Check."""
    sicherung = Path(sicherung)
    if not sicherung.is_dir():
        return 0
    shutil.rmtree(sicherung, ignore_errors=True)
    print(f"  {sicherung} entfernt")
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--erfassen", action="store_true")
    p.add_argument("--pruefen", action="store_true")
    p.add_argument("--einspielen", action="store_true")
    p.add_argument("--aufraeumen", action="store_true")
    p.add_argument("--quelle", default="")
    p.add_argument("--sicherung", default="")
    p.add_argument("--auf-stick", default="")
    p.add_argument("--von", default="")
    p.add_argument("--voll", action="store_true")
    p.add_argument("--aus-dem-netz", action="store_true",
                   dest="aus_dem_netz",
                   help="fehlende Stimmen aus dem Piper-Vorrat holen")
    a = p.parse_args()

    if a.erfassen:
        return erfassen()
    if a.pruefen:
        erg = lage()
        if erg is None:
            print("Keine teile.json.")
            return 0
        fehlend, abweichend, da = erg
        print(f"  {len(da)} stimmen, {len(fehlend)} fehlen, "
              f"{len(abweichend)} weichen ab")
        # ALLE, nicht die ersten zehn (bis zum 28.10.2026: "16 fehlen",
        # und zehn standen da).
        for e in fehlend:
            print(f"    {e['art']}/{e['pfad']}")
        for e in abweichend:
            print(f"    {e['art']}/{e['pfad']}  (weicht ab)")
        andere = [e for e in fehlend + abweichend if e["art"] != "stimmen"]
        for satz in ausser_stimmen_beschreiben(andere):
            print(f"  {satz}")
        return 1 if (fehlend or abweichend) else 0
    if a.aus_dem_netz:
        return aus_dem_netz()
    if a.einspielen:
        if not a.quelle or not a.sicherung:
            sys.exit("--einspielen braucht --quelle und --sicherung")
        return einspielen(a.quelle, a.sicherung)
    if a.auf_stick:
        return auf_stick(a.auf_stick, a.von, a.voll)
    if a.aufraeumen:
        if not a.sicherung:
            sys.exit("--aufraeumen braucht --sicherung")
        return aufraeumen(a.sicherung)
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
