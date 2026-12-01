"""Configuração guardada e assistente de setup (sem rede, sem keyring real)."""
import os
import stat

import pytest

from regybox_mcp import config, setup
from regybox_mcp.client import RegyboxError

BOXES = [{"id": 314, "name": "CrossFit Alges | Hybrid Lisboa"},
         {"id": 305, "name": "CrossFit Lisboa"},
         {"id": 362, "name": "101 Training Club"}]


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("REGYBOX_CONFIG", str(tmp_path / "config.json"))
    for v in ("REGYBOX_BOX", "REGYBOX_EMAIL", "REGYBOX_PASSWORD"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(config, "_keyring", lambda: None)


class FakeKeyring:
    def __init__(self):
        self.store = {}

    def set_password(self, svc, user, pw):
        self.store[(svc, user)] = pw

    def get_password(self, svc, user):
        return self.store.get((svc, user))

    def delete_password(self, svc, user):
        self.store.pop((svc, user), None)


def test_file_fallback_is_private():
    config.save_box(305, "CrossFit Lisboa")
    assert config.save_credentials("a@b.c", "pw") == str(config.config_path())
    assert stat.S_IMODE(os.stat(config.config_path()).st_mode) == 0o600
    s = config.load()
    assert (s.box, s.box_name, s.email, s.password) == ("305", "CrossFit Lisboa", "a@b.c", "pw")
    assert config.describe()["password_guardada_em"] == "ficheiro"


def test_keyring_keeps_password_out_of_file(monkeypatch):
    kr = FakeKeyring()
    monkeypatch.setattr(config, "_keyring", lambda: kr)
    assert config.save_credentials("a@b.c", "pw") == "keyring"
    assert "pw" not in config.config_path().read_text()
    assert config.load().password == "pw"
    config.save_credentials("novo@b.c", "pw2")
    assert ("regybox-mcp", "a@b.c") not in kr.store


def test_env_overrides_file(monkeypatch):
    config.save_box(305, "CrossFit Lisboa")
    config.save_credentials("a@b.c", "pw")
    monkeypatch.setenv("REGYBOX_BOX", "314")
    monkeypatch.setenv("REGYBOX_PASSWORD", "envpw")
    s = config.load()
    assert (s.box, s.box_name, s.password) == ("314", "", "envpw")
    assert config.describe()["password_guardada_em"] == "ambiente"


def test_describe_never_shows_password():
    config.save_credentials("a@b.c", "super-secreta")
    assert "super-secreta" not in repr(config.describe())


def scripted(*answers):
    it = iter(answers)
    return lambda prompt="": next(it)


def test_setup_searches_then_saves():
    out, tried = [], []
    rc = setup.run(ask=scripted("zzz", "lisboa", "2", "a@b.c"), secret=scripted("pw"),
                   say=out.append, boxes=BOXES, test_login=lambda *a: tried.append(a))
    assert rc == 0 and tried == [(305, "a@b.c", "pw")]
    assert any("Nenhuma box" in line for line in out)
    s = config.load()
    assert (s.box, s.email, s.password) == ("305", "a@b.c", "pw")


def test_setup_saves_nothing_if_login_fails():
    def bad(*a):
        raise RegyboxError("Login falhou: Acesso negado")
    rc = setup.run(ask=scripted("101", "1", "a@b.c"), secret=scripted("errada"),
                   say=lambda m: None, boxes=BOXES, test_login=bad)
    assert rc == 1 and not config.config_path().exists()
