# regybox-mcp

MCP não oficial (Python, `mcp>=2`, classe `MCPServer`) para o Regybox: ver WOD, listar aulas, reservar e cancelar.
Não há API pública: usa os endpoints da PWA em `https://www.regibox.pt/php8/app3/` com a sessão do utilizador.

## Comandos
- Instalar: `python3 -m venv .venv && source .venv/bin/activate && pip install -e . pytest`
- Testes: `pytest -q`
- Configurar: `regybox-mcp setup` (box + e-mail + password, testa o login antes de guardar)
- Correr: `regybox-mcp` (ou com `REGYBOX_BOX`/`REGYBOX_EMAIL`/`REGYBOX_PASSWORD`, que se sobrepõem ao guardado)
- Descobrir o id da box: `regybox-mcp boxes <nome>`

## Login (relativo à base)
1. `pwa/999999/pages/login/escolha_clube.php?pwa=999999` → HTML com `li.lista_clubes` (`id_box` no onclick), público
2. `pwa/999999/pages/login/index.php`, depois `login.php?id_box=…&pwa=999999&lang=pt&v=` → `form.ajax-submit`
   com `csrf_token`, `acs` e campos de e-mail/password com nome dinâmico (ex.: `login0366f41`)
3. POST para o `action` do form → JSON `{action: "verifica_acesso_fun", id, v}` em sucesso, `{toast: {text}}` em erro
4. GET `pwa/<id>/?pwa=<id>&ignore=s&v=` (o que o browser faz a seguir) para fixar a box na sessão
Validado contra o Regybox real (2026-12-01). Sem o GET ao `index.php` antes do formulário, o POST dá `CSRF token invalid`.

## Endpoints (todos GET, relativos à base)
- `pages/cross/load_wod_dia.php?date=AAAA-MM-DD&src=home` → HTML do WOD (`.wod-group`, `.wod-card`)
- `pages/classes/classes_list.php?date=…&type=1&plano=0&box=` → HTML das aulas (`.a_aula`)
- `pages/classes/scripts/book_classes.php?id_aula=…&plano=0&acs=…&x=…` → JSON `{success, message, conf?, wait_url?}`
- `pages/classes/scripts/cancel_class.php?id_aula=…&acs=…&x=…` → JSON `{success, message}`

## Regras
- Os tokens `acs`/`x` são por pedido: voltar sempre a listar o dia antes de reservar ou cancelar.
- Reservar e cancelar só executam com `confirmar=True`; sem isso devolvem uma pré-visualização.
- Credenciais só vêm do ambiente ou de `config.py` (`~/.config/regybox-mcp/config.json` + keyring; sem keyring, ficheiro 600). Nunca no código, testes ou git. Sem suporte a cookies copiados.
- A password nunca passa pelo chat: nenhuma tool a recebe ou devolve; se faltar, mandar correr `regybox-mcp setup`.
- Testes de config usam `REGYBOX_CONFIG` num tmp e keyring falso; nunca tocar no config/keyring reais.
- A password nunca aparece em `repr`, logs ou mensagens de erro.
- Aulas reservadas não têm `input.timers`: o `id_aula` vem do URL.
- Parsers em `parsers.py` são puros (sem rede) e testados com HTML-fixture; manter assim.
- Se `conf` ou `wait_url` vierem na reserva (janela sem cancelamento / lista de espera), `reservar_aula` devolve
  `ok=False` com `aviso`: não forçar nem seguir o URL; o utilizador decide na app.
- Reservar/cancelar nunca se repetem depois de novo login (tokens da sessão antiga, ação não idempotente).
- O servidor recria o cliente quando o config muda e o cliente relê o config em cada login.
- Config ilegível é erro (`ConfigError`), nunca `{}`; `setup` move-o para `config.json.corrompido`.
- Versão só em `src/regybox_mcp/__init__.py` (o `pyproject` lê-a de lá).

## Por validar / ideias
- Reservar e `conf` nunca foram executados contra o Regybox real; só o cancelamento foi mapeado.
- Histórico (`classes_historic_list.php`) e `minhas_marcacoes`.
