"""Tools do servidor com um cliente falso (sem rede)."""
from datetime import date, timedelta

import pytest

from regybox_mcp import config, server
from regybox_mcp.parsers import ClassSlot


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("REGYBOX_CONFIG", str(tmp_path / "config.json"))
    for v in ("REGYBOX_BOX", "REGYBOX_EMAIL", "REGYBOX_PASSWORD"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(config, "_keyring", lambda: None)
    monkeypatch.setattr(server, "_client", None)


OPEN = ClassSlot(1, "WOD", "07:00", 3, 20, "RESERVAR", "open", book_path="book?id_aula=1")
BOOKED = ClassSlot(2, "WOD", "08:00", 3, 20, "CANCELAR", "booked", cancel_path="cancel?id_aula=2")


class FakeClient:
    def __init__(self, resp=None):
        self.resp, self.booked, self.cancelled = resp or {"success": 1, "message": "ok"}, [], []

    def classes(self, d):
        return [OPEN, BOOKED]

    def book(self, slot):
        self.booked.append(slot.id_aula)
        return self.resp

    def cancel(self, slot):
        self.cancelled.append(slot.id_aula)
        return self.resp


def use(monkeypatch, fake):
    monkeypatch.setattr(server, "client", lambda: fake)
    return fake


def test_day():
    assert server._day(None) == server._day("hoje") == date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert server._day("amanha") == server._day("Amanhã") == tomorrow
    assert server._day("2026-12-02") == "2026-12-02"
    with pytest.raises(ValueError, match="AAAA-MM-DD"):
        server._day("terça")


def test_book_needs_confirmation(monkeypatch):
    fake = use(monkeypatch, FakeClient())
    r = server.reservar_aula(1, "2026-12-02")
    assert r["precisa_confirmacao"] and not r["ok"] and fake.booked == []
    assert server.reservar_aula(1, "2026-12-02", confirmar=True)["ok"] and fake.booked == [1]


def test_book_rejects_missing_or_closed(monkeypatch):
    fake = use(monkeypatch, FakeClient())
    assert "não encontrada" in server.reservar_aula(9, "2026-12-02", confirmar=True)["erro"]
    assert not server.reservar_aula(2, "2026-12-02", confirmar=True)["ok"]
    assert fake.booked == []


@pytest.mark.parametrize("extra, key", [({"conf": 1}, "aviso"), ({"wait_url": "x"}, "lista_espera")])
def test_book_conf_or_waitlist_is_not_success(monkeypatch, extra, key):
    use(monkeypatch, FakeClient({"success": 1, "message": "?", **extra}))
    r = server.reservar_aula(1, "2026-12-02", confirmar=True)
    assert r["ok"] is False and r[key]


def test_cancel_needs_confirmation_and_booking(monkeypatch):
    fake = use(monkeypatch, FakeClient())
    assert not server.cancelar_reserva(1, "2026-12-02", confirmar=True)["ok"]  # não reservada
    assert server.cancelar_reserva(2, "2026-12-02")["precisa_confirmacao"]
    assert server.cancelar_reserva(2, "2026-12-02", confirmar=True)["ok"] and fake.cancelled == [2]


def test_configurar_box_saves_and_resets_client(monkeypatch):
    monkeypatch.setattr(server, "list_boxes", lambda: [{"id": 305, "name": "CrossFit Lisboa"}])
    server._client = object()
    r = server.configurar_box(305)
    assert r["ok"] and r["falta"] == ["email", "password"] and r["nota"] is None
    assert server._client is None and config.load().box == "305"
    assert not server.configurar_box(1)["ok"]


def test_client_recreated_when_config_changes():
    first = server.client()
    assert server.client() is first
    config.save_box(305, "CrossFit Lisboa")
    second = server.client()
    assert second is not first and second._box == "305"
