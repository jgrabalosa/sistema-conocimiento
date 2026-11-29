"""Zotero, leído directamente de su base de datos (solo lectura).

Zotero bloquea `zotero.sqlite` mientras está abierto, así que el robot trabaja sobre una
**copia** (`datos/zotero/`), hecha cada pasada junto con el `-wal`. Funciona igual con Zotero
abierto o cerrado, y nunca escribe en la base de datos de Zotero.

Lo que se usa (comprobado en el PC, Zotero 10.0.8):
- los PDF son adjuntos sueltos (sin ficha) con título «Título - Autor», en `Libros/Técnicos`
  y `Libros/Divulgación`; estudio, en `Estudio/<asignatura>`;
- `itemAnnotations`: tipo (1 subrayado, 2 nota adhesiva…), texto, comentario, color, página
  impresa (`pageLabel`) y `sortIndex` («00034|…»: la página física, desde 0);
- `syncedSettings` `lastPageIndex_u_<clave>`: la página por la que va el lector (desde 0).
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .config import Config

# Código de colores (marcas de Adler, guía, «Palabras reservadas»). Lo demás cuenta como subrayado normal.
COLORES = {
    "#ffd400": "",          # amarillo: subrayado normal
    "#ff6666": "estrella",  # rojo
    "#a28ae5": "duda",      # morado
    "#aaaaaa": "no",        # gris
}
TIPO_SUBRAYADO, TIPO_NOTA = 1, 2


@dataclass
class Anotacion:
    clave: str
    tipo: int
    texto: str
    comentario: str
    color: str
    pagina: str  # la impresa (pageLabel), o la física + 1
    indice: int  # página física, desde 0
    orden: str
    fecha: str  # dateAdded (UTC, «AAAA-MM-DD HH:MM:SS»)

    @property
    def marca(self) -> str:
        """estrella / duda / no / entero / paso N / '' (normal) / apunte."""
        com = (self.comentario or "").strip().lower()
        if self.tipo == TIPO_NOTA:
            return "apunte"
        if com == "entero":
            return "entero"
        if re.fullmatch(r"\d{1,2}", com):
            return f"paso {com}"
        return COLORES.get((self.color or "").lower(), "")

    @property
    def apunte(self) -> str:
        """El comentario que no es una palabra reservada es un apunte del lector."""
        if self.tipo == TIPO_NOTA:
            return (self.comentario or self.texto or "").strip()
        com = (self.comentario or "").strip()
        if not com or com.lower() == "entero" or re.fullmatch(r"\d{1,2}", com):
            return ""
        return com


@dataclass
class Documento:
    clave: str
    titulo: str
    ruta_pdf: Path | None
    tipo_contenido: str
    coleccion: list[str]  # camino de colecciones, p. ej. ["Libros", "Técnicos"]
    ultima_pagina: int | None  # lastPageIndex (desde 0)
    anotaciones: list[Anotacion] = field(default_factory=list)

    @property
    def es_pdf(self) -> bool:
        return "pdf" in (self.tipo_contenido or "") and self.ruta_pdf is not None \
            and self.ruta_pdf.suffix.lower() == ".pdf"


def copiar_base(cfg: Config) -> Path:
    """Copia zotero.sqlite (y el -wal) a datos/zotero y comprueba que la copia está sana."""
    if not cfg.zotero:
        raise RuntimeError("Falta [rutas] zotero en config.toml")
    if not (cfg.zotero / "zotero.sqlite").exists():
        raise RuntimeError(f"No encuentro zotero.sqlite en {cfg.zotero}")
    destino = cfg.copia_zotero
    destino.mkdir(parents=True, exist_ok=True)
    for sufijo in ("", "-wal"):
        origen = cfg.zotero / f"zotero.sqlite{sufijo}"
        copia = destino / f"zotero.sqlite{sufijo}"
        if origen.exists():
            shutil.copyfile(origen, copia)
        elif copia.exists():
            copia.unlink()
    base = destino / "zotero.sqlite"
    con = sqlite3.connect(base)
    try:
        ok = con.execute("pragma quick_check").fetchone()[0]
    finally:
        con.close()
    if ok != "ok":
        raise RuntimeError(f"La copia de Zotero no está sana ({ok}): se reintenta en la siguiente pasada")
    return base


def _caminos(con) -> dict[int, list[str]]:
    filas = {cid: (nombre, padre) for cid, nombre, padre in
             con.execute("select collectionID, collectionName, parentCollectionID from collections")}
    caminos = {}
    for cid in filas:
        camino, c = [], cid
        while c is not None and c in filas:
            camino.insert(0, filas[c][0])
            c = filas[c][1]
        caminos[cid] = camino
    return caminos


def leer(cfg: Config, base: Path, raiz: str) -> list[Documento]:
    """Los adjuntos (PDF o EPUB) de una colección y sus subcolecciones, con sus anotaciones."""
    con = sqlite3.connect(f"file:{base.as_posix()}?mode=ro", uri=True)
    try:
        caminos = _caminos(con)
        posiciones = {}
        for clave_ajuste, valor in con.execute(
                "select setting, value from syncedSettings where setting like 'lastPageIndex_u_%'"):
            try:
                posiciones[clave_ajuste.removeprefix("lastPageIndex_u_")] = int(json.loads(str(valor)))
            except (ValueError, TypeError):
                pass
        q = """
        select a.itemID, i.key, a.path, a.contentType, ci.collectionID,
          (select v.value from itemData d join itemDataValues v using(valueID)
             join fields f using(fieldID) where d.itemID = coalesce(a.parentItemID, a.itemID)
             and f.fieldName = 'title') as titulo
        from itemAttachments a join items i using(itemID)
        join collectionItems ci on ci.itemID = coalesce(a.parentItemID, a.itemID)
        """
        docs: dict[int, Documento] = {}
        for item_id, clave, ruta, tipo, cid, titulo in con.execute(q):
            camino = caminos.get(cid, [])
            if not camino or camino[0] != raiz or item_id in docs:
                continue
            ruta_pdf = None
            if ruta and ruta.startswith("storage:"):
                ruta_pdf = cfg.zotero / "storage" / clave / ruta.removeprefix("storage:")
            docs[item_id] = Documento(clave, (titulo or "").strip(), ruta_pdf, tipo or "", camino,
                                      posiciones.get(clave))
        if docs:
            marcas = ",".join(str(i) for i in docs)
            for (padre, clave, tipo, texto, comentario, color, etiqueta, orden,
                 fecha) in con.execute(f"""
                select n.parentItemID, i.key, n.type, n.text, n.comment, n.color, n.pageLabel,
                       n.sortIndex, i.dateAdded
                from itemAnnotations n join items i using(itemID)
                where n.parentItemID in ({marcas})"""):
                try:
                    indice = int(str(orden).split("|")[0])
                except ValueError:
                    indice = 0
                docs[padre].anotaciones.append(Anotacion(
                    clave, tipo, (texto or "").strip(), (comentario or "").strip(), color or "",
                    (etiqueta or "").strip() or str(indice + 1), indice, orden, fecha))
        for d in docs.values():
            d.anotaciones.sort(key=lambda a: a.orden)
        return list(docs.values())
    finally:
        con.close()


def fecha_anotacion(a: Anotacion) -> datetime:
    return datetime.strptime(a.fecha, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
