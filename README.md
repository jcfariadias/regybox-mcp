# regybox-mcp (não oficial)

Servidor MCP para o Regybox: ver o WOD, listar aulas e reservar. Não há API pública;
isto usa os mesmos endpoints da PWA, com a tua sessão. Uso pessoal; pode quebrar se o Regybox mudar.

## Instalar e configurar
    pip install -e .
Define `REGYBOX_COOKIE` com o cabeçalho Cookie da tua sessão (DevTools → Application → Cookies em
`regibox.pt`/`regybox.pt`, ex.: `PHPSESSID=...; regybox_user=...`). Não vai para ficheiros nem para o git.

Claude Desktop (`claude_desktop_config.json`):
    {"mcpServers": {"regybox": {"command": "regybox-mcp", "env": {"REGYBOX_COOKIE": "PHPSESSID=..."}}}}

## Tools
- `ver_wod(data)` — treino do dia (`AAAA-MM-DD`, `hoje`, `amanha`)
- `listar_aulas(data)` — horários, vagas e estado (`open` = reservável)
- `reservar_aula(id_aula, data, confirmar)` — só reserva com `confirmar=True`
- `cancelar_reserva(id_aula, data, confirmar)` — cancela uma reserva tua (estado `booked`); só com `confirmar=True`

## Limites conhecidos
- Os links de reserva têm tokens por sessão, por isso `reservar_aula` volta a listar o dia antes de reservar.
- A sessão expira; quando isso acontece o erro pede para voltar a copiar o cookie.
