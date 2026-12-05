// Compila _data/<pack>.json a packs/<pack> (LevelDB, Adventure) y empaqueta dist/mr-puertas-de-nadie.zip
import fs from "node:fs/promises";
import { createWriteStream } from "node:fs";
import { ClassicLevel } from "classic-level";
import archiver from "archiver";

const ID = "mr-puertas-de-nadie";
const manifest = JSON.parse(await fs.readFile("module.json"));
// La dirección de descarga sale de la versión, para que nunca apunte a un zip antiguo.
manifest.download = `${manifest.url}/releases/download/v${manifest.version}/${ID}.zip`;
await fs.writeFile("module.json", JSON.stringify(manifest, null, 2) + "\n");
for (const pack of manifest.packs ?? []) {
  await fs.rm(pack.path, { recursive: true, force: true });
  const db = new ClassicLevel(pack.path, { valueEncoding: "json" });
  const docs = JSON.parse(await fs.readFile(`_data/${pack.name}.json`));
  for (const d of docs) await db.put(`!adventures!${d._id}`, d);
  await db.close();
  console.log(`pack ${pack.name}: ${docs.length} aventura(s)`);
}
if (process.argv.includes("--sin-zip")) process.exit(0);
await fs.mkdir("dist", { recursive: true });
const out = createWriteStream(`dist/${ID}.zip`);
const zip = archiver("zip", { zlib: { level: 9 } });
zip.pipe(out);
const done = new Promise((res, rej) => { out.on("close", res); out.on("error", rej); zip.on("error", rej); });
for (const p of ["module.json", "scripts", "styles", "lang", "packs", "assets", "content/direccion-es.json", "content/direccion-en.json", "content/primer-plano-escenas.json", "NOTICE.md", "README.md", "CHANGELOG.md"]) {
  try {
    const st = await fs.stat(p);
    if (st.isDirectory()) zip.directory(p, p); else zip.file(p, { name: p });
  } catch { /* opcional */ }
}
await zip.finalize();
await done;
await fs.copyFile("module.json", "dist/module.json");
const z = await fs.stat(`dist/${ID}.zip`);
console.log(`dist/${ID}.zip ${(z.size / 1048576).toFixed(1)} MB`);
