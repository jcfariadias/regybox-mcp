"""Configuração guardada: box e e-mail num JSON, password no keyring do sistema.

Ordem de prioridade: variáveis de ambiente > ficheiro/keyring.
Sem keyring disponível (comum em WSL/servidores), a password fica no ficheiro com permissões 600.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

KEYRING_SERVICE = "regybox-mcp"


class ConfigError(RuntimeError):
    pass


def config_path() -> Path:
    if p := os.environ.get("REGYBOX_CONFIG"):
        return Path(p)
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "regybox-mcp" / "config.json"


def _read() -> dict:
    """Conteúdo do ficheiro; {} se não existir. Um ficheiro corrompido dá erro em vez de ser
    tratado como vazio, para a próxima escrita não apagar o que lá estava."""
    path = config_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        raise ConfigError(f"Não consegui ler {path} ({type(e).__name__}). "
                          "Corre `regybox-mcp setup` para o recriar.") from None
    if not isinstance(data, dict):
        raise ConfigError(f"{path} não tem o formato esperado. Corre `regybox-mcp setup` para o recriar.")
    return data


def _write(data: dict) -> Path:
    """Escrita atómica: ficheiro temporário (criado já com 600) na mesma pasta, depois replace."""
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".config-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def quarantine() -> Path:
    """Move um config ilegível para `<nome>.corrompido` e devolve o novo caminho."""
    path = config_path()
    dest = path.with_name(path.name + ".corrompido")
    os.replace(path, dest)
    return dest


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
    password: str = field(repr=False)
    password_source: str | None = None  # ambiente | keyring | ficheiro | None

    def missing(self) -> list[str]:
        return [n for n, v in (("box", self.box), ("email", self.email), ("password", self.password)) if not v]


def load() -> Settings:
    data = _read()
    email = os.environ.get("REGYBOX_EMAIL") or data.get("email", "")
    password, source = os.environ.get("REGYBOX_PASSWORD", ""), "ambiente"
    if not password and email:
        kr = _keyring()
        if kr is not None:
            try:
                password, source = kr.get_password(KEYRING_SERVICE, email) or "", "keyring"
            except Exception:
                password = ""
        if not password:
            password, source = data.get("password", ""), "ficheiro"
    env_box = os.environ.get("REGYBOX_BOX", "")
    box = env_box or str(data.get("box_id", "") or "")
    return Settings(box=box, box_name="" if env_box else data.get("box_name", ""), email=email,
                    password=password, password_source=source if password else None)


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
            data.pop("password", None)
            stored = "keyring"
        except Exception:
            stored = None
    if stored is None:
        data["password"] = password
    path = _write(data)
    if kr is not None:
        # Entradas que deixaram de ser as boas: a do e-mail antigo e, se a password ficou
        # no ficheiro, uma antiga deste e-mail (senão `load()` preferia-a à nova).
        stale = [e for e in (old_email if old_email != email else None,
                             email if stored is None else None) if e]
        for e in stale:
            try:
                kr.delete_password(KEYRING_SERVICE, e)
            except Exception:
                pass
    return stored or str(path)


def describe() -> dict:
    """Estado da configuração sem revelar a password."""
    s = load()
    return {
        "box_id": s.box or None,
        "box_name": s.box_name or None,
        "email": s.email or None,
        "password_guardada_em": s.password_source,
        "ficheiro": str(config_path()),
        "falta": s.missing(),
    }
