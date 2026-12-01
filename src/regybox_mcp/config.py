"""Configuração guardada: box e e-mail num JSON, password no keyring do sistema.

Ordem de prioridade: variáveis de ambiente > ficheiro/keyring.
Sem keyring disponível (comum em WSL/servidores), a password fica no ficheiro com permissões 600.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

KEYRING_SERVICE = "regybox-mcp"


def config_path() -> Path:
    if p := os.environ.get("REGYBOX_CONFIG"):
        return Path(p)
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "regybox-mcp" / "config.json"


def _read() -> dict:
    try:
        return json.loads(config_path().read_text())
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return {}


def _write(data: dict) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.chmod(path, 0o600)  # se o ficheiro já existia com outras permissões
    return path


def _keyring():
    """Devolve o módulo keyring se houver um backend real, senão None."""
    try:
        import keyring
        from keyring.backends import fail
    except ImportError:
        return None
    if isinstance(keyring.get_keyring(), fail.Keyring):
        return None
    return keyring


@dataclass
class Settings:
    box: str  # id numérico (ou nome, via env)
    box_name: str
    email: str
    password: str

    def missing(self) -> list[str]:
        return [n for n, v in (("box", self.box), ("email", self.email), ("password", self.password)) if not v]


def load() -> Settings:
    data = _read()
    email = os.environ.get("REGYBOX_EMAIL") or data.get("email", "")
    password = os.environ.get("REGYBOX_PASSWORD", "")
    if not password and email:
        kr = _keyring()
        if kr is not None:
            try:
                password = kr.get_password(KEYRING_SERVICE, email) or ""
            except Exception:
                password = ""
        password = password or data.get("password", "")
    env_box = os.environ.get("REGYBOX_BOX", "")
    box = env_box or str(data.get("box_id", "") or "")
    return Settings(box=box, box_name="" if env_box else data.get("box_name", ""), email=email, password=password)


def save_box(box_id: int, box_name: str) -> Path:
    data = _read()
    data.update(box_id=box_id, box_name=box_name)
    return _write(data)


def save_credentials(email: str, password: str) -> str:
    """Guarda e-mail e password. Devolve onde ficou a password ('keyring' ou o caminho do ficheiro)."""
    data = _read()
    old_email = data.get("email")
    data["email"] = email
    kr = _keyring()
    stored = None
    if kr is not None:
        try:
            kr.set_password(KEYRING_SERVICE, email, password)
            if old_email and old_email != email:
                try:
                    kr.delete_password(KEYRING_SERVICE, old_email)
                except Exception:
                    pass
            data.pop("password", None)
            stored = "keyring"
        except Exception:
            stored = None
    if stored is None:
        data["password"] = password
    path = _write(data)
    return stored or str(path)


def describe() -> dict:
    """Estado da configuração sem revelar a password."""
    s = load()
    data = _read()
    if os.environ.get("REGYBOX_PASSWORD"):
        where = "ambiente"
    elif not s.password:
        where = None
    elif data.get("password"):
        where = "ficheiro"
    else:
        where = "keyring"
    return {
        "box_id": s.box or None,
        "box_name": s.box_name or None,
        "email": s.email or None,
        "password_guardada_em": where,
        "ficheiro": str(config_path()),
        "falta": s.missing(),
    }
