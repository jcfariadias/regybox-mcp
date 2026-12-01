# regybox-mcp

MCP não oficial (Python, `mcp>=2`, classe `MCPServer`) para o Regybox: ver WOD, listar aulas, reservar e cancelar.
Não há API pública: usa os endpoints da PWA em `https://www.regibox.pt/php8/app3/` com a sessão do utilizador.

## Comandos
- Instalar: `python3 -m venv .venv && source .venv/bin/activate && pip install -e . pytest`
- Testes: `pytest -q`
- Correr: `REGYBOX_COOKIE="PHPSESSID=...; regybox_user=..." regybox-mcp`

## Endpoints (todos GET, relativos à base)
- `pages/cross/load_wod_dia.php?date=AAAA-MM-DD&src=home` → HTML do WOD (`.wod-group`, `.wod-card`)
- `pages/classes/classes_list.php?date=…&type=1&plano=0&box=` → HTML das aulas (`.a_aula`)
- `pages/classes/scripts/book_classes.php?id_aula=…&plano=0&acs=…&x=…` → JSON `{success, message, conf?, wait_url?}`
- `pages/classes/scripts/cancel_class.php?id_aula=…&acs=…&x=…` → JSON `{success, message}`

## Regras
- Os tokens `acs`/`x` são por pedido: voltar sempre a listar o dia antes de reservar ou cancelar.
- Reservar e cancelar só executam com `confirmar=True`; sem isso devolvem uma pré-visualização.
- Nunca guardar cookies ou credenciais no código, em testes ou no git (`REGYBOX_COOKIE` vem do ambiente).
- Aulas reservadas não têm `input.timers`: o `id_aula` vem do URL.
- Parsers em `parsers.py` são puros (sem rede) e testados com HTML-fixture; manter assim.
- Se `data.conf` vier na reserva, a aula está na janela sem cancelamento: não forçar, avisar o utilizador.

## Por validar / ideias
- Reservar e `conf` nunca foram executados contra o Regybox real; só o cancelamento foi mapeado.
- Login automático (`pages/login/scripts/verifica_acesso.php`, POST com `id_box`) em vez de copiar o cookie.
- Histórico (`classes_historic_list.php`) e `minhas_marcacoes`.
