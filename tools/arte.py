#!/usr/bin/env python3
"""Arte propio de MR- Las puertas de nadie (patrón de mr-reputacion-castineira/tools/arte.py).
Escenas vacías 16:9, figuras de cuerpo entero con alfa (retrato y ficha redonda) y fondos de ayudas sin texto.
Genera con Codex CLI (image_gen), reanudable: salta lo que ya está en art_src/raw.
Uso: python3 tools/arte.py gen [--only a,b] [--jobs 2]   |   python3 tools/arte.py post [--only a,b]"""
import argparse, hashlib, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

R = Path(__file__).resolve().parent.parent
RAW = R / "art_src" / "raw"
sys.path.insert(0, "/Volumes/Datos_Dock/FoundryVTT/Trabajo LOGO/marca")

ESTILO = ("Art direction for the whole series: painterly storybook fantasy illustration for adults, textured gouache and oil, "
          "a rain-soaked old Atlantic port city of granite, slate roofs and wax-candle light, late-medieval clothing and furniture. "
          "Muted palette of wet slate blue, granite grey and warm candle amber, soft volumetric light, intimate and melancholic, quiet. "
          "Magical but grounded: everything inside the hidden refuges is tied, strapped or bolted down because the rooms turn. "
          "One coherent style across the series. Do not draw any readable text, letters, numbers, logos or watermarks.")

ESCENAS = {
    "00-portada": "Inside a small cube-shaped room of grey granite with a wooden door on every face: four walls, one in the ceiling and one in the floor. The ceiling door hangs open and a long dark wet braid of hair dangles down through it into the candlelit room; rain light from above. Dramatic, mysterious, beautiful key art, low angle looking up.",
    "01-seis-puertas": "Inside a small cube-shaped room of grey granite, four paces wide, with a plain wooden door set in every face: one in each of the four walls, one in the ceiling and one in the floor (seen in perspective). A small hand-carved mark above each lintel. A single candle in an iron cage bolted to the wall. Seen from eye level. Empty.",
    "02-el-hueco": "A vast dark shaft between floating stone rooms: granite cubes drift and grind against each other like millstones in the darkness, some with open doorways glowing warm candle light, one doorway of a kitchen with an oven glow drifting below, cold wind, dust falling, a sense of vertigo. No people.",
    "03-dormitorio": "A modest bedroom in a granite town house at night: rain streaming down a small leaded window, an unmade double bed with wool blankets, a chest, a crucifix-free plain wall with a nail, a single worn woman's left boot standing on the threshold of the door. Candle light. Empty.",
    "04-cuarto-amaro": "A small sickroom at night: a narrow bed with a wooden rail for an old man, blankets, a chair beside the bed with two clay cups on it, bottles of medicine and camphor on a shelf, a basin, a door ajar to a dark corridor. Warm dim light. Empty.",
    "05-cocina": "A hidden cosy kitchen refuge with stone walls and a wooden door on every wall and one in the ceiling and floor: a bread oven glowing, a table bolted to the floor set for two with bowls tied by cords, cups hanging on strings, pots strapped to the wall, a narrow bed with leather straps in a corner, a basket with half a loaf by one door. Empty.",
    "06-salas-polvo": "A long-abandoned hidden stone room with wooden doors on every face: furniture covered by grey dust sheets, a hat on a coat stand nailed to the floor, a thick layer of dust on the floor showing old barefoot footprints overlaid by fresh hobnailed boot prints and big dog paw prints crossing to another door. Cold grey light. Empty.",
    "07-sala-cuerdas": "A hidden stone room used as a home for a mother and children: laundry hung on ropes from wall to wall, three straw mattresses tied to the floor, a small wooden rocking horse tied with a cord, a washtub strapped down, doors on every face. Soft candle light. Empty.",
    "08-imprenta": "A hidden printer's workshop inside a stone room: an old wooden hand press bolted to the floor, printed sheets hung to dry on lines across the room, type cases with lids and little iron bolts, ink pots on cords, ink drips on the floor, doors on every face. Warm lamp light. Empty.",
    "09-gozne": "The only round room of a magical labyrinth: a circular granite chamber, the floor worn smooth in a circle by generations of feet, two tall doors facing each other: one of dark oak held ajar by an iron crowbar wedged in the gap with rainy lantern light beyond, the other door smooth with no handle and no keyhole, faintly glowing at its edges. Empty.",
    "10-patio-cereria": "The back yard of a wax chandlery in a granite port city at night in heavy rain: stacked crates of candles and wax, lanterns hanging, puddles, a back door forced open with an iron crowbar, wet cobblestones. Empty, no people.",
    "11-sala-mesa": "An empty hidden stone room with doors on every face, swept clean: a simple wooden table with four mismatched chairs around it in the middle, a candle on the table, dust on the floor with fresh footprints of several people. Warm and hopeful. Empty.",
}

FIGURAS = {
    "sabina": "Sabina Lauro, woman of about 35, pale tired face, a long thick dark braid wet with rain, plain grey wool dress and dark shawl, one boot on her right foot and a stockinged left foot, holding her other boot in her hand, wary eyes.",
    "teo": "Teo Lauro, lanky young man of about 28, curly brown hair, shirtsleeves and a worn waistcoat soaked with rain, scraped hands, anxious gentle face.",
    "damian": "Damián Ferro, big broad-shouldered man of about 45, cropped greying beard, tired heavy face, linen nightshirt and work trousers, barefoot, holding a small worn woman's leather boot in his large hands.",
    "amaro": "Amaro Lauro, frail old man of about 75, white stubble, linen nightshirt, a wool blanket over his shoulders, leaning on a walking stick.",
    "nuno": "Nuno Abrantes, small bald printer of about 55, round spectacles, ink-blackened fingers, leather apron under a long dark coat with a lumpy lining, holding a composing stick.",
    "ines": "Captain Inês Calvo of the City Guard, woman of about 40, short cropped dark hair, stern composed face, slate-blue tabard over a steel breastplate, oilskin rain cape, sword at the hip, holding a lantern.",
    "baltasar": "Sergeant Baltasar Pires of the City Guard, stocky man of about 50, grey moustache, chewing a liquorice root, slate-blue tabard and leather jerkin, a satchel of iron wedges and a coil of rope over his shoulder, a short spear.",
    "guardia": "A City Guard soldier, slate-blue tabard over mail, oilskin rain cape, spear and round shield, wet from the rain.",
    "mastin": "A huge grey mastiff guard dog with a studded leather collar, standing, alert.",
    "marta": "Marta Rebelo, laundress of about 30, sleeves rolled up, strong reddened hands, headscarf, holding a cloth bundle, protective and tense.",
    "hijos": "Two small children of about five and seven, a girl and a boy, holding hands, in patched wool clothes, the boy holding a wooden toy horse on a cord.",
    "lino": "Lino Mota, gaunt young man of about 27 recently out of prison, shaved head, threadbare clothes, carrying a rush-seat wooden chair on his back.",
}

AYUDAS = {
    "orden": "A single old official paper document of the city prison: an aged vellum sheet with a red wax seal at the bottom, ornate printed border, empty space for text, ink stains, slightly crumpled, lying flat seen from above, filling the frame. Absolutely no text or letters at all.",
    "nota": "A small torn scrap of cheap grey paper, slightly wet from rain, folded twice and unfolded, lying flat seen from above, filling the frame. Absolutely no text or letters.",
    "tarjeta": "A wide card of thick cream paper with a simple engraved border of six small doors at the corners and edges, slight wear, lying flat seen from above, filling the frame. Absolutely no text or letters.",
}

TAM = {"escena": "1536x1024", "figura": "1024x1536", "ayuda": "1024x1536"}


def lista():
    return ([("escena", k, v) for k, v in ESCENAS.items()] + [("figura", k, v) for k, v in FIGURAS.items()]
            + [("ayuda", k, v) for k, v in AYUDAS.items()])


def valida(p, size):
    try: w, h = Image.open(p).size
    except Exception: return False
    rw, rh = map(int, size.split("x"))
    return min(w, h) >= 900 and abs(w / h - rw / rh) < 0.15


def uno(tipo, clave, desc, modelo):
    out = f"art_src/raw/{tipo}-{clave}.png"; size = TAM[tipo]
    if tipo == "escena" and clave != "00-portada":
        extra = " EMPTY location: absolutely no characters, no people, no bodies, no silhouettes of people."
    elif tipo == "figura":
        extra = " Full body, standing, whole figure visible from head to feet, isolated on a fully transparent background (real alpha channel), no floor, no shadow plane."
    else:
        extra = ""
    prompt = (f"Usa tu herramienta de generación de imágenes para crear UNA sola imagen, tamaño {size}. Descripción: {desc} {ESTILO}{extra}\n"
              f"Después copia EL PNG QUE TU HERRAMIENTA ACABA DE DEVOLVER EN ESTA SESIÓN (usa su ruta exacta; nunca busques el archivo más reciente "
              f"de la carpeta, puede ser de otra sesión) a {out}. No generes más de una imagen ni modifiques otros archivos.")
    t0 = time.time(); r = None
    for _ in range(2):
        r = subprocess.run(["codex", "exec", "-m", modelo, "-c", 'model_reasoning_effort="low"', "--skip-git-repo-check", "-s", "workspace-write", prompt],
                           cwd=R, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
        p = R / out
        if p.exists() and not valida(p, size): p.unlink()
        if p.exists(): return f"OK  {tipo}-{clave} {time.time() - t0:.0f}s"
    return f"ERR {tipo}-{clave} {(r.stdout + r.stderr)[-200:]}".replace("\n", " ")


def gen(a):
    RAW.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    todo = [t for t in lista() if (not only or t[1] in only) and not (RAW / f"{t[0]}-{t[1]}.png").exists()]
    print("pendientes:", len(todo), flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for res in ex.map(lambda t: uno(*t, a.modelo), todo): print(res, flush=True)
    h = {}
    for f in sorted(RAW.iterdir()): h.setdefault(hashlib.md5(f.read_bytes()).hexdigest(), []).append(f.name)
    for fs in h.values():
        if len(fs) > 1: print("DUPLICADOS:", fs)
# ---------- posproceso ----------
def guarda(im, rel, q=86):
    p = R / "assets" / rel; p.parent.mkdir(parents=True, exist_ok=True); im.save(p, "WEBP", quality=q, method=6)


def recorta_alfa(im):
    bb = im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    return im.crop(bb) if bb else im


def sin_fondo(im):
    """Si Codex no devolvió alfa real, quita un fondo liso por inundación desde las esquinas."""
    if im.getchannel("A").getextrema()[0] < 250: return im
    rgb = im.convert("RGB"); w, h = rgb.size
    base = Image.new("RGB", (w + 2, h + 2), rgb.getpixel((0, 0))); base.paste(rgb, (1, 1))
    ImageDraw.floodfill(base, (0, 0), (255, 0, 255), thresh=40)
    fondo = Image.eval(ImageChops.difference(base, Image.new("RGB", base.size, (255, 0, 255))).convert("L"), lambda v: 0 if v < 8 else 255)
    im.putalpha(fondo.crop((1, 1, w + 1, h + 1))); return im


def figura(im, lado=1024, visible=0.96, pie=0.02):
    import marca
    alto = round(lado * visible); ancho = round(im.width * alto / im.height)
    if ancho > lado: ancho, alto = lado, round(im.height * lado / im.width)
    im = im.resize((ancho, alto), Image.LANCZOS); out = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    out.alpha_composite(im, ((lado - ancho) // 2, round(lado * (1 - pie)) - alto)); return marca.hombro(out)


def redondo(cab, lado=400):
    s = min(cab.size); cab = cab.crop(((cab.width - s) // 2, 0, (cab.width + s) // 2, s)).resize((lado, lado), Image.LANCZOS)
    fondo = Image.new("RGBA", (lado, lado), (34, 28, 20, 255)); fondo.alpha_composite(cab)
    m = Image.new("L", (lado, lado), 0); ImageDraw.Draw(m).ellipse((2, 2, lado - 3, lado - 3), fill=255)
    out = Image.new("RGBA", (lado, lado), (0, 0, 0, 0)); out.paste(fondo, (0, 0), m)
    ImageDraw.Draw(out).ellipse((4, 4, lado - 5, lado - 5), outline=(214, 170, 60, 255), width=8); return out


def post(a):
    import marca
    only = set(a.only.split(",")) if a.only else None
    for tipo, clave, _ in lista():
        if only and clave not in only: continue
        raw = RAW / f"{tipo}-{clave}.png"
        if not raw.exists(): continue
        im = Image.open(raw).convert("RGBA")
        if tipo == "ayuda":
            guarda(im.convert("RGB").resize((1024, 1536), Image.LANCZOS), f"ayudas/fondos/{clave}.webp", 88); print("hecho", tipo, clave); continue
        if tipo == "escena":
            w, h = im.size; nh = round(w * 9 / 16); y0 = (h - nh) // 2
            im = im.crop((0, y0, w, y0 + nh)).convert("RGB").resize((2560, 1440), Image.LANCZOS)
            guarda(marca.esquina(im), f"escenas/{clave}.webp", 84)
            guarda(im.resize((400, 225), Image.LANCZOS), f"escenas/thumbs/{clave}.webp", 80)
        else:
            fig = recorta_alfa(sin_fondo(im))
            guarda(figura(fig), f"actores/figuras/{clave}.webp", 88)
            cab = fig.crop((0, 0, fig.width, min(fig.height, int(fig.width * 0.95))))
            ret = Image.new("RGBA", (512, 512), (40, 33, 24, 255)); c = cab.copy(); c.thumbnail((512, 512))
            ret.alpha_composite(c, ((512 - c.width) // 2, 0)); guarda(marca.esquina(ret.convert("RGB")), f"actores/retratos/{clave}.webp")
            guarda(marca.discreta(redondo(cab), 329, 329, 17, contraste=.22), f"actores/tokens/{clave}.webp")
        print("hecho", tipo, clave)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("accion", choices=["gen", "post"]); ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=2); ap.add_argument("--modelo", default="gpt-6.1-sol")
    a = ap.parse_args(); gen(a) if a.accion == "gen" else post(a)
