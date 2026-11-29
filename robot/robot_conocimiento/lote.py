"""La API por lotes: estimar, mandar y recoger.

- **Estimar** (gratis): el conteo de tokens de la API, sin la búsqueda web (no la admite):
  se suman las búsquedas al máximo y `tokens_resultados` por petición con búsqueda, y una
  salida típica por trabajo. Con los topes de la noche y del mes.
- **Mandar**: un solo lote por noche. Lo que no cabe espera a la noche siguiente.
- **Recoger**: cada resultado bueno se guarda tal cual en `datos/resultados/` y pasa a
  «por aplicar». Aplicarlo es otro paso (así, si una nota está ocupada, el resultado no se
  pierde ni se vuelve a pagar).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from . import api, consumos, peticiones
from .config import Config
from .peticiones import Peticion

# Salida típica por trabajo (tokens, razonamiento incluido), para estimar antes de mandar.
SALIDA_TIPICA = {"capitulo": 12000, "ficha": 1500, "mapa": 3000, "test": 3000, "estudio": 3000,
                 "resumen": 10000, "examen": 6000,
                 "mantenimiento": 6000, "que_dice": 4000}


@dataclass
class Envio:
    mandadas: list[Peticion] = field(default_factory=list)
    esperan: list[Peticion] = field(default_factory=list)
    estimado: float = 0.0
    lote_id: str = ""
    error: api.Resultado | None = None


def estimar(cfg: Config, p: Peticion, cli=None) -> float:
    params = p.params
    entrada = None
    if cli is not None:
        try:
            conteo = cli.messages.count_tokens(model=params["model"], system=params.get("system"),
                                               messages=params["messages"])
            entrada = conteo.input_tokens
        except Exception:  # noqa: BLE001 - si el conteo falla, se estima por caracteres
            entrada = None
    if entrada is None:
        texto = json.dumps(params.get("system"), ensure_ascii=False) + json.dumps(params["messages"], ensure_ascii=False)
        entrada = int(len(texto) / 3.2)
    if p.busquedas_max:
        entrada += int(cfg.sec("busqueda").get("tokens_resultados", 15000))
    uso = consumos.Uso(entrada=entrada, salida=SALIDA_TIPICA.get(p.trabajo, 4000), busquedas=p.busquedas_max)
    return consumos.coste(cfg, params["model"], uso, lote=True)


def mandar(cfg: Config, lista: list[Peticion], gastado_noche: float, sin_tope_noche: bool = False,
           simular: bool = False, cli=None) -> Envio:
    envio = Envio()
    if not lista:
        return envio
    for p in lista:
        coste = estimar(cfg, p, cli)
        if consumos.cabe(cfg, envio.estimado + coste, gastado_noche, sin_tope_noche):
            envio.mandadas.append(p)
            envio.estimado += coste
        else:
            envio.esperan.append(p)
    if simular or not envio.mandadas:
        return envio
    try:
        cli = cli or api.cliente()
        lote = cli.messages.batches.create(requests=[{"custom_id": p.custom_id, "params": p.params}
                                                     for p in envio.mandadas])
        envio.lote_id = lote.id
    except Exception as e:  # noqa: BLE001
        envio.error = api.clasificar_excepcion(e)
        envio.esperan = envio.mandadas + envio.esperan
        envio.mandadas = []
    return envio


def registrar(estado: dict[str, Any], envio: Envio, cuando: datetime) -> None:
    estado.setdefault("lotes", []).append({
        "id": envio.lote_id,
        "creado": cuando.isoformat(timespec="seconds"),
        "estimado": round(envio.estimado, 4),
        "peticiones": {p.custom_id: {"trabajo": p.trabajo, "meta": p.meta, "modelo": p.params["model"],
                                     "version": p.version} for p in envio.mandadas},
    })


@dataclass
class Recogida:
    buenos: list[tuple[str, dict[str, Any], dict[str, Any]]] = field(default_factory=list)  # (cid, info, json)
    fallidos: list[tuple[str, dict[str, Any], api.Resultado]] = field(default_factory=list)
    terminados: list[str] = field(default_factory=list)
    gasto: float = 0.0


def recoger(cfg: Config, estado: dict[str, Any], cli=None, cuando: datetime | None = None) -> Recogida:
    """Recoge los lotes terminados. Los que siguen en marcha se quedan para la siguiente pasada."""
    rec = Recogida()
    if not estado.get("lotes"):
        return rec
    cli = cli or api.cliente()
    for lote in list(estado["lotes"]):
        try:
            info = cli.messages.batches.retrieve(lote["id"])
        except Exception as e:  # noqa: BLE001
            r = api.clasificar_excepcion(e)
            if r.tipo == api.Tipo.FALLO and "not_found" in (r.tipo_error or ""):
                rec.terminados.append(lote["id"])
            continue
        if getattr(info, "processing_status", "") != "ended":
            continue
        vistos = set()
        for item in cli.messages.batches.results(lote["id"]):
            cid = item.custom_id
            vistos.add(cid)
            datos = lote["peticiones"].get(cid)
            if datos is None:
                continue
            resultado = item.result
            tipo = getattr(resultado, "type", "")
            if tipo == "succeeded":
                msg = resultado.message
                importe = consumos.apuntar(cfg, trabajo=datos["trabajo"], modelo=datos["modelo"],
                                           uso=consumos.uso_de_respuesta(msg.usage), lote=True,
                                           version_prompt=datos.get("version", ""), id_peticion=cid,
                                           cuando=cuando)
                rec.gasto += importe
                try:
                    js = peticiones.json_de_respuesta(msg)
                    peticiones.validar(js, peticiones.ESQUEMAS[datos["trabajo"]])
                    rec.buenos.append((cid, datos, js))
                except (ValueError, json.JSONDecodeError) as e:
                    rec.fallidos.append((cid, datos, api.Resultado(api.Tipo.FALLO, mensaje=f"JSON inválido: {e}")))
            elif tipo == "errored":
                rec.fallidos.append((cid, datos, api.clasificar_error_lote(getattr(resultado, "error", None))))
            else:  # expired · canceled
                rec.fallidos.append((cid, datos, api.Resultado(api.Tipo.PASAJERO, mensaje=f"petición {tipo}")))
        for cid, datos in lote["peticiones"].items():
            if cid not in vistos:
                rec.fallidos.append((cid, datos, api.Resultado(api.Tipo.PASAJERO, mensaje="sin resultado")))
        rec.terminados.append(lote["id"])
    estado["lotes"] = [l for l in estado["lotes"] if l["id"] not in rec.terminados]
    return rec
