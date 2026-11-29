import httpx
import pytest

from robot_conocimiento import bot, telegram


def test_trocear_respeta_el_largo():
    texto = ("línea de prueba\n" * 600) + "x" * 5000
    trozos = telegram.trocear(texto, 4096)
    assert all(len(t) <= 4096 for t in trozos)
    assert "".join(trozos) == texto


def test_bot_ignora_otros_chats(cfg, tg):
    act = {"update_id": 1, "message": {"chat": {"id": 999}, "text": "/estado"}}
    assert bot.atender(cfg, tg, act) is None


def test_bot_contesta_estado_al_lector(cfg, tg):
    act = {"update_id": 1, "message": {"chat": {"id": tg.chat_lector}, "text": "/estado"}}
    respuesta = bot.atender(cfg, tg, act)
    assert "Gasto del mes" in respuesta and "Trabajos encendidos: ninguno" in respuesta


def test_bot_guarda_el_offset(cfg, tg):
    tg.pendientes = [
        {"update_id": 7, "message": {"chat": {"id": tg.chat_lector}, "text": "hola"}},
        {"update_id": 8, "message": {"chat": {"id": 5}, "text": "/estado"}},
    ]
    bot.una_vuelta(cfg, tg, espera=0)
    assert cfg.offset_bot.read_text() == "9"
    assert len(tg.enviados) == 1  # solo al lector


def test_error_de_telegram_no_enseña_el_token():
    def caer(request):
        raise httpx.ConnectError(f"no llega a {request.url}")

    http = httpx.Client(transport=httpx.MockTransport(caer))
    tg = telegram.Telegram("123:SECRETO", 1, http=http)
    with pytest.raises(RuntimeError) as e:
        tg.enviar("hola")
    assert "SECRETO" not in str(e.value)


def test_probar_telegram_dice_si_falla(cfg, monkeypatch, capsys):
    from robot_conocimiento import __main__ as cli

    monkeypatch.delenv("TELEGRAM_TOKEN_CONOCIMIENTO", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert cli.main(["probar-telegram"]) == 2
    assert "NO mandado" in capsys.readouterr().out
