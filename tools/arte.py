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

ESTILO = ("Art direction for the whole series: painterly storybook fantasy illustration for adults, textured gouache and oil. "
          "A witch's labyrinth made of stone cubes, each holding a homely room stolen from an old granite port town: kitchens, workshops, bedrooms. "
          "Every room has a door on each of its six faces; the doors are of reddish cedar wood with a small carved mark of a letter I crossed by a compass above the lintel. "
          "Muted palette of granite grey, cedar red and warm candle amber, soft volumetric light, homely and quietly uncanny. "
          "One coherent style across the series. Do not draw any readable text, letters, numbers, logos or watermarks.")

# Escenas reaprovechadas del 1.0.1 (ya en art_src/raw): 01-seis-puertas, 02-el-hueco, 05-cocina, 06-salas-polvo, 08-imprenta, 11-sala-mesa.
ESCENAS_HECHAS = ["01-seis-puertas", "02-el-hueco", "05-cocina", "06-salas-polvo", "08-imprenta", "11-sala-mesa"]
ESCENAS = {
    "00-portada-coleccionista": "Key art: inside a huge cube-shaped stone chamber turned on its side, a long dining table set for four with candles and steaming plates hangs on what is now a wall, chairs bolted to the floor, and cedar doors open on every face showing glimpses of other stolen rooms (a kitchen, a workshop, a child's bedroom) drifting in darkness. Dramatic low angle, beautiful and uncanny.",
    "03-dormitorio-lia": "A small child's bedroom of a modest town house, stolen and set inside a stone cube with a cedar door on every face: a narrow bed with a patchwork quilt, a rag doll, children's charcoal drawings of a house pinned to the wall, a saucer of milk on the floor, a wardrobe pushed against one door. Soft candle light. Empty.",
    "04-taller": "A carpenter's workshop inside a stone cube with a cedar door on every face: a workbench bolted to the floor, cedar wood shavings everywhere, half-carved cedar doors leaning against the walls, four carved chair backs lined up on the bench, chisels and mallets hanging on cords, a box of wooden wedges. Warm lamp light. Empty.",
    "09-gozne": "The central chamber of the labyrinth: the biggest stone cube of all, its six faces each with a tall cedar door, two of them larger and banded with iron, opposite each other. Iron rings and handholds on every wall and on the ceiling for climbing when the room turns. A faint glow along the seams of the stone. Empty.",
    "12-armeria": "A rotating armoury inside a stone cube with a cedar door on every face: suits of plate armour wedged to the door frames with wooden wedges, round shields hanging point-down on one wall like teeth, swords on racks, wedges and a mallet on the floor. Cold steel light with candle glow. Empty.",
    "13-acertijo": "A bare stone cube room with a cedar door on every face and a different large carved symbol in the centre of each face: a plate, a spoon, a cup, a candle, a chair and a small hand bell. A bronze dinner bell hangs from a chain in the very centre of the room. Mysterious, quiet. Empty.",
    "14-lavanderia": "A laundry room inside a stone cube with a cedar door on every face: drying lines strung wall to wall with sheets, washtubs strapped to the floor, a slick wet floor with soap suds, and in one corner a huge faintly shimmering transparent cube of jelly with keys, a chamber pot and a silver spoon suspended inside it. Steamy, eerie. Empty of people.",
    "15-posada": "A large guest room of an old seaside inn at dawn: four simple beds with rumpled blankets, travellers' packs, a window with wooden shutters and morning light, an ordinary pine-wood door. Calm, ordinary, relieved. Empty.",
}

FIGURAS = {
    "almoneda": "Almoneda, an ancient green hag disguised as a kindly grandmother: stooped old woman in a black dress, lace shawl and spotless white apron, grey hair in a bun, warm smile, but her skin is faintly mossy green and her fingers end in long dirty claws; she holds a wooden spoon.",
    "nives": "Nives, a tiny very old woman of the town, flour on her hands and apron, sleeves rolled up, headscarf, wrinkled kind face, holding a loaf of bread.",
    "ilario": "Ilario, a carpenter of about 60, lean and quiet, leather apron full of cedar shavings, a pencil behind his ear, a mallet in one hand and a wooden wedge in the other, looks down at his hands.",
    "lia": "Lía, a girl of nine in a nightgown and woollen socks, tousled dark hair, brave frank face, holding a black cat in her arms.",
    "espada": "An animated flying sword: an old household longsword with a worn leather grip and a little ribbon tied to the hilt, floating upright on its own, point down, faint glow along the blade.",
    "armadura": "An animated suit of old plate armour, empty inside, slightly dented, with a lace doily still hooked on one pauldron and wooden wedge marks on its feet, standing ready, gauntlets raised.",
    "capa": "A darkmantle: a squid-like creature with a dark rubbery cloak-like mantle spread wide and many short tentacles, hanging from the ceiling, seen from below.",
    "cieno": "A gray ooze: a puddle-like blob of glistening grey slime rising like a wave, with small bubbles and a dissolved copper pot handle inside.",
    "jalea": "An ochre jelly: a large amorphous blob of translucent yellow-orange jelly oozing forward, a half-dissolved wooden spoon inside.",
    "cubo": "A gelatinous cube: a perfectly cube-shaped transparent wobbling block of jelly as tall as a man, with keys, a chamber pot and a silver spoon suspended inside it.",
}

AYUDAS = {
    "libro": "An old leather-bound ledger lying open, seen from above, filling the frame: on its pages small paper labels are pasted in neat rows, each label blank, some yellowed, a few stained with dust. Absolutely no text, letters or numbers anywhere.",
    "respaldos": "Four carved cedar chair backs side by side, seen from the front, filling the frame, each half-finished with a different carved flower (rose, daisy, thistle, lily) and a blank smooth oval cartouche in the middle. Wood shavings around them. Absolutely no text or letters.",
    "caras": "Six square granite tiles arranged as the unfolded net of a cube (a cross shape), seen from above, filling the frame, each tile with one large simple carved symbol: a plate, a spoon, a cup, a candle, a chair and a small hand bell. Absolutely no text, letters or numbers.",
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
