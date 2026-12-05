import { elevacionPies } from "./primer-plano.mjs";

const ID = "mr-puertas-de-nadie";
const ASSETS = `modules/${ID}/assets`;
const GOZNE = `${ASSETS}/escenas/09-gozne.webp`;
const GOZNE_ANTERIOR = `${ASSETS}/escenas/anterior/09-gozne.webp`;
const slug = (scene) => scene.flags?.[ID]?.slug;
const fondo = (scene) => scene.background?.src;
const marcaPrimerPlano = (tile) => tile.flags?.[ID]?.primerPlano;

export async function leerContenido(file) {
  const url = foundry.utils.getRoute(`modules/${ID}/content/${file}`);
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.json();
}

let catalogo;
function catalogoEscenas() {
  catalogo ??= leerContenido("escenas-ediciones.json").catch((error) => {
    catalogo = undefined;
    throw error;
  });
  return catalogo;
}

function fondoOriginal(scene) {
  return fondo(scene) === GOZNE_ANTERIOR ? GOZNE : fondo(scene);
}

export async function edicionMundo() {
  const { anterior, actual } = await catalogoEscenas();
  if (game.scenes.some((scene) => slug(scene) === "e00" && fondo(scene) === actual.e00)) return "actual";
  return game.scenes.some((scene) => anterior[slug(scene)] === fondoOriginal(scene)
    && anterior[slug(scene)] !== actual[slug(scene)])
    || game.journal?.some((journal) => journal.flags?.[ID]?.clave === "cuerdas")
    ? "anterior" : "actual";
}

function datosBaldosa(scene, objeto) {
  return {
    texture: { src: objeto.src, alphaThreshold: 0.75 },
    x: Math.round(objeto.x * scene.width),
    y: Math.round(objeto.y * scene.height),
    width: Math.round(objeto.w * scene.width),
    height: Math.round(objeto.h * scene.height),
    elevation: Math.round(objeto.base * 10000) / 100,
    locked: true,
    occlusion: { mode: 0, alpha: 0 },
    restrictions: { light: false, weather: false },
    flags: { [ID]: { primerPlano: objeto.base } }
  };
}

// En 2.0.0 se pudieron añadir recortes por número de escena aunque el fondo fuera de 1.x.
async function repararPrimerPlano(scene, objetos, objetosActuales) {
  const correctas = new Set(objetos.map((objeto) => objeto.src));
  const injertadas = objetosActuales.filter((objeto) => !correctas.has(objeto.src))
    .map((objeto) => datosBaldosa(scene, objeto));
  const sobra = scene.tiles.filter((tile) => injertadas.some((datos) =>
    tile.texture.src === datos.texture.src && marcaPrimerPlano(tile) === marcaPrimerPlano(datos)
    && tile.locked && ["x", "y", "width", "height", "elevation"].every((key) => tile[key] === datos[key])));
  const quitar = new Set(sobra.map((tile) => tile.id));
  const existentes = new Set(scene.tiles.filter((tile) => !quitar.has(tile.id) && typeof marcaPrimerPlano(tile) === "number")
    .map((tile) => tile.texture.src));
  const faltan = objetos.filter((objeto) => !existentes.has(objeto.src));
  if (sobra.length) await scene.deleteEmbeddedDocuments("Tile", [...quitar]);
  if (!faltan.length) return;
  await scene.createEmbeddedDocuments("Tile", faltan.map((objeto) => datosBaldosa(scene, objeto)));
  const fichas = scene.tokens.map((token) => ({ _id: token.id,
    elevation: elevacionPies(scene, token.x, token.y, token.height) }));
  if (fichas.length) await scene.updateEmbeddedDocuments("Token", fichas, { mrPrimerPlano: true, animate: false });
}

export async function actualizarEscenas() {
  const [fondos, actual, anterior] = await Promise.all([
    catalogoEscenas(),
    leerContenido("primer-plano-escenas.json"),
    leerContenido("anterior/primer-plano-escenas.json")
  ]);
  for (const scene of game.scenes) {
    const clave = slug(scene);
    const imagen = fondoOriginal(scene);
    if (!clave || !imagen) continue;
    if (fondos.actual[clave] === imagen) {
      await repararPrimerPlano(scene, actual[clave] ?? [], []);
    } else if (fondos.anterior[clave] === imagen) {
      await repararPrimerPlano(scene, anterior[clave] ?? [], actual[clave] ?? []);
      if (fondo(scene) === GOZNE) {
        const cambios = { "background.src": GOZNE_ANTERIOR };
        if (scene.thumb === `${ASSETS}/escenas/thumbs/09-gozne.webp`) {
          cambios.thumb = `${ASSETS}/escenas/anterior/thumbs/09-gozne.webp`;
        }
        await scene.update(cambios);
      }
    }
  }
}

export async function actualizarAyudasAnteriores() {
  if (await edicionMundo() !== "anterior") return;
  const { ayudasAnteriores } = await catalogoEscenas();
  for (const diario of game.journal) {
    if (diario.flags?.[ID]?.clave !== "ayudas") continue;
    const cambios = diario.pages.filter((page) => page.type === "image" && Object.hasOwn(ayudasAnteriores, page.src))
      .map((page) => ({ _id: page.id, src: ayudasAnteriores[page.src] }));
    if (cambios.length) await diario.updateEmbeddedDocuments("JournalEntryPage", cambios);
  }
}
