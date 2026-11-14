// Die Startanzeige auf einem Handy: geht sie von allein zur
// Hoererseite, sobald der Server bereit ist? (0.6.0)
//
//     node pruefstand/startanzeige_test.mjs
//
// Ein Handy, das waehrend der Startkette den QR-Code scannt, bekommt auf
// "/" die Startanzeige (startanzeige.py). Ihr Skript laeuft hier in
// einem nachgebauten Browser, mit vorgegebenen Antworten:
//
//   1. waehrend des Starts: 503 ueberall -- sie zeigt die Kette und
//      laedt NICHT neu;
//   2. Server bereit, ohne Pult-Passwort -- sie laedt neu;
//   3. Server bereit, MIT Pult-Passwort: /api/zustand antwortet dem
//      Handy 401 -- sie laedt trotzdem neu (bis zur Korrektur am
//      14.11.2026 wartete sie hier ewig);
//   4. zwischen zwei Starts antwortet niemand -- sie sagt es und fragt
//      weiter.

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const WURZEL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const quelle = fs.readFileSync(path.join(WURZEL, "startanzeige.py"), "utf-8");
const skript = quelle.match(/<script>([\s\S]*?)<\/script>/)[1];

let fehler = 0;
function pruefe(was, bedingung, einzelheit = "") {
  if (bedingung) console.log(`   ok    ${was}`);
  else { fehler++; console.log(`   FEHLER ${was}` + (einzelheit ? `  -> ${einzelheit}` : "")); }
}

function element() {
  // textContent setzen leert die Kinder, wie im Browser.
  return { _t: "", className: "", kinder: [],
           get textContent() { return this._t; },
           set textContent(w) { this._t = String(w); this.kinder = []; },
           append(...k) { this.kinder.push(...k); } };
}

const KETTE = { startet: true, kette: [
  { schritt: "karte", zustand: "ok", grund: "", dauer_s: 0.3 },
  { schritt: "whisper", zustand: "neustart", grund: "CUDA failed", dauer_s: 0.4,
    versuch: 2 } ] };

// antworten: Weg -> {status, json} oder "weg" (keine Verbindung).
async function lauf(antworten, sprache = "de-DE", runden = 3) {
  const ids = { kopf: element(), unter: element(), liste: element() };
  const gefragt = [];
  let neu = 0;
  const wartend = [];
  const fenster = {
    document: { documentElement: {}, createElement: () => element() },
    navigator: { language: sprache },
    location: { reload: () => { neu++; } },
    setTimeout: (f) => { wartend.push(f); },
    fetch: async (u) => {
      gefragt.push(u);
      const a = antworten[u];
      if (!a || a === "weg") throw new TypeError("Failed to fetch");
      return { ok: a.status >= 200 && a.status < 300, status: a.status,
               json: async () => { if (a.json === undefined) throw new SyntaxError("kein JSON"); return a.json; } };
    },
    ...ids,
  };
  vm.createContext(fenster);
  vm.runInContext(skript, fenster);
  for (let i = 0; i < runden; i++) {
    await new Promise(r => setImmediate(r));
    await new Promise(r => setImmediate(r));
    const f = wartend.shift();
    if (!f) break;
    f();
  }
  await new Promise(r => setImmediate(r));
  return { neu, gefragt, ids };
}

console.log("\n1. Waehrend des Starts");
{
  const r = await lauf({ "/api/sprachen": { status: 503 },
                         "/api/zustand": { status: 503, json: KETTE } });
  pruefe("laedt nicht neu", r.neu === 0);
  pruefe("fragt weiter (jede Sekunde)", r.gefragt.length >= 4, r.gefragt.join(" "));
  pruefe("zeigt die Kette", r.ids.liste.kinder.length === 2);
  pruefe("deutsch: Devarenu startet", r.ids.kopf.textContent === "Devarenu startet");
  const en = await lauf({ "/api/sprachen": { status: 503 },
                          "/api/zustand": { status: 503, json: KETTE } }, "ru-RU");
  pruefe("andere Sprache: englisch", en.ids.kopf.textContent === "Devarenu is starting");
}

console.log("\n2. Bereit, ohne Pult-Passwort");
{
  const r = await lauf({ "/api/sprachen": { status: 200, json: {} },
                         "/api/zustand": { status: 200, json: {} } });
  pruefe("laedt neu -- danach steht die Hoererseite da", r.neu === 1);
}

console.log("\n3. Bereit, MIT Pult-Passwort (/api/zustand: 401 fuer das Handy)");
{
  const r = await lauf({ "/api/sprachen": { status: 200, json: {} },
                         "/api/zustand": { status: 401 } });
  pruefe("laedt trotzdem neu", r.neu === 1, `gefragt: ${r.gefragt.join(" ")}`);
  pruefe("gefragt wurde /api/sprachen", r.gefragt[0] === "/api/sprachen");
}

console.log("\n4. Zwischen zwei Starts antwortet niemand");
{
  const r = await lauf({ "/api/sprachen": "weg", "/api/zustand": "weg" });
  pruefe("laedt nicht neu", r.neu === 0);
  pruefe("sagt, dass der Dienst neu startet",
         r.ids.unter.textContent === "Der Dienst startet neu. Einen Augenblick.",
         r.ids.unter.textContent);
  pruefe("und fragt weiter", r.gefragt.length >= 2);
}

console.log(fehler ? `\n${fehler} FEHLER` : "\nAlles in Ordnung.");
process.exit(fehler ? 1 : 0);
