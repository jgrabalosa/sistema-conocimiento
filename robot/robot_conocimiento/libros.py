"""Las fichas de los libros (`30 Conocimiento/Libros/` y `Libros/Técnicos/`).

- Buscar la ficha de un libro por su nombre («Título - Autor»), sin distinguir mayúsculas.
- Crear una ficha mínima con la plantilla de la guía cuando un libro no tiene (el resto de
  los datos los completa una petición pequeña con búsqueda web).
- Saber qué capítulos están ya escritos: los que tienen ids de bloque `^<cap>-sNN` en la
  ficha. Así cuentan también los capítulos que Claude procesó en el chat antes del robot.
- Insertar el bloque de un capítulo, o ampliarlo, dentro de «## Subrayados».
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

from . import notas
from .config import Config

SECCION = "## Subrayados"


def _clave(nombre: str) -> str:
    n = unicodedata.normalize("NFC", nombre).casefold()
    return re.sub(r"\s+", " ", n).strip()


def buscar(cfg: Config, libro: str) -> Path | None:
    objetivo = _clave(notas.nombre_fichero(libro, largo=200))
    for carpeta in (cfg.dir_libros, cfg.dir_tecnicos):
        if not carpeta.exists():
            continue
        for ruta in carpeta.glob("*.md"):
            if _clave(ruta.stem) == objetivo:
                return ruta
    return None


def partir_nombre(libro: str) -> tuple[str, str]:
    if " - " in libro:
        titulo, autor = libro.rsplit(" - ", 1)
        return titulo.strip(), autor.strip()
    return libro.strip(), ""


def crear(cfg: Config, libro: str, formato: str, tecnico: bool, clave_zotero: str = "") -> Path:
    """Ficha mínima con la plantilla de la guía. `rama: tecnico` si viene de Libros/Técnicos."""
    _, autor = partir_nombre(libro)
    carpeta = cfg.dir_tecnicos if tecnico else cfg.dir_libros
    ruta = carpeta / f"{notas.nombre_fichero(libro, largo=200)}.md"
    props = {
        "categories": ["[[Libros]]"],
        "autor": [f"[[{autor}]]"] if autor else [],
        "rama": "tecnico" if tecnico else None,
        "tags": [],
        "estado": "leyendo",
        "subrayado": True,
        "formato": formato,
        "zotero": f"zotero://open-pdf/library/items/{clave_zotero}" if clave_zotero else None,
        "procesado": "pendiente",
        "polimatas": None,
        "paginas": None,
        "editorial": None,
        "valoracion": None,
        "fecha_fin": None,
        "avance": None,
        "hecho_por": "api",
        "creado": date.today().isoformat(),
    }
    cuerpo = (
        "## Idea principal del libro\n\n\n"
        f"{SECCION}\n\n\n"
        "## Mapa del libro\n\n\n"
        "## Ideas de este libro\n![[Ideas de esta nota.base]]\n"
    )
    notas.escribir(ruta, notas.frontmatter(props) + cuerpo, nueva=True)
    return ruta


def ids_en_ficha(texto: str) -> dict[str, int]:
    """{cap_id: último número de subrayado} de los bloques ya escritos."""
    capitulos: dict[str, int] = {}
    for cap, num in re.findall(r"\^((?:p\d+-)?(?:c\d+|e\d+|intro))-s(\d+)\b", texto):
        capitulos[cap] = max(capitulos.get(cap, 0), int(num))
    return capitulos


def _fin_seccion(texto: str) -> int:
    """Dónde termina «## Subrayados» (antes del siguiente encabezado ##)."""
    i = texto.find(SECCION)
    if i < 0:
        return -1
    m = re.compile(r"^## ", re.M).search(texto, i + len(SECCION))
    return m.start() if m else len(texto)


def titulo_bloque(cap_id: str, cap_titulo: str) -> str:
    m = re.search(r"c(\d+)$", cap_id)
    if cap_id.endswith("intro"):
        nombre = "Introducción"
    elif m and cap_id.split("-")[-1].startswith("c"):
        nombre = f"Capítulo {int(m.group(1))}"
    else:
        nombre = ""
    if nombre and cap_titulo and cap_titulo.lower() != nombre.lower():
        # Quita del título el número que ya va en «Capítulo N».
        limpio = re.sub(r"^\s*(cap[ií]tulo\s+)?\d+[\.\s:—-]+", "", cap_titulo, flags=re.I).strip()
        return f"{nombre} — {limpio or cap_titulo}"
    return nombre or cap_titulo or cap_id


def insertar_bloque(texto: str, bloque: str, parte: str = "") -> str:
    """Añade el bloque de un capítulo al final de «## Subrayados». Si el capítulo es de una
    parte, va bajo `### Parte`, que se crea si no existe (y el capítulo pasa a `####`)."""
    fin = _fin_seccion(texto)
    if fin < 0:
        # Ficha sin la sección: se añade al final.
        return texto.rstrip() + f"\n\n{SECCION}\n\n" + bloque.strip() + "\n"
    antes, despues = texto[:fin].rstrip(), texto[fin:]
    if parte:
        cabecera = f"### {parte}"
        if cabecera not in antes:
            antes += f"\n\n{cabecera}"
        bloque = re.sub(r"^### ", "#### ", bloque, count=1)
    return antes + "\n\n" + bloque.strip() + "\n\n\n" + despues


def ampliar_bloque(texto: str, cap_id: str, añadido: str) -> str:
    """Añade líneas al final del bloque de un capítulo (tras su último subrayado o apunte)."""
    ultimo = None
    for m in re.finditer(rf"\^{re.escape(cap_id)}-s\d+\b.*$", texto, re.M):
        ultimo = m
    if not ultimo:
        return insertar_bloque(texto, añadido)
    # El bloque sigue hasta el siguiente encabezado.
    sig = re.compile(r"^#{2,4} ", re.M).search(texto, ultimo.end())
    corte = sig.start() if sig else len(texto)
    return texto[:corte].rstrip() + "\n\n" + añadido.strip() + "\n\n\n" + texto[corte:].lstrip("\n")
