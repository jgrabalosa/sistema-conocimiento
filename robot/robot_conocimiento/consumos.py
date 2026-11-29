"""Coste de cada petición y `99 Sistema/API/consumos.csv`.

El gasto real es el de la Console por clave; este CSV sirve para saber dónde va
y para que el script respete los topes de la noche y del mes.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .config import Config

COLUMNAS = [
    "fecha",
    "trabajo",
    "modelo",
    "lote",
    "entrada",
    "cache_escritura",
    "cache_lectura",
    "salida",
    "busquedas",
    "coste_usd",
    "version_prompt",
    "id",
]


@dataclass
class Uso:
    entrada: int = 0  # tokens de entrada sin caché
    cache_escritura: int = 0  # escritos en la caché de 1 hora
    cache_lectura: int = 0
    salida: int = 0  # incluye el razonamiento
    busquedas: int = 0


def coste(cfg: Config, modelo: str, uso: Uso, lote: bool = False) -> float:
    """Dólares de una petición, con los precios de config.toml."""
    p = cfg.precios[modelo]
    entrada_total = uso.entrada + uso.cache_escritura + uso.cache_lectura
    mult = 1.0
    if p.umbral_entrada is not None and entrada_total > p.umbral_entrada:
        mult = p.multiplicador_umbral
    lectura = p.cache_lectura if p.cache_lectura is not None else cfg.cache_lectura
    tokens = (
        uso.entrada * p.entrada
        + uso.cache_escritura * p.entrada * cfg.cache_escritura_1h
        + uso.cache_lectura * p.entrada * lectura
        + uso.salida * p.salida
    ) * mult / 1_000_000
    if lote:
        tokens *= cfg.descuento_lote
    # Las búsquedas cuestan lo mismo con lote o sin él.
    return tokens + uso.busquedas * cfg.busqueda_web_usd


def uso_de_respuesta(usage) -> Uso:
    """Convierte el `usage` de la API en un Uso."""
    stu = getattr(usage, "server_tool_use", None)
    return Uso(
        entrada=getattr(usage, "input_tokens", 0) or 0,
        cache_escritura=getattr(usage, "cache_creation_input_tokens", 0) or 0,
        cache_lectura=getattr(usage, "cache_read_input_tokens", 0) or 0,
        salida=getattr(usage, "output_tokens", 0) or 0,
        busquedas=(getattr(stu, "web_search_requests", 0) or 0) if stu else 0,
    )


def apuntar(
    cfg: Config,
    *,
    trabajo: str,
    modelo: str,
    uso: Uso,
    lote: bool,
    version_prompt: str = "",
    id_peticion: str = "",
    cuando: datetime | None = None,
) -> float:
    """Añade una fila a consumos.csv y devuelve el coste."""
    cuando = cuando or datetime.now().astimezone()
    importe = coste(cfg, modelo, uso, lote)
    ruta = cfg.consumos
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        if nuevo:
            w.writeheader()
        fila = {
            "fecha": cuando.isoformat(timespec="seconds"),
            "trabajo": trabajo,
            "modelo": modelo,
            "lote": "sí" if lote else "no",
            **asdict(uso),
            "coste_usd": f"{importe:.6f}",
            "version_prompt": version_prompt,
            "id": id_peticion,
        }
        w.writerow(fila)
    return importe


def _filas(cfg: Config):
    if not cfg.consumos.exists():
        return
    with open(cfg.consumos, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def gastado_mes(cfg: Config, hoy: datetime | None = None) -> float:
    """Lo gastado en el mes en curso, según consumos.csv.

    El límite de la Console se renueva el día 1 en UTC: se cuenta en UTC.
    """
    hoy_utc = (hoy or datetime.now().astimezone()).astimezone(timezone.utc)
    total = 0.0
    for fila in _filas(cfg):
        f = datetime.fromisoformat(fila["fecha"]).astimezone(timezone.utc)
        if (f.year, f.month) == (hoy_utc.year, hoy_utc.month):
            total += float(fila["coste_usd"])
    return total


def gastado_desde(cfg: Config, desde: datetime) -> float:
    total = 0.0
    for fila in _filas(cfg):
        if datetime.fromisoformat(fila["fecha"]) >= desde:
            total += float(fila["coste_usd"])
    return total


def cabe(cfg: Config, estimado: float, gastado_noche: float, sin_tope_noche: bool = False,
         hoy: datetime | None = None) -> bool:
    """¿Cabe un gasto estimado dentro de los topes?

    `sin_tope_noche` es para la puesta al día tras quedarse sin API:
    ahí no manda el tope de la noche, pero el del mes sí.
    """
    if gastado_mes(cfg, hoy) + estimado > cfg.tope_mes_usd:
        return False
    if not sin_tope_noche and gastado_noche + estimado > cfg.tope_noche_usd:
        return False
    return True
