// Das Pult zeigt die Startkette (0.6.0).
//
//     node pruefstand/kette_pult_test.mjs
//
// Zwei Lagen:
//   1. Der Dienst startet noch: /api/zustand antwortet 503 mit
//      {"startet": true, "kette": [...]} (startanzeige.py). Das Pult
//      sagt "Devarenu startet" und je Schritt den Stand -- KEINE
//      Stoerung, und nicht "Server nicht erreichbar".
//   2. Der Dienst laeuft: /api/zustand traegt das Feld "kette". Das Pult
//      zeigt es unter Fehlersuche; ein gescheiterter Schritt ist rot.
// Deutsch und Englisch. Ohne Browser, mit pultnachbau.mjs.

import { pultBauen } from "./pultnachbau.mjs";

let fehler = 0;
function pruefe(was, bedingung, einzelheit = "") {
  if (bedingung) { console.log(`   ok    ${was}`); }
  else { fehler++; console.log(`   FEHLER ${was}` + (einzelheit ? `  -> ${einzelheit}` : "")); }
}
const warte = () => new Promise(r => setTimeout(r, 80));

const GRUNDLAGE = {
  live: false, gesendet: 0, hoerer: {}, gesamt: 0, laeuft_seit: 0,
  fassung: "0.6.0", stt_fehler: null, stellen: [], namen: [],
  kontext_fehlt: false, nachrichten: [], wartung: [], letzte: [],
  mitschnitt: null, am_rechner: true, update: null, befunde: [], ton: null,
  netz: {}, gemeinde: "", pult_passwort: false, protokoll_mitschrift: false,
  pruefprotokoll: null, sprachverdacht: "", spendenkonto: "",
  nutzung_melden: false, rechenwerk: "cuda (float16)",
};
const PEGEL = {
  lage: "still", lage_text: "", einmessen: null, jetzt: 0.0, spitze: 0.0,
  grund: 0.001, schwelle: 0.0005, fest: false, modus: "aus",
  grundmodus: "aus", gemessen: null, knapp: 0, spricht: false, verworfen: 0,
};
const STARTET = {
  startet: true, fassung: "0.6.0",
  kette: [
    { schritt: "karte", zustand: "ok", grund: "", dauer_s: 0.3 },
    { schritt: "llama", zustand: "neustart", versuch: 2,
      grund: "llama-server rechnet nicht auf der Grafikkarte", dauer_s: 4.1 },
    { schritt: "whisper", zustand: "laeuft", grund: "", dauer_s: null },
    { schritt: "bereit", zustand: "wartet", grund: "", dauer_s: null },
  ],
};

async function bauen(zustand, extra = {}, englisch = false) {
  const p = pultBauen({ zustand, pegel: PEGEL, extra });
  await warte();
  if (englisch) { p.fenster.uiSprache(); await warte(); }
  // Nach dem Umschalten noch einmal lesen, wie es der Takt taete.
  await p.fenster.lies();
  await warte();
  return p;
}

console.log("\n1. Waehrend des Starts (503 von der Startanzeige), deutsch");
{
  const p = await bauen(STARTET, { status: { "/api/zustand": 503 } });
  const pille = p.nachId.get("pille"), w = p.nachId.get("warnung");
  pruefe("die Pille sagt: Devarenu startet", pille.textContent === "Devarenu startet",
         pille.textContent);
  pruefe("gelb, keine Stoerung", pille.classList.contains("hinweis")
         && !pille.classList.contains("kaputt"), pille.className);
  pruefe("das Band steht da, gelb", !w.hidden && w.classList.contains("gelb")
         && !w.classList.contains("rot"), w.className);
  pruefe("mit jedem Schritt und Zustand",
         w.textContent.includes("Grafikkarte ok")
         && w.textContent.includes("Sprachmodell (llama-server) gescheitert, startet neu")
         && w.textContent.includes("Spracherkennung (Whisper) läuft"), w.textContent);
  pruefe("mit Versuch und Grund", w.textContent.includes("(2. Start)")
         && w.textContent.includes("rechnet nicht auf der Grafikkarte"), w.textContent);
  pruefe("nicht 'Server nicht erreichbar'", !/erreichbar|HTTP 503/.test(w.textContent),
         w.textContent);
}

console.log("\n2. Waehrend des Starts, englisch");
{
  const p = await bauen(STARTET, { status: { "/api/zustand": 503 } }, true);
  const pille = p.nachId.get("pille"), w = p.nachId.get("warnung");
  pruefe("Devarenu is starting", pille.textContent === "Devarenu is starting",
         pille.textContent);
  pruefe("englische Schritte", w.textContent.includes("Graphics card ok")
         && w.textContent.includes("Language model (llama-server) failed, restarting")
         && w.textContent.includes("(start 2)"), w.textContent);
}

console.log("\n3. Eine 503 ohne Startanzeige bleibt eine Stoerung");
{
  const p = await bauen({}, { status: { "/api/zustand": 503 } });
  const pille = p.nachId.get("pille");
  pruefe("Stoerung", pille.classList.contains("kaputt"), pille.className);
}

console.log("\n4. Der Dienst laeuft: die Kette unter Fehlersuche");
{
  const kette = [
    { schritt: "karte", zustand: "ok", grund: "", dauer_s: 0.3 },
    { schritt: "llama", zustand: "gescheitert", versuch: 3,
      grund: "llama-server rechnet nicht auf der Grafikkarte", dauer_s: 4.0 },
    { schritt: "whisper", zustand: "ok", grund: "", dauer_s: 1.5 },
    { schritt: "bereit", zustand: "gescheitert", grund: "Sprachmodell", dauer_s: 41.4 },
  ];
  const p = await bauen({ ...GRUNDLAGE, kette });
  const kopf = p.nachId.get("kettekopf"), liste = p.nachId.get("ketteliste");
  pruefe("Ueberschrift und Liste stehen da", !kopf.hidden && !liste.hidden);
  pruefe("vier Zeilen", liste.kinder.length === 4, String(liste.kinder.length));
  const z = liste.kinder.map(k => k.textContent);
  pruefe("mit Dauer, Versuch und Grund",
         z[1] === "Sprachmodell (llama-server): GESCHEITERT, 4 s, 3. Start — "
                  + "llama-server rechnet nicht auf der Grafikkarte", z[1]);
  pruefe("Dauer mit Komma", z[3].includes("41,4 s"), z[3]);
  pruefe("gescheitert ist rot, ok nicht",
         liste.kinder[1].classList.contains("schwer")
         && !liste.kinder[0].classList.contains("schwer"));
  const en = await bauen({ ...GRUNDLAGE, kette }, {}, true);
  const ez = en.nachId.get("ketteliste").kinder.map(k => k.textContent);
  pruefe("englisch", ez[1].startsWith("Language model (llama-server): FAILED, 4 s, start 3")
         && ez[3].includes("41.4 s"), ez.join(" | "));
  const ohne = await bauen({ ...GRUNDLAGE });
  pruefe("ohne Feld kette: nichts zu sehen", ohne.nachId.get("kettekopf").hidden
         && ohne.nachId.get("ketteliste").hidden);
}

console.log("\n5. Arbeitsspeicher unter Fehlersuche");
{
  const speicher = { gesamt_mb: 7800, verfuegbar_min_mb: 600, um: "10:42",
                     swap_gesamt_mb: 0, swap_belegt_hoechst_mb: 0,
                     reicht: false, noetig_mb: 8000 };
  const p = await bauen({ ...GRUNDLAGE, speicher });
  const e = p.nachId.get("speicherheute");
  pruefe("die Zeile steht da", !e.hidden && !p.nachId.get("speicherkopf").hidden);
  pruefe("ohne Swap, mit Tiefstand und Uhrzeit", e.textContent.startsWith(
    "Der Rechner hat 7800 MB und keinen Swap. Heute waren mindestens 600 MB "
    + "verfügbar (um 10:42)."), e.textContent);
  pruefe("zu wenig: der Satz dazu, gelb", e.textContent.includes("rund 8000 MB")
         && e.classList.contains("warnung"), e.textContent);
  const gut = await bauen({ ...GRUNDLAGE, speicher: { ...speicher,
    gesamt_mb: 32000, verfuegbar_min_mb: 20000, swap_gesamt_mb: 4096,
    swap_belegt_hoechst_mb: 10, reicht: true } });
  const g = gut.nachId.get("speicherheute");
  pruefe("genug: ohne Warnung, mit Swap", !g.classList.contains("warnung")
         && g.textContent.includes("Swap höchstens 10 von 4096 MB"), g.textContent);
}

console.log(fehler ? `\n${fehler} FEHLER` : "\nAlles in Ordnung.");
process.exit(fehler ? 1 : 0);
