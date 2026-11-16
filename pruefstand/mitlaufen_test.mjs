// Laeuft die Hoererseite mit, wenn ein neuer Abschnitt kommt? (0.5.5)
//
//     node pruefstand/mitlaufen_test.mjs
//     MITLAUFEN_NUR=firefox node pruefstand/mitlaufen_test.mjs
//     MITLAUFEN_SEITE=/pfad/zu/alter/client.html node ...   (Gegenprobe)
//
// Ein Helfer hat es an einem neuen Android-Handy gesehen: neue Abschnitte
// kommen unten dazu, aber die Seite bleibt stehen, und der neueste liegt
// unter dem sichtbaren Bereich. Bis 0.5.4 rollte die Seite den neuen
// Abschnitt hinter die klebende Leiste und erklaerte sich danach selbst
// fuer "nicht am Ende", sobald Leiste und Abstand zusammen 120 px
// erreichten -- mit einem Rand fuer die Gestenleiste, auf Russisch oder
// mit grosser Schrift. Begruendung in client.html, "Mitlaufen und
// Nachlesen".
//
// Das laesst sich nur in einem ECHTEN Browser pruefen: der Nachbau
// (browsernachbau.mjs) bricht nichts um und rollt nicht. Darum laeuft
// die echte client.html in Chromium (electron, die Engine der
// Android-Handys) und in Firefox, ohne Grafikkarte, ohne Fenster.
// Server und WebSocket sind Attrappen; die Abschnitte kommen ueber
// abschnittZeigen(), wie im Betrieb.
//
// Was NICHT geprueft ist und nur am Geraet zu sehen: der Finger. "Der
// Hoerer rollt hoch" ist hier ein scrollTo des Pruefstands. Die Seite
// unterscheidet beides nicht -- sie sieht nur, dass es nach oben ging.
// Ebenso nicht: die ein- und ausfahrende Adressleiste eines Handys.
//
// Die Seite misst sich selbst und schickt EINEN Bericht an den Melder
// hier. Erst dann gibt der Melder das Bild frei, auf das "load" wartet
// (derselbe Kniff wie in seitenbreite_test.py) -- und erst nach "load"
// beenden sich beide Browser.

import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, rmSync }
  from "node:fs";
import { join } from "node:path";
import { execFile, execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { ohneKarte } from "./firefox_ohne_karte.mjs";

const WURZEL = new URL("../", import.meta.url).pathname;
const SEITE = process.env.MITLAUFEN_SEITE || join(WURZEL, "web", "client.html");
// Alles Fluechtige unter .tmp, nicht unter /tmp.
const ZWISCHEN = join(WURZEL, ".tmp/mitlaufen_test");
mkdirSync(ZWISCHEN, { recursive: true });
const ARBEIT = mkdtempSync(join(ZWISCHEN, "lauf-"));

let fehler = 0;
function pruefe(was, erwartet, ist) {
  if (JSON.stringify(erwartet) === JSON.stringify(ist)) {
    console.log(`   ok    ${was}`);
  } else {
    fehler++;
    console.log(`   \x1b[31mFEHL\x1b[0m  ${was}: erwartet `
                + `${JSON.stringify(erwartet)}, ist ${JSON.stringify(ist)}`);
  }
}
const titel = (t) => console.log(`\n\x1b[1m== ${t}\x1b[0m`);

// ------------------------------------------------------------- Melder
const GIF = Buffer.from(
  "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7", "base64");
const berichte = [];
let wartende = [];
const dienst = createServer((anfrage, antwort) => {
  const weg = (anfrage.url || "/").split("?")[0];
  if (anfrage.method === "POST") {
    let roh = "";
    anfrage.on("data", (d) => { roh += d; });
    anfrage.on("end", () => {
      try { berichte.push(JSON.parse(roh)); } catch (e) { /* kein Bericht */ }
      antwort.writeHead(204); antwort.end();
      wartende.forEach((f) => f()); wartende = [];
    });
    return;
  }
  if (weg === "/warte") {
    let geschickt = false;
    const schicken = () => {
      if (geschickt) return;
      geschickt = true;
      antwort.writeHead(200, { "Content-Type": "image/gif",
                               "Cache-Control": "no-store" });
      antwort.end(GIF);
    };
    wartende.push(schicken);
    // Kommt kein Bericht, soll der Browser trotzdem enden.
    setTimeout(schicken, 80000).unref();
    return;
  }
  try {
    const inhalt = readFileSync(join(ARBEIT, weg.replace(/^\/+/, "")));
    antwort.writeHead(200, { "Content-Type": "text/html; charset=utf-8",
                             "Cache-Control": "no-store" });
    antwort.end(inhalt);
  } catch (e) { antwort.writeHead(404); antwort.end(); }
});
await new Promise((f) => dienst.listen(0, "127.0.0.1", f));
const wurzel = `http://127.0.0.1:${dienst.address().port}`;

// ------------------------------------------------- Die Seite im Versuch
// Erfundener Text. 31 Woerter: so lang wie ein kurzer Abschnitt im
// Betrieb (ABSCHNITT.woerterMin in client.html ist 28).
const SATZ = "Dies ist ein erfundener Abschnitt fuer den Pruefstand, lang "
  + "genug fuer mehrere Zeilen auf einem Handy, damit sich zeigt, ob sein "
  + "Ende sichtbar bleibt oder hinter der Leiste verschwindet, wenn der "
  + "naechste kommt.";

function seiteBauen({ sprache, lupe = 1, rand = 0, ohneLeiste = false,
                      wenigBewegung = false }) {
  const quelle = readFileSync(SEITE, "utf8");
  const vorweg =
    (lupe !== 1
      ? `<style>html{font-size:${Math.round(16 * lupe)}px}</style>` : "")
    // Den unteren Rand eines Handys mit Gestenleiste
    // (env(safe-area-inset-bottom)) kann man am Rechner nicht einstellen.
    // Hier steht er als Polster an derselben Stelle.
    + (rand ? `<style>.fussblock{padding-bottom:${rand}px}</style>` : "")
    + (ohneLeiste ? "<style>.fussblock{display:none}</style>" : "")
    + `<script>
window.fetch = function(u){
  const d = String(u).startsWith("/api/texte")
    ? {rueckmeldung:"(Attrappe)", spende:null} : {};
  return Promise.resolve({ok:true,status:200,json:()=>Promise.resolve(d)});
};
window.WebSocket = function(){ this.close = function(){}; };
${wenigBewegung ? `
// "Bewegung reduzieren" ist eine Einstellung des Geraets. Hier sagt es
// die Abfrage selbst; alles andere fragt weiter den Browser.
{ const echt = window.matchMedia.bind(window);
  window.matchMedia = (f) => /prefers-reduced-motion:\\s*reduce/.test(f)
    ? {matches:true, media:f, addEventListener(){}, removeEventListener(){}}
    : echt(f); }` : ""}
<\/script>`;
  const lauf = `
<img alt="" width=1 height=1 style="position:absolute;left:0;top:0" src="/warte">
<script>
const _warte = (ms) => new Promise((f) => setTimeout(f, ms));
// Warten, bis nichts mehr rollt: fuenfmal hintereinander dieselbe Hoehe.
async function _ruhe(){
  let vorher = -1, gleich = 0;
  const seit = Date.now();
  while(Date.now() - seit < 5000){
    await _warte(60);
    if(Math.abs(scrollY - vorher) < 0.5){ if(++gleich >= 5) return; }
    else gleich = 0;
    vorher = scrollY;
  }
}
function _rest(){
  return Math.round(document.documentElement.scrollHeight
                    - (scrollY + innerHeight));
}
function _lage(){
  const letzte = [...document.querySelectorAll(".abschnitt")].pop();
  const q = letzte.getBoundingClientRect();
  const kopf = document.querySelector(".kopfleiste").getBoundingClientRect();
  const leiste = document.querySelector(".fussblock").getBoundingClientRect();
  const leisteOben = leiste.height ? leiste.top : innerHeight;
  const k = document.getElementById("nachschub");
  const kq = k.getBoundingClientRect();
  const zahl = document.getElementById("nachschub-anzahl");
  return {
    hoehe: Math.round(scrollY), rest: _rest(), amEnde: zustand.amEnde,
    ungelesen: zustand.ungelesen,
    // Ganz zu sehen: unter der Kopfleiste und ueber der Leiste.
    ganz: q.top >= kopf.bottom - 1 && q.bottom <= leisteOben + 1,
    ueberLeiste: Math.round(leisteOben - q.bottom),
    unterKopf: Math.round(q.top - kopf.bottom),
    blasenhoehe: Math.round(q.height),
    platz: Math.round(leisteOben - kopf.bottom),
    knopf: k.classList.contains("an"),
    knopfUeberLeiste: Math.round(leisteOben - kq.bottom),
    knopfLinks: Math.round(kq.left),
    knopfRechts: Math.round(innerWidth - kq.right),
    knopfText: (k.textContent || "").trim(),
    wort: k.getAttribute("aria-label") || "",
    zahl: zahl ? zahl.textContent : null,
  };
}
addEventListener("DOMContentLoaded", async () => {
  const b = {fehler: "", schritte: {}};
  const kurz = (n) => "Abschnitt " + n + ". " + ${JSON.stringify(SATZ)};
  let nr = 0;
  const neu = () => abschnittZeigen(kurz(++nr), Date.now());
  try{
    try{ localStorage.clear(); }catch(e){}
    rueckmeldungSetzen("(Attrappe)", null);
    zustand.sprache = ${JSON.stringify(sprache)};
    $("starten").click();
    zustand.laeuft = true;
    $("ankommen").classList.remove("an");
    $("zuhoeren").classList.add("an");
    beschriftungenSetzen();
    zustandZeigen("live");
    await _warte(300);
    b.richtung = document.documentElement.dir;
    b.sollWort = (TEXTE[zustand.sprache] || {}).zumNeuesten || null;
    b.ohneWort = Object.keys(TEXTE).filter((k) => !TEXTE[k].zumNeuesten);

    // 1) Am Ende: acht Abschnitte, nach jedem die Lage.
    b.schritte.mitlaufen = [];
    for(let i = 0; i < 8; i++){
      neu();
      if(i === 7) b.sofortRest = _rest();   // noch im selben Augenblick
      await _ruhe();
      b.schritte.mitlaufen.push(_lage());
    }

    // 2) Ein Stueck zurueck, aber noch am Ende: weiter mitlaufen.
    scrollTo({top: scrollY - 20, behavior: "auto"});
    await _ruhe();
    b.schritte.kleinerRuck = _lage();
    neu(); await _ruhe();
    b.schritte.nachKleinemRuck = _lage();

    // 3) Hochgerollt zum Nachlesen.
    scrollTo({top: scrollY - 400, behavior: "auto"});
    await _ruhe();
    b.schritte.hoch = _lage();
    neu(); await _ruhe();
    neu(); await _ruhe();
    b.schritte.hochUndZweiNeue = _lage();

    // 4) Der Knopf.
    $("nachschub").click();
    await _ruhe();
    b.schritte.nachKnopf = _lage();
    neu(); await _ruhe();
    b.schritte.nachKnopfNeuer = _lage();

    // 5) Hoch und von Hand wieder ganz hinunter.
    scrollTo({top: scrollY - 400, behavior: "auto"});
    await _ruhe();
    scrollTo({top: document.documentElement.scrollHeight, behavior: "auto"});
    await _ruhe();
    b.schritte.vonHandUnten = _lage();

    // 6) Ein Abschnitt, hoeher als der Bildschirm.
    abschnittZeigen(Array(12).fill(kurz(++nr)).join(" "), Date.now());
    await _ruhe();
    b.schritte.riese = _lage();
    neu(); await _ruhe();
    b.schritte.nachRiese = _lage();
  }catch(e){ b.fehler = String(e && e.stack || e); }
  // fetch ist die Attrappe; der Bericht geht ueber XMLHttpRequest.
  const x = new XMLHttpRequest();
  x.open("POST", "/bericht");
  x.send(JSON.stringify(b));
});
<\/script>`;
  return quelle.replace("</head>", vorweg + "</head>")
               .replace("</body>", lauf + "</body>");
}

// ------------------------------------------------------------- Browser
function finden(namen) {
  for (const n of namen) {
    try { return execFileSync("which", [n], { stdio: ["ignore", "pipe",
                                                    "ignore"] })
                   .toString().trim(); }
    catch (e) { /* der naechste */ }
  }
  return null;
}
const FIREFOX = finden(["firefox"]);
// Ein Electron vom System, juengstes zuerst -- wie seitenbreite_test.py.
const CHROMIUM = finden(["electron",
  ...Array.from({ length: 31 }, (_, i) => `electron${60 - i}`)]);

function laden(browser, adresse, breite, hoehe) {
  const profil = mkdtempSync(join(ARBEIT, "profil-"));
  const umgebung = ohneKarte(profil);
  const befehl = browser === "firefox"
    ? [FIREFOX, ["--headless", "--profile", profil, "--window-size",
                 `${breite},${hoehe}`, "--screenshot",
                 join(profil, "bild.png"), adresse]]
    : [CHROMIUM, ["--ozone-platform=headless", "--disable-gpu",
                  "--hide-scrollbars", `--user-data-dir=${profil}`,
                  join(WURZEL, "pruefstand/chromium_laden.cjs"),
                  adresse, String(breite), String(hoehe)]];
  return new Promise((fertig) => {
    execFile(befehl[0], befehl[1], { timeout: 120000, env: umgebung },
             () => { rmSync(profil, { recursive: true, force: true });
                     fertig(); });
  });
}

// ----------------------------------------------------------- Auswerten
function auswerten(b, lage) {
  if (!b) { pruefe("die Seite hat berichtet", true, false); return; }
  if (b.fehler) { pruefe("der Ablauf lief durch", "", b.fehler); return; }
  const s = b.schritte;

  // -- am Ende -> laeuft mit
  // Die ersten Abschnitte fuellen den Bildschirm erst; geprueft wird
  // ab dem, mit dem die Seite laenger ist als das Fenster.
  const voll = s.mitlaufen.filter((m) => m.hoehe > 0);
  pruefe("die Seite wurde laenger als das Fenster", true, voll.length >= 3);
  pruefe("am Ende: jeder neue Abschnitt ist GANZ zu sehen", [],
         s.mitlaufen.map((m, i) => m.ganz ? null : `Abschnitt ${i + 1}: `
           + `${-m.ueberLeiste} px hinter der Leiste`).filter(Boolean));
  pruefe("   und die Seite steht danach am Ende (0 px Rest)", [],
         voll.filter((m) => Math.abs(m.rest) > 1).map((m) => m.rest));
  pruefe("   und laeuft weiter mit", [],
         s.mitlaufen.filter((m) => !m.amEnde).map((m) => m.hoehe));
  pruefe("   ohne Knopf", false, s.mitlaufen.some((m) => m.knopf));
  if (lage.wenigBewegung) {
    pruefe("weniger Bewegung: die Seite SPRINGT (sofort am Ende)", true,
           Math.abs(b.sofortRest) <= 1);
  } else {
    pruefe("sonst GLEITET sie (im selben Augenblick noch nicht am Ende)",
           true, b.sofortRest > 40);
  }

  // -- ein kleiner Ruck ist kein Nachlesen
  pruefe("20 px zurueck: laeuft weiter mit, kein Knopf",
         [true, false], [s.kleinerRuck.amEnde, s.kleinerRuck.knopf]);
  pruefe("   der naechste Abschnitt ist ganz zu sehen", true,
         s.nachKleinemRuck.ganz);

  // -- hochgerollt -> bleibt stehen
  pruefe("hochgerollt: das Mitlaufen ist aus", false, s.hoch.amEnde);
  pruefe("   der Knopf ist da, sofort", true, s.hoch.knopf);
  pruefe("   zwei neue Abschnitte: die Seite bleibt stehen", s.hoch.hoehe,
         s.hochUndZweiNeue.hoehe);
  pruefe("   der Knopf zaehlt sie", "2", s.hochUndZweiNeue.zahl);
  pruefe("   er ist ein Zeichen, kein Wort", "↓2",
         s.hochUndZweiNeue.knopfText.replace(/\s+/g, ""));
  pruefe(`   sein aria-label, ${lage.sprache}`, `${b.sollWort} (2)`,
         s.hochUndZweiNeue.wort);
  pruefe("   er steht ueber der Leiste, nicht auf ihr", true,
         s.hochUndZweiNeue.knopfUeberLeiste >= 4);
  if (b.richtung === "rtl") {
    pruefe("   von rechts nach links: der Knopf steht LINKS", true,
           s.hochUndZweiNeue.knopfLinks < s.hochUndZweiNeue.knopfRechts
           && s.hochUndZweiNeue.knopfLinks >= 0
           && s.hochUndZweiNeue.knopfLinks <= 48);
  } else {
    pruefe("   der Knopf steht rechts", true,
           s.hochUndZweiNeue.knopfRechts < s.hochUndZweiNeue.knopfLinks
           && s.hochUndZweiNeue.knopfRechts >= 0
           && s.hochUndZweiNeue.knopfRechts <= 48);
  }

  // -- Knopf -> springt und laeuft wieder mit
  pruefe("Knopf: die Seite steht am Ende, laeuft mit, der Knopf ist weg",
         [true, true, false, 0],
         [Math.abs(s.nachKnopf.rest) <= 1, s.nachKnopf.amEnde,
          s.nachKnopf.knopf, s.nachKnopf.ungelesen]);
  pruefe("   der naechste Abschnitt ist wieder ganz zu sehen",
         [true, true], [s.nachKnopfNeuer.ganz, s.nachKnopfNeuer.amEnde]);

  // -- von Hand hinunter
  pruefe("hoch und von Hand wieder hinunter: laeuft mit, ohne Knopf",
         [true, false], [s.vonHandUnten.amEnde, s.vonHandUnten.knopf]);

  // -- hoeher als der Bildschirm
  pruefe("der Riese ist hoeher als der Platz zwischen den Leisten", true,
         s.riese.blasenhoehe > s.riese.platz);
  pruefe("   gezeigt wird sein ANFANG, gleich unter der Kopfleiste", true,
         s.riese.unterKopf >= 0 && s.riese.unterKopf <= 24);
  pruefe("   das Mitlaufen bleibt an, kein Knopf", [true, false],
         [s.riese.amEnde, s.riese.knopf]);
  pruefe("   der Abschnitt danach ist wieder ganz zu sehen", true,
         s.nachRiese.ganz);
}

// ---------------------------------------------------------------- Lauf
const LAGEN = [
  ["Deutsch, 390 x 780, die Leiste wie sie ist",
   { sprache: "de" }, 390, 780],
  ["Deutsch, 24 px Rand unten (Handy mit Gestenleiste)",
   { sprache: "de", rand: 24 }, 390, 780],
  ["Russisch, 360 x 780 (zweireihige Leiste)",
   { sprache: "ru" }, 360, 780],
  ["Persisch, von rechts nach links",
   { sprache: "fa" }, 390, 780],
  ["Deutsch, 360 x 640, Schrift 130 %",
   { sprache: "de", lupe: 1.3 }, 360, 640],
  ["Deutsch, OHNE Leiste",
   { sprache: "de", ohneLeiste: true }, 390, 780],
  ["Deutsch, weniger Bewegung (prefers-reduced-motion)",
   { sprache: "de", wenigBewegung: true }, 390, 780],
];

const nur = process.env.MITLAUFEN_NUR || "";
try {
  titel("Vorweg");
  pruefe("firefox ist da", true, Boolean(FIREFOX));
  pruefe("Chromium (electron) ist da -- der Browser der Android-Handys",
         true, Boolean(CHROMIUM));
  let texteGeprueft = false;
  for (const [kurz, browser, da] of [["Chromium", "chromium", CHROMIUM],
                                     ["Firefox", "firefox", FIREFOX]]) {
    if (!da) continue;
    for (const [name, lage, breite, hoehe] of LAGEN) {
      if (nur && !`${browser} ${name}`.includes(nur)) continue;
      titel(`${kurz}: ${name}`);
      const datei = `seite_${berichte.length}_${browser}.html`;
      writeFileSync(join(ARBEIT, datei), seiteBauen(lage));
      const vorher = berichte.length;
      await laden(browser, `${wurzel}/${datei}`, breite, hoehe);
      const bericht = berichte[vorher];
      auswerten(bericht, lage);
      if (bericht && !bericht.fehler && !texteGeprueft) {
        texteGeprueft = true;
        pruefe("jede Sprache mit eigener Oberflaeche nennt den Knopf", [],
               bericht.ohneWort);
      }
    }
  }
} finally {
  dienst.close();
  rmSync(ARBEIT, { recursive: true, force: true });
}

console.log();
if (fehler) {
  console.log(`\x1b[31m${fehler} Fehler.\x1b[0m`);
  process.exit(1);
}
console.log("\x1b[32mAlle Faelle wie erwartet.\x1b[0m");
