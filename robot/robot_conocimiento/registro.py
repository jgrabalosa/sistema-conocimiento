"""`99 Sistema/API/Registro/AAAA-MM-DD.md`: lo que pasó cada noche."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


def ahora() -> datetime:
    """Hora local del PC."""
    return datetime.now().astimezone()


def apuntar(dir_registro: Path, texto: str, cuando: datetime | None = None) -> Path:
    """Añade una línea con la hora al registro del día. Nunca borra nada."""
    cuando = cuando or ahora()
    dir_registro.mkdir(parents=True, exist_ok=True)
    ruta = dir_registro / f"{cuando:%Y-%m-%d}.md"
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="\n") as f:
        if nuevo:
            f.write(f"# Registro del robot de conocimiento — {cuando:%Y-%m-%d}\n\n")
        f.write(f"- {cuando:%H:%M} {texto}\n")
    return ruta
