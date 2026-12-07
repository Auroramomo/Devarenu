#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Steht in der Uebersetzung Text, den niemand gesagt hat? (0.6.0)

ANLASS

Probe mit dem echten Modell am 13.11.2026 (gemma4 12b, llama-server
b11962). Der Abschnitt war eine Stellenangabe von 20 Zeichen, sonst
nichts. Das Modell schrieb im ERSTEN Versuch, ohne jeden Hinweis, den
Vers dazu: 16-mal in vier Durchgaengen, spanisch 261 bis 479 Zeichen,
portugiesisch 145. Die Gemeinde haette einen Bibeltext gehoert, den der
Prediger nicht gelesen hat -- und nicht den, den er gleich liest, sondern
den, den das Modell fuer richtig haelt.

WAS GEPRUEFT WIRD -- bei JEDER Uebersetzung, der ersten wie einer zweiten

  laenge   Die Uebersetzung ist laenger als
               FAKTOR x Zeichen des Abschnitts + SOCKEL Zeichen.
  zitat    In der Uebersetzung steht etwas in Anfuehrungszeichen (drei
           Woerter oder mehr), und im Abschnitt steht kein einziges
           Anfuehrungszeichen.

DIE GRENZE, GEMESSEN (14.11.2026, .tmp/060/laengen.py)

2152 Uebersetzungen in sechs Sprachen (en, ru, uk, es, pt, fa): 1872 aus
der Probe vom 13.11. (Abschnitte mit Stellenangaben, 18 bis 150
Zeichen), 280 aus einer echten Predigt ueber Whisper.

  Verhaeltnis Uebersetzung / Abschnitt in Zeichen, ohne die erfundenen:
      Median 0,87 (en, es) bis 0,99 (uk); in 99 von 100 Faellen
      hoechstens 1,50; das groesste 1,80 (pt).
  Die 16 erfundenen: 7,2- bis 24-fach.

Dazwischen liegt nichts. Mit FAKTOR 2,0 und SOCKEL 40:
      kein einziger falscher Treffer in 2136 unauffaelligen;
      die naechste unauffaellige liegt 44 Zeichen UNTER der Grenze,
      die knappste erfundene 65 Zeichen DARUEBER.
Von 1,3/20 bis 2,5/40 trifft jede Grenze dieselben 16 und sonst nichts;
2,0/40 liegt in der Mitte der Luecke. Der Sockel ist fuer die kurzen
Abschnitte da: "Amen." darf "Аминь." werden und auch "So be it, amen.",
ohne dass ein Verhaeltnis von 3 etwas bedeutet.

Was die Laenge NICHT findet: einen erfundenen Zusatz, der kurz ist --
ein Halbsatz, ein Vers von fuenf Woertern. Dafuer gibt es keine
Regel, die nicht auch gute Uebersetzungen traefe.

ZITAT: in keiner der 2136 unauffaelligen Uebersetzungen steht ein
Anfuehrungszeichen, das der Abschnitt nicht hat (Whisper schreibt
keine, und die Anweisung an das Modell verbietet sie). Die Regel
kostet also nichts. Sie hat in der Probe aber auch nichts gefunden --
die erfundenen Verse standen ohne Anfuehrungszeichen da. Sie steht
hier fuer die andere Form desselben Fehlers.

WAS DANN GESCHIEHT (server.py, uebersetzen_mit_befund)

Einmal neu uebersetzen, mit hinweis_bauen(). Besteht die zweite, gilt
sie. Besteht sie nicht, geht die KUERZERE der beiden hinaus -- weniger
Erfundenes ist besser als mehr --, und es steht als Warnung im Journal:
nur Zahlen, kein Wort aus der Predigt.

Der zweite Versuch laeuft OHNE KONTEXT (seit 0.6.2), sonst mit
demselben Auftrag. Gemessen am 07.12.2026: stand der Abschnitt selbst
im Kontext, antwortete das Modell mit einer langen Rueckfrage nach dem
Text statt einer Uebersetzung. Mit demselben Kontext kam im zweiten
Versuch wieder eine, und in 2 von 20 Laeufen (ru) ging sie hinaus.
Ohne Kontext gab es in diesen Messungen keine Rueckfrage. Zusammenspiel
mit den anderen Wachen: vollstaendigkeit.py.

Gemessen ist nur Deutsch als Ausgangssprache. Die Grenze gilt trotzdem
fuer jede: von 0,87 bis 2,0 ist Platz fuer jede Sprache, die hier
gesprochen wird.
"""

import re

import config

FAKTOR = float(getattr(config, "ZUSATZTEXT_FAKTOR", 2.0))
SOCKEL = int(getattr(config, "ZUSATZTEXT_SOCKEL", 40))

_AUF = "\"„“«‚‘"
_ZU = "\"“”»‘’"
_ANFUEHRUNG = set(_AUF + _ZU)
_ZITAT = re.compile(rf"[{re.escape(_AUF)}]([^{re.escape(_AUF + _ZU)}]+)"
                    rf"[{re.escape(_ZU)}]")
ZITAT_AB_WOERTERN = 3


def an():
    return bool(getattr(config, "ZUSATZTEXT_WACHE", True))


def grenze_zeichen(abschnitt):
    """So viele Zeichen darf die Uebersetzung dieses Abschnitts haben."""
    return int(FAKTOR * len((abschnitt or "").strip()) + SOCKEL)


def ist_zu_lang(abschnitt, uebersetzung):
    return len((uebersetzung or "").strip()) > grenze_zeichen(abschnitt)


def zitate_ohne_vorlage(abschnitt, uebersetzung):
    """Was in der Uebersetzung in Anfuehrungszeichen steht (ab drei
    Woertern), wenn der Abschnitt gar keine Anfuehrungszeichen hat.
    Hat er welche, wird nichts geprueft: dann hat der Prediger zitiert,
    und was er zitiert hat, laesst sich hier nicht nachzaehlen."""
    if any(z in _ANFUEHRUNG for z in (abschnitt or "")):
        return []
    return [z.strip() for z in _ZITAT.findall(uebersetzung or "")
            if len(z.split()) >= ZITAT_AB_WOERTERN]


def grund(abschnitt, uebersetzung):
    """"laenge", "zitat" oder "" -- warum diese Uebersetzung nicht
    besteht. Leer heisst: sie besteht."""
    if ist_zu_lang(abschnitt, uebersetzung):
        return "laenge"
    if zitate_ohne_vorlage(abschnitt, uebersetzung):
        return "zitat"
    return ""


def hinweis_bauen(gefunden):
    """Der Zusatz zur Anweisung fuer den zweiten Versuch.

    Nennt die Regel und den Fall, der gemessen ist (die Stellenangabe,
    zu der das Modell den Vers schreibt). Kein Beispiel mit einem
    Bibeltext: was als Beispiel dasteht, schreibt das Modell ab."""
    text = ("\n- WICHTIG: Deine Uebersetzung enthaelt nur, was im "
            "Abschnitt steht, und ist etwa so lang wie er. Nennt der "
            "Abschnitt eine Bibelstelle, uebersetze NUR die Angabe "
            "(Buch, Kapitel, Vers). Schreibe den Bibeltext NICHT dazu "
            "und ergaenze nichts.")
    if gefunden == "zitat":
        text += (" Setze nichts in Anfuehrungszeichen, was im Abschnitt "
                 "nicht in Anfuehrungszeichen steht.")
    return text


def kuerzere(erste, zweite):
    """Die kuerzere von zwei Uebersetzungen; bei gleicher Laenge die
    erste. Eine leere zweite zaehlt nicht."""
    if not (zweite or "").strip():
        return erste
    return zweite if len(zweite.strip()) < len(erste.strip()) else erste
