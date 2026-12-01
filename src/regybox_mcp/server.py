from __future__ import annotations

import sys
from datetime import date as _date, timedelta

from mcp.server.mcpserver import MCPServer

from .client import RegyboxClient, RegyboxError, find_boxes, list_boxes

mcp = MCPServer("regybox")
_client: RegyboxClient | None = None


def client() -> RegyboxClient:
    global _client
    if _client is None:
        _client = RegyboxClient()
    return _client


def _day(d: str | None) -> str:
    if not d or d == "hoje":
        return _date.today().isoformat()
    if d == "amanha":
        return (_date.today() + timedelta(days=1)).isoformat()
    _date.fromisoformat(d)  # valida AAAA-MM-DD
    return d


@mcp.tool()
def procurar_box(nome: str) -> list[dict]:
    """Procura boxes pelo nome e devolve [{id, name}]. Usa o id em REGYBOX_BOX. Não precisa de login."""
    return find_boxes(nome, list_boxes())[:20]


@mcp.tool()
def ver_wod(data: str = "hoje") -> list[dict]:
    """Treino (WOD) publicado pela box. data: AAAA-MM-DD, 'hoje' ou 'amanha'."""
    return client().wod(_day(data))


@mcp.tool()
def listar_aulas(data: str = "hoje") -> list[dict]:
    """Aulas/horários de um dia com vagas e estado (open = reservável)."""
    return [s.public() for s in client().classes(_day(data))]


@mcp.tool()
def reservar_aula(id_aula: int, data: str, confirmar: bool = False) -> dict:
    """Reserva uma aula. Sem confirmar=True só mostra o que seria reservado."""
    d = _day(data)
    slot = next((s for s in client().classes(d) if s.id_aula == id_aula), None)
    if slot is None:
        return {"ok": False, "erro": f"Aula {id_aula} não encontrada em {d}."}
    if slot.status != "open":
        return {"ok": False, "erro": "Aula não reservável.", "aula": slot.public()}
    if not confirmar:
        return {"ok": False, "precisa_confirmacao": True, "aula": slot.public(),
                "nota": "Volta a chamar com confirmar=True depois de o utilizador aprovar."}
    try:
        resp = client().book(slot)
    except RegyboxError as e:
        return {"ok": False, "erro": str(e)}
    return {"ok": bool(resp.get("success")), "resposta": resp}


@mcp.tool()
def cancelar_reserva(id_aula: int, data: str, confirmar: bool = False) -> dict:
    """Cancela uma reserva tua (status booked). Sem confirmar=True só mostra a aula."""
    d = _day(data)
    slot = next((s for s in client().classes(d) if s.id_aula == id_aula), None)
    if slot is None or slot.status != "booked":
        return {"ok": False, "erro": "Não tens reserva nessa aula.", "aula": slot.public() if slot else None}
    if not confirmar:
        return {"ok": False, "precisa_confirmacao": True, "aula": slot.public(),
                "nota": "Volta a chamar com confirmar=True depois de o utilizador aprovar."}
    try:
        resp = client().cancel(slot)
    except RegyboxError as e:
        return {"ok": False, "erro": str(e)}
    return {"ok": bool(resp.get("success")), "resposta": resp}


def main() -> None:
    # `regybox-mcp boxes <nome>`: ajuda a descobrir o id da box antes de configurar.
    if len(sys.argv) > 1 and sys.argv[1] == "boxes":
        for b in find_boxes(" ".join(sys.argv[2:]), list_boxes()):
            print(f"{b['id']}\t{b['name']}")
        return
    mcp.run()


if __name__ == "__main__":
    main()
