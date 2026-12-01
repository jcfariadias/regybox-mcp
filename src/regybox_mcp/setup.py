"""Assistente `regybox-mcp setup`: escolher a box, guardar e-mail e password, testar o login."""
from __future__ import annotations

import getpass
from typing import Callable

from . import config
from .client import RegyboxClient, RegyboxError, find_boxes, list_boxes


def choose_box(boxes: list[dict], ask: Callable[[str], str], say: Callable[[str], None]) -> dict:
    """Pergunta um nome, mostra até 15 resultados e devolve a box escolhida."""
    while True:
        query = ask("Nome da tua box (ou parte dele): ").strip()
        if not query:
            continue
        matches = find_boxes(query, boxes)
        if not matches:
            say("Nenhuma box encontrada. Tenta outra parte do nome.")
            continue
        shown = matches[:15]
        for i, b in enumerate(shown, 1):
            say(f"  {i:2}. {b['name']}  (id {b['id']})")
        if len(matches) > len(shown):
            say(f"  … e mais {len(matches) - len(shown)}. Escreve um nome mais específico para ver as restantes.")
        pick = ask("Número da box (Enter para pesquisar de novo): ").strip()
        if pick.isdigit() and 1 <= int(pick) <= len(shown):
            return shown[int(pick) - 1]


def run(ask: Callable[[str], str] = input, secret: Callable[[str], str] = getpass.getpass,
        say: Callable[[str], None] = print, boxes: list[dict] | None = None,
        test_login: Callable[[int, str, str], None] | None = None) -> int:
    try:
        current = config.describe()
    except config.ConfigError as e:
        moved = config.quarantine()
        say(f"{e}\nO ficheiro antigo ficou em {moved}; vou criar um novo.")
        current = config.describe()
    if current["box_id"]:
        say(f"Configuração atual: {current['box_name'] or current['box_id']} / {current['email'] or '-'}")
    say("A carregar a lista de boxes…")
    box = choose_box(boxes if boxes is not None else list_boxes(), ask, say)
    default_email = current["email"] or ""
    email = ask(f"E-mail da conta{f' [{default_email}]' if default_email else ''}: ").strip() or default_email
    password = secret("Password (não aparece no ecrã): ")
    if not email or not password:
        say("E-mail e password são obrigatórios. Nada foi guardado.")
        return 1

    say("A testar o login…")
    try:
        (test_login or _test_login)(box["id"], email, password)
    except RegyboxError as e:
        say(f"{e} Nada foi guardado; corre `regybox-mcp setup` outra vez.")
        return 1

    config.save_box(box["id"], box["name"])
    where = config.save_credentials(email, password)
    say(f"Guardado: {box['name']} (id {box['id']}), {email}.")
    if where == "keyring":
        say("Password guardada no keyring do sistema.")
    else:
        say(f"Sem keyring disponível: a password ficou em {where} (só tu tens permissão de leitura).")
    return 0


def _test_login(box_id: int, email: str, password: str) -> None:
    RegyboxClient(box=box_id, email=email, password=password).login()
