**Português** · [English](README.en.md)

# Regybox MCP (não oficial)

> [!WARNING]
> **Projeto não oficial.** Não é feito, apoiado nem suportado pelo Regybox. Usa a tua conta através da app web do Regybox,
> tal como o browser. Se o Regybox mudar a app, pode deixar de funcionar até ser atualizado. Dúvidas ou problemas:
> abre um [issue aqui](https://github.com/jcfariadias/regybox-mcp/issues), não ao suporte do Regybox.

Liga o teu Regybox a um assistente de IA e pergunta em linguagem normal: *"Qual é o WOD de amanhã?"*,
*"Que aulas há quinta à tarde?"*, *"Reserva-me a aula das 7h"*, *"Cancela a minha reserva de sexta"*.
O assistente só reserva ou cancela depois de tu confirmares.

Funciona com qualquer app que suporte **MCP** (o padrão aberto para ligar ferramentas a assistentes de IA):
Claude, Cursor, VS Code, LM Studio e outras. **Até agora só foi testado com o Claude.**

## Instalação (10 minutos)

Precisas de uma app com MCP e da tua conta Regybox (e-mail e password).

**1. Instala o uv.** Abre a janela de comandos e cola a linha do teu sistema:

| Sistema | Abrir | Colar |
|---|---|---|
| Windows | Menu Iniciar → **PowerShell** | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Mac / Linux | **Terminal** | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Depois **fecha a janela e abre outra**.

**2. Escolhe a box e entra na conta:**

```
uvx --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp setup
```

Escreve parte do nome da box (ex.: `alges`) e escolhe o número na lista, depois o e-mail e a password
(não aparece nada enquanto escreves; é normal). Só guarda se o login funcionar. No Mac, aceita o pedido do Porta-chaves.

**3. Liga à tua app.** A maioria das apps MCP usa um ficheiro de configuração com este bloco:

```json
{
  "mcpServers": {
    "regybox": {
      "command": "CAMINHO-DO-UVX",
      "args": ["--from", "https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip", "regybox-mcp"]
    }
  }
}
```

Para saber o `CAMINHO-DO-UVX`, corre `which uvx` (Mac/Linux) ou `where.exe uvx` (Windows) e copia o resultado.
Exemplo para a utilizadora `ana`:

| Sistema | O comando mostra | No ficheiro fica |
|---|---|---|
| Windows | `C:\Users\ana\.local\bin\uvx.exe` | `"command": "C:\\Users\\ana\\.local\\bin\\uvx.exe",` |
| Mac | `/Users/ana/.local/bin/uvx` | `"command": "/Users/ana/.local/bin/uvx",` |
| Linux | `/home/ana/.local/bin/uvx` | `"command": "/home/ana/.local/bin/uvx",` |

No Windows, cada `\` passa a `\\`. Se o ficheiro já tiver outras ferramentas, junta só o bloco `"regybox"`. Guarda e **fecha a app por completo** antes de a reabrir.

| App | Onde | Estado |
|---|---|---|
| Claude Desktop | **Windows:** tecla Windows + R, cola `notepad %APPDATA%\Claude\claude_desktop_config.json` e Enter (se perguntar, cria o ficheiro).<br>**Mac:** menu Claude → Settings → Developer → Edit Config | ✅ testado |
| Claude Code | sem ficheiro: `claude mcp add --scope user regybox -- uvx --from <link acima> regybox-mcp` | ✅ testado |
| Cursor | Settings → MCP (`~/.cursor/mcp.json`) | não testado |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` | não testado |
| LM Studio | Program → Install → Edit mcp.json | não testado |
| VS Code | comando *MCP: Add Server*; usa `"servers"` em vez de `"mcpServers"` e `"type": "stdio"` | não testado |

Outra app? Procura "MCP server" nas definições; se aceitar `command` + `args`, funciona.

## Usar

Pergunta *"Que aulas há hoje no Regybox?"* e aceita quando a app pedir para usar a ferramenta "regybox".
Para mudar de box, pede *"muda a minha box para …"*. Para mudar de conta ou password, repete o passo 2.
**Nunca escrevas a password no chat**: o assistente não precisa dela.

## Problemas comuns

| Mensagem | Solução |
|---|---|
| `uvx` não reconhecido / `command not found` | Fecha e reabre a janela depois do passo 1. |
| `Login falhou: Acesso negado` | E-mail, password ou box errados. |
| A app não mostra o Regybox | Confirma o `CAMINHO-DO-UVX` e fecha a app por completo. |
| `Falta configurar…` | Faz o passo 2. |

**Atualizar:** corre `uvx --refresh --from <link acima> regybox-mcp boxes x` e reinicia a app.

**Privacidade:** tudo fica no teu computador. A password vai para o gestor de passwords do sistema
(ou, sem ele, para um ficheiro só teu). O programa só fala com o site do Regybox e o assistente nunca vê a password.

## Para quem desenvolve

```
python3 -m venv .venv && source .venv/bin/activate && pip install -e . pytest && pytest -q
```

Servidor MCP por stdio. `regybox-mcp setup` guarda em `~/.config/regybox-mcp/config.json` (ou `REGYBOX_CONFIG`)
e no keyring (serviço `regybox-mcp`); `REGYBOX_BOX`/`REGYBOX_EMAIL`/`REGYBOX_PASSWORD` têm prioridade.
`regybox-mcp boxes <nome>` lista ids. Endpoints e regras em [CLAUDE.md](CLAUDE.md).
