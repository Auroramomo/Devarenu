#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Antwortet, solange der Server noch startet. (0.6.0)

Bis 0.5.5 lauschte der Server erst, wenn Whisper und alle Stimmen
geladen waren -- eine halbe Minute lang zeigte der Browser am Pult
"Verbindung fehlgeschlagen", und niemand sah, woran es gerade hing.
Seit der Startkette (startkette.py) kann der Start ausserdem laenger
dauern: ein Dienst, der auf der CPU gelandet ist, wird neu gestartet.

Darum lauscht der Server jetzt SOFORT, auf denselben Sockets, die
spaeter uvicorn bekommt, und antwortet bis dahin von hier:

  /, /pult, /qr      eine kleine Seite "Devarenu startet", die jede
                     Sekunde den Stand der Kette holt und sich neu
                     laedt, sobald der richtige Server antwortet.
                     Deutsch und Englisch, nach der Sprache des
                     Browsers. "/" ist auch das Ziel des QR-Codes
                     (server.hoereradresse): ein Handy, das ihn
                     waehrend des Starts scannt, landet hier und
                     danach von selbst auf der Hoererseite. Ob der
                     Server da ist, fragt die Seite an /api/sprachen
                     -- dem Weg der Hoererseite, auch mit
                     Pult-Passwort offen.
  /api/zustand       503 mit {"startet": true, "kette": [...]}.
  alles andere       503, als Text.

503 UND NICHT 200, auch fuer /api/zustand: wer auf den Server wartet
(Pruefstaende, aktualisierung.sh, die Hoererseite beim Neuverbinden,
die Pruefadressen der Handys), fragt, bis er 200 bekommt. Fuer alle die
bleibt es, wie es war: "noch nicht da". Eine schon offene Hoererseite
bekommt auf ihren Strom (/strom) 503 und verbindet von selbst neu, in
wachsendem Abstand bis 15 s (client.html, Verbindung._wartezeit).

Die Sockets werden hier nicht geschlossen. beenden() haelt nur die
Schleife an; Verbindungen, die in dem Augenblick ankommen, warten in
der Schlange des Kerns auf uvicorn.

Nur Standardbibliothek.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SEITEN = ("/", "/pult", "/pult/", "/qr")

SEITE = """<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Devarenu</title>
<style>
:root{color-scheme:light dark}
body{font:17px/1.5 system-ui,sans-serif;margin:0;padding:8vh 6vw;
  background:#f4f2ee;color:#222}
@media (prefers-color-scheme:dark){body{background:#17181a;color:#e8e6e1}}
h1{font-size:1.5em;margin:0 0 .2em}
p{margin:.3em 0 1.2em;opacity:.8}
ul{list-style:none;padding:0;margin:0;max-width:44em}
li{padding:.55em 0;border-top:1px solid #8884;display:flex;gap:.8em;
  flex-wrap:wrap;align-items:baseline}
li b{min-width:15em;font-weight:600}
.z{min-width:8em}
.ok .z{color:#2a8a3e}.gescheitert .z{color:#c62828;font-weight:700}
.neustart .z,.laeuft .z{color:#b26a00}
.g{flex-basis:100%;font-size:.88em;opacity:.8}
</style></head><body>
<h1 id="kopf"></h1><p id="unter"></p><ul id="liste"></ul>
<script>
const EN = !(navigator.language||"de").toLowerCase().startsWith("de");
const T = EN ? {
  kopf:"Devarenu is starting", unter:"This page continues by itself.",
  weg:"The service is restarting. One moment.",
  karte:"Graphics card", llama:"Language model (llama-server)",
  whisper:"Speech recognition (Whisper)",
  wartet:"waiting", laeuft:"in progress", ok:"ok", entfaellt:"not needed",
  neustart:"failed, restarting", gescheitert:"FAILED",
  versuch:"start {n}", s:"s"
} : {
  kopf:"Devarenu startet", unter:"Diese Seite geht von selbst weiter.",
  weg:"Der Dienst startet neu. Einen Augenblick.",
  karte:"Grafikkarte", llama:"Sprachmodell (llama-server)",
  whisper:"Spracherkennung (Whisper)",
  wartet:"wartet", laeuft:"läuft", ok:"ok", entfaellt:"entfällt",
  neustart:"gescheitert, startet neu", gescheitert:"GESCHEITERT",
  versuch:"{n}. Start", s:"s"
};
document.documentElement.lang = EN ? "en" : "de";
kopf.textContent = T.kopf; unter.textContent = T.unter;
function zeigen(kette){
  liste.textContent = "";
  for(const s of kette||[]){
    const li = document.createElement("li");
    li.className = s.zustand||"";
    const b = document.createElement("b");
    b.textContent = T[s.schritt]||s.schritt;
    const z = document.createElement("span"); z.className = "z";
    z.textContent = T[s.zustand]||s.zustand||"";
    const d = document.createElement("span");
    d.textContent = (s.dauer_s!=null ? s.dauer_s.toLocaleString(
        EN?"en":"de")+" "+T.s : "")
      + (s.versuch>1 ? " · "+T.versuch.replace("{n}", s.versuch) : "");
    li.append(b, z, d);
    if(s.grund){
      const g = document.createElement("span"); g.className = "g";
      g.textContent = s.grund; li.append(g);
    }
    liste.append(li);
  }
}
async function holen(){
  try{
    // Ist der richtige Server da? Gefragt wird /api/sprachen: der Weg
    // der Hoererseite, auch mit Pult-Passwort offen (pultschutz.py).
    // /api/zustand antwortet einem Handy dann mit 401 -- daran haette
    // die Seite nie gemerkt, dass der Server fertig ist.
    const s = await fetch("/api/sprachen", {cache:"no-store"});
    if(s.ok){ location.reload(); return; }
    const a = await fetch("/api/zustand", {cache:"no-store"});
    const d = await a.json();
    unter.textContent = T.unter;
    if(d && d.startet) zeigen(d.kette);
  }catch(e){
    // Der Prozess ist gerade weg: er wird neu gestartet (Startkette)
    // oder das Pult war schneller als der Dienst.
    unter.textContent = T.weg;
  }
  setTimeout(holen, 1000);
}
holen();
</script></body></html>
"""


class Anzeige:
    """Die Startanzeige auf schon horchenden Sockets."""

    def __init__(self, sockets, stand_holen, fassung=""):
        self.stand_holen = stand_holen
        self.fassung = fassung
        self.diener = []
        self.faeden = []
        anzeige = self

        class Antwort(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"       # eine Antwort, dann zu

            def _senden(self, status, art, rumpf):
                roh = rumpf.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", art)
                self.send_header("Content-Length", str(len(roh)))
                self.send_header("Cache-Control", "no-store")
                if status == 503:
                    self.send_header("Retry-After", "2")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(roh)

            def _antworten(self):
                weg = self.path.split("?", 1)[0]
                if self.headers.get("Upgrade"):
                    # Ein Handy, das seinen Strom wieder aufbauen will:
                    # nein, noch nicht. Es versucht es von selbst wieder.
                    self._senden(503, "text/plain; charset=utf-8",
                                 "startet\n")
                elif weg == "/api/zustand":
                    try:
                        kette = anzeige.stand_holen()
                    except Exception:
                        kette = []
                    self._senden(503, "application/json", json.dumps(
                        {"startet": True, "fassung": anzeige.fassung,
                         "kette": kette}, ensure_ascii=False))
                elif self.command in ("GET", "HEAD") and weg in SEITEN:
                    self._senden(200, "text/html; charset=utf-8", SEITE)
                else:
                    # KEIN JSON: die Hoererseite und manches Skript lesen
                    # die Antwort als JSON, ohne auf den Status zu sehen.
                    # Mit Text scheitert das wie bisher an einem Server,
                    # der noch nicht da ist -- und genau darauf sind sie
                    # eingerichtet.
                    self._senden(503, "text/plain; charset=utf-8",
                                 "Devarenu startet\n")

            do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = _antworten

            def log_message(self, *a):
                pass

        for s in sockets:
            d = ThreadingHTTPServer(s.getsockname(), Antwort,
                                    bind_and_activate=False)
            d.socket.close()            # den eigenen, ungebundenen
            d.socket = s
            d.daemon_threads = True
            self.diener.append(d)

    def starten(self):
        for d in self.diener:
            f = threading.Thread(target=d.serve_forever,
                                 kwargs={"poll_interval": 0.1}, daemon=True,
                                 name="startanzeige")
            f.start()
            self.faeden.append(f)
        return self

    def beenden(self):
        """Haelt die Schleifen an. Die Sockets bleiben offen und
        horchen weiter -- sie gehoeren gleich uvicorn."""
        for d in self.diener:
            try:
                d.shutdown()
            except Exception:
                pass
        for f in self.faeden:
            f.join(timeout=2)
        self.diener, self.faeden = [], []
