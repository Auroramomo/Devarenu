#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kommt eine Bibelstelle in der Uebersetzung richtig an? (0.5.5)

WORUM ES GEHT

Eine falsche Stellenangabe bemerkt kein Zuhoerer -- bis er sie
aufschlaegt. Gemessen am 12.11.2026 mit gemma4 12b, 79 Stellen aus
allen 66 Buechern in sechs Sprachen, dreimal:

    Persisch, Ukrainisch   "Maleachi 1,10" kam als 1:1 an
    Englisch               "Joel 3,1" kam als "Joel 2:1" an -- das
                           Kapitel umgerechnet, der Vers nicht
    Russisch, Spanisch     "Joel 3,1" und "Maleachi 3,23" blieben in
                           der deutschen Zaehlung
    Russisch               "1. Koenige" kam als "1-я Царств" an -- das
                           ist 1. Samuel

Sechs bis sieben von 474 je Lauf, in allen drei Laeufen dieselben.

WAS DIESES MODUL TUT

Es sagt, WELCHE ZAHLEN in der Uebersetzung stehen muessen (Kapitel,
Vers, und die Ziffer im Buchnamen, wo das Buch in der Zielsprache eine
andere Nummer traegt), und sieht nach, ob sie dastehen. Mehr nicht: es uebersetzt nicht, es ersetzt nichts, und
es kennt keine Bibel. Was bei einem Fund geschieht, steht in
server.Werk.uebersetzen_mit_befund -- einmal neu uebersetzen, mit
einem Hinweis, nie ersetzen.

WAS ES NICHT SIEHT

  * Zahlen in Worten. "Johannes drei, Vers sechzehn" ist hier keine
    Stelle, und "verse sixteen" keine Zahl. Dafuer braeuchte es
    Zahlwoerter in jeder Zielsprache.
  * Halbe Angaben ohne Buch ("in Vers 5", "im selben Kapitel").
  * Spannen ("Matthaeus 18, 21 bis 35").
  * Vertauschtes: geprueft wird, DASS die Zahlen dastehen, nicht in
    welcher Reihenfolge. In den Messungen hat das alle Fehler gefunden
    und nie falsch angeschlagen; eine strengere Regel (Zahl direkt
    hinter dem Buchnamen) haette "فصل ۲، آیه ۷" -- Kapitel 2, Vers 7 --
    als Fehler gemeldet.
  * Was Whisper schon falsch gehoert hat.

Die drei ersten fallen unter das Mitschreiben der Zahlen
(zahlen_die_fehlen), ohne Wirkung auf die Ausgabe.
"""

import re
import unicodedata
from collections import Counter

import bibelstellen
import zaehlung
from glossar import stamm


def _ziffern_angleichen(text):
    """Persische und arabische Ziffern als 0-9."""
    return "".join(str(unicodedata.digit(z)) if z.isdigit() else z
                   for z in text)


def zahlen(text):
    """Jede Zahl im Text, als Liste von Zeichenketten."""
    return re.findall(r"\d+", _ziffern_angleichen(text))


# ------------------------------------------------------- Sollangaben

def _knapp_geschrieben(quelltext):
    """ "Maleachi 1,10" und "Psalm 23" ja; "ersten Mose 15, ab Vers 1"
    und "Lukas Kapitel 15, Vers 11" nein.

    Daran haengt, was der Hinweis vorgibt: einer knappen Angabe darf
    man die knappe Form der Zielsprache vorschreiben; einer
    ausgesprochenen nicht -- sonst wuerde aus "ab Vers 1" ein "15:1",
    und das ist nicht, was gesagt wurde."""
    return re.search(r"\b(kapitel|vers(en|e)?|ab)\b", quelltext,
                     re.IGNORECASE) is None


def sollangaben(text, umgerechnet, buchname):
    """Was fuer jede Stelle des Abschnitts in der Uebersetzung stehen
    muss.

    umgerechnet  [(quelltext, name, kapitel, vers), ...] -- die
                 Angaben, die in der Zielsprache ANDERS zaehlen, wie
                 Werk.stellen_umrechnen sie liefert. Leer fuer eine
                 Sprache ohne Umrechnung (Persisch): dann gilt, was
                 dasteht.
    buchname     Funktion (Buchnummer, deutscher Name) -> Name in der
                 Zielsprache, oder "".

    Zurueck eine Liste von dicts: stelle (wie sie im Abschnitt steht),
    name, kapitel, vers (oder None), umgerechnet, knapp."""
    anders = {q: (n, k, v) for q, n, k, v in umgerechnet}
    aus = []
    for nummer, buch, kapitel, vers, quelltext, _ in \
            bibelstellen.stellen_mit_versen(text):
        # Die Nummer des Buchs im Deutschen: "2" bei "2. Koenige".
        nummer_im_namen = re.match(r"([1-5])\.", buch)
        gemeinsam = {"stelle": quelltext,
                     "buchziffer": (nummer_im_namen.group(1)
                                    if nummer_im_namen else ""),
                     "knapp": _knapp_geschrieben(quelltext)}
        if quelltext in anders:
            name, k, v = anders[quelltext]
            aus.append(dict(gemeinsam, name=name, kapitel=k, vers=v,
                            umgerechnet=True))
        else:
            aus.append(dict(gemeinsam, name=buchname(nummer, buch) or "",
                            kapitel=kapitel, vers=vers, umgerechnet=False))
    return aus


def soll_schreiben(soll, trenner=","):
    """ "Малахия 4:5" -- die Angabe, wie sie im Hinweis und im
    Protokoll steht. Ohne bekannten Buchnamen nur die Zahlen."""
    return zaehlung.stelle_schreiben(soll["name"], soll["kapitel"],
                                     soll["vers"], trenner).strip()


def buch_zaehlt_anders(soll):
    """Traegt das Buch in der Zielsprache eine ANDERE Nummer als im
    Deutschen? "1. Koenige" heisst russisch "3-я Царств", "2. Koenige"
    "4-я Царств" -- und "1-я Царств" ist 1. Samuel."""
    im_ziel = zahlen(soll["name"])
    return bool(im_ziel) and im_ziel != [soll.get("buchziffer", "")]


def _noetige_zahlen(soll):
    """Kapitel und Vers -- und die Ziffer im Buchnamen, wo das Buch in
    der Zielsprache eine andere Nummer traegt als im Deutschen.

    Nur dort. Traegt es dieselbe (2. Korinther, "2-е Коринфянам"), darf
    das Modell sie auch ausschreiben: "Во втором послании к
    Коринфянам" ist richtig. Mit der Ziffer als Pflicht schlug die
    Regel in der Probe vom 13.11.2026 rund zehnmal je Lauf an, wo
    nichts falsch war, und der zweite Versuch machte daraus "В 2-е
    Коринфянам" -- schlechter als vorher. Wo die Nummer anders ist,
    ist die ausgeschriebene dagegen FALSCH: "Вторую книгу Царств" fuer
    2. Koenige ist 2. Samuel."""
    noetig = [str(soll["kapitel"])]
    if buch_zaehlt_anders(soll):
        noetig = zahlen(soll["name"]) + noetig
    if soll["vers"] is not None:
        noetig.append(str(soll["vers"]))
    return Counter(noetig)


def fehlende_angaben(soll_liste, uebersetzung):
    """Die Sollangaben, deren Zahlen in der Uebersetzung NICHT stehen.

    Jede Zahl der Uebersetzung zaehlt nur einmal: stehen im Abschnitt
    "Johannes 3,16" und "Roemer 8,3", braucht es die 3 zweimal."""
    vorhanden = Counter(zahlen(uebersetzung))
    fehlen = []
    for soll in soll_liste:
        noetig = _noetige_zahlen(soll)
        if all(vorhanden[z] >= n for z, n in noetig.items()):
            vorhanden -= noetig
        else:
            fehlen.append(soll)
    return fehlen


# ---------------------------------------------------------- Hinweis

def hinweis_bauen(fehlende, trenner=","):
    """Der Zusatz zum Systemprompt fuer den EINEN neuen Versuch.

    Vorgegeben wird die fertige Angabe, nicht eine Regel -- wie in
    zaehlung.hinweis_bauen. Drei Formen:

      umgerechnet   die Zielangabe, fertig
      knapp         ("Maleachi 1,10") die knappe Form der Zielsprache
      ausgesprochen ("ersten Mose 15, ab Vers 1") NUR die Zahlen als
                    Ziffern, keine vorgeschriebene Form. Der Buchname
                    steht nur dabei, wo das Buch in der Zielsprache
                    eine andere Nummer traegt.

    DER WORTLAUT IST AUSPROBIERT, NICHT ERDACHT (Probe mit gemma4 12b
    am 13.11.2026, vier Durchgaenge, je 26 Saetze in sechs Sprachen
    dreimal). Drei Verbesserungen, die keine waren -- damit sie niemand
    ein zweites Mal versucht:

      * Den Buchnamen immer nennen: das Modell setzt die Nennform aus
        dem Glossar in den Satz ("В 2-е Коринфянам").
      * "Uebersetze die Angabe so, wie sie gesagt ist": es uebersetzt
        woertlich ("primer libro de Moisés" statt Génesis) und laesst
        "2 Царств" fuer 2. Koenige stehen.
      * Bei umgerechneten Stellen Kapitel und Vers noch einmal in
        Worten dazuschreiben: englisch blieb danach "Malachi 3:23"
        stehen, das vorher dreimal von dreien behoben war.

    Was mit diesem Wortlaut NICHT behoben wird (dann bleibt die erste
    Uebersetzung): russisch "Maleachi Kapitel 3, Vers 23" -- der zweite
    Versuch schreibt "4:23" --, und in einem von drei Faellen russisch
    das 2. Buch der Koenige."""
    zeilen = []
    for s in fehlende:
        ziel = soll_schreiben(s, trenner)
        was = f"Kapitel {s['kapitel']}"
        if s["vers"] is not None:
            was += f", Vers {s['vers']}"
        if s["umgerechnet"]:
            zeilen.append(
                f"\n- WICHTIG: „{s['stelle']}“ wird in der Uebersetzung "
                f"als {ziel} angegeben, genau mit diesen Zahlen.")
        elif s["knapp"]:
            zeilen.append(
                f"\n- WICHTIG: „{s['stelle']}“ ist eine Bibelstelle: "
                f"{was}. Schreibe sie als {ziel}, genau mit diesen "
                f"Zahlen.")
        else:
            buch = (f" Das Buch heisst in der Zielsprache {s['name']}."
                    if buch_zaehlt_anders(s) else "")
            zeilen.append(
                f"\n- WICHTIG: „{s['stelle']}“ ist eine Bibelstelle: "
                f"{was}. Diese Zahlen muessen als Ziffern in der "
                f"Uebersetzung stehen.{buch}")
    return "".join(zeilen)


# ------------------------------------------------- Fuer das Protokoll

# So weit hinter dem Buchnamen wird nach den Zahlen der Angabe gesucht.
# "Genesis, chapter 15, starting at verse 1" braucht 33 Zeichen.
_FENSTER = 40


def angabe_im_text(uebersetzung, soll):
    """Die Stellenangabe, wie sie in der Uebersetzung steht -- und
    NICHTS darueber hinaus.

    Fuer Journal und Testprotokoll. Vom Buchnamen bis zur letzten
    Ziffer in den naechsten 40 Zeichen; was danach kommt, ist
    Predigttext und bleibt draussen. Steht der Buchname nicht da (das
    Modell hat ihn anders geschrieben), gibt es nur die Zahlen des
    Abschnitts: Zahlen sind kein Text."""
    text = _ziffern_angleichen(uebersetzung)
    name = soll["name"]
    if name:
        worte = name.split()
        kopf = r"\s+".join([re.escape(w) for w in worte[:-1]]
                           + [re.escape(stamm(worte[-1])) + r"\w*"])
        m = re.search(kopf, text, re.IGNORECASE)
        if m:
            danach = text[m.end():m.end() + _FENSTER]
            letzte = None
            for z in re.finditer(r"\d+", danach):
                letzte = z.end()
            return (text[m.start():m.end()]
                    + (danach[:letzte] if letzte else "")).strip()
    gefunden = zahlen(text)
    return ("(Buch nicht gefunden) " + " ".join(gefunden)).strip()


# ------------------------------------------------- Zahlen mitschreiben

def _mit_tausendern(text):
    """Wie zahlen(), aber "1.250", "1,250" und "1 250" sind EINE Zahl."""
    t = _ziffern_angleichen(text)
    t = re.sub(r"(?<!\d)\d{1,3}(?:[.,   '’]\d{3})+(?!\d)",
               lambda m: re.sub(r"\D", "", m.group(0)), t)
    return re.findall(r"\d+", t)


def zahlen_die_fehlen(text, uebersetzung):
    """Zahlen des Abschnitts, die in der Uebersetzung nicht als Ziffern
    stehen -- NUR ZUM MITSCHREIBEN.

    Kein Urteil: "12 Koerbe" wird zu Recht "twelve baskets", "18 Uhr"
    zu Recht "6 p.m.". Gemessen am 12.11.2026: 20 von 180 Uebersetzungen
    wichen so ab, keine davon war falsch -- und der eine echte Fehler
    ("Vierzig Jahre" -> "Cincuenta años") stand in Worten, die hier
    niemand sieht. Darum loest das nichts aus. Es steht im
    Testprotokoll, damit sich nach einem Gottesdienst sagen laesst, wie
    oft es vorkommt.

    Die Zahlen erkannter Bibelstellen bleiben draussen: um die kuemmert
    sich die Stellenpruefung, und umgerechnete SOLLEN anders sein."""
    rest, ende = [], 0
    for *_, (von, bis) in bibelstellen.stellen_mit_versen(text):
        rest.append(text[ende:von])
        ende = bis
    rest.append(text[ende:])
    quelle = Counter(_mit_tausendern(" ".join(rest)))
    ziel = Counter(_mit_tausendern(uebersetzung))
    return sorted((quelle - ziel).elements(), key=int)
