"""El modo «acumulando».

Sin saldo o en el límite del mes: no se pierde nada, porque el trabajo pendiente
vive en la bóveda. Un solo aviso al entrar; cada noche, una sola prueba mínima;
cuando vuelve la API, aviso y puesta al día de golpe (la puesta al día llega
con los trabajos, a partir de la fase 1).
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from . import api, registro
from .config import Config
from .salida import Salida


def _motivo(resultado: api.Resultado) -> str:
    """Solo para el texto del aviso: el script no decide nada por el mensaje."""
    m = (resultado.mensaje or "").lower()
    if resultado.codigo in ("enforced_spend_limit_reached", "contract_spend_limit_reached"):
        return "límite de gasto"
    if "credit" in m or "balance" in m or "saldo" in m:
        return "sin saldo"
    if "limit" in m or "límite" in m:
        return "límite de gasto"
    return "límite del mes o sin saldo"


def cuando_vuelve(motivo: str, cfg: Config, hoy: datetime | None = None) -> str:
    hoy = hoy or datetime.now().astimezone()
    hoy_utc = hoy.astimezone(timezone.utc)
    mes = date(hoy_utc.year + (hoy_utc.month == 12), hoy_utc.month % 12 + 1, 1)
    dia = cfg.dia_renueva_credito
    credito = date(hoy.year, hoy.month, dia)
    if hoy.date() >= credito:
        credito = date(hoy.year + (hoy.month == 12), hoy.month % 12 + 1, dia)
    if motivo == "límite de gasto":
        return f"el {mes:%d-%m} (el límite se renueva el día 1)"
    if motivo == "sin saldo":
        return f"el {credito:%d-%m} (el crédito se renueva el día {dia})"
    return f"el {mes:%d-%m} si es el límite, o el {credito:%d-%m} si es el saldo"


def resumen_pendiente(cfg: Config) -> str:
    """Lo que hay esperando en la bóveda. Crece con cada fase."""
    partes = []
    cola = cfg.dir_api / "Cola.md"
    if cola.exists():
        en_pendiente, n = False, 0
        for linea in cola.read_text(encoding="utf-8").splitlines():
            if linea.startswith("## "):
                en_pendiente = linea.strip() == "## Pendiente"
            elif en_pendiente and linea.startswith("- "):
                n += 1
        if n:
            partes.append(f"{n} capítulo{'s' if n != 1 else ''}")
    return ", ".join(partes) if partes else "nada todavía"


def entrar(cfg: Config, estado: dict[str, Any], resultado: api.Resultado, salida: Salida,
           cuando: datetime | None = None) -> None:
    """Entra en el modo. Si ya estaba, no vuelve a avisar."""
    if estado.get("acumulando"):
        return
    cuando = cuando or registro.ahora()
    motivo = _motivo(resultado)
    vuelve = cuando_vuelve(motivo, cfg, cuando)
    estado["acumulando"] = {
        "desde": cuando.isoformat(timespec="seconds"),
        "motivo": motivo,
        "detalle": resultado.texto(),
        "ultima_prueba": cuando.date().isoformat(),
        "vuelve": vuelve,
    }
    pendiente = resumen_pendiente(cfg)
    salida.apuntar(f"**Sin API** ({motivo}): {resultado.texto()}. "
                   f"Modo «acumulando». Debería volver {vuelve}.", cuando)
    salida.avisar(f"Sin API ({motivo}). Voy acumulando: {pendiente}.\nDebería volver {vuelve}.\n"
           f"Detalle: {resultado.texto()}")


def noche(cfg: Config, estado: dict[str, Any], salida: Salida, cli=None,
          cuando: datetime | None = None) -> bool:
    """Una pasada en modo «acumulando». Devuelve True si la API ha vuelto.

    Una sola prueba por noche: si ya se hizo hoy, no se repite (la tarea corre
    a las 22:30, a las 23:30 y al encender el PC).
    """
    acu = estado.get("acumulando")
    if not acu:
        return True
    cuando = cuando or registro.ahora()
    hoy = cuando.date().isoformat()
    if acu.get("ultima_prueba") == hoy:
        return False
    if salida.simular:
        salida.apuntar("En modo «acumulando»: esta noche tocaría la prueba mínima "
                       "(no se manda).", cuando)
        return False
    resultado, importe = api.prueba_minima(cfg, cli=cli)
    acu["ultima_prueba"] = hoy
    if resultado.tipo == api.Tipo.BIEN:
        desde = acu.get("desde", "?")
        estado["acumulando"] = None
        pendiente = resumen_pendiente(cfg)
        salida.apuntar(f"**API de vuelta** (sin API desde {desde}). "
                       f"Prueba mínima: {importe:.6f} $. Pendiente: {pendiente}.", cuando)
        salida.avisar(f"API de vuelta. Puesta al día: {pendiente}.")
        return True
    salida.apuntar(f"Sigue sin API ({resultado.texto()}). Acumulado: "
                   f"{resumen_pendiente(cfg)}.", cuando)
    return False
