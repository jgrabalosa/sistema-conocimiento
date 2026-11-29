"""Configuración: rutas, topes, modelos y precios.

Se lee de `config.toml` (en la raíz del repo) o del fichero que diga la
variable de entorno ROBOT_CONOCIMIENTO_CONFIG (los tests la usan).
Las claves NUNCA van aquí: solo en variables de entorno de usuario.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parent.parent

# Variables de entorno. Solo los nombres: los valores, nunca.
ENV_CLAVE_API = "ANTHROPIC_API_KEY_CONOCIMIENTO"
ENV_TOKEN_TELEGRAM = "TELEGRAM_TOKEN_CONOCIMIENTO"
ENV_CHAT_LECTOR = "TELEGRAM_CHAT_ID"


@dataclass(frozen=True)
class Precio:
    """Dólares por millón de tokens (precio normal, sin lote)."""

    entrada: float
    salida: float
    # Haiku 5.5: por encima de este número de tokens de entrada, todo x5.
    umbral_entrada: int | None = None
    multiplicador_umbral: float = 1.0
    # Multiplicador de la lectura de caché; None = el general de [precios].
    cache_lectura: float | None = None


@dataclass(frozen=True)
class Config:
    boveda: Path
    instalacion: Path
    tope_noche_usd: float
    tope_mes_usd: float
    dia_renueva_credito: int
    modelo_prueba: str
    trabajos: dict[str, bool]
    precios: dict[str, Precio]
    busqueda_web_usd: float
    descuento_lote: float
    cache_escritura_1h: float
    cache_lectura: float
    origen: Path = field(default=RAIZ_REPO / "config.toml")
    # El config.toml entero, para las secciones de las fases 1 y siguientes.
    toml: dict = field(default_factory=dict, compare=False, hash=False)
    zotero: Path | None = None

    def sec(self, nombre: str) -> dict:
        return self.toml.get(nombre, {})

    def modelo(self, trabajo: str) -> str:
        return self.sec("modelos")[trabajo]

    # --- rutas dentro de la bóveda ---
    @property
    def dir_api(self) -> Path:
        return self.boveda / "99 Sistema" / "API"

    @property
    def pausa(self) -> Path:
        return self.dir_api / "PAUSA.md"

    @property
    def dir_registro(self) -> Path:
        return self.dir_api / "Registro"

    @property
    def consumos(self) -> Path:
        return self.dir_api / "consumos.csv"

    @property
    def estado(self) -> Path:
        return self.dir_api / "estado.json"

    # --- rutas fuera de la bóveda (no se sincronizan con Syncthing) ---
    @property
    def dir_datos(self) -> Path:
        return self.instalacion / "datos"

    @property
    def bloqueo_escritura(self) -> Path:
        return self.dir_datos / "escritura.lock"

    @property
    def bloqueo_noche(self) -> Path:
        return self.dir_datos / "noche.lock"

    @property
    def offset_bot(self) -> Path:
        return self.dir_datos / "bot_offset.txt"

    @property
    def dir_logs(self) -> Path:
        return self.instalacion / "logs"

    @property
    def dir_prompts(self) -> Path:
        return RAIZ_REPO / "prompts"

    # --- más rutas de la bóveda (fase 1) ---
    @property
    def dir_libros(self) -> Path:
        return self.boveda / "30 Conocimiento" / "Libros"

    @property
    def dir_tecnicos(self) -> Path:
        return self.dir_libros / "Técnicos"

    @property
    def dir_ideas(self) -> Path:
        return self.boveda / "30 Conocimiento" / "Ideas"

    @property
    def dir_conceptos(self) -> Path:
        return self.boveda / "30 Conocimiento" / "Conceptos"

    @property
    def dir_autores(self) -> Path:
        return self.boveda / "30 Conocimiento" / "Autores"

    @property
    def dir_papel(self) -> Path:
        """Dictados de papel que escribe Claude en el chat (no se tocan nunca)."""
        return self.boveda / "99 Sistema" / "Subrayado bruto" / "Papel"

    @property
    def repaso(self) -> Path:
        return self.dir_api / "repaso.json"

    @property
    def dir_estudio(self) -> Path:
        return self.boveda / Path(self.sec("estudio").get("carpeta", "20 Áreas/Estudio"))

    @property
    def copia_zotero(self) -> Path:
        return self.dir_datos / "zotero"

    @property
    def estado_bot(self) -> Path:
        return self.dir_datos / "bot.json"


def cargar(ruta: Path | None = None) -> Config:
    if ruta is None:
        ruta = Path(os.environ.get("ROBOT_CONOCIMIENTO_CONFIG", RAIZ_REPO / "config.toml"))
    with open(ruta, "rb") as f:
        d = tomllib.load(f)

    precios = {
        modelo: Precio(
            entrada=p["entrada"],
            salida=p["salida"],
            umbral_entrada=p.get("umbral_entrada"),
            multiplicador_umbral=p.get("multiplicador_umbral", 1.0),
            cache_lectura=p.get("cache_lectura"),
        )
        for modelo, p in d["precios"]["modelos"].items()
    }
    instalacion = d["rutas"].get("instalacion") or str(RAIZ_REPO)
    return Config(
        boveda=Path(d["rutas"]["boveda"]),
        instalacion=Path(instalacion),
        tope_noche_usd=float(d["topes"]["noche_usd"]),
        tope_mes_usd=float(d["topes"]["mes_usd"]),
        dia_renueva_credito=int(d["topes"]["dia_renueva_credito"]),
        modelo_prueba=d["modelos"]["prueba"],
        trabajos={k: bool(v) for k, v in d["trabajos"].items()},
        precios=precios,
        busqueda_web_usd=float(d["precios"]["busqueda_web_usd"]),
        descuento_lote=float(d["precios"]["descuento_lote"]),
        cache_escritura_1h=float(d["precios"]["cache_escritura_1h"]),
        cache_lectura=float(d["precios"]["cache_lectura"]),
        origen=Path(ruta),
        toml=d,
        zotero=Path(d["rutas"]["zotero"]) if d["rutas"].get("zotero") else None,
    )
