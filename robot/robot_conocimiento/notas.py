"""Leer y escribir notas de Obsidian sin romperlas.

- Las propiedades (YAML) se leen con PyYAML y se cambian **línea a línea**, para no
  reformatear lo que el lector escribió a mano.
- Antes de escribir en una nota que ya existe se mira que no haya cambiado desde que se
  leyó ni en los últimos 15 minutos (para no pisar al lector ni crear conflictos de Syncthing).
- Escritura atómica (temporal + reemplazo), siempre en UTF-8 sin BOM y con saltos LF.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

MINUTOS_SIN_TOCAR = 15
# Windows no admite : ? * " < > | / \ ; Obsidian rompe los enlaces con # ^ [ ]
PROHIBIDOS = re.compile(r'[:?*"<>|/\\#^\[\]]')


@dataclass
class Nota:
    ruta: Path
    props: dict[str, Any]
    cuerpo: str
    texto: str
    mtime: float


def separar(texto: str) -> tuple[dict[str, Any], str, str]:
    """(propiedades, cuerpo, bloque YAML en bruto). Sin propiedades: ({}, texto, "")."""
    if not texto.startswith("---"):
        return {}, texto, ""
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", texto, re.S)
    if not m:
        return {}, texto, ""
    bruto = m.group(1)
    try:
        props = yaml.safe_load(bruto) or {}
    except yaml.YAMLError:
        props = {}
    if not isinstance(props, dict):
        props = {}
    return props, texto[m.end():], bruto


def leer(ruta: Path) -> Nota:
    texto = ruta.read_text(encoding="utf-8-sig")
    props, cuerpo, _ = separar(texto)
    return Nota(ruta, props, cuerpo, texto, ruta.stat().st_mtime)


def _valor(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    if s == "" or re.search(r'[:#\[\]{}&*!|>\'"%@`,]', s) or s.strip() != s or s.lower() in (
            "true", "false", "null", "yes", "no") or re.fullmatch(r"[\d.\-]+", s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def yaml_propiedad(clave: str, v: Any) -> str:
    """Una propiedad en el estilo de Obsidian (listas en bloque)."""
    if isinstance(v, (list, tuple)):
        if not v:
            return f"{clave}: []"
        return f"{clave}:\n" + "\n".join(f"  - {_valor(x)}" for x in v)
    texto = _valor(v)
    return f"{clave}:" + (f" {texto}" if texto else "")


def frontmatter(props: dict[str, Any]) -> str:
    return "---\n" + "\n".join(yaml_propiedad(k, v) for k, v in props.items()) + "\n---\n"


def poner_props(texto: str, cambios: dict[str, Any]) -> str:
    """Cambia o añade propiedades sin tocar el resto del bloque YAML."""
    if not texto.startswith("---"):
        return frontmatter(cambios) + texto
    m = re.match(r"^---\r?\n(.*?)\r?\n---", texto, re.S)
    if not m:
        return texto
    lineas = m.group(1).split("\n")
    for clave, v in cambios.items():
        nueva = yaml_propiedad(clave, v).split("\n")
        inicio = next((i for i, l in enumerate(lineas) if re.match(rf"^{re.escape(clave)}\s*:", l)), None)
        if inicio is None:
            lineas.extend(nueva)
            continue
        fin = inicio + 1
        while fin < len(lineas) and (lineas[fin].startswith("  ") or lineas[fin].startswith("- ")):
            fin += 1
        lineas[inicio:fin] = nueva
    return "---\n" + "\n".join(lineas) + "\n---" + texto[m.end():]


def nombre_fichero(titulo: str, largo: int = 120) -> str:
    t = PROHIBIDOS.sub("", titulo).strip().rstrip(".")
    t = re.sub(r"\s+", " ", t)
    return t[:largo].strip()


# Notas que ha escrito este mismo proceso (ruta → mtime): para ellas no cuenta la regla de los
# 15 minutos (si no, dos capítulos del mismo libro no se podrían escribir en la misma pasada).
_PROPIAS: dict[str, float] = {}


class Pisaria(Exception):
    """La nota cambió hace poco o desde que se leyó: se deja para la noche siguiente."""


def puede_tocar(ruta: Path, mtime_leido: float | None = None, ahora: float | None = None) -> bool:
    if not ruta.exists():
        return True
    m = ruta.stat().st_mtime
    if mtime_leido is not None and abs(m - mtime_leido) > 1e-6:
        return False
    if abs(_PROPIAS.get(str(ruta), -1) - m) < 1e-6:
        return True
    return (ahora or time.time()) - m >= MINUTOS_SIN_TOCAR * 60


def escribir(ruta: Path, texto: str, mtime_leido: float | None = None, nueva: bool = False,
             ahora: float | None = None) -> None:
    """Escribe una nota. `nueva=True`: falla si ya existe (nunca se pisa una nota)."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if nueva and ruta.exists():
        raise FileExistsError(str(ruta))
    if not nueva and ruta.exists() and not puede_tocar(ruta, mtime_leido, ahora):
        raise Pisaria(str(ruta))
    tmp = ruta.with_name(ruta.name + ".tmp-robot")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)
    _PROPIAS[str(ruta)] = ruta.stat().st_mtime


def enlace(nombre: str) -> str:
    return f"[[{nombre}]]"


def quitar_enlace(v: Any) -> str:
    """'[[Nombre]]' o '[[Nombre|alias]]' → 'Nombre'."""
    s = str(v or "").strip()
    m = re.match(r"^\[\[([^\]|#]+)", s)
    return m.group(1).strip() if m else s
