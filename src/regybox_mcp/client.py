"""Cliente HTTP mínimo para a PWA do Regybox (não oficial).

Autenticação: cabeçalho Cookie copiado da tua sessão (variável REGYBOX_COOKIE),
por exemplo "PHPSESSID=...; regybox_user=...". Nunca é escrito em disco.
"""
from __future__ import annotations

import os
from urllib.parse import urljoin

import requests

from .parsers import ClassSlot, parse_classes, parse_wod

DEFAULT_BASE = "https://www.regibox.pt/php8/app3/"


class RegyboxError(RuntimeError):
    pass


class RegyboxClient:
    def __init__(self, cookie: str | None = None, base: str | None = None, timeout: float = 20):
        self.cookie = cookie or os.environ.get("REGYBOX_COOKIE", "")
        self.base = base or os.environ.get("REGYBOX_BASE_URL", DEFAULT_BASE)
        self.timeout = timeout
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": "regybox-mcp/0.1 (uso pessoal)", "Cookie": self.cookie})

    def _get(self, path: str, **params) -> requests.Response:
        if not self.cookie:
            raise RegyboxError("Falta REGYBOX_COOKIE (cookie da tua sessão Regybox).")
        r = self.s.get(urljoin(self.base, path), params=params or None, timeout=self.timeout)
        r.raise_for_status()
        if "pages/login" in r.url or "verifica_acesso" in r.text[:500]:
            raise RegyboxError("Sessão expirada: volta a copiar o cookie.")
        return r

    def wod(self, date: str) -> list[dict]:
        return parse_wod(self._get("pages/cross/load_wod_dia.php", date=date, src="home").text)

    def classes(self, date: str) -> list[ClassSlot]:
        html = self._get("pages/classes/classes_list.php", date=date, type=1, plano=0, box="").text
        return parse_classes(html)

    def _run(self, path: str) -> dict:
        r = self._get(path)
        try:
            return r.json()
        except ValueError:
            raise RegyboxError(f"Resposta inesperada: {r.text[:200]!r}")

    def book(self, slot: ClassSlot) -> dict:
        if not slot.book_path:
            raise RegyboxError("Esta aula não está aberta para reserva.")
        return self._run(slot.book_path)

    def cancel(self, slot: ClassSlot) -> dict:
        if not slot.cancel_path:
            raise RegyboxError("Não tens reserva nesta aula.")
        return self._run(slot.cancel_path)
