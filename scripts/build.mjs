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
const datosContenido = [
  "content/direccion-es.json", "content/direccion-en.json",
  "content/escenas-ediciones.json", "content/primer-plano-escenas.json",
  "content/anterior/direccion-es.json", "content/anterior/direccion-en.json",
  "content/anterior/primer-plano-escenas.json"
];
const fuentes = await Promise.all([
  ...datosContenido,
  ...(manifest.packs ?? []).map((pack) => `_data/${pack.name}.json`)
].map(async (path) => ({ path, data: await fs.readFile(path, "utf8") })));
const prefijo = `modules/${ID}/`;
const referencias = new Map();
for (const { path, data } of fuentes) {
  for (const [referencia] of data.matchAll(/modules\/mr-puertas-de-nadie\/assets\/[^"'<>\\\s(),;]+/g)) {
    referencias.set(referencia.slice(prefijo.length), path);
  }
}
const faltan = [];
await Promise.all([...referencias].map(async ([asset, fuente]) => {
  const stat = await fs.stat(asset).catch((error) => {
    if (error.code !== "ENOENT") throw error;
  });
  if (!stat?.isFile() || !stat.size) faltan.push(`${asset} (${fuente})`);
}));
if (faltan.length) throw new Error(`Recursos ausentes:\n${faltan.sort().join("\n")}`);

const catalogo = JSON.parse(fuentes.find(({ path }) => path === "content/escenas-ediciones.json").data);
for (const { path, data } of fuentes.filter(({ path }) => path.startsWith("_data/"))) {
  for (const aventura of JSON.parse(data)) {
    for (const scene of aventura.scenes) {
      const slug = scene.flags?.[ID]?.slug;
      if (!slug || !scene.background?.src || !scene.thumb || catalogo.actual[slug] !== scene.background.src) {
        throw new Error(`Fondo o miniatura incoherentes en ${path}: ${scene.name}`);
      }
    }
  }
}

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
zip.on("warning", (error) => zip.destroy(error));
for (const p of ["module.json", "scripts", "styles", "lang", "packs", "assets", ...datosContenido, "NOTICE.md", "README.md", "CHANGELOG.md"]) {
  const st = await fs.stat(p);
  if (st.isDirectory()) zip.directory(p, p); else zip.file(p, { name: p });
}
await zip.finalize();
await done;
await fs.copyFile("module.json", "dist/module.json");
const z = await fs.stat(`dist/${ID}.zip`);
console.log(`dist/${ID}.zip ${(z.size / 1048576).toFixed(1)} MB`);
