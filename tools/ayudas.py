#!/usr/bin/env python3
"""Las cinco ayudas, en es y en, sobre los fondos de Codex (assets/ayudas/fondos) -> assets/ayudas/ayuda-N-LANG.webp
Letra: IM Fell English (impreso) y Caveat (a mano), ambas OFL. Uso: python3 tools/ayudas.py"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, "/Volumes/Datos_Dock/FoundryVTT/Trabajo LOGO/marca")
import marca  # noqa: E402
FELL, MANO = str(R / "assets/fonts/IMFellEnglish-Regular.ttf"), str(R / "assets/fonts/Caveat-Regular.ttf")
TINTA = (38, 28, 20)

# (fondo, márgenes x0,y0,x1, [(estilo, texto)])  estilo: t título · p párrafo · f firma a mano · m texto a mano · s sello · l lista · r fila de tabla · e espacio
AYUDAS = {
 1: {"fondo": "tarjeta", "caja": (200, 250, 824), "es": [
   ("t", "Las puertas"), ("e", ""),
   ("l", "Cada sala es un cubo con seis puertas."),
   ("l", "Si se cierran las seis, la sala gira. Lo que era pared pasa a ser suelo."),
   ("l", "Quien no esté agarrado a algo, cae."),
   ("l", "Una puerta abierta y sujeta fija la sala: una mano, una cuña, la tranca."),
   ("l", "Una puerta abierta que nadie sujeta se cierra sola."),
   ("l", "Ninguna puerta da afuera.")],
  "en": [
   ("t", "The doors"), ("e", ""),
   ("l", "Every room is a cube with six doors."),
   ("l", "If all six are shut, the room turns. What was a wall becomes the floor."),
   ("l", "Anyone not holding on to something falls."),
   ("l", "An open door that is held keeps the room still: a hand, a wedge, the bar."),
   ("l", "An open door nobody holds swings shut."),
   ("l", "No door leads outside.")]},
 2: {"fondo": "tarjeta", "caja": (200, 260, 824), "es": [
   ("t", "¿Qué tenías a mano?"), ("e", ""),
   ("r", "1 · Una cuerda de 15 m."),
   ("r", "2 · La tranca de la puerta."),
   ("r", "3 · Una lámpara de aceite."),
   ("r", "4 · La manta."),
   ("r", "5 · Una jarra de agua."),
   ("r", "6 · El orinal."), ("e", ""),
   ("p", "Tira 1d6, sin repetir. Cada cosa tiene un uso ahí dentro.")],
  "en": [
   ("t", "What did you have to hand?"), ("e", ""),
   ("r", "1 · A 50-foot rope."),
   ("r", "2 · The door bar."),
   ("r", "3 · An oil lamp."),
   ("r", "4 · The blanket."),
   ("r", "5 · A jug of water."),
   ("r", "6 · The chamber pot."), ("e", ""),
   ("p", "Roll 1d6, no repeats. Everything has a use in there.")]},
 # el libro: una entrada a mano en cada etiqueta (centros medidos sobre el fondo)
 3: {"fondo": "libro", "etiquetas": {"x": ((130, 478), (556, 904)), "y": (322, 470, 600, 730, 858, 988, 1120)}, "es": [
   ["El comedor. Mío. Cuatro sillas.", "Cocina, calle del Tinte. Con lo que haya dentro: una.",
    "Taller, puerto de abajo. Con lo que haya dentro: uno. Que talle puertas.", "Dormitorio. Con lo que haya dentro: una niña y un gato.",
    "polvo", "polvo", "polvo"],
   ["polvo", "polvo", "polvo", "polvo",
    "Cuarto grande, posada de la Lonja Vieja. Con lo que haya dentro: cuatro. Para la mesa."]],
  "en": [
   ["The dining room. Mine. Four chairs.", "Kitchen, Dyers' Street. With whatever is inside: one.",
    "Workshop, lower harbour. With whatever is inside: one. To carve doors.", "Bedroom. With whatever is inside: a girl and a cat.",
    "dust", "dust", "dust"],
   ["dust", "dust", "dust", "dust",
    "Big room, Old Exchange inn. With whatever is inside: four. For the table."]]},
 4: {"fondo": "respaldos", "caja": (0, 0, 1024), "es": [], "en": []},
 5: {"fondo": "caras", "caja": (0, 0, 1024), "es": [], "en": []},
}
ESTILO = {"t": (FELL, 50, 1.15, "c"), "t2": (FELL, 40, 1.3, "c"), "p": (FELL, 36, 1.3, "l"), "m": (MANO, 54, 1.1, "l"),
          "f": (MANO, 54, 1.2, "r"), "l": (FELL, 42, 1.3, "l"), "r": (FELL, 40, 1.25, "l"), "e": (FELL, 24, 1, "l"), "fs": (MANO, 44, 1.2, "c")}


def envuelve(d, texto, fuente, ancho):
    lineas, linea = [], ""
    for w in texto.split():
        prueba = (linea + " " + w).strip()
        if d.textlength(prueba, font=fuente) <= ancho: linea = prueba
        else: lineas.append(linea); linea = w
    return lineas + [linea] if linea else lineas


def pinta(n, lang):
    a = AYUDAS[n]; im = Image.open(R / f"assets/ayudas/fondos/{a['fondo']}.webp").convert("RGB"); d = ImageDraw.Draw(im)
    if "etiquetas" in a:
        f = ImageFont.truetype(MANO, 29)
        for (x0, x1), col in zip(a["etiquetas"]["x"], a[lang]):
            for yc, texto in zip(a["etiquetas"]["y"], col):
                ls = envuelve(d, texto, f, x1 - x0 - 24); y = yc - len(ls) * 16 - 4
                for ln in ls: d.text(((x0 + x1 - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=TINTA); y += 32
        a = {**a, lang: []}
    x0, y, x1 = a.get("caja", (0, 0, 0))
    for est, texto in a[lang]:
        fam, tam, interl, al = ESTILO[est]; f = ImageFont.truetype(fam, tam)
        if est == "e": y += tam; continue
        sangria = 34 if est == "l" else 0
        for i, ln in enumerate(envuelve(d, texto, f, x1 - x0 - sangria)):
            w = d.textlength(ln, font=f)
            x = {"l": x0 + sangria, "c": (x0 + x1 - w) / 2, "r": x1 - w}[al]
            if est == "l" and i == 0: d.text((x0, y), "•", font=f, fill=TINTA)
            d.text((x, y), ln, font=f, fill=TINTA); y += tam * interl
        y += tam * (0.5 if est in ("l", "r") else 0.35)
    if y > 1500: print(f"AVISO: ayuda {n} {lang} se sale ({y:.0f})")
    im = marca.esquina(im)
    im.save(R / f"assets/ayudas/ayuda-{n}-{lang}.webp", "WEBP", quality=88)


if __name__ == "__main__":
    for n in AYUDAS:
        for lang in ("es", "en"): pinta(n, lang)
    print("ayudas:", sorted(p.name for p in (R / "assets/ayudas").glob("ayuda-*.webp")))
