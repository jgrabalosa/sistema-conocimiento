from datetime import datetime

import anthropic
import httpx
import pytest

from robot_conocimiento import acumulando, api, consumos, estado, noche
from robot_conocimiento.api import Tipo
from robot_conocimiento.salida import Salida

T = datetime(2026, 11, 28, 22, 30).astimezone()


def error_api(estado_http, tipo, codigo=None, mensaje="m"):
    cuerpo = {"type": "error", "error": {"type": tipo, "message": mensaje}}
    if codigo:
        cuerpo["error"]["details"] = {"error_code": codigo}
    resp = httpx.Response(estado_http, json=cuerpo,
                          request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
    cliente = anthropic.Anthropic(api_key="x")
    return cliente._make_status_error(mensaje, body=cuerpo, response=resp)


@pytest.mark.parametrize("estado_http,tipo,codigo,es_prueba,esperado", [
    (400, "invalid_request_error", None, True, Tipo.SIN_API),     # límite del espacio de trabajo
    (400, "invalid_request_error", None, False, Tipo.REVISAR),    # ¿mal hecha o límite? → prueba
    (402, "billing_error", None, False, Tipo.SIN_API),
    (429, "rate_limit_error", "enforced_spend_limit_reached", False, Tipo.SIN_API),
    (429, "rate_limit_error", None, False, Tipo.PASAJERO),
    (529, "overloaded_error", None, False, Tipo.PASAJERO),
    (500, "api_error", None, False, Tipo.PASAJERO),
    (401, "authentication_error", None, True, Tipo.FALLO),        # clave mal: no es «acumulando»
    (403, "permission_error", None, False, Tipo.FALLO),
])
def test_clasificar_excepciones_del_sdk(estado_http, tipo, codigo, es_prueba, esperado):
    r = api.clasificar_excepcion(error_api(estado_http, tipo, codigo), es_prueba=es_prueba)
    assert r.tipo == esperado


def test_clasificar_sin_conexion():
    e = anthropic.APIConnectionError(request=httpx.Request("POST", "https://x"))
    assert api.clasificar_excepcion(e).tipo == Tipo.PASAJERO


def test_clasificar_error_de_lote():
    err = {"type": "error", "error": {"type": "invalid_request_error", "message": "m"}}
    assert api.clasificar_error_lote(err).tipo == Tipo.REVISAR
    assert api.clasificar_error_lote(err, es_prueba=True).tipo == Tipo.SIN_API
    err = {"type": "error", "error": {"type": "billing_error", "message": "m"}}
    assert api.clasificar_error_lote(err).tipo == Tipo.SIN_API


class Usage:
    input_tokens = 12
    output_tokens = 2
    cache_creation_input_tokens = 0
    cache_read_input_tokens = 0
    server_tool_use = None


class Respuesta:
    id = "msg_prueba"
    usage = Usage()


class ClienteFalso:
    def __init__(self, error=None):
        self.error = error
        self.llamadas = []
        self.messages = self

    def create(self, **kw):
        self.llamadas.append(kw)
        if self.error:
            raise self.error
        return Respuesta()


def test_prueba_minima_bien_apunta_consumo(cfg):
    cli = ClienteFalso()
    r, importe = api.prueba_minima(cfg, cli=cli)
    assert r.tipo == Tipo.BIEN and importe > 0
    assert cli.llamadas[0]["model"] == "claude-haiku-5-5"
    assert cli.llamadas[0]["max_tokens"] <= 16
    assert "prueba" in cfg.consumos.read_text(encoding="utf-8")


def test_prueba_minima_400_es_sin_api(cfg):
    cli = ClienteFalso(error_api(400, "invalid_request_error"))
    r, importe = api.prueba_minima(cfg, cli=cli)
    assert r.tipo == Tipo.SIN_API and importe == 0
    assert not cfg.consumos.exists()  # un error no se cobra


def test_entrar_avisa_una_sola_vez(cfg, tg):
    e = estado.cargar(cfg.estado)
    salida = Salida(cfg, telegram=tg)
    r = api.Resultado(Tipo.SIN_API, 400, "invalid_request_error",
                      mensaje="Your credit balance is too low")
    acumulando.entrar(cfg, e, r, salida, cuando=T)
    acumulando.entrar(cfg, e, r, salida, cuando=T)
    assert len(tg.enviados) == 1
    assert e["acumulando"]["motivo"] == "sin saldo"
    assert "10-12" in e["acumulando"]["vuelve"]  # el crédito se renueva el día 10
    assert "Sin API" in (cfg.dir_registro / "2026-11-28.md").read_text(encoding="utf-8")


def test_cuando_vuelve_limite_y_diciembre(cfg):
    assert "01-12" in acumulando.cuando_vuelve("límite de gasto", cfg, T)
    dic = datetime(2026, 12, 15, 12, 0).astimezone()
    assert "01-01" in acumulando.cuando_vuelve("límite de gasto", cfg, dic)
    assert "10-01" in acumulando.cuando_vuelve("sin saldo", cfg, dic)


def test_resumen_pendiente_cuenta_la_cola(cfg):
    assert acumulando.resumen_pendiente(cfg) == "nada todavía"
    cola = cfg.dir_api / "Cola.md"
    cola.parent.mkdir(parents=True)
    cola.write_text("## Pendiente\n- A - B | 1\n- C - D | 2 | fin\n## Enviado\n- E - F | 3\n## Hecho\n",
                    encoding="utf-8")
    assert acumulando.resumen_pendiente(cfg) == "2 capítulos"


def _en_acumulando(cfg, ultima_prueba=None):
    e = estado.cargar(cfg.estado)
    e["acumulando"] = {"desde": "2026-11-27T22:30:00+01:00", "motivo": "sin saldo",
                       "detalle": "x", "ultima_prueba": ultima_prueba, "vuelve": "el 10-12"}
    estado.guardar(cfg.estado, e)


def test_noche_en_acumulando_sale_si_vuelve_la_api(cfg, tg):
    _en_acumulando(cfg)
    cli = ClienteFalso()
    assert noche.ejecutar(cfg, cli=cli, telegram=tg) == 0
    assert estado.cargar(cfg.estado)["acumulando"] is None
    assert any("API de vuelta" in m for m in tg.enviados)
    assert len(cli.llamadas) == 1


def test_noche_una_sola_prueba_por_dia(cfg, tg):
    _en_acumulando(cfg)
    cli = ClienteFalso(error_api(402, "billing_error"))
    noche.ejecutar(cfg, cli=cli, telegram=tg)
    noche.ejecutar(cfg, cli=cli, telegram=tg)  # 23:30: no repite la prueba
    assert len(cli.llamadas) == 1
    assert estado.cargar(cfg.estado)["acumulando"] is not None
    assert tg.enviados == []  # sigue sin API: no hay aviso nuevo


def test_noche_simular_no_escribe_ni_llama(cfg, tg):
    _en_acumulando(cfg)
    antes = cfg.estado.read_text(encoding="utf-8")
    cli = ClienteFalso()
    noche.ejecutar(cfg, simular=True, cli=cli, telegram=tg)
    assert cli.llamadas == [] and tg.enviados == []
    assert cfg.estado.read_text(encoding="utf-8") == antes
    assert not cfg.dir_registro.exists()


def test_noche_sin_trabajo_0_dolares_y_una_linea_al_dia(cfg, tg):
    cli = ClienteFalso()
    noche.ejecutar(cfg, cli=cli, telegram=tg)
    noche.ejecutar(cfg, cli=cli, telegram=tg)
    assert cli.llamadas == []
    hoy = datetime.now().astimezone()
    texto = (cfg.dir_registro / f"{hoy:%Y-%m-%d}.md").read_text(encoding="utf-8")
    assert texto.count("Sin trabajo") == 1
    assert consumos.gastado_mes(cfg) == 0


def test_pausa_no_hace_nada(cfg, tg):
    cfg.pausa.parent.mkdir(parents=True)
    cfg.pausa.write_text("parado", encoding="utf-8")
    _en_acumulando(cfg)
    cli = ClienteFalso()
    noche.ejecutar(cfg, cli=cli, telegram=tg)
    assert cli.llamadas == [] and not cfg.dir_registro.exists()


def test_trabajo_encendido_que_no_existe_no_corre(cfg, tg, monkeypatch):
    trabajos = dict(cfg.trabajos, pildoras=True)
    object.__setattr__(cfg, "trabajos", trabajos)
    cli = ClienteFalso()
    noche.ejecutar(cfg, cli=cli, telegram=tg)
    assert cli.llamadas == []
    hoy = datetime.now().astimezone()
    assert "aún no existe: pildoras" in (cfg.dir_registro / f"{hoy:%Y-%m-%d}.md").read_text(
        encoding="utf-8")


def test_telegram_caido_no_tumba_la_noche(cfg):
    class Roto:
        def enviar(self, texto):
            raise RuntimeError("Telegram sendMessage: ConnectError")

    _en_acumulando(cfg)
    noche.ejecutar(cfg, cli=ClienteFalso(), telegram=Roto())
    assert estado.cargar(cfg.estado)["acumulando"] is None
    hoy = datetime.now().astimezone()
    assert "Telegram no ha podido avisar" in (cfg.dir_registro / f"{hoy:%Y-%m-%d}.md").read_text(
        encoding="utf-8")
