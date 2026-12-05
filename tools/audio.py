#!/usr/bin/env python3
"""Copia la música, ambientes y efectos de la Biblioteca Sonora MR y convierte los efectos de Freesound (CC0) a OGG.
Escribe content/creditos-audio.json con el autor y la licencia de cada pista (del catálogo). Uso: python3 tools/audio.py"""
import json, shutil, subprocess
from pathlib import Path
R = Path(__file__).resolve().parent.parent
B = Path("/Volumes/Datos_Dock/Trigkey NAS/Compartido/Biblioteca_Sonora_MR")
FS = Path("/Volumes/Datos_Dock/FoundryVTT/Trabajo PUERTAS/audio-fuentes/freesound")
MUSICA = {  # clave -> ruta en la biblioteca
    "seis-puertas": "Musica/terror-gotico/misterio/penumbra.ogg", "hueco": "Musica/terror-gotico/tension/katabasis-ii.ogg",
    "dormitorio": "Musica/terror-gotico/anoranza/home-was-you.ogg", "cocina": "Musica/terror-gotico/calma/winter-waltz.ogg",
    "polvo": "Musica/terror-gotico/investigacion/unraveling.ogg", "taller": "Musica/medieval/calma/teller-of-the-tales.ogg",
    "acertijo": "Musica/medieval/investigacion/midnight-tale.ogg", "gozne": "Musica/terror-gotico/miedo/katabasis-i.ogg",
    "salas": "Musica/terror-gotico/tension/this-house.ogg", "posada": "Musica/medieval/calma/angevin.ogg",
    "motivo-tension": "Musica/medieval/tension/final-count.ogg", "motivo-combate": "Musica/medieval/accion/volatile-reaction.ogg",
    "motivo-melancolia": "Musica/medieval/anoranza/sad-trio.ogg"}
AMBIENTES = {"lluvia": "Ambientes/lluvia-suave.ogg", "corriente": "Ambientes/cripta-corriente-helada.ogg", "viento": "Ambientes/viento-nocturno.ogg",
             "horno": "Ambientes/hoguera-chimenea.ogg", "reloj": "Ambientes/reloj-tictac.ogg",
             "agua": "Efectos/rpg-medieval/sfx100v2-loop-water-01.ogg"}
EFECTOS = {"puerta": "Efectos/puertas-pasos/puerta-chirrido.ogg", "campana": "Efectos/puertas-pasos/campana.ogg",
           "golpe-metal": "Efectos/combate/espada-metal.ogg", "latido": "Efectos/terror-tension/latido-corazon.ogg"}

cat = {p["ruta"]: p for p in json.load(open(B / "catalogo.json"))["pistas"]}
cred = {"musica": [], "biblioteca": [], "freesound": []}
for f in (R / "assets/audio").rglob("*.ogg"): f.unlink()  # limpia claves viejas
for carpeta, tabla in (("musica", MUSICA), ("ambientes", AMBIENTES), ("efectos", EFECTOS)):
    d = R / "assets/audio" / carpeta; d.mkdir(parents=True, exist_ok=True)
    for k, ruta in tabla.items():
        shutil.copy(B / ruta, d / f"{k}.ogg"); p = cat[ruta]
        (cred["musica"] if carpeta == "musica" else cred["biblioteca"]).append(
            {"clave": k, "titulo": p["nombre"], "autor": p["autor"], "licencia": p["licencia"], "origen": p.get("origen", "")})
for linea in (FS / "lista.tsv").read_text().splitlines():
    k, fid, autor, titulo, _ = linea.split("\t")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(FS / f"{k}.mp3"), "-ac", "1", "-af", "loudnorm=I=-18:TP=-2", "-ar", "48000", "-c:a", "libopus", "-b:a", "96k",
                    str(R / "assets/audio/efectos" / f"{k}.ogg")], check=True)
    cred["freesound"].append({"clave": k, "id": fid, "autor": autor, "titulo": titulo})
json.dump(cred, open(R / "content/creditos-audio.json", "w"), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in cred.items()}, sum(f.stat().st_size for f in (R / "assets/audio").rglob("*.ogg")) // 2**20, "MB")
