"""`99 Sistema/API/estado.json`: lo que el script recuerda entre noches.

Solo lo escribe el script. Se escribe de forma atómica
(fichero temporal + reemplazo) para que un corte no lo deje a medias.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

VACIO: dict[str, Any] = {
    "version": 1,
    # Lotes mandados y aún sin recoger (fase 1).
    "lotes": [],
    # Fecha del último mantenimiento (fase 2).
    "ultimo_mantenimiento": None,
    # Modo «acumulando»: None o {desde, motivo, detalle, ultima_prueba, vuelve}.
    "acumulando": None,
    # Ideas de píldoras descartadas (fase 3).
    "pildoras_descartadas": [],
    # Para no repetir la misma línea del registro varias veces el mismo día.
    "ultimo_sin_trabajo": None,
    # Por libro: anotaciones y dictados ya escritos, lo que va en un lote, mapa (fase 1).
    "libros": {},
    # estudio: anotaciones con tarjeta y las que van en un lote.
    "estudio": {"vistas": [], "en_vuelo": []},
    # Resultados de la API guardados en datos/resultados y aún sin escribir en la bóveda.
    "por_aplicar": [],
    # Lo que el bot manda al lector por la mañana.
    "aviso": [],
    # Peticiones de prueba (test) en un lote: ids de items.
    "test_en_vuelo": [],
    # Resúmenes de estudio en un lote.
    "resumen_en_vuelo": [],
}


def cargar(ruta: Path) -> dict[str, Any]:
    if not ruta.exists():
        return json.loads(json.dumps(VACIO))
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    for clave, valor in VACIO.items():
        datos.setdefault(clave, json.loads(json.dumps(valor)))
    return datos


def guardar(ruta: Path, datos: dict[str, Any]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)


# ---------- los avisos de la mañana (datos/avisos.json, fuera de la bóveda) ----------
# El script los añade; el bot los manda y los vacía. Siempre con el bloqueo de escritura.

def _ruta_avisos(cfg) -> Path:
    return cfg.dir_datos / "avisos.json"


def añadir_avisos(cfg, textos: list[str]) -> None:
    ruta = _ruta_avisos(cfg)
    actuales = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    actuales.extend(t for t in textos if t)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    guardar(ruta, actuales)


def sacar_avisos(cfg) -> list[str]:
    ruta = _ruta_avisos(cfg)
    if not ruta.exists():
        return []
    actuales = json.loads(ruta.read_text(encoding="utf-8"))
    guardar(ruta, [])
    return actuales


# ---------- cola compartida entre el script y el bot (datos/<nombre>.json) ----------
# generacion.json: capítulos escritos por los que el bot pregunta «¿cuál es la idea?».
# frases.json: lo que contestó el lector, que el script escribe en la ficha («*Tu idea:*»).

def _ruta(cfg, nombre: str) -> Path:
    return cfg.dir_datos / f"{nombre}.json"


def añadir_cola(cfg, nombre: str, elementos: list) -> None:
    ruta = _ruta(cfg, nombre)
    actuales = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    actuales.extend(e for e in elementos if e)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    guardar(ruta, actuales)


def leer_cola(cfg, nombre: str) -> list:
    ruta = _ruta(cfg, nombre)
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []


def poner_cola(cfg, nombre: str, elementos: list) -> None:
    ruta = _ruta(cfg, nombre)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    guardar(ruta, elementos)
