#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fehlt in der Uebersetzung ein Satz? (0.6.2)

ANLASS

Im Gottesdienst kam "Ich hab euch lieb! Ihr seid toll! Amen" als
"I love you! Amen!" heraus: ein Satz fehlte. Gemessen am 05.12.2026 mit
gemma4 12b (llama-server b11962), 2400 Uebersetzungen in en, ru, fa,
uk: das Modell laesst Saetze weg, die am ANFANG des Abschnitts und
zugleich im Kontext stehen -- die Kontext-Anweisung sagt "Uebersetze
diesen Teil NICHT". Bis 57 von 80 Laeufen, je nach Text. Ohne Kontext
fehlte in 480 Laeufen kein einziger Satz. Den Fall aus dem Gottesdienst
selbst hat die Messung nicht nachgebaut (dort fehlte der mittlere
Satz); eine Wache, die nachzaehlt, faengt ihn trotzdem.

WAS GEZAEHLT WIRD

Saetze: die Stuecke zwischen den Zeichen . ! ? … und dem persischen
Fragezeichen -- aber nur, wo LEERRAUM oder das Ende folgt und KEINE
ZIFFER davorsteht. Was nach dem Trennen nur aus Leerraum,
Anfuehrungszeichen, Strichen, Kommas oder Klammern besteht, zaehlt
nicht. Schlaegt an, wenn die Uebersetzung weniger Saetze hat als der
Abschnitt.

GEMESSEN (Bericht vom 06.12.2026)

  Fehlalarme   0 von 2265 vollstaendigen ersten Antworten der eigenen
               Laeufe; 0 von 2716 aus frueheren Proben (1872
               Stellensaetze vom 13.11. in sechs Sprachen, 844 echte
               Predigtuebersetzungen vom 14.11. in vier).
  Treffer      134 von 135 ersten Antworten mit fehlendem Satz oder
               ohne Uebersetzung. Nicht erkannt: eine persische Antwort,
               die stattdessen auf Deutsch kam, mit allen drei Saetzen.

Die einfache Zaehlweise, bei der jedes Satzzeichen trennt, taugt NICHT:
sie schlug in den Stellensaetzen 144-mal falsch an, immer bei
"1. Koenige", "2. Buch ..." -- darum "keine Ziffer davor".

Nicht vertreten in den Daten: Abschnitte mit vielen kurzen Saetzen,
die das Modell zusammenzieht ("Ja. Ja. Genau." -> "Yes, yes,
exactly."). Die schlagen an und kosten einen zweiten Aufruf; die erste
Uebersetzung bleibt, wenn die zweite nicht mehr Saetze hat.

WAS DANN GESCHIEHT

Einmal neu uebersetzen, OHNE KONTEXT. Mit demselben Kontext kommt bei
Temperatur 0,1 fast sicher dasselbe heraus (C3 en und ru: 20 von 20
gleich); ohne Kontext waren alle Saetze da. Besteht die zweite --
vollstaendig, kein Zusatztext, keine bekannte Fehlform, jede
Bibelstelle da --, gilt sie. Sonst geht die erste hinaus.

Nur fuer die Zielsprachen in config.VOLLSTAENDIGKEIT_SPRACHEN und nur
fuer Deutsch als Ausgangssprache -- gemessen ist nur das. Nicht neu
uebersetzt wird ein Abschnitt, der schon zu alt ist (dieselbe Frist wie
die Stellenpruefung, config.STELLEN_NEU_BIS_S); dann wird nur
mitgeschrieben.

DAS ZUSAMMENSPIEL MIT DEN ANDEREN WACHEN

Hoechstens EIN zweiter Aufruf je Abschnitt und Sprache, wie bisher. Die
Wachen kommen in dieser Reihenfolge an die Reihe, und wer den zweiten
Aufruf verbraucht hat, verbraucht ihn fuer alle danach:

  1. Zusatztext (zusatztext.py) -- hat VORRANG. Eine Fassung mit
     erfundenem Text gewinnt nie, auch nicht, weil sie vollstaendiger
     ist. Ihr zweiter Versuch laeuft wie der hier OHNE KONTEXT, mit
     ihrem Hinweis: eine Rueckfrage, die der Kontext ausgeloest hat,
     kommt so nicht zweimal hintereinander (gemessen 07.12.2026: mit
     Kontext ging sie in 2 von 20 Laeufen hinaus).
  2. Bekannte Fehlformen (config.FEHLFORMEN)
  3. Bibelstellen (stellenpruefung.py)
  4. Vollstaendigkeit (hier)

JEDE zweite Uebersetzung, gleich aus welcher Wache, wird auch auf
Vollstaendigkeit geprueft, bevor sie die erste ersetzt. Ist sie
unvollstaendig und die erste nicht, bleibt die erste.

DIE ENTSCHEIDUNGSTABELLE (E = erste, Z = zweite Uebersetzung; "voll" =
nicht weniger Saetze als der Abschnitt). Jede Zeile steht in
pruefstand/vollstaendigkeit_test.py als eigener Fall.

  Fall  Lage                                 2. Aufruf    hinaus  Ausgang
  ----  -----------------------------------  -----------  ------  -----------------------
  T1    E voll, keine Wache                  keiner       E       (kein Fund)
  T2    E unvoll, sonst nichts               ohne Kontext Z       behoben
  T3    wie T2, Z auch unvoll                ohne Kontext E       blieb
  T4    wie T2, Z voll, aber Zusatztext      ohne Kontext E       blieb
  T5    wie T2, Z voll, aber Stelle fehlt    ohne Kontext E       blieb
  T6    wie T2, der zweite Aufruf scheitert  ohne Kontext E       blieb
  T7    E unvoll, Rueckstand                 keiner       E       nicht_neu_rueckstand
  T8    Zusatztext in E, Z sauber und voll   Zusatztext*  Z       (kein Fund)
  T9    Zusatztext in E, Z sauber, unvoll    Zusatztext*  Z       nicht_neu_schon_einmal
  T10   Zusatztext in E und Z                Zusatztext*  kuerzere wie bisher;
                                                                  unvoll: nicht_neu_schon_einmal
  T11   Fehlform in E, Z voll                Fehlform     Z       (kein Fund)
  T12   Fehlform in E, Z unvoll, E voll      Fehlform     E       zweite_verworfen
  T13   Fehlform in E, E und Z unvoll        Fehlform     Z       nicht_neu_schon_einmal
  T14   Stelle fehlt in E, Z hat sie, voll   Stelle       Z       (kein Fund)
  T15   Stelle fehlt in E, Z hat sie,        Stelle       E       zweite_verworfen
        unvoll, E voll
  T16   Stelle fehlt in E, E und Z unvoll,   Stelle       Z       nicht_neu_schon_einmal
        Z hat die Stelle
  T17   E unvoll, Fehlform, Z voll           Fehlform     Z       behoben
  T18   Wache aus (VOLLSTAENDIGKEIT_WACHE)   wie bis 0.6.1        (kein Fund)
  T19   Sprache nicht in der Liste (Twi)     wie bis 0.6.1        (kein Fund)

  * Zusatztext: ohne Kontext, mit dem Hinweis der Zusatztext-Wache.
    Fehlform und Stelle fragen weiter mit Kontext und ihrem Hinweis.

Kein dritter Aufruf, in keinem Fall: ist der zweite verbraucht und die
gewaehlte Fassung unvollstaendig, wird nur mitgeschrieben (T9, T10,
T13, T16).

IM JOURNAL UND IM TESTPROTOKOLL nur Zahlen: Saetze im Abschnitt, in der
ersten und in der zweiten Uebersetzung, die Dauer, der Ausgang, welche
Wache den zweiten Aufruf hatte. Kein Wort des Satzes, keine Warnstufe
-- wie bei der Stellenpruefung: der Fehlerbericht sammelt das Journal
ab Warnstufe, und was in einer Predigt gesagt wurde, gehoert dort nicht
hinein.
"""

import re

import config

# Satzgrenze: . ! ? … oder das persische Fragezeichen, einmal oder
# mehrmals, dahinter Leerraum oder das Ende, davor keine Ziffer.
_GRENZE = re.compile(r"(?<!\d)[.!?…؟]+(?=\s|$)")
# Was nach dem Trennen allein kein Satz ist. U+200C ist der
# Halbabstand, den das Persische zwischen Wortteilen setzt.
_KEIN_SATZ = " ‌\"'«»„“”-–—,()"


def an():
    return bool(getattr(config, "VOLLSTAENDIGKEIT_WACHE", True))


def gilt_fuer(sprache, quelle="de"):
    """Wird diese Uebersetzung nachgezaehlt? Nur mit eingeschalteter
    Wache, fuer eine gemessene Zielsprache und aus dem Deutschen."""
    return (an() and quelle == "de"
            and sprache in getattr(config, "VOLLSTAENDIGKEIT_SPRACHEN", ()))


def saetze_zaehlen(text):
    """Wie viele Saetze in text stehen, nach der Zaehlweise oben."""
    teile = _GRENZE.split((text or "").strip())
    return len([t for t in teile if t.strip(_KEIN_SATZ)])


def weniger_saetze(abschnitt, uebersetzung):
    """Hat die Uebersetzung weniger Saetze als der Abschnitt?"""
    return saetze_zaehlen(uebersetzung) < saetze_zaehlen(abschnitt)


def ersetzt_nicht(abschnitt, erste, zweite):
    """Darf die zweite die erste NICHT ersetzen, weil sie unvollstaendig
    ist und die erste nicht? Fuer jede Wache, die einen zweiten Aufruf
    macht."""
    return (weniger_saetze(abschnitt, zweite)
            and not weniger_saetze(abschnitt, erste))
