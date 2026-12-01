# regybox-mcp (não oficial)

Servidor MCP para o Regybox: ver o WOD, listar aulas e reservar. Não há API pública;
isto usa os mesmos endpoints da PWA, com a tua conta. Uso pessoal; pode quebrar se o Regybox mudar.

## Instalar e configurar
    pip install -e .

Configuração (variáveis de ambiente; nunca em ficheiros versionados):
- `REGYBOX_BOX` — id da box (ou o nome, se for único). Descobre o id com `regybox-mcp boxes <nome>`.
- `REGYBOX_EMAIL` — e-mail da conta Regybox
- `REGYBOX_PASSWORD` — password da conta

O servidor faz login sozinho e volta a entrar quando a sessão expira.

Claude Desktop (`claude_desktop_config.json`):
    {"mcpServers": {"regybox": {"command": "regybox-mcp", "env": {
      "REGYBOX_BOX": "314", "REGYBOX_EMAIL": "tu@exemplo.pt", "REGYBOX_PASSWORD": "..."}}}}

## Tools
- `procurar_box(nome)` — procura boxes e devolve o id (não precisa de login)
- `ver_wod(data)` — treino do dia (`AAAA-MM-DD`, `hoje`, `amanha`)
- `listar_aulas(data)` — horários, vagas e estado (`open` = reservável)
- `reservar_aula(id_aula, data, confirmar)` — só reserva com `confirmar=True`
- `cancelar_reserva(id_aula, data, confirmar)` — cancela uma reserva tua (estado `booked`); só com `confirmar=True`

## Limites conhecidos
- Os links de reserva têm tokens por sessão, por isso `reservar_aula` volta a listar o dia antes de reservar.
- O login replica o formulário da PWA (campos com nomes dinâmicos e `csrf_token`); se o Regybox o mudar, o login parte.
