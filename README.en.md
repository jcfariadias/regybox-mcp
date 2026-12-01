[Português](README.md) · **English**

# Regybox MCP (unofficial)

> [!WARNING]
> **Unofficial project.** Not made, endorsed or supported by Regybox. It uses your account through Regybox's web app,
> just like a browser does. If Regybox changes its app, this may break until it is updated. Questions or problems:
> open an [issue here](https://github.com/jcfariadias/regybox-mcp/issues), not with Regybox support.

Connect your Regybox account to an AI assistant and ask in plain language: *"What's tomorrow's WOD?"*,
*"Which classes are on Thursday afternoon?"*, *"Book me into the 7am class"*, *"Cancel my Friday booking"*.
The assistant only books or cancels after you confirm.

Works with any app that supports **MCP** (the open standard for connecting tools to AI assistants):
Claude, Cursor, VS Code, LM Studio and others. **So far it has only been tested with Claude.**
The setup prompts are in Portuguese; your assistant will answer you in English.

## Setup (10 minutes)

You need an MCP-capable app and your Regybox account (e-mail and password).

**1. Install uv.** Open a command window and paste the line for your system:

| System | Open | Paste |
|---|---|---|
| Windows | Start menu → **PowerShell** | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Mac / Linux | **Terminal** | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Then **close the window and open a new one**.

**2. Pick your box and sign in:**

```
uvx --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp setup
```

Type part of your box name (e.g. `alges`) and pick its number from the list, then your e-mail and password
(nothing shows while typing; that's normal). It only saves if the login works. On a Mac, allow the Keychain prompt.

**3. Connect your app.** Most MCP apps use a config file with this block:

```json
{
  "mcpServers": {
    "regybox": {
      "command": "PATH-TO-UVX",
      "args": ["--from", "https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip", "regybox-mcp"]
    }
  }
}
```

To get `PATH-TO-UVX`, run `which uvx` (Mac/Linux) or `where.exe uvx` (Windows) and copy the result.
Example for a user called `ana`:

| System | The command prints | In the file it becomes |
|---|---|---|
| Windows | `C:\Users\ana\.local\bin\uvx.exe` | `"command": "C:\\Users\\ana\\.local\\bin\\uvx.exe",` |
| Mac | `/Users/ana/.local/bin/uvx` | `"command": "/Users/ana/.local/bin/uvx",` |
| Linux | `/home/ana/.local/bin/uvx` | `"command": "/home/ana/.local/bin/uvx",` |

On Windows, each `\` becomes `\\`. If the file already lists other tools, just add the `"regybox"` block. Save and **quit the app completely** before reopening it.

| App | Where | Status |
|---|---|---|
| Claude Desktop | **Windows:** press Windows key + R, paste `notepad %APPDATA%\Claude\claude_desktop_config.json` and Enter (if asked, create the file).<br>**Mac:** Claude menu → Settings → Developer → Edit Config | ✅ tested |
| Claude Code | no file: `claude mcp add --scope user regybox -- uvx --from <link above> regybox-mcp` | ✅ tested |
| Cursor | Settings → MCP (`~/.cursor/mcp.json`) | not tested |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` | not tested |
| LM Studio | Program → Install → Edit mcp.json | not tested |
| VS Code | *MCP: Add Server* command; use `"servers"` instead of `"mcpServers"` and `"type": "stdio"` | not tested |

Another app? Look for "MCP server" in its settings; if it takes a `command` + `args`, it will work.

## Using it

Ask *"Which classes are on today at Regybox?"* and allow the "regybox" tool when the app asks.
To switch box, ask *"switch my box to …"*. To change account or password, repeat step 2.
**Never type your password in the chat**: the assistant doesn't need it.

## Common problems

| Message | Fix |
|---|---|
| `uvx` not recognized / `command not found` | Close and reopen the window after step 1. |
| `Login falhou: Acesso negado` (access denied) | Wrong e-mail, password or box. |
| The app doesn't show Regybox | Check `PATH-TO-UVX` and quit the app completely. |
| `Falta configurar…` (missing configuration) | Do step 2. |

**Updating:** run `uvx --refresh --from <link above> regybox-mcp boxes x` and restart the app.

**Privacy:** everything stays on your computer. The password goes to the system password manager
(or, without one, a file only you can read). The program only talks to the Regybox website, and the
assistant never sees your password.

## For developers

```
python3 -m venv .venv && source .venv/bin/activate && pip install -e . pytest && pytest -q
```

stdio MCP server. `regybox-mcp setup` saves to `~/.config/regybox-mcp/config.json` (or `REGYBOX_CONFIG`)
and the keyring (service `regybox-mcp`); `REGYBOX_BOX`/`REGYBOX_EMAIL`/`REGYBOX_PASSWORD` take priority.
`regybox-mcp boxes <name>` lists ids. Endpoints and rules in [CLAUDE.md](CLAUDE.md) (Portuguese).
