"""Parsers puros (sem rede) para o HTML devolvido pela PWA do Regybox."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from bs4 import BeautifulSoup

_BOOK_URL = re.compile(r"""book_class\s*\(\s*['"]([^'"]+)['"]""")
_CANCEL_URL = re.compile(r"""cancel_class\s*\(\s*['"]([^'"]+)['"]""")
_ID_AULA = re.compile(r"[?&]id_aula=(\d+)")
_SLOT = re.compile(r"(\d{1,3})\s*de\s*(\d+|∞)")


@dataclass
class ClassSlot:
    id_aula: int | None
    name: str
    time: str
    enrolled: int | None
    capacity: int | None  # None = sem limite
    button: str  # texto do botão (ex.: RESERVAR); vazio se a aula já passou
    status: str  # open | booked | closed | other
    book_path: str | None = field(default=None, repr=False)
    cancel_path: str | None = field(default=None, repr=False)

    def public(self) -> dict:
        d = asdict(self)
        d.pop("book_path")
        d.pop("cancel_path")
        return d


def parse_classes(html: str) -> list[ClassSlot]:
    soup = BeautifulSoup(html, "lxml")
    slots: list[ClassSlot] = []
    for card in soup.select(".a_aula"):
        name_el = card.select_one(".a_nome_aula_on") or card.select_one(".a_nome_aula")
        time_el = card.select_one(".a_hora")
        insc_el = card.select_one(".a_insc")
        timer = card.select_one("input.timers")
        id_aula = None
        if timer is not None:
            m = re.search(r"(\d+)$", timer.get("id", ""))
            id_aula = int(m.group(1)) if m else None
        enrolled = capacity = None
        if insc_el is not None:
            m = _SLOT.search(insc_el.get_text(" ", strip=True))
            if m:
                enrolled = int(m.group(1))
                capacity = None if m.group(2) == "∞" else int(m.group(2))
        # O botão de ação é o que tem book_class/cancel_class; pode não ser o primeiro do cartão.
        buttons = card.find_all("button")
        book = cancel = None
        btn = buttons[0] if buttons else None
        for b in buttons:
            onclick = b.get("onclick", "")
            book, cancel = _BOOK_URL.search(onclick), _CANCEL_URL.search(onclick)
            if book or cancel:
                btn = b
                break
        btn_text = btn.get_text(strip=True) if btn else ""
        if id_aula is None:
            m = _ID_AULA.search((book or cancel).group(1)) if (book or cancel) else None
            id_aula = int(m.group(1)) if m else None
        if book:
            status = "open"
        elif cancel:
            status = "booked"
        elif btn_text:
            status = "other"
        else:
            status = "closed"
        slots.append(
            ClassSlot(
                id_aula=id_aula,
                name=name_el.get_text(strip=True) if name_el else "",
                time=time_el.get_text(strip=True) if time_el else "",
                enrolled=enrolled,
                capacity=capacity,
                button=btn_text,
                status=status,
                book_path=book.group(1) if book else None,
                cancel_path=cancel.group(1) if cancel else None,
            )
        )
    return slots


_BOX_ID = re.compile(r"[?&]id_box=(\d+)")


def parse_boxes(html: str) -> list[dict]:
    """Lista de boxes do ecrã 'escolha_clube': [{id, name}]."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for li in soup.select("li.lista_clubes"):
        m = _BOX_ID.search(li.get("onclick", ""))
        title = li.select_one(".item-title")
        if m and title:
            out.append({"id": int(m.group(1)), "name": title.get_text(" ", strip=True)})
    return out


@dataclass
class LoginForm:
    action: str  # relativo à página de login
    fields: dict[str, str]  # campos escondidos (csrf_token, acs, id_box, ...)
    email_field: str  # o nome muda por pedido (ex.: login0366f41)
    password_field: str


def parse_login_form(html: str) -> LoginForm:
    soup = BeautifulSoup(html, "lxml")
    form = soup.select_one("form.ajax-submit") or soup.find("form")
    if form is None or not form.get("action"):
        raise ValueError("Formulário de login não encontrado.")
    fields: dict[str, str] = {}
    email = password = None
    for inp in form.find_all("input"):
        name, typ = inp.get("name"), (inp.get("type") or "text").lower()
        if not name or typ == "submit":
            continue
        if typ == "password":
            password = name
        elif typ == "hidden":
            fields[name] = inp.get("value", "")
        elif email is None:
            email = name
    if not email or not password:
        raise ValueError("Campos de e-mail/password não encontrados no formulário de login.")
    return LoginForm(form["action"], fields, email, password)


def parse_wod(html: str) -> list[dict]:
    """Devolve blocos de treino: [{group, subtitle, cards:[{title, description}]}]."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for g in soup.select(".wod-group"):
        typ = g.select_one(".wod-group-type")
        sub = g.select_one(".wod-group-sub")
        cards = []
        for c in g.select(".wod-card"):
            title = c.select_one(".wod-card-title")
            desc = c.select_one(".wod-card-desc")
            cards.append(
                {
                    "title": title.get_text(" ", strip=True) if title else "",
                    "description": desc.get_text("\n", strip=True) if desc else "",
                }
            )
        out.append(
            {
                "group": typ.get_text(strip=True) if typ else "",
                "subtitle": sub.get_text(strip=True) if sub else "",
                "cards": cards,
            }
        )
    return out
