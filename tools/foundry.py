#!/usr/bin/env python3
"""Construye MR- Las puertas de nadie para dnd5e (Foundry v13-v14):
  _data/aventura.json        cuatro Adventure: es/en × reglas 2014/2024 (mismos ids: Dirección y enlaces valen para todas)
  content/direccion-LANG.json paquetes de MR- Dirección
Entradas: content/diarios-LANG.md, tools/srd.json (node tools/srd.mjs), assets/ (arte.py, ayudas.py, audio.py), content/primer-plano.json.
Uso: python3 tools/foundry.py   y después   node scripts/build.mjs"""
import copy, hashlib, html, json, re, shutil, sys
from pathlib import Path
from PIL import Image

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools")); sys.path.insert(0, "/Volumes/Datos_Dock/FoundryVTT/Trabajo LOGO/marca")
import marca  # noqa: E402
import perspectiva  # noqa: E402

MOD = "mr-puertas-de-nadie"
VERSION = json.loads((R / "module.json").read_text())["version"] if (R / "module.json").exists() else "1.0.0"
A = lambda rel: f"modules/{MOD}/assets/{rel}"
SRD = json.load(open(R / "tools" / "srd.json"))
CREDITOS = json.load(open(R / "content" / "creditos-audio.json"))
ALF = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
L = lambda es, en: {"es": es, "en": en}
TITULO = L("MR- Las puertas de nadie", "MR- Nobody's Doors")


def fid(clave):
    n = int(hashlib.sha256(f"{MOD}:{clave}".encode()).hexdigest(), 16); s = ""
    for _ in range(16): n, r = divmod(n, 62); s += ALF[r]
    return s


# ---------------------------------------------------------------- carpetas
CARPETAS = [("Actor", "coleccion", L("La colección", "The collection"), "#7a5c1e"), ("Actor", "ajuar", L("El ajuar", "The household"), "#2c4257"),
            ("Scene", "escenas", TITULO, "#4b3a26"), ("JournalEntry", "diarios", TITULO, "#7a5c1e"), ("Playlist", "listas", TITULO, "#7a5c1e")]
FOLD = {k: fid(f"carpeta:{k}") for _, k, _, _ in CARPETAS}


def carpetas(lang):
    return [{"_id": FOLD[k], "name": n[lang], "type": t, "folder": None, "sorting": "m", "sort": (i + 1) * 1000, "color": c,
             "flags": {MOD: {"carpeta": k}}} for i, (t, k, n, c) in enumerate(CARPETAS)]


# ---------------------------------------------------------------- actores (fichas SRD con nombre, retrato y figura propios)
# slug: (base SRD, carpeta, figura, nombre es, nombre en, generico)
ACTORES = [
    ("almoneda", "saga", "coleccion", "almoneda", "Almoneda", "Almoneda", False),
    ("nives", "plebeyo", "coleccion", "nives", "Nives", "Nives", False),
    ("ilario", "plebeyo", "coleccion", "ilario", "Ilario", "Ilario", False),
    ("lia", "plebeyo", "coleccion", "lia", "Lía", "Lía", False),
    ("espada", "espada", "ajuar", "espada", "Espada voladora", "Flying sword", True),
    ("armadura", "armadura", "ajuar", "armadura", "Armadura animada", "Animated armor", True),
    ("capa", "capa", "ajuar", "capa", "Capa oscura", "Darkmantle", True),
    ("cieno", "cieno", "ajuar", "cieno", "Cieno gris", "Gray ooze", True),
    ("jalea", "jalea", "ajuar", "jalea", "Jalea ocre", "Ochre jelly", True),
    ("cubo", "cubo", "ajuar", "cubo", "Cubo gelatinoso", "Gelatinous cube", True),
]
ACTOR_ID = {a[0]: fid(f"actor:{a[0]}") for a in ACTORES}
BIO = {}  # slug -> {lang: html}, sale de «Quién es quién»


def limpia(d):
    d = copy.deepcopy(d); d.pop("_key", None)
    for k in ("items", "effects"):
        for x in d.get(k, []): x.pop("_key", None)
    return d


def actor(a, reglas, lang):
    slug, base, carpeta, fig, n_es, n_en, gen = a
    pack = "monsters" if reglas == "2014" else "actors24"
    src = SRD[pack][base]; d = limpia(src); nombre = n_es if lang == "es" else n_en
    d.update({"_id": ACTOR_ID[slug], "name": nombre, "img": A(f"actores/retratos/{fig}.webp"), "folder": FOLD[carpeta], "sort": 0,
              "ownership": {"default": 0}, "flags": {MOD: {"slug": slug, "figura": fig}}})
    d["_stats"] = {"compendiumSource": f"Compendium.dnd5e.{pack}.Actor.{src['_id']}"}
    bio = BIO.get(slug, {}).get(lang, "")
    d["system"]["details"]["biography"] = {"value": bio, "public": ""}
    t = d["prototypeToken"]
    t.update({"name": nombre, "displayName": 30, "actorLink": not gen,
              "disposition": -1 if carpeta == "ajuar" or slug == "almoneda" else 1, "ring": {"enabled": False}})
    t["texture"] = {**t.get("texture", {}), "src": A(f"actores/figuras/{fig}.webp"), "scaleX": 1, "scaleY": 1}
    if slug == "almoneda": guarida(d, lang)
    return d


def guarida(d, lang):
    """Acciones de guarida del Gozne (contenido propio, igual en 2014 y 2024): un rasgo con actividad de guarida en iniciativa 20."""
    d["system"]["resources"]["lair"].update({"value": True, "initiative": 20})
    base = next(i for i in d["items"] if i["type"] == "feat" and i["system"].get("activities"))
    it = copy.deepcopy(base); act = copy.deepcopy(next(iter(it["system"]["activities"].values())))
    aid = fid(f"actividad:guarida:{lang}")
    act.update({"_id": aid, "type": "utility", "name": "", "activation": {"type": "lair", "value": None, "override": False, "condition": ""}})
    texto = next("\n".join(l) for jc, _, ps in lee(lang) for pc, _, l in ps if pc == "guarida")
    it.update({"_id": fid(f"item:guarida:{lang}"), "name": "Acciones de guarida: el Gozne" if lang == "es" else "Lair actions: the Hinge",
               "sort": 900000, "effects": [], "flags": {MOD: {"guarida": True}}})
    it["system"]["activities"] = {aid: act}
    it["system"]["description"] = {"value": bloques(texto.splitlines(), lang), "chat": ""}
    it.pop("_stats", None)
    d["items"].append(it)


# ---------------------------------------------------------------- diarios (content/diarios-LANG.md -> HTML de dnd5e)
def enlaces(s, lang):
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"@Actor\[([\w-]+)\]\{(.+?)\}", lambda m: f"@UUID[Actor.{ACTOR_ID[m.group(1)]}]{{{m.group(2)}}}", s)
    s = re.sub(r"@Pag\[([\w-]+)\]\{(.+?)\}", lambda m: f"@UUID[{PAG[m.group(1)]}]{{{m.group(2)}}}", s)
    s = re.sub(r"@Ayuda\[(\d)\]\{(.+?)\}", lambda m: f"@UUID[{PAG['ayuda-' + m.group(1)]}]{{{m.group(2)}}}", s)
    return s


def bloques(lineas, lang):
    out, i = [], 0
    while i < len(lineas):
        ln = lineas[i]
        if not ln.strip(): i += 1; continue
        if ln.startswith("> ") or ln == ">":
            ps, cur = [], []
            while i < len(lineas) and (lineas[i].startswith(">")):
                t = lineas[i][1:].strip()
                if t: cur.append(t)
                elif cur: ps.append(" ".join(cur)); cur = []
                i += 1
            if cur: ps.append(" ".join(cur))
            out.append('<div class="narrative">' + "".join(f"<p>{enlaces(p, lang)}</p>" for p in ps) + "</div>")
        elif ln.startswith(":: "):
            caja = []
            while i < len(lineas) and lineas[i].startswith(":: "): caja.append(lineas[i][3:]); i += 1
            tit, cuerpo = caja[0], caja[1:]
            h = ""
            for c in cuerpo:
                h += (f'<div class="narrative"><p>{enlaces(c[2:], lang)}</p></div>' if c.startswith("> ") else f"<p>{enlaces(c, lang)}</p>")
            out.append(f'<aside class="notable"><h4>{enlaces(tit, lang)}</h4>{h}</aside>')
        elif ln.startswith("### "): out.append(f"<h3>{enlaces(ln[4:], lang)}</h3>"); i += 1
        elif ln.startswith("- "):
            items = []
            while i < len(lineas) and lineas[i].startswith("- "): items.append(lineas[i][2:]); i += 1
            out.append("<ul>" + "".join(f"<li>{enlaces(x, lang)}</li>" for x in items) + "</ul>")
        elif re.match(r"\d+\. ", ln):
            items = []
            while i < len(lineas) and re.match(r"\d+\. ", lineas[i]): items.append(re.sub(r"^\d+\. ", "", lineas[i])); i += 1
            out.append("<ol>" + "".join(f"<li>{enlaces(x, lang)}</li>" for x in items) + "</ol>")
        elif ln.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].startswith("|"):
                if not re.match(r"^\|[-| ]+\|$", lineas[i]): filas.append([c.strip() for c in lineas[i].strip("|").split("|")])
                i += 1
            th = "".join(f"<th>{enlaces(c, lang)}</th>" for c in filas[0])
            tb = "".join("<tr>" + "".join(f"<td>{enlaces(c, lang)}</td>" for c in f) + "</tr>" for f in filas[1:])
            out.append(f"<table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>")
        else:
            ps = []
            while i < len(lineas) and lineas[i].strip() and not re.match(r"(> |>$|:: |### |- |\||\d+\. )", lineas[i]): ps.append(lineas[i]); i += 1
            out.append(f"<p>{enlaces(' '.join(ps), lang)}</p>")
    return "\n".join(out)


def lee(lang):
    """[(clave diario, nombre, [(clave pagina, nombre, lineas)])]"""
    js = []
    for ln in (R / "content" / f"diarios-{lang}.md").read_text().splitlines():
        m = re.match(r"^(#{1,2}) (.+?) \{([\w-]+)\}$", ln)
        if m and m.group(1) == "#": js.append((m.group(3), m.group(2), [])); continue
        if m: js[-1][2].append((m.group(3), m.group(2), [])); continue
        if js and js[-1][2]: js[-1][2][-1][2].append(ln)
    return js


PAG = {}
J_AYUDAS = fid("diario:ayudas")
AYUDAS = {1: L("Las puertas", "The doors"), 2: L("¿Qué tenías a mano?", "What did you have to hand?"),
          3: L("El libro de la colección", "The ledger of the collection"), 4: L("Los respaldos", "The chair backs"),
          5: L("Las seis caras", "The six faces")}


def ids_paginas():
    for jc, _, ps in lee("es"):
        for pc, _, _ in ps: PAG[pc] = f"JournalEntry.{fid('diario:' + jc)}.JournalEntryPage.{fid('pagina:' + jc + ':' + pc)}"
    for n in AYUDAS: PAG[f"ayuda-{n}"] = f"JournalEntry.{J_AYUDAS}.JournalEntryPage.{fid(f'pagina:ayuda:{n}')}"
    PAG["guia"] = PAG["guia"]


def creditos(lang):
    es = lang == "es"
    mus = "".join(f"<li><em>{html.escape(m['titulo'])}</em> — {html.escape(m['autor'])} ({m['licencia']})</li>" for m in CREDITOS["musica"])
    bib = "".join(f"<li>{html.escape(m['titulo'])} — {html.escape(m['autor'])} ({m['licencia']})</li>" for m in CREDITOS["biblioteca"])
    fs = "".join(f"<li>{html.escape(f['titulo'])} — {html.escape(f['autor'])} (freesound.org/s/{f['id']}, CC0)</li>" for f in CREDITOS["freesound"])
    if es:
        return (f"<p><em>Las puertas de nadie</em> es una aventura original de Manuel Romera Chinchilla (MR-): texto, escenas, retratos, figuras y "
                f"ayudas. Las fichas de los personajes no jugadores salen del <strong>System Reference Document 5.1 y 5.2</strong> de Wizards of the Coast, "
                f"con licencia <strong>Creative Commons Atribución 4.0</strong> (incluidos en el sistema dnd5e de Foundry).</p>"
                f"<h3>Música</h3><ul>{mus}</ul><h3>Ambientes y efectos</h3><ul>{bib}{fs}</ul>"
                f"<p>Letras de las ayudas: IM Fell English (Igino Marini) y Caveat (Impallari Type), licencia SIL Open Font.</p>")
    return (f"<p><em>Nobody's Doors</em> is an original adventure by Manuel Romera Chinchilla (MR-): text, scenes, portraits, figures and handouts. "
            f"The non-player character stat blocks come from Wizards of the Coast's <strong>System Reference Document 5.1 and 5.2</strong>, "
            f"licensed under <strong>Creative Commons Attribution 4.0</strong> (bundled with Foundry's dnd5e system).</p>"
            f"<h3>Music</h3><ul>{mus}</ul><h3>Ambiences and effects</h3><ul>{bib}{fs}</ul>"
            f"<p>Handout typefaces: IM Fell English (Igino Marini) and Caveat (Impallari Type), SIL Open Font Licence.</p>")


def diarios(lang):
    out = []
    for k, (jc, nombre, ps) in enumerate(lee(lang)):
        jid = fid(f"diario:{jc}"); pags = []
        for n, (pc, pn, lineas) in enumerate(ps):
            texto = "\n".join(lineas).replace("{{CREDITOS}}", creditos(lang))
            pags.append({"_id": fid(f"pagina:{jc}:{pc}"), "name": pn, "type": "text", "title": {"show": True, "level": 1}, "sort": (n + 1) * 100,
                         "text": {"format": 1, "content": bloques(texto.splitlines(), lang)}, "ownership": {"default": -1}, "flags": {MOD: {"clave": pc}}})
        if jc == "ayudas":
            jid = J_AYUDAS
            for n, t in AYUDAS.items():
                pags.append({"_id": fid(f"pagina:ayuda:{n}"), "name": f"{n} · {t[lang]}", "type": "image", "title": {"show": False, "level": 1},
                             "sort": n * 100, "src": A(f"ayudas/ayuda-{n}-{lang}.webp"), "image": {"caption": t[lang]},
                             "ownership": {"default": -1}, "flags": {MOD: {"clave": f"ayuda-{n}"}}})
        out.append({"_id": jid, "name": nombre, "pages": pags, "folder": FOLD["diarios"], "sort": k * 100, "ownership": {"default": 0},
                    "flags": {MOD: {"clave": jc}}, "categories": []})
    return out


def bios(lang):
    for jc, _, ps in lee(lang):
        if jc != "personas": continue
        for pc, _, lineas in ps:
            texto = "\n".join(l for l in lineas if not l.startswith("@Actor"))
            BIO.setdefault(pc, {})[lang] = bloques(texto.splitlines(), lang)


# ---------------------------------------------------------------- audio
ETIQ = {"puerta": L("Puerta que chirría", "Creaking door"), "campana": L("Campana", "Bell"), "golpe-metal": L("Golpe de acero", "Steel strike"),
        "latido": L("Latido", "Heartbeat"), "piedra": L("Piedra que muele", "Grinding stone"),
        "martillo": L("Martillo en la cuña", "Hammer on a wedge"), "imprenta": L("La prensa", "The press"), "portazo": L("Portazo", "Door slams"),
        "lluvia": L("Lluvia", "Rain"), "corriente": L("Corriente del hueco", "Draught from the gap"), "viento": L("Viento", "Wind"),
        "horno": L("Horno", "Oven"), "reloj": L("Reloj", "Clock"), "agua": L("Agua", "Water")}
ICONO = {"puerta": "door-open", "campana": "bell", "golpe-metal": "shield-halved", "latido": "heart-pulse", "piedra": "cube",
         "martillo": "hammer", "imprenta": "scroll", "portazo": "door-closed", "lluvia": "cloud-rain", "corriente": "wind", "viento": "wind",
         "horno": "fire", "reloj": "clock", "agua": "droplet"}
NOMBRE_MUSICA = {"seis-puertas": L("Las seis puertas", "The six doors"), "hueco": L("El hueco", "The gap"), "dormitorio": L("Hogar", "Home"),
                 "cocina": L("La cocina", "The kitchen"), "polvo": L("Las salas del polvo", "The dust rooms"), "taller": L("El taller", "The workshop"),
                 "acertijo": L("El acertijo", "The riddle"), "gozne": L("El Gozne", "The Hinge"), "salas": L("Las salas que giran", "The turning rooms"),
                 "posada": L("La posada", "The inn"), "motivo-tension": L("Tensión", "Tension"), "motivo-combate": L("Combate", "Combat"),
                 "motivo-melancolia": L("La nana", "The lullaby")}


def listas(lang):
    tit = {m["clave"]: m["titulo"] for m in CREDITOS["musica"]}
    def snd(clave, nombre, ruta, repetir, vol, i):
        return {"_id": fid(f"sonido:{clave}"), "name": nombre, "path": A(ruta), "playing": False, "repeat": repetir, "volume": vol,
                "fade": 1500, "sort": i * 100, "flags": {MOD: {"slug": clave}}}
    mus = [snd(k, f"{NOMBRE_MUSICA[k][lang]} — {tit[k]}", f"audio/musica/{k}.ogg", True, 0.5, i) for i, k in enumerate(tit) if not k.startswith("motivo-")]
    mot = [snd(k, f"{NOMBRE_MUSICA[k][lang]} — {tit[k]}", f"audio/musica/{k}.ogg", True, 0.5, i) for i, k in enumerate(tit) if k.startswith("motivo-")]
    amb = [snd(f"amb-{p.stem}", ETIQ[p.stem][lang], f"audio/ambientes/{p.name}", True, 0.35, i) for i, p in enumerate(sorted((R / "assets/audio/ambientes").glob("*.ogg")))]
    efe = [snd(f"sfx-{p.stem}", ETIQ[p.stem][lang], f"audio/efectos/{p.name}", False, 0.7, i) for i, p in enumerate(sorted((R / "assets/audio/efectos").glob("*.ogg")))]
    n = L(["Música", "Motivos", "Ambientes", "Efectos"], ["Music", "Motifs", "Ambiences", "Effects"])[lang]
    pl = lambda c, nom, s, i: {"_id": fid(f"lista:{c}"), "name": f"{TITULO[lang][4:]} · {nom}", "mode": -1, "playing": False, "fade": 1500, "sorting": "m",
                               "folder": FOLD["listas"], "sort": i * 100, "sounds": s, "ownership": {"default": 0}, "flags": {MOD: {"slug": c}}}
    return [pl("musica", n[0], mus, 1), pl("motivos", n[1], mot, 2), pl("ambientes", n[2], amb, 3), pl("efectos", n[3], efe, 4)]


# ---------------------------------------------------------------- escenas
# (imagen, nombre es, nombre en, música, efectos y ambientes, figuras, ayudas, página de lectura)
ESC = [
    ("00-portada-coleccionista", "Las puertas de nadie", "Nobody's Doors", "seis-puertas", ["sfx-piedra", "sfx-campana"], [], [1], "guia"),
    ("15-posada", "La posada de la Lonja Vieja", "The Old Exchange inn", "posada", ["amb-lluvia", "sfx-puerta"], [], [2], "de-que-va"),
    ("01-seis-puertas", "La sala de las seis puertas", "The room of six doors", "seis-puertas", ["sfx-piedra", "sfx-puerta", "sfx-portazo", "sfx-golpe-metal"], ["espada"], [1, 2], "seis"),
    ("02-el-hueco", "El hueco", "The gap", "hueco", ["amb-corriente", "sfx-piedra", "sfx-latido"], ["capa"], [], "hueco"),
    ("05-cocina", "La cocina de Nives", "Nives's kitchen", "cocina", ["amb-horno", "sfx-puerta"], ["nives"], [], "cocina"),
    ("04-taller", "El taller de Ilario", "Ilario's workshop", "taller", ["sfx-martillo", "sfx-puerta"], ["ilario"], [4], "taller"),
    ("12-armeria", "La armería giratoria", "The turning armoury", "salas", ["sfx-golpe-metal", "sfx-portazo", "sfx-piedra", "sfx-martillo"], ["armadura", "espada"], [1], "armeria"),
    ("14-lavanderia", "La lavandería del cubo", "The laundry of the cube", "salas", ["amb-agua", "sfx-piedra", "sfx-portazo"], ["cubo", "cieno"], [1], "lavanderia"),
    ("13-acertijo", "El acertijo de las seis caras", "The riddle of six faces", "acertijo", ["sfx-campana", "sfx-piedra", "sfx-portazo"], [], [5], "acertijo"),
    ("06-salas-polvo", "Las salas del polvo", "The dust rooms", "polvo", ["amb-viento", "sfx-puerta", "sfx-piedra"], ["jalea", "cieno"], [], "polvo"),
    ("08-imprenta", "La imprenta de las etiquetas", "The label print shop", "polvo", ["sfx-imprenta", "sfx-piedra"], [], [3], "imprenta"),
    ("03-dormitorio-lia", "El dormitorio de Lía", "Lía's bedroom", "dormitorio", ["amb-reloj", "sfx-puerta"], ["lia"], [], "dormitorio"),
    ("09-gozne", "El Gozne", "The Hinge", "gozne", ["sfx-piedra", "sfx-portazo", "sfx-golpe-metal", "sfx-campana", "sfx-latido"], ["almoneda", "armadura"], [4], "gozne"),
    ("11-sala-mesa", "El comedor", "The dining room", "dormitorio", ["amb-horno", "sfx-campana", "sfx-latido"], ["almoneda"], [4], "comedor"),
]
PRIMER = json.load(open(R / "content" / "primer-plano.json")) if (R / "content" / "primer-plano.json").exists() else {}


def primeros_planos(slug, img, w, h):
    return [{"_id": fid(f"tile:{slug}:primer-plano:{n}"), "texture": {"src": o["src"], "scaleX": 1, "scaleY": 1, "tint": "#ffffff", "alphaThreshold": 0.75,
                                                                     "fit": "fill", "anchorX": 0.5, "anchorY": 0.5},
             "x": round(o["x"] * w), "y": round(o["y"] * h), "width": round(o["w"] * w), "height": round(o["h"] * h),
             "elevation": round(o["base"] * 100, 2), "sort": 0, "rotation": 0, "alpha": 1, "hidden": False, "locked": True,
             "restrictions": {"light": False, "weather": False}, "occlusion": {"mode": 0, "alpha": 0}, "video": {"loop": False, "autoplay": False, "volume": 0},
             "flags": {MOD: {"primerPlano": o["base"]}}} for n, o in enumerate(PRIMER.get(img, []))]


def escenas(lang):
    (R / "assets" / "marca").mkdir(exist_ok=True)
    shutil.copy("/Volumes/Datos_Dock/FoundryVTT/Trabajo LOGO/marca/mr-marca.webm", R / "assets" / "marca" / "mr-marca.webm")
    out = []
    for i, (img, n_es, n_en, *_r) in enumerate(ESC):
        slug = f"e{i:02d}"; nombre = n_es if lang == "es" else n_en
        w, h = Image.open(R / "assets" / "escenas" / f"{img}.webp").size
        mx, my, mw, mh = marca.caja_animada(w, h)
        tile = {"_id": fid(f"tile:{slug}"), "texture": {"src": A("marca/mr-marca.webm"), "scaleX": 1, "scaleY": 1, "tint": "#ffffff", "alphaThreshold": 0,
                                                         "fit": "fill", "anchorX": 0.5, "anchorY": 0.5},
                "x": mx, "y": my, "width": mw, "height": mh, "elevation": 1000, "sort": 0, "rotation": 0, "alpha": 1, "hidden": False, "locked": True,
                "restrictions": {"light": False, "weather": False}, "occlusion": {"mode": 0, "alpha": 0}, "video": {"loop": True, "autoplay": True, "volume": 0}, "flags": {}}
        out.append({"_id": fid(f"escena:{slug}"), "name": f"{i:02d} · {nombre}", "navName": nombre, "active": False, "navigation": False, "navOrder": i,
                    "background": {"src": A(f"escenas/{img}.webp"), "anchorX": 0, "anchorY": 0, "offsetX": 0, "offsetY": 0, "scaleX": 1, "scaleY": 1, "tint": "#ffffff"},
                    "width": w, "height": h, "padding": 0, "backgroundColor": "#14100c",
                    "grid": {"type": 0, "size": 200, "style": "solidLines", "thickness": 1, "color": "#000000", "alpha": 0, "distance": 5, "units": "ft"},
                    "tokenVision": False, "fog": {"exploration": False}, "environment": {"darknessLevel": 0}, "initial": None,
                    "playlist": None, "playlistSound": None, "walls": [], "lights": [], "tokens": [], "notes": [], "tiles": [tile] + primeros_planos(slug, img, w, h),
                    "drawings": [], "sounds": [], "templates": [], "regions": [], "thumb": A(f"escenas/thumbs/{img}.webp"), "folder": FOLD["escenas"],
                    "sort": i * 100, "ownership": {"default": 0}, "flags": {MOD: {"slug": slug, "escena": i}}})
    return out


# ---------------------------------------------------------------- MR- Dirección
def direccion(lang):
    es = lang == "es"
    ref = lambda k: {"flag": [MOD, "slug", k]}
    cue = lambda k: {"label": ETIQ[k.split("-", 1)[1]][lang], "icon": ICONO[k.split("-", 1)[1]], "sound": ref(k)}
    motivos = [("tension", L("Tensión", "Tension"), "eye"), ("combate", L("Combate", "Combat"), "hand-fist"), ("melancolia", L("La nana", "The lullaby"), "moon")]
    mesa = L(["Platos: ruido de loza por las rendijas.", "Velas: luz bajo las puertas, y la nana.", "Sillas: patas que se arrastran, arriba o abajo.",
              "La campana: todas las puertas llevan al Gozne."],
             ["Plates: the clatter of crockery through the cracks.", "Candles: light under the doors, and the lullaby.",
              "Chairs: chair legs dragging, above or below.", "The bell: every door leads to the Hinge."])
    hitos = [("reglas", L("Si se cierran las seis, la sala gira", "Shut all six and the room turns")),
             ("nombre", L("La señora se llama Almoneda", "The lady is called Almoneda")),
             ("salida", L("Si ella muere, todo vuelve a su casa", "If she dies, everything goes home")),
             ("gozne", L("Todas las puertas acaban en el Gozne", "Every door ends at the Hinge")),
             ("cunas", L("Dos cuñas a la vez fijan el Gozne", "Two wedges at once pin the Hinge")),
             ("sillas", L("Cuatro sillas con vuestros nombres", "Four chairs with your names"))]
    pack = {"schema": 1, "id": MOD, "title": TITULO[lang], "version": VERSION, "author": "Manuel Romera Chinchilla", "license": "CC BY 4.0 (SRD) · MR-",
            "settings": {"fade": 3.5,
                         "motifs": [{"id": i, "label": l[lang], "icon": c, "music": ref(f"motivo-{i}")} for i, l, c in motivos],
                         "effects": [cue("sfx-piedra"), cue("sfx-puerta"), cue("sfx-latido")],
                         "markers": {"clocks": [
                             {"id": "mesa", "label": "La mesa puesta" if es else "The table is laid", "segments": 4, "public": False, "announce": False, "phrases": mesa[lang]}],
                             "milestones": [{"id": k, "label": l[lang], "public": True} for k, l in hitos]}},
            "scenes": []}
    nombres = {a[0]: (a[4] if es else a[5]) for a in ACTORES}
    for i, (img, n_es, n_en, mus, cues, figs, ays, lectura) in enumerate(ESC):
        pack["scenes"].append({
            "ref": {"flag": [MOD, "slug", f"e{i:02d}"]}, "order": i, "name": n_es if es else n_en,
            "reading": {"uuid": PAG[lectura]}, "music": ref(mus), "motifs": None, "cues": [cue(c) for c in cues], "ambient": None,
            "figures": [{"ref": {"uuid": f"Actor.{ACTOR_ID[f]}"}, "label": nombres[f].split(",")[0]} for f in figs],
            "handouts": [{"ref": {"uuid": PAG[f"ayuda-{n}"]}, "label": f"{n} · {AYUDAS[n][lang]}"} for n in ays],
            "notes": "", "thumb": A(f"escenas/thumbs/{img}.webp"), "stage": perspectiva.stage(img)})
    json.dump(pack, open(R / "content" / f"direccion-{lang}.json", "w"), ensure_ascii=False, indent=1)
    return pack


DESC = L("<p>Cuatro viajeros se duermen en una posada y despiertan en la colección de una saga: cubos de piedra de seis puertas que giran al cerrarse, "
         "cada uno con una habitación robada dentro. Hay que salir, y por el camino entender para qué los quiere. Una mazmorra en tres dimensiones de 3-4 horas "
         "para nivel 3 (con tabla para 1 y 2), reglas de 2014 y 2024: diarios con las tiradas enlazadas, catorce escenas, retratos y figuras, acciones de guarida, "
         "cinco ayudas, banda sonora e integración con MR- Dirección.</p>",
         "<p>Four travellers fall asleep at an inn and wake inside a hag's collection: six-door stone cubes that turn when shut, each holding a stolen room. "
         "They must get out, and on the way work out what she wants them for. A 3-4 hour three-dimensional dungeon for 3rd level (with a table for 1st and 2nd), "
         "2014 and 2024 rules: journals with linked rolls, fourteen scenes, portraits and figures, lair actions, five handouts, a soundtrack and "
         "MR- Dirección integration.</p>")


def main():
    ids_paginas()
    advs = []
    for lang in ("es", "en"):
        bios(lang)
        js, esc, pls = diarios(lang), escenas(lang), listas(lang)
        for reglas in ("2014", "2024"):
            acts = [actor(a, reglas, lang) for a in ACTORES]
            for k, d in enumerate(acts): d["sort"] = (k + 1) * 100
            regla_txt = {"es": {"2014": "reglas de 2014", "2024": "reglas de 2024"}, "en": {"2014": "2014 rules", "2024": "2024 rules"}}[lang][reglas]
            advs.append({"_id": fid(f"aventura:{lang}:{reglas}"), "name": f"{TITULO[lang]} ({regla_txt})", "img": A("escenas/00-portada-coleccionista.webp"),
                         "sort": len(advs), "caption": f"D&D 5.ª · {regla_txt}" if lang == "es" else f"D&D 5e · {regla_txt}", "description": DESC[lang],
                         "actors": acts, "items": [], "scenes": esc, "journal": js, "playlists": pls, "tables": [], "macros": [], "cards": [],
                         "combats": [], "folders": carpetas(lang), "flags": {MOD: {"version": VERSION, "lang": lang, "reglas": reglas}}})
        direccion(lang)
    (R / "_data").mkdir(exist_ok=True)
    json.dump(advs, open(R / "_data" / "aventura.json", "w"), ensure_ascii=False)
    json.dump({f"e{i:02d}": PRIMER[e[0]] for i, e in enumerate(ESC) if e[0] in PRIMER}, open(R / "content" / "primer-plano-escenas.json", "w"), indent=1)
    a = advs[0]
    print(f"{len(advs)} aventuras · cada una: {len(a['actors'])} actores, {len(a['scenes'])} escenas, {len(a['journal'])} diarios "
          f"({sum(len(j['pages']) for j in a['journal'])} páginas), {sum(len(p['sounds']) for p in a['playlists'])} sonidos")


if __name__ == "__main__":
    main()
