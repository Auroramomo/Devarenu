# Für die Technik

## Einschalten

Netzschalter drücken. Der Rechner meldet sich von selbst an, startet den
Dienst, richtet das Saalnetz ein und ist nach ein bis zwei Minuten
bereit. Es ist **kein Handgriff nötig** — keine Anmeldung, kein
Programmstart.

Prüfen lässt sich das am Pult: **http://10.0.0.1/pult**

Solange der Dienst noch startet, steht dort **„Devarenu startet“** mit
vier Zeilen: *Grafikkarte*, *Sprachmodell*, *Spracherkennung*,
*Bereit*. Jede wird grün, wenn sie sich bewiesen hat — die Karte ist
da, das Sprachmodell rechnet auf ihr und übersetzt einen Probesatz, die
Erkennung rechnet auf ihr. Danach kommt das Pult von selbst. Im guten
Fall dauert das wenige Sekunden.

Landet ein Teil auf dem Prozessor, startet der Rechner ihn **von selbst
neu**, bis zu zweimal; die Seite zeigt dann „gescheitert, startet neu“
und den Grund. Klappt es auch beim dritten Mal nicht, läuft Devarenu
trotzdem — aber zu langsam für den Gottesdienst. Dann steht am Pult ein
**roter Hinweis**, und ein Fehlerbericht geht an den Betreuer. Den
Rechner einmal ganz aus- und wieder einschalten; hilft das nicht,
Betreuer anrufen. Wie es beim Start lief, steht jederzeit unter
*Einrichtung → Fehlersuche → Start des Dienstes*.

### Läuft es von selbst? *Einrichtung → Autostart*

Dort steht, ob Devarenu als Dienst eingerichtet ist, ob der **Autostart**
an ist, ob der Dienst gerade läuft und wie oft er seit seinem Start von
selbst neu gestartet wurde — jeweils mit einem Satz, was das bedeutet.
Darunter: ob dieses Pult vom Dienst kommt oder vom Schreibtischsymbol,
und die letzten zehn Doppelklicks auf das Symbol mit dem, was es
jeweils getan hat.

Steht dort **Autostart: aus** (oder *Dienst: nicht eingerichtet*),
startet Devarenu nach dem Einschalten nicht von selbst. Darunter steht
seit 0.5.2 der Befehl, der das ändert — mit dem Ordner, in dem
Devarenu auf diesem Rechner liegt, etwa:

    bash ~/Devarenu/dienst.sh

Abgetippt wird er am Rechner selbst, in einem Terminal; er fragt nach
dem Passwort. Das Pult schaltet nichts ein, auch kein Update tut es.

### Das Schreibtischsymbol

Seit 0.5.1 sieht das Symbol zuerst nach, ob der Dienst schon läuft:

- **Läuft er mit Ton**, startet es nichts. Im Fenster steht „Devarenu
  läuft schon, mit Ton“ und die Adressen. Das Fenster kann zu.
- **Startet er gerade** (kurz nach dem Einschalten), wartet es bis zu
  drei Minuten und entscheidet dann.
- **Läuft er ohne Ton**, hält es ihn für diese Sitzung an — dafür fragt
  es nach dem Passwort des Rechners — und startet Devarenu im Fenster.
  Wird das Fenster geschlossen, ist Devarenu weg, bis der Rechner neu
  startet. Wird das Passwort nicht eingegeben, startet es **nichts**.
- **Läuft kein Dienst**, startet es Devarenu im Fenster, wie bisher.

„Mit Ton“ heißt: das Aufnahmegerät liefert. Stille im Saal ist dabei
kein Problem — auch Stille kommt als Ton an.

## Ausschalten

Netzschalter kurz drücken. Der Rechner fährt herunter. Nicht den Strom
ziehen — dabei kann die Einstellungsdatei Schaden nehmen.

## Wenn kein Handy eine Adresse bekommt

Das ist fast immer einer von drei Fällen.

**Der Zugangspunkt ist aus, oder das Kabel ist ab.** Der einfachste Fall
und der häufigste. Sitzt das Kabel zwischen Rechner und Zugangspunkt
fest? Leuchtet am Zugangspunkt eine Lampe? Ohne ihn gibt es gar kein
WLAN, in das sich ein Handy einbuchen könnte.

**Am Zugangspunkt ist DHCP noch eingeschaltet.** Dann vergeben zwei
Geräte Adressen, und welches zuerst antwortet, entscheidet der Zufall.
Die Handys aus dem falschen Topf finden diesen Rechner nicht. Am Pult
steht dann eine Warnung. Abhilfe: am Zugangspunkt DHCP ausschalten.

**dnsmasq läuft nicht.** Am Rechner:

    sudo systemctl status dnsmasq
    sudo systemctl restart dnsmasq

## Wenn etwas nicht stimmt

    bash pruefen.sh

Das geht alles durch: Rechner, Grafikkarte, Arbeitsspeicher, Netz,
Saalnetz, Dienste, Sprechtempo, Ton, Reparaturvorrat,
Rechner-Einstellungen. Jede Meldung sagt, was zu tun ist.

Seit 0.6.0 steht unter *Grafikkarte* auch, **wie viel Arbeitsspeicher
und Swap** der Rechner hat, wie viel gerade frei ist und welche
Programme am meisten belegen. Hat er weniger, als der Betrieb braucht
(rund 8 GB), steht dort ein gelber Hinweis. Wird der Speicher im
Betrieb doch einmal voll, beendet der Rechner nur das Sprachmodell oder
nur Devarenu und startet es gleich neu; beim nächsten Start geht ein
Bericht „Arbeitsspeicher voll“ an den Betreuer.

Zum Verschicken:

    bash pruefen.sh > bericht.txt 2>&1

## Update per USB-Stick

Die neueste Fassung liegt immer unter

    https://github.com/Auroramomo/Devarenu/releases/latest/download/Devarenu-Update.zip

— am Pult unter *Einrichtung → Update* auch als QR-Code. Seit 0.5.2
genügt es, diese Datei **so, wie sie ist** (nicht auspacken), oben auf
einen USB-Stick zu kopieren. Rechner vor 0.5.2 brauchen sie ausgepackt.

Das ZIP enthält keine NVIDIA-Dateien. Braucht der Rechner welche, holt
er sie selbst aus der Originalquelle, sobald er Internet hat, und prüft
jede gegen ihre Prüfsumme. Ohne Internet steht am Pult, was fehlt.

1. Stick einstecken. Der Rechner erkennt ihn selbst.
2. Warten. Eingespielt wird erst, wenn die Übersetzung angehalten ist
   und zwanzig Minuten niemand mehr zugehört hat.
3. Am Pult steht unter *Einrichtung*, was zuletzt passiert ist. Wartet
   ein Update, steht dort auch der Knopf **Jetzt einspielen** — damit
   muss man nicht bis zum nächsten Durchlauf warten.
4. Stick wieder abziehen.

Ein Update wird **nur** eingespielt, wenn die Signatur stimmt und die
Fassung neuer ist. Beides prüft der Rechner selbst, und zwar mit der
Schlüsselliste, die auf **ihm** liegt — nicht mit einer vom Stick.

### Wenn etwas schiefgeht

Der Rechner stellt den vorigen Stand selbst wieder her: Code, Dienste,
und die Einstellungen, falls das Update sie angefasst hat. Danach steht
am Pult, was passiert ist und welche Fassung wieder läuft. Es ist kein
Handgriff nötig.

Als gescheitert gilt ein Update auch, wenn danach das **Pult** nicht
kommt (seit 0.5.2) — der Rechner prüft es nach jedem Update mit.

Den **Grund** eines Fehlschlags zeigt *Einrichtung → Update* seit 0.5.2
auf jedem Weg: Stick, Wartungsfenster, der Knopf *Jetzt aus dem Netz*
und `bash aktualisieren.sh` von Hand — auch wenn es schon vor dem
Einspielen scheitert, etwa an der Signatur. Ein Update von Hand meldet
sein Ergebnis außerdem über denselben Kanal wie das Wartungsfenster,
wenn er eingerichtet ist (`meldung.json`).

### Das letzte Wartungsfenster und der Wecker

Unter *Einrichtung → Update* steht unter der Meldung des Updaters — jetzt
vollständig, nicht mehr abgeschnitten — das letzte Wartungsfenster:

- zuerst das Urteil: **nicht aufgewacht** oder **aufgewacht, Update
  gescheitert** (eingespielt, nichts zu tun),
- wann es begann, ob das Internet erreicht wurde, welche Fassung das
  Ziel war,
- bei einem Fehlschlag der **Grund**, so wie ihn der Updater
  geschrieben hat.

Darunter das **nächste geplante Aufwachen** aus der Uhr des Rechners.
Der Wecker wird beim Hoch- und beim Herunterfahren gestellt, wenn das
Wartungsfenster an ist. Er wirkt nur, wenn der Rechner Strom hat — eine
ausgeschaltete Steckdosenleiste weckt nichts — und das BIOS das Wecken
über die Uhr zulässt.

Was der Rechner ohne Root-Rechte nicht verrät, steht dort als
**unbekannt**. Den Grund eines Fensterlaufs liest das Pult aus dem
Systemprotokoll; das darf nur ein Benutzer in der Gruppe *adm*.

### Wenn der Rechner den Stick nicht bemerkt

Am Pult steht unter *Einrichtung*, was zuletzt mit einem Stick passiert
ist. Steht dort gar nichts, hat er ihn nicht gelesen. Fast immer liegen
die Dateien dann zu tief: sie gehören **ganz oben** auf den Stick, nicht
in einen Unterordner. Einen Ordner tief findet er sie auch noch, zwei
nicht mehr.

### Lokale Änderungen

Hat jemand am Rechner eine Datei des Projekts geändert, gewinnt beim
Update der signierte Stand. Die Änderung geht aber nicht verloren — sie
wird vorher als Patch gesichert, und das Pult nennt den Ablageort.

## Den Fehlerbericht schicken

Am Pult unter *Einrichtung* → *Fehlersuche* → *Fehler melden*;
am Laptop steht der Knopf oben rechts. Der Bericht entsteht beim
Abruf — er beschreibt den Rechner in diesem Moment, eine alte Kopie
wäre schlimmer als keine.

Zwei Wege, je nachdem, wo man steht:

- **Am Rechner oder am Laptop:** Knopf *Fehlerbericht herunterladen*,
  dann an die Mail hängen.
- **Mit dem Handy:** den zweiten QR-Code scannen. Das Handy lädt den
  Bericht über das Saalnetz und kann ihn später anhängen, wenn es
  wieder Internet hat.

## Die Mitschrift im Protokoll

Normalerweise steht der gesprochene Satz **nicht** im Protokoll — nur
seine Länge. Das ist Absicht: über Wochen ergäbe sich sonst eine
Sammlung von Predigtinhalten, die niemand angelegt hat und niemand
löscht.

Zur Fehlersuche lässt sich das am Pult unter *Einrichtung*
einschalten: **Mitschrift im Protokoll** — wie beim Testprotokoll nur,
wenn die sprechende Person gefragt wurde und einverstanden ist; das
Pult fragt danach. Solange es an ist, steht ein Hinweis am Pult — und
auf jedem Handy im Saal, wie bei der Aufnahme und beim Testprotokoll.
**Danach wieder ausschalten.** Ein Neustart schaltet es ohnehin ab.

## Das Pult-Passwort

**Freiwillig.** Ohne Eintrag bleibt alles wie bisher: jeder im Saal-WLAN
kann das Pult öffnen und bedienen. In einer kleinen Gemeinde ist das oft
richtig — ein Passwort, das sonntags getippt werden muss, landet sonst
als Zettel am Bildschirm.

Der Gemeinde-PC läuft ohne Bildschirm. Darum geht seit 0.5.2 **alles
vom Handy**, was vorher nur am Rechner selbst ging: Aufnahmen abrufen
und löschen, ihre Frist, das Testprotokoll, die Mitschrift und der Knopf
*Jetzt aus dem Netz aktualisieren*. Geschützt ist das allein durch das
Pult-Passwort.

Ohne Pult-Passwort kann jeder im Saal-WLAN das Pult bedienen, auch die
Aufnahmen. Wer Aufnahmen macht, sollte ein Pult-Passwort setzen. Das
Passwort geht über HTTP unverschlüsselt durchs Saal-WLAN.

Wer es anders will, trägt unter *Einrichtung*, ganz unten, eines ein.
Dann gilt:

- **Jedes Gerät im Saal wird einmal gefragt** und merkt sich die
  Anmeldung ein Jahr lang.
- **Die Zuhörerseite bleibt offen.** Sie ist der Zweck des Netzes.
- **An diesem Rechner wird nie gefragt.** Wer davorsitzt, hat ohnehin
  Tastatur und Bildschirm.
- **Der Fehlerbericht aufs Handy geht weiter.** Der QR-Code trägt einen
  Schlüssel, der eine Viertelstunde und drei Abrufe gilt.

Gespeichert wird nur ein Hash, nie das Passwort selbst. Im Fehlerbericht
taucht weder das eine noch das andere auf.

### Vergessen

Das ist der Fall, der eintritt — nach einem halben Jahr, mit einem
anderen Techniker. Am Rechner selbst, ohne Pult:

```
cd ~/Devarenu
python werkzeuge/pult_passwort.py --stand
python werkzeuge/pult_passwort.py --loeschen
```

Danach ist das Pult wieder offen, und unter *Einrichtung* lässt sich ein
neues setzen. **Ein Neustart ist nicht nötig** — der Dienst merkt die
Änderung von selbst.

Setzen geht dort absichtlich nicht: ein Passwort in der Kommandozeile
landet in der Verlaufsdatei der Shell.

## Meldekanal und Wartungs-WLAN

Unter *Einrichtung → Update* steht, ob ein **Meldekanal** (ntfy) und ein
**Wartungs-WLAN** eingetragen sind — nur „gesetzt“ oder „nicht
gesetzt“. Den Kanal selbst und das WLAN-Passwort zeigt das Pult nie,
auch nicht verdeckt.

- **Meldekanal ändern:** neue Adresse ins Feld, *Ändern*. Das Feld
  bleibt danach leer. Ein leeres Feld entfernt den Kanal (mit
  Rückfrage).
- **WLAN-Passwort ändern** geht nicht über das Pult: es steht in der
  Netzwerkverwaltung des Rechners, und die ändert nur root. Am Rechner,
  auch per Fernwartung:

      sudo nmcli connection modify "Profilname" wifi-sec.psk "neues Passwort"

Der Knopf *Jetzt aus dem Netz aktualisieren* nimmt seit 0.6.0 **jede
Verbindung, über die der Update-Server erreichbar ist** — ein Kabel,
ein von Hand verbundenes WLAN, einen Handy-Hotspot. Erst wenn keine
davon reicht, verbindet er das Wartungs-WLAN. Ohne Internet sagt er
klar **Kein Internet** — ob das Wartungs-WLAN nicht verbunden werden
konnte, die Verbindung nicht ins Internet führt oder der Update-Server
nicht antwortet. Geändert wird dann nichts.

## Der Sprachmodell-Server

Übersetzt wird seit 0.5.2 über **llama-server** (llama.cpp) oder, wie
bisher, über **Ollama**. Devarenu nimmt, was es vorfindet — erst
llama-server, dann Ollama. Ein Update schaltet nichts um.

Antwortet keiner, oder fehlt dort das Modell, startet Devarenu trotzdem:
Pult und Untertitel in der Ausgangssprache laufen, und hinter der
Statuspille steht, was fehlt. Nachsehen mit:

    systemctl status devarenu-llama ollama
    bash pruefen.sh

Es darf immer nur **einer** laufen: zwei Sprachmodelle passen nicht
neben Whisper in 16 GB. Der Systemcheck meldet es, wenn doch.

**Der Umstieg geschieht beim Update auf 0.5.2 von selbst** — auf jedem
Weg, auch per Stick. Devarenu richtet llama-server ein, prüft mit einer
echten Übersetzung, und schaltet Ollama erst danach ab (ohne es zu
deinstallieren). Klappt die Probe nicht, bleibt Ollama, und unter
*Einrichtung → Update* steht der Grund. Ohne Internet und ohne Stick
wird es beim nächsten Update wieder versucht. Von Hand:

    sudo bash dienst.sh --llama

## Was die Technik nicht anfassen muss

Das Saalnetz. Es ist einmal eingerichtet und bleibt so.

Wer es doch ändern muss, tut das **vor Ort, an Tastatur und Bildschirm
des Rechners**. Nicht weil es technisch unmöglich wäre — der Umbau
betrifft nur die Kabelkarte zum Zugangspunkt —, sondern weil dabei
Schritte nötig sind, die man sehen muss: Steckt das Kabel? Leuchtet der
Zugangspunkt? Hat ein Handy eine Adresse bekommen? Das beantwortet
niemand aus der Ferne.

Für Wartungsarbeiten kann jemand vor Ort einen Handy-Hotspot
einschalten; der Rechner verbindet sich dann per WLAN, und die
Fernwartung wird möglich. Das ist die Ausnahme. Danach wird der Hotspot
wieder getrennt — im Gottesdienst braucht der Rechner kein Netz nach
draußen.
