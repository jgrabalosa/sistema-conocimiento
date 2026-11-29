"""La API de Anthropic: el cliente, la prueba mínima y cómo se clasifican los errores.

Comprobado en la documentación oficial:
- límite de gasto del espacio de trabajo (el de 30 $): 400 `invalid_request_error`,
  sin código propio;
- tope mensual del nivel de uso: 429 `rate_limit_error` con
  `error.details.error_code = enforced_spend_limit_reached`;
- problemas de facturación: 402 `billing_error`;
- la documentación no dice qué devuelve el crédito agotado.

Como el 400 del límite no se distingue de una petición mal hecha, la regla es:
**si una petición de verdad falla con 400 o 402, se hace la prueba mínima**, una
petición de Haiku que sabemos que está bien. Si también falla, no hay API
(modo «acumulando»). Si va bien, el fallo era de esa petición. La documentación
pide no decidir por el texto del mensaje: el texto solo se enseña al lector.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum

import anthropic

from . import consumos
from .config import ENV_CLAVE_API, Config


class Tipo(str, Enum):
    BIEN = "bien"
    SIN_API = "sin_api"  # límite de gasto o sin saldo → modo «acumulando»
    PASAJERO = "pasajero"  # se reintenta en la siguiente pasada
    REVISAR = "revisar"  # 400 en una petición de verdad: hay que hacer la prueba mínima
    FALLO = "fallo"  # de verdad: clave mal, permiso, petición rota


# Códigos que significan «sin dinero o en un límite de gasto», sea cual sea el estado HTTP.
CODIGOS_SIN_API = {
    "enforced_spend_limit_reached",
    "contract_spend_limit_reached",
    "linked_organization_spend_limit_reached",
    "organization_on_hold",
}


@dataclass
class Resultado:
    tipo: Tipo
    estado_http: int | None = None
    tipo_error: str | None = None
    codigo: str | None = None
    mensaje: str = ""

    def texto(self) -> str:
        partes = [p for p in (str(self.estado_http or ""), self.tipo_error, self.codigo) if p]
        base = " ".join(partes) or self.tipo.value
        return f"{base}: {self.mensaje}" if self.mensaje else base


def clasificar(estado_http: int | None, tipo_error: str | None, codigo: str | None,
               mensaje: str = "", es_prueba: bool = False) -> Resultado:
    """Decide qué hacer con un error. `es_prueba`: viene de la prueba mínima."""
    r = Resultado(Tipo.FALLO, estado_http, tipo_error, codigo, mensaje or "")
    if codigo in CODIGOS_SIN_API or estado_http == 402 or tipo_error == "billing_error":
        r.tipo = Tipo.SIN_API
    elif estado_http in (401, 403) or tipo_error in ("authentication_error", "permission_error"):
        r.tipo = Tipo.FALLO
    elif estado_http == 429 or tipo_error in ("rate_limit_error", "overloaded_error", "api_error",
                                               "timeout_error"):
        r.tipo = Tipo.PASAJERO
    elif estado_http is not None and estado_http >= 500:
        r.tipo = Tipo.PASAJERO
    elif estado_http == 400 or tipo_error == "invalid_request_error":
        # La prueba mínima está bien hecha: si da 400, es el límite o el saldo.
        r.tipo = Tipo.SIN_API if es_prueba else Tipo.REVISAR
    return r


def clasificar_excepcion(e: Exception, es_prueba: bool = False) -> Resultado:
    if isinstance(e, anthropic.APIStatusError):
        return clasificar(e.status_code, getattr(e, "type", None), getattr(e, "error_code", None),
                          getattr(e, "api_message", None) or str(e), es_prueba)
    if isinstance(e, (anthropic.APIConnectionError, anthropic.APITimeoutError)):
        return Resultado(Tipo.PASAJERO, mensaje=f"sin conexión con la API ({type(e).__name__})")
    return Resultado(Tipo.FALLO, mensaje=f"{type(e).__name__}: {e}")


def clasificar_error_lote(error: dict | object, es_prueba: bool = False) -> Resultado:
    """Para una petición `errored` de un lote: el tipo está en result.error.error.type."""
    def coger(obj, *ruta):
        for clave in ruta:
            if obj is None:
                return None
            obj = obj.get(clave) if isinstance(obj, dict) else getattr(obj, clave, None)
        return obj

    tipo = coger(error, "error", "type")
    codigo = coger(error, "error", "details", "error_code")
    mensaje = coger(error, "error", "message") or ""
    estados = {"invalid_request_error": 400, "authentication_error": 401, "billing_error": 402,
               "permission_error": 403, "rate_limit_error": 429, "api_error": 500,
               "overloaded_error": 529}
    return clasificar(estados.get(tipo), tipo, codigo, mensaje, es_prueba)


def cliente() -> anthropic.Anthropic:
    clave = os.environ.get(ENV_CLAVE_API)
    if not clave:
        raise RuntimeError(f"Falta la variable de entorno {ENV_CLAVE_API} (abre una terminal nueva "
                           "si acabas de crearla).")
    # max_retries=0: los reintentos los decide el script (una vez, en la siguiente pasada).
    return anthropic.Anthropic(api_key=clave, max_retries=0, timeout=60)


def peticion_prueba(cfg: Config) -> dict:
    """La petición mínima de Haiku: unos pocos tokens, una fracción de céntimo."""
    return {
        "model": cfg.modelo_prueba,
        "max_tokens": 8,
        "thinking": {"type": "disabled"},
        "output_config": {"effort": "low"},
        "messages": [{"role": "user", "content": "Responde solo: ok"}],
    }


def prueba_minima(cfg: Config, cli: anthropic.Anthropic | None = None,
                  simular: bool = False) -> tuple[Resultado, float]:
    """¿Hay API? Devuelve (resultado, coste). Con simular, solo cuenta los tokens."""
    peticion = peticion_prueba(cfg)
    try:
        cli = cli or cliente()
        if simular:
            conteo = cli.messages.count_tokens(
                model=peticion["model"], messages=peticion["messages"])
            estimado = consumos.coste(cfg, peticion["model"],
                                      consumos.Uso(entrada=conteo.input_tokens,
                                                   salida=peticion["max_tokens"]))
            return Resultado(Tipo.BIEN, mensaje=f"simulado: {conteo.input_tokens} tokens de "
                                                f"entrada, ~{estimado:.6f} $"), 0.0
        resp = cli.messages.create(**peticion)
    except Exception as e:  # noqa: BLE001 - se clasifica todo
        return clasificar_excepcion(e, es_prueba=True), 0.0
    importe = consumos.apuntar(cfg, trabajo="prueba", modelo=peticion["model"],
                               uso=consumos.uso_de_respuesta(resp.usage), lote=False,
                               id_peticion=getattr(resp, "id", ""))
    return Resultado(Tipo.BIEN), importe
