// Saca de los compendios de dnd5e (SRD 5.1 y 5.2, CC BY 4.0) las fichas que usa la aventura -> tools/srd.json
// Uso: node tools/srd.mjs  (necesita classic-level: se toma del módulo de Castiñeira)
import { createRequire } from "module";
import { writeFileSync, cpSync, rmSync, mkdtempSync } from "fs";
import { tmpdir } from "os"; import { join } from "path";
const require = createRequire("/Volumes/Datos_Dock/FoundryVTT/Data/modules/mr-reputacion-castineira/package.json");
const { ClassicLevel } = require("classic-level");
const SYS = "/Volumes/Datos_Dock/FoundryVTT/Data/systems/dnd5e/packs";
const QUIERO = {
  monsters: { guardia: "E9CvDPDg5dFEpVjS", veterano: "J8xjoG4Dxb8WkHtV", maton: "Cy3A0rsNMPLZozam", mastin: "YTpL2c3NO4sOn2UA", plebeyo: "SqZRuJ8lt2KGJBbq" },
  actors24: { guardia: "mmGuard000000000", veterano: "mmGuardCaptain00", maton: "mmTough000000000", mastin: "mmMastiff0000000", plebeyo: "mmCommoner000000", guerrero: "mmWarriorVeteran" }
};
const out = {};
for (const [pack, ids] of Object.entries(QUIERO)) {
  const tmp = mkdtempSync(join(tmpdir(), "srd-")); cpSync(`${SYS}/${pack}`, tmp, { recursive: true }); rmSync(`${tmp}/LOCK`, { force: true });
  const db = new ClassicLevel(tmp, { valueEncoding: "json" }); await db.open();
  out[pack] = {};
  for (const [slug, id] of Object.entries(ids)) {
    const a = await db.get(`!actors!${id}`);
    a.items = await Promise.all(a.items.map(async (i) => {
      const it = await db.get(`!actors.items!${id}.${i}`);
      it.effects = await Promise.all((it.effects ?? []).map((e) => db.get(`!actors.items.effects!${id}.${i}.${e}`)));
      return it;
    }));
    a.effects = await Promise.all((a.effects ?? []).map((e) => db.get(`!actors.effects!${id}.${e}`)));
    out[pack][slug] = a;
  }
  await db.close(); rmSync(tmp, { recursive: true });
}
writeFileSync(new URL("./srd.json", import.meta.url), JSON.stringify(out));
for (const [p, as] of Object.entries(out)) console.log(p, Object.values(as).map((a) => `${a.name} (CR ${a.system.details.cr}, ${a.items.length} obj)`).join(" · "));
