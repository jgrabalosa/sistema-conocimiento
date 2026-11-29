"""Estudio: tarjetas de estudio y resúmenes. Sin ideas, fichas, feedback ni píldoras.

- Cada noche, los subrayados nuevos de cada tema (Zotero, colección `Estudio/<asignatura>`)
  se convierten en tarjetas (pregunta y respuesta) en `20 Áreas/Estudio/Tarjetas/<asignatura>.md`.
  Es la única carpeta de `20 Áreas` donde escribe el robot. Si el lector edita o borra una tarjeta,
  el repaso lo respeta (manda el fichero).
- `/resumen <asignatura>` en Telegram: esa noche, un resumen en `20 Áreas/Estudio/Resúmenes/`.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from . import notas, zotero
from .config import Config


def ruta_tarjetas(cfg: Config, asignatura: str):
    return cfg.dir_estudio / "Tarjetas" / f"{notas.nombre_fichero(asignatura)}.md"


def pendientes(cfg: Config, estado: dict[str, Any], docs: list[zotero.Documento]) -> list[dict[str, Any]]:
    """Por tema, los subrayados que aún no tienen tarjeta."""
    vistas = set(estado.setdefault("estudio", {}).setdefault("vistas", []))
    en_vuelo = set(estado["estudio"].setdefault("en_vuelo", []))
    grupos = []
    for d in docs:
        if len(d.coleccion) < 2:
            continue
        nuevas = [a for a in d.anotaciones if a.clave not in vistas and a.clave not in en_vuelo
                  and (a.texto or a.comentario)]
        if not nuevas:
            continue
        grupos.append({
            "asignatura": d.coleccion[1], "tema": d.titulo, "clave": d.clave,
            "subrayados": [{"texto": a.texto, "pagina": a.pagina, "comentario": a.comentario} for a in nuevas],
            "claves": [a.clave for a in nuevas],
        })
    return grupos


def preguntas_existentes(cfg: Config, asignatura: str, tema: str) -> list[str]:
    ruta = ruta_tarjetas(cfg, asignatura)
    if not ruta.exists():
        return []
    from .repaso import leer_tarjetas_estudio

    return [t["pregunta"] for t in leer_tarjetas_estudio(cfg) if t["asignatura"] == ruta.stem and t["tema"] == tema]


def añadir_tarjetas(cfg: Config, asignatura: str, tema: str, clave_doc: str, tarjetas: list[dict[str, str]]) -> int:
    ruta = ruta_tarjetas(cfg, asignatura)
    if ruta.exists():
        nota = notas.leer(ruta)
        texto, mtime = nota.texto, nota.mtime
    else:
        texto = notas.frontmatter({"tipo": "tarjetas", "asignatura": asignatura, "hecho_por": "api"}) + \
            f"Tarjetas de repaso de {asignatura}. Las escribe el robot con tus subrayados de Zotero; " \
            "puedes corregir o borrar las que quieras (el repaso hace caso a este fichero).\n"
        mtime = None
    usados = {int(n) for n in re.findall(rf"<!-- id: estudio-{re.escape(clave_doc)}-(\d+) -->", texto)}
    siguiente = max(usados, default=0) + 1
    bloques = []
    for k, t in enumerate(tarjetas):
        pregunta = " ".join(t["pregunta"].split())
        respuesta = t["respuesta"].strip()
        num = re.sub(r"^\s*p(á|a)?g?(ina)?\.?\s*", "", str(t.get("pagina") or ""), flags=re.I).strip()
        pagina = f" (p. {num})" if num else ""
        bloques.append(f"<!-- id: estudio-{clave_doc}-{siguiente + k:02d} -->\n**P:** {pregunta}\n**R:** {respuesta}{pagina}\n")
    if not bloques:
        return 0
    cabecera = f"## {tema}"
    if cabecera in texto:
        i = texto.index(cabecera)
        fin = re.compile(r"^## ", re.M).search(texto, i + len(cabecera))
        corte = fin.start() if fin else len(texto)
        texto = texto[:corte].rstrip() + "\n\n" + "\n".join(bloques) + "\n" + texto[corte:]
    else:
        texto = texto.rstrip() + f"\n\n{cabecera}\n\n" + "\n".join(bloques)
    notas.escribir(ruta, texto, mtime)
    return len(bloques)


def contenido_resumen(cfg: Config, asignatura: str, docs: list[zotero.Documento]) -> str:
    partes = []
    for d in sorted((d for d in docs if len(d.coleccion) > 1 and d.coleccion[1] == asignatura), key=lambda d: d.titulo):
        subs = [f"- {a.texto} (p. {a.pagina})" for a in d.anotaciones if a.texto]
        if subs:
            partes.append(f"## {d.titulo}\n" + "\n".join(subs))
    return "\n\n".join(partes)


def escribir_resumen(cfg: Config, asignatura: str, markdown: str, hoy: str | None = None) -> str:
    hoy = hoy or date.today().isoformat()
    ruta = cfg.dir_estudio / "Resúmenes" / f"Resumen - {notas.nombre_fichero(asignatura)} - {hoy}.md"
    props = {"tipo": "resumen", "asignatura": asignatura, "creado": hoy, "hecho_por": "api"}
    notas.escribir(ruta, notas.frontmatter(props) + markdown.strip() + "\n", nueva=not ruta.exists())
    return ruta.name
