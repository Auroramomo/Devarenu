// Der rote Hinweis "Erkennung auf der CPU" nennt den Grund (0.5.4).
//
//     node pruefstand/rechenwerk_grund_test.mjs
//
// Anlass: Rostock, 31.10. und 06.11.2026. Am Pult stand nur
// "cpu (int8), Rückfall von der Grafikkarte", der Grund allein im
// Journal. Seit 0.5.4 liefert /api/zustand rechenwerk_grund und
// rechenwerk_neustart, und das Pult setzt beides in den Hinweis, auf
// Deutsch und auf Englisch. Ohne Browser, mit pultnachbau.mjs.

import { pultBauen } from "./pultnachbau.mjs";

let fehler = 0;
function pruefe(was, bedingung, einzelheit = "") {
  if (bedingung) { console.log(`   ok    ${was}`); }
  else { fehler++; console.log(`   FEHLER ${was}` + (einzelheit ? `  -> ${einzelheit}` : "")); }
}
const warte = () => new Promise(r => setTimeout(r, 80));

const GRUND = "CUDA failed with error no CUDA-capable device is detected";
const GRUNDLAGE = {
  live: false, gesendet: 0, hoerer: {}, gesamt: 0, laeuft_seit: 0,
  fassung: "0.5.4", stt_fehler: null, stellen: [], namen: [],
  kontext_fehlt: false, nachrichten: [], wartung: [], letzte: [],
  mitschnitt: null, am_rechner: true, update: null, befunde: [], ton: null,
  netz: {}, gemeinde: "", pult_passwort: false, protokoll_mitschrift: false,
  pruefprotokoll: null, sprachverdacht: "", spendenkonto: "",
  nutzung_melden: false,
};
const PEGEL = {
  lage: "still", lage_text: "", einmessen: null, jetzt: 0.0, spitze: 0.0,
  grund: 0.001, schwelle: 0.0005, fest: false, modus: "aus",
  grundmodus: "aus", gemessen: null, knapp: 0, spricht: false, verworfen: 0,
};

async function hinweis(zustand, englisch = false) {
  const p = pultBauen({ zustand: { ...GRUNDLAGE, ...zustand }, pegel: PEGEL });
  await warte();
  if (englisch) { p.fenster.uiSprache(); await warte(); }
  const e = p.nachId.get("rechenwarnung");
  return { sichtbar: !e.hidden, text: e.textContent || "" };
}

const RUECKFALL = "cpu (int8), Rückfall von der Grafikkarte";

console.log("\n1. Rueckfall mit Grund, deutsch");
{
  const h = await hinweis({ rechenwerk: RUECKFALL, rechenwerk_grund: GRUND });
  pruefe("der Hinweis steht da", h.sichtbar);
  pruefe("mit Rechenwerk", h.text.includes(RUECKFALL), h.text);
  pruefe("mit Grund", h.text.includes(` Grund: ${GRUND}.`), h.text);
  pruefe("ohne Neustart-Satz", !h.text.includes("neu starten"), h.text);
}

console.log("\n2. Rueckfall mit Grund, englisch");
{
  const h = await hinweis({ rechenwerk: RUECKFALL, rechenwerk_grund: GRUND },
                          true);
  pruefe("englischer Satz", h.text.startsWith("Recognition is running on the CPU"),
         h.text);
  pruefe("mit Grund", h.text.includes(` Reason: ${GRUND}.`), h.text);
}

console.log("\n3. Ein neuer Prozess saehe die Karte: Neustart hilft");
{
  const de = await hinweis({ rechenwerk: RUECKFALL, rechenwerk_grund: GRUND,
                             rechenwerk_neustart: true });
  pruefe("deutsch: Rechner neu starten", de.text.includes("den Rechner neu starten"),
         de.text);
  const en = await hinweis({ rechenwerk: RUECKFALL, rechenwerk_grund: GRUND,
                             rechenwerk_neustart: true }, true);
  pruefe("englisch: restart the computer", en.text.includes("restart the computer"),
         en.text);
}

console.log("\n4. Ein Server vor 0.5.4 (kein Grund im Zustand)");
{
  const h = await hinweis({ rechenwerk: RUECKFALL });
  pruefe("Hinweis wie bisher", h.sichtbar && h.text.includes(RUECKFALL), h.text);
  pruefe("kein 'Grund:' ohne Grund", !h.text.includes("Grund:"), h.text);
  pruefe("kein undefined", !h.text.includes("undefined"), h.text);
}

console.log("\n5. Auf der Karte kein Hinweis");
{
  const h = await hinweis({ rechenwerk: "cuda (float16)", rechenwerk_grund: "" });
  pruefe("verborgen", !h.sichtbar);
}

console.log();
if (fehler) { console.log(`${fehler} FEHLER`); process.exit(1); }
console.log("Alles in Ordnung.");
process.exit(0);
