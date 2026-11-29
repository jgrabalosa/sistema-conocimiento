"""Uso: python -m robot_conocimiento <orden> [--simular]

Órdenes:
  noche               la pasada de la noche (la lanza la tarea «Conocimiento API»)
  bot                 el bot de Telegram (lo lanza la tarea «Conocimiento Telegram»)
  estado              cómo está el robot
  prueba-api          la prueba mínima: ¿hay API? (Haiku, una fracción de céntimo)
  probar-telegram     manda un mensaje de prueba al lector
  probar-acumulando   entra en el modo «acumulando» a propósito, para probar el aviso
                      y que la siguiente `noche` salga de él con la prueba mínima

--simular: prepara y cuenta, pero no manda nada a la API, no escribe en la
bóveda ni avisa por Telegram.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from datetime import datetime

from . import acumulando, api, bot, config, estado as est, noche
from .bloqueo import Bloqueo
from .salida import Salida


def _log_sin_consola(cfg: config.Config) -> None:
    """Con pythonw (las tareas programadas) no hay consola: lo que se imprime va a logs/."""
    if sys.stdout is None or sys.stderr is None:
        cfg.dir_logs.mkdir(parents=True, exist_ok=True)
        f = open(cfg.dir_logs / f"robot-{datetime.now():%Y-%m}.log", "a", encoding="utf-8",
                 buffering=1)
        sys.stdout = sys.stderr = f


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="robot_conocimiento", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("orden", choices=["noche", "bot", "estado", "prueba-api", "probar-telegram",
                                     "probar-acumulando"])
    p.add_argument("--simular", action="store_true")
    args = p.parse_args(argv)

    cfg = config.cargar()
    _log_sin_consola(cfg)
    print(f"--- {datetime.now().astimezone():%Y-%m-%d %H:%M:%S} {args.orden}"
          f"{' --simular' if args.simular else ''}")
    try:
        return _ejecutar(cfg, args.orden, args.simular)
    except Exception:  # noqa: BLE001 - cualquier error queda escrito
        traceback.print_exc()
        return 1


def _ejecutar(cfg: config.Config, orden: str, simular: bool) -> int:
    if orden == "noche":
        return noche.ejecutar(cfg, simular=simular)
    if orden == "bot":
        return bot.ejecutar(cfg)
    if orden == "estado":
        print(noche.resumen(cfg))
        return 0
    if orden == "prueba-api":
        resultado, importe = api.prueba_minima(cfg, simular=simular)
        print(f"Resultado: {resultado.tipo.value} — {resultado.texto()}")
        if not simular and resultado.tipo == api.Tipo.BIEN:
            print(f"Coste: {importe:.6f} $ (apuntado en consumos.csv)")
        return 0 if resultado.tipo == api.Tipo.BIEN else 2
    if orden == "probar-telegram":
        texto = "Hola: el robot de conocimiento llega a Telegram."
        if simular:
            print(f"[simular] Telegram: {texto}")
            return 0
        # Sin pasar por Salida: aquí un fallo tiene que verse, no quedarse en el registro.
        from .telegram import Telegram

        try:
            Telegram.desde_entorno().enviar(texto)
        except Exception as e:  # noqa: BLE001
            print(f"NO mandado: {e}")
            return 2
        print("Mandado.")
        return 0
    if orden == "probar-acumulando":
        e = est.cargar(cfg.estado)
        if e.get("acumulando"):
            print("Ya está en modo «acumulando».")
            return 0
        falso = api.Resultado(api.Tipo.SIN_API, mensaje="prueba a propósito (probar-acumulando)")
        salida = Salida(cfg, simular=simular)
        acumulando.entrar(cfg, e, falso, salida)
        # Para que la siguiente `noche` haga la prueba mínima hoy mismo.
        e["acumulando"]["ultima_prueba"] = None
        if not simular:
            with Bloqueo(cfg.bloqueo_escritura, espera=60):
                est.guardar(cfg.estado, e)
        print("Simulado: no se ha guardado nada." if simular else
              "En modo «acumulando». Lanza `noche` para que la prueba mínima lo saque.")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
