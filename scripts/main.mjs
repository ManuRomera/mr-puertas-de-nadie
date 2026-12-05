// MR- Las puertas de nadie: importa la aventura en el idioma y las reglas del mundo, registra el paquete de MR- Dirección,
// piel de las fichas y tiradas de dnd5e y portada del mundo.
import { registrarPrimerPlano, elevacionPies } from "./primer-plano.mjs";

const ID = "mr-puertas-de-nadie";
const PACK = `${ID}.aventura`;
const t = (k, d) => (d ? game.i18n.format(`MRP.${k}`, d) : game.i18n.localize(`MRP.${k}`));
const lang = () => (game.i18n.lang?.startsWith("es") ? "es" : "en");
const reglas = () => (game.settings.get("dnd5e", "rulesVersion") === "legacy" ? "2014" : "2024");

Hooks.once("init", () => {
  registrarPrimerPlano();
  game.settings.register(ID, "piel", {
    name: "MRP.Ajustes.piel.Name", hint: "MRP.Ajustes.piel.Hint", scope: "client", config: true, type: Boolean, default: true,
    onChange: (v) => document.body.classList.toggle("mrp-piel-on", v)
  });
  game.settings.register(ID, "importada", { scope: "world", config: false, type: Boolean, default: false });
  // Piel: solo una clase en las ventanas y mensajes de dnd5e; el CSS hace el resto.
  Hooks.on("renderApplicationV2", (app) => {
    const el = app.element;
    if (el?.classList.contains("dnd5e2")) el.classList.add("mrp-piel");
    if (app.document?.flags?.[ID] && el?.classList.contains("journal-entry")) el.classList.add("mrp-diario");
  });
  Hooks.on("renderChatMessageHTML", (_m, html) => { if (html.matches?.(".dnd5e2") || html.querySelector?.(".dnd5e2, .dice-roll")) html.classList.add("mrp-piel"); });
});

/** Vacío = sin escenas ni actores: entonces se importa sin preguntar. */
const mundoVacio = () => game.scenes.size <= 1 && !game.actors.size && !game.journal.size;
const importada = () => game.settings.get(ID, "importada") || game.scenes.some((s) => s.flags?.[ID]?.slug);

async function importar({ preguntar = true } = {}) {
  const pack = game.packs.get(PACK);
  if (!pack) return ui.notifications.error(t("Importar.SinPack"));
  const r = reglas();
  if (preguntar) {
    const ok = await foundry.applications.api.DialogV2.confirm({
      window: { title: t("Importar.Titulo"), icon: "fa-solid fa-door-open" },
      content: `<p>${t("Importar.Aviso", { reglas: r })}</p>`, yes: { label: t("Importar.Si"), icon: "fa-solid fa-file-import" },
      no: { label: t("Importar.No"), icon: "fa-solid fa-xmark" }, rejectClose: false
    });
    if (!ok) { await game.settings.set(ID, "importada", true); return; }
  }
  ui.notifications.info(t("Importar.Empieza"));
  const indice = await pack.getIndex({ fields: [`flags.${ID}`] });
  const elegida = indice.find((e) => e.flags?.[ID]?.lang === lang() && e.flags?.[ID]?.reglas === r) ?? indice.contents[0];
  const adv = await pack.getDocument(elegida._id);
  await adv.import({ dialog: false });
  await game.settings.set(ID, "importada", true);
  await ponerPortada();
  const portada = game.scenes.find((s) => s.flags?.[ID]?.slug === "e00");
  const dir = game.modules.get("mr-direccion");
  if (portada) await (dir?.active && dir.api?.dispatch ? dir.api.dispatch("activate", portada.id) : portada.activate());
  ui.notifications.info(t("Importar.Hecho"));
  game.journal.find((j) => j.flags?.[ID]?.clave === "guia")?.sheet.render(true);
}

/** Primeros planos: una baldosa por objeto delantero a la altura de su base; las fichas toman la de sus pies (primer-plano.mjs).
 *  Pone al día los mundos importados antes de que existieran. */
async function primerosPlanos() {
  let mapa;
  try { mapa = await (await fetch(`modules/${ID}/content/primer-plano-escenas.json`)).json(); } catch { return; }
  for (const scene of game.scenes) {
    const slug = scene.flags?.[ID]?.slug, objetos = mapa[slug];
    if (!objetos?.length || scene.tiles.some((x) => typeof x.flags?.[ID]?.primerPlano === "number")) continue;
    const W = scene.width, H = scene.height;
    await scene.createEmbeddedDocuments("Tile", objetos.map((o) => ({
      texture: { src: o.src, alphaThreshold: 0.75 }, x: Math.round(o.x * W), y: Math.round(o.y * H), width: Math.round(o.w * W),
      height: Math.round(o.h * H), elevation: Math.round(o.base * 10000) / 100, locked: true, occlusion: { mode: 0, alpha: 0 },
      restrictions: { light: false, weather: false }, flags: { [ID]: { primerPlano: o.base } }
    })));
    const fichas = scene.tokens.map((x) => ({ _id: x.id, elevation: elevacionPies(scene, x._source.x, x._source.y, x._source.height) }));
    if (fichas.length) await scene.updateEmbeddedDocuments("Token", fichas, { mrPrimerPlano: true, animate: false });
  }
}

/** Portada del mundo: si no tiene fondo ni descripción, pone los del módulo. Nunca pisa lo que haya. */
async function ponerPortada() {
  const cambios = {};
  if (!game.world.background) cambios.background = `modules/${ID}/assets/portada-mundo.webp`;
  if (!game.world.description?.trim()) cambios.description = t("DescripcionMundo");
  if (!Object.keys(cambios).length) return;
  try {
    await foundry.utils.fetchJsonWithTimeout(foundry.utils.getRoute("setup"), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "editWorld", id: game.world.id, ...cambios })
    });
  } catch (e) { console.warn(`${ID} | portada del mundo:`, e); }
}

// MR- Dirección: el paquete del idioma del mundo (los ids son los mismos en las cuatro versiones de la aventura).
let registrado = false;
async function registrarDireccion(api) {
  if (registrado || !api?.registerPack) return;
  try {
    api.registerPack(await (await fetch(`modules/${ID}/content/direccion-${lang()}.json`)).json());
    registrado = true;
  } catch (e) { console.error(`${ID} | no se pudo registrar el paquete de MR- Dirección`, e); }
}
Hooks.on("mrDireccion.ready", registrarDireccion);

Hooks.once("ready", async () => {
  document.body.classList.toggle("mrp-piel-on", game.settings.get(ID, "piel"));
  const dir = game.modules.get("mr-direccion");
  if (dir?.active && dir.api) await registrarDireccion(dir.api);
  game.modules.get(ID).api = { importar: () => importar({ preguntar: !mundoVacio() }) };
  if (!game.user.isGM) return;
  if (importada()) { await primerosPlanos(); return ponerPortada(); }
  await importar({ preguntar: !mundoVacio() });
});
