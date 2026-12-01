"""Testes do fluxo de login sem rede (sessão HTTP falsa)."""
import pytest

from regybox_mcp import config
from regybox_mcp.client import RegyboxClient, RegyboxError, find_boxes
from regybox_mcp.parsers import ClassSlot

from test_parsers import LOGIN_FORM

BASE = "https://x.test/php8/app3/"


class Resp:
    def __init__(self, url, text="", json=None):
        self.url, self.text, self._json = url, text, json

    def raise_for_status(self):
        pass

    def json(self):
        if self._json is None:
            raise ValueError
        return self._json


class FakeSession:
    def __init__(self, login_json, pages):
        self.headers, self.cookies = {}, type("C", (), {"clear": lambda self: None})()
        self.login_json, self.pages, self.posts, self.gets = login_json, list(pages), [], []

    def get(self, url, params=None, **kw):
        self.gets.append(url)
        if url.endswith("login.php"):
            return Resp(url, LOGIN_FORM)
        if "classes_list.php" in url or "/scripts/" in url:
            return self.pages.pop(0)
        return Resp(url)

    def post(self, url, data=None, **kw):
        self.posts.append((url, data))
        return Resp(url, json=self.login_json)


def make(login_json, pages=()):
    c = RegyboxClient(box="314", email="a@b.c", password="segredo", base=BASE)
    c.s = FakeSession(login_json, pages)
    return c


OK = {"action": "verifica_acesso_fun", "id": "314", "pwa": "314", "v": ""}
CLASSES_OK = Resp(BASE + "pages/classes/classes_list.php", "<div></div>")
EXPIRED = Resp(BASE + "pwa/999999/pages/login/index.php", "")


def test_login_posts_credentials_in_dynamic_fields():
    c = make(OK, [CLASSES_OK])
    assert c.classes("2026-12-02") == []
    (url, data), = c.s.posts
    assert url == BASE + "pwa/999999/pages/login/scripts/verifica_acesso.php?pwa=999999&id_box=314&v="
    assert data["login0366f41"] == "a@b.c" and data["password0366f41"] == "segredo"
    assert data["csrf_token"] == "tok"
    assert BASE + "pwa/314/" in c.s.gets


def test_login_failure_shows_server_message():
    c = make({"toast": {"text": "Acesso negado"}})
    with pytest.raises(RegyboxError, match="Acesso negado"):
        c.classes("2026-12-02")


def test_relogin_once_when_session_expires():
    c = make(OK, [EXPIRED, CLASSES_OK])
    assert c.classes("2026-12-02") == []
    assert len(c.s.posts) == 2


def test_missing_config():
    c = RegyboxClient(box="", email="", password="", base=BASE)
    with pytest.raises(RegyboxError, match="regybox-mcp setup"):
        c.login()


def test_password_not_in_repr():
    assert "segredo" not in repr(make(OK))


def test_find_boxes_prefers_exact():
    boxes = [{"id": 1, "name": "Box A"}, {"id": 2, "name": "Box AB"}]
    assert find_boxes("box a", boxes) == [boxes[0]]
    assert find_boxes("box", boxes) == boxes


def test_gives_up_after_second_expiry():
    c = make(OK, [EXPIRED, EXPIRED])
    with pytest.raises(RegyboxError, match="continua inválida"):
        c.classes("2026-12-02")


SLOT = ClassSlot(1, "Hyrox", "11:00", 1, 30, "RESERVAR", "open",
                 book_path="pages/classes/scripts/book_classes.php?id_aula=1&acs=a&x=b")


def test_book_is_not_replayed_after_expiry():
    c = make(OK, [EXPIRED])
    with pytest.raises(RegyboxError, match="nada foi feito"):
        c.book(SLOT)
    assert len(c.s.posts) == 1 and not c.s.pages
    assert sum("book_classes.php" in u for u in c.s.gets) == 1


def test_book_returns_json():
    c = make(OK, [Resp(BASE + SLOT.book_path, json={"success": 1, "message": "ok"})])
    assert c.book(SLOT) == {"success": 1, "message": "ok"}


def test_login_rereads_config_after_setup(tmp_path, monkeypatch):
    monkeypatch.setenv("REGYBOX_CONFIG", str(tmp_path / "config.json"))
    for v in ("REGYBOX_BOX", "REGYBOX_EMAIL", "REGYBOX_PASSWORD"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(config, "_keyring", lambda: None)
    c = RegyboxClient(base=BASE)
    c.s = FakeSession(OK, [CLASSES_OK])
    with pytest.raises(RegyboxError, match="regybox-mcp setup"):
        c.classes("2026-12-02")
    config.save_box(314, "Box")
    config.save_credentials("a@b.c", "segredo")
    assert c.classes("2026-12-02") == []
    (_, data), = c.s.posts
    assert data["password0366f41"] == "segredo"
