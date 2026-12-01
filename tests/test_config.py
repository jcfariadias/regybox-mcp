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


def test_settings_repr_hides_password():
    config.save_credentials("a@b.c", "super-secreta")
    assert "super-secreta" not in repr(config.load())


def test_rewrite_makes_existing_file_private():
    path = config.config_path()
    path.write_text("{}")
    os.chmod(path, 0o644)
    config.save_credentials("a@b.c", "pw")
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert [p.name for p in path.parent.iterdir()] == ["config.json"]  # sem temporários


def test_box_without_credentials_reports_missing():
    config.save_box(305, "CrossFit Lisboa")
    assert config.describe()["falta"] == ["email", "password"]
    assert config.describe()["password_guardada_em"] is None


@pytest.mark.parametrize("content", ["{nope", "[]"])
def test_corrupt_config_is_an_error_not_empty(content):
    config.config_path().write_text(content)
    with pytest.raises(config.ConfigError, match="regybox-mcp setup"):
        config.load()
    with pytest.raises(config.ConfigError):
        config.save_box(305, "X")
    assert config.config_path().read_text() == content  # não foi apagado


def test_setup_moves_corrupt_config_aside():
    config.config_path().write_text("{nope")
    out = []
    rc = setup.run(ask=scripted("lisboa", "2", "a@b.c"), secret=scripted("pw"),
                   say=out.append, boxes=BOXES, test_login=lambda *a: None)
    assert rc == 0 and config.load().email == "a@b.c"
    assert config.config_path().with_name("config.json.corrompido").read_text() == "{nope"


class FlakyKeyring(FakeKeyring):
    def set_password(self, svc, user, pw):
        raise RuntimeError("keyring bloqueado")


def test_file_fallback_drops_stale_keyring_entry(monkeypatch):
    kr = FlakyKeyring()
    kr.store[("regybox-mcp", "a@b.c")] = "velha"
    monkeypatch.setattr(config, "_keyring", lambda: kr)
    assert config.save_credentials("a@b.c", "nova") == str(config.config_path())
    s = config.load()
    assert (s.password, s.password_source) == ("nova", "ficheiro")
    assert config.describe()["password_guardada_em"] == "ficheiro"


def test_describe_reports_keyring_when_it_wins(monkeypatch):
    config.save_credentials("a@b.c", "no-ficheiro")
    kr = FakeKeyring()
    kr.store[("regybox-mcp", "a@b.c")] = "no-keyring"
    monkeypatch.setattr(config, "_keyring", lambda: kr)
    assert config.load().password == "no-keyring"
    assert config.describe()["password_guardada_em"] == "keyring"
