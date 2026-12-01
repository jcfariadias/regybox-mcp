"""Cliente HTTP mínimo para a PWA do Regybox (não oficial).

Autenticação: faz login com as credenciais do utilizador, vindas de `config.load()`
(variáveis REGYBOX_BOX/REGYBOX_EMAIL/REGYBOX_PASSWORD ou o que `regybox-mcp setup` guardou).
A sessão fica só em memória; quando expira, volta a fazer login uma vez.
"""
from __future__ import annotations

import os
from urllib.parse import urljoin

import requests

from . import USER_AGENT, config
from .parsers import ClassSlot, parse_boxes, parse_classes, parse_login_form, parse_wod

DEFAULT_BASE = "https://www.regibox.pt/php8/app3/"
# A PWA "genérica" (sem box escolhida) usa o id 999999 no caminho.
GENERIC_PWA = "999999"


class RegyboxError(RuntimeError):
    pass


class SessionExpired(RegyboxError):
    pass


def list_boxes(base: str | None = None, timeout: float = 20) -> list[dict]:
    """Todas as boxes do Regybox (não precisa de login)."""
    base = base or os.environ.get("REGYBOX_BASE_URL", DEFAULT_BASE)
    url = urljoin(base, f"pwa/{GENERIC_PWA}/pages/login/escolha_clube.php")
    r = requests.get(url, params={"pwa": GENERIC_PWA}, timeout=timeout,
                     headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    return parse_boxes(r.text)


def find_boxes(query: str, boxes: list[dict]) -> list[dict]:
    q = query.strip().lower()
    exact = [b for b in boxes if b["name"].lower() == q]
    return exact or [b for b in boxes if q in b["name"].lower()]


def resolve_box(value: str, base: str | None = None) -> int:
    value = value.strip()
    if value.isdigit():
        return int(value)
    matches = find_boxes(value, list_boxes(base))
    if len(matches) != 1:
        nomes = ", ".join(f"{b['name']} ({b['id']})" for b in matches[:10]) or "nenhuma"
        raise RegyboxError(f"REGYBOX_BOX={value!r} não identifica uma box única: {nomes}. Usa o id numérico.")
    return matches[0]["id"]


class RegyboxClient:
    def __init__(self, box: str | int | None = None, email: str | None = None,
                 password: str | None = None, base: str | None = None, timeout: float = 20):
        self.base = base or os.environ.get("REGYBOX_BASE_URL", DEFAULT_BASE)
        self._explicit = (box, email, password)
        self._box: str | None = None
        self.box_id: int | None = None
        self.timeout = timeout
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": USER_AGENT})
        self._logged_in = False
        self._load_credentials()

    def _load_credentials(self) -> None:
        """Lê o que não foi passado ao construtor do config, de novo em cada login: assim um
        `regybox-mcp setup` feito com o servidor a correr conta sem ter de o reiniciar."""
        box, email, password = self._explicit
        saved = config.load() if None in self._explicit else None
        new_box = str(box if box is not None else saved.box)
        if new_box != self._box:
            self.box_id = None
        self._box = new_box
        self.email = email if email is not None else saved.email
        self._password = password if password is not None else saved.password

    def __repr__(self) -> str:  # nunca mostrar a password
        return f"RegyboxClient(box={self._box!r}, email={self.email!r})"

    # --- login -----------------------------------------------------------
    def login(self) -> None:
        self._logged_in = False
        self._load_credentials()
        missing = [n for n, v in (("box", self._box), ("email", self.email),
                                  ("password", self._password)) if not v]
        if missing:
            raise RegyboxError(f"Falta configurar: {', '.join(missing)}. Corre `regybox-mcp setup` no terminal.")
        if self.box_id is None:
            self.box_id = resolve_box(self._box, self.base)
        self.s.cookies.clear()
        login_dir = urljoin(self.base, f"pwa/{GENERIC_PWA}/pages/login/")
        # Mesma sequência que o browser: a shell de login abre a sessão PHP, depois o formulário.
        self.s.get(urljoin(login_dir, "index.php"), timeout=self.timeout)
        page = self.s.get(urljoin(login_dir, "login.php"), timeout=self.timeout,
                          params={"id_box": self.box_id, "pwa": GENERIC_PWA, "lang": "pt", "v": ""})
        page.raise_for_status()
        try:
            form = parse_login_form(page.text)
        except ValueError as e:
            raise RegyboxError(str(e)) from None
        data = dict(form.fields)
        data[form.email_field] = self.email
        data[form.password_field] = self._password
        r = self.s.post(urljoin(page.url, form.action), data=data, timeout=self.timeout,
                        headers={"Referer": page.url, "Origin": urljoin(self.base, "/").rstrip("/"),
                                 "X-Requested-With": "XMLHttpRequest"})
        r.raise_for_status()
        try:
            resp = r.json()
        except ValueError:
            raise RegyboxError(f"Resposta inesperada no login: {r.text[:200]!r}") from None
        if resp.get("action") != "verifica_acesso_fun":
            msg = (resp.get("toast") or {}).get("text") or "Acesso negado"
            raise RegyboxError(f"Login falhou: {msg}")
        # O browser segue para a shell da box; isso fixa a box escolhida na sessão.
        box = resp.get("id") or self.box_id
        self.s.get(urljoin(self.base, f"pwa/{box}/"), timeout=self.timeout,
                   params={"pwa": box, "ignore": "s", "v": resp.get("v", "")})
        self._logged_in = True

    # --- pedidos autenticados -------------------------------------------
    def _get_once(self, path: str, params: dict) -> requests.Response:
        r = self.s.get(urljoin(self.base, path), params=params or None, timeout=self.timeout)
        r.raise_for_status()
        if "pages/login" in r.url or "verifica_acesso" in r.text[:500]:
            raise SessionExpired("Sessão expirada.")
        return r

    def _get(self, path: str, retry: bool = True, **params) -> requests.Response:
        if not self._logged_in:
            self.login()
        try:
            return self._get_once(path, params)
        except SessionExpired:
            self._logged_in = False
            if not retry:
                raise
            self.login()
            try:
                return self._get_once(path, params)
            except SessionExpired:
                raise RegyboxError("A sessão continua inválida depois do login.") from None

    def wod(self, date: str) -> list[dict]:
        return parse_wod(self._get("pages/cross/load_wod_dia.php", date=date, src="home").text)

    def classes(self, date: str) -> list[ClassSlot]:
        html = self._get("pages/classes/classes_list.php", date=date, type=1, plano=0, box="").text
        return parse_classes(html)

    def _run(self, path: str) -> dict:
        # Reservar/cancelar não se repetem depois de novo login: os tokens acs/x do caminho
        # eram da sessão anterior e a ação não é idempotente. Quem chama volta a listar.
        try:
            r = self._get(path, retry=False)
        except SessionExpired:
            raise RegyboxError("A sessão expirou antes de concluir; nada foi feito. "
                               "Volta a listar as aulas e tenta de novo.") from None
        try:
            return r.json()
        except ValueError:
            raise RegyboxError(f"Resposta inesperada: {r.text[:200]!r}") from None

    def book(self, slot: ClassSlot) -> dict:
        if not slot.book_path:
            raise RegyboxError("Esta aula não está aberta para reserva.")
        return self._run(slot.book_path)

    def cancel(self, slot: ClassSlot) -> dict:
        if not slot.cancel_path:
            raise RegyboxError("Não tens reserva nesta aula.")
        return self._run(slot.cancel_path)
