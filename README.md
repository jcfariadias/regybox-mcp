# Regybox no Claude

Fala com o Claude sobre os teus treinos no Regybox:

- *"Qual é o WOD de amanhã?"*
- *"Que aulas há na quinta à tarde? Ainda há vagas?"*
- *"Reserva-me a aula das 7h de amanhã."*
- *"Cancela a minha reserva de sexta."*

O Claude mostra sempre o que vai fazer e só reserva ou cancela depois de tu confirmares.

> Projeto não oficial, feito por um atleta para uso pessoal. Não tem ligação ao Regybox.
> Se o Regybox mudar a aplicação, isto pode deixar de funcionar até ser atualizado.

---

## O que precisas

- A app **Claude Desktop** ([claude.ai/download](https://claude.ai/download)) no Windows ou Mac.
  No Linux usa o **Claude Code** (ver [Linux](#linux)).
- A tua conta Regybox (o e-mail e a password com que entras na app).
- Uns 10 minutos.

A instalação tem 3 passos: instalar o **uv** (um programa que trata do resto), configurar a tua box e conta,
e ligar ao Claude.

---

## Windows

### 1. Instalar o uv
Abre o menu Iniciar, escreve **PowerShell** e abre-o. Copia esta linha, cola (clique com o botão direito) e carrega Enter:

```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Quando terminar, **fecha o PowerShell e abre outro**.

### 2. Escolher a box e entrar na conta
No novo PowerShell, cola:

```
uvx --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp setup
```

Vai perguntar-te ([ver exemplo](#como-é-o-passo-2)):
1. **o nome da tua box**: escreve parte do nome (ex.: `alges`) e escolhe o número certo da lista;
2. **o teu e-mail** do Regybox;
3. **a tua password**: enquanto escreves não aparece nada no ecrã. É normal.

Testa o login e, se der certo, guarda tudo. A password fica guardada de forma segura no Windows.

### 3. Ligar ao Claude Desktop
1. Abre o Claude Desktop → **Settings** (Definições) → **Developer** → **Edit Config**.
   Abre uma pasta com o ficheiro `claude_desktop_config.json`; abre-o com o Bloco de Notas.
2. Substitui o conteúdo por isto, trocando `O-TEU-NOME` pelo nome da tua pasta de utilizador
   (o que aparece em `C:\Users\...`):

```json
{
  "mcpServers": {
    "regybox": {
      "command": "C:\\Users\\O-TEU-NOME\\.local\\bin\\uvx.exe",
      "args": ["--from", "https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip", "regybox-mcp"]
    }
  }
}
```

3. Guarda o ficheiro, **fecha o Claude Desktop por completo** (também no ícone junto ao relógio) e volta a abri-lo.

Se já tinhas outras coisas nesse ficheiro, acrescenta só o bloco `"regybox": {...}` dentro de `"mcpServers"`.

---

## Mac

### 1. Instalar o uv
Abre o **Terminal** (Cmd + Espaço, escreve *Terminal*). Cola esta linha e carrega Enter:

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Quando terminar, **fecha o Terminal e abre outro**.

### 2. Escolher a box e entrar na conta
No novo Terminal, cola:

```
uvx --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp setup
```

Vai perguntar o nome da box (escolhes da lista), o e-mail e a password. Enquanto escreves a password
não aparece nada no ecrã. É normal. Se o Mac pedir acesso ao **Porta-chaves** (Keychain), aceita:
é onde a password fica guardada.

### 3. Ligar ao Claude Desktop
1. Abre o Claude Desktop → **Settings** → **Developer** → **Edit Config**. Abre o ficheiro
   `claude_desktop_config.json` (com o TextEdit, por exemplo).
2. Substitui o conteúdo por isto, trocando `O-TEU-NOME` pelo teu nome de utilizador do Mac
   (para o descobrir, escreve `whoami` no Terminal):

```json
{
  "mcpServers": {
    "regybox": {
      "command": "/Users/O-TEU-NOME/.local/bin/uvx",
      "args": ["--from", "https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip", "regybox-mcp"]
    }
  }
}
```

3. Guarda, sai do Claude Desktop por completo (Cmd + Q) e volta a abri-lo.

---

## Linux

O Claude Desktop não existe para Linux; usa o [Claude Code](https://docs.claude.com/en/docs/claude-code).

```
curl -LsSf https://astral.sh/uv/install.sh | sh
# fecha e reabre o terminal, depois:
uvx --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp setup
claude mcp add --scope user regybox -- uvx --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp
```

Se o teu sistema não tiver um gestor de passwords (comum em servidores ou WSL), a password fica num
ficheiro que só o teu utilizador consegue ler. O setup avisa quando isso acontece.

---

## Como saber se funcionou

No Claude, pergunta: **"Que aulas há hoje no Regybox?"**
Na primeira vez o Claude pede autorização para usar a ferramenta "regybox": aceita.

## Como é o passo 2

```
A carregar a lista de boxes…
Nome da tua box (ou parte dele): crossfit lisboa
   1. CrossFit Lisboa  (id 305)
   2. CrossFit Alges | Hybrid Lisboa  (id 314)
Número da box (Enter para pesquisar de novo): 1
E-mail da conta: ana@exemplo.pt
Password (não aparece no ecrã):
A testar o login…
Guardado: CrossFit Lisboa (id 305), ana@exemplo.pt.
Password guardada no keyring do sistema.
```

## Mudar de box ou de conta

- **Outra box:** diz ao Claude *"muda a minha box para …"*. Ele procura e pergunta qual é.
- **Outra conta ou password nova:** volta a correr o passo 2.

O Claude nunca te pede a password no chat. Se pedir, não a escrevas lá: corre o passo 2.

## Problemas comuns

| O que aparece | O que fazer |
|---|---|
| `uvx` não é reconhecido / `command not found` | Fecha e volta a abrir o PowerShell ou Terminal depois do passo 1. |
| `Login falhou: Acesso negado` | E-mail, password ou box errados. Confirma que entras na app do Regybox com esses dados e nessa box. |
| O Claude não mostra o Regybox | Confirma o caminho em `"command"` (o teu nome de utilizador) e fecha o Claude Desktop **por completo** antes de o abrir. |
| `Falta configurar…` | Ainda não fizeste o passo 2 (ou foi cancelado). |

## Atualizar

Para receber a versão mais recente, corre uma vez:

```
uvx --refresh --from https://github.com/jcfariadias/regybox-mcp/archive/refs/heads/main.zip regybox-mcp boxes x
```

e reinicia o Claude Desktop.

## Privacidade

- Os teus dados ficam só no teu computador: a box e o e-mail num ficheiro de configuração, a password no
  gestor de passwords do sistema (Credential Manager no Windows, Porta-chaves no Mac).
- O programa só fala com o site do Regybox, tal como a app faz.
- O Claude vê as aulas e o WOD que pedes, mas nunca a tua password.

---

## Para quem desenvolve

```
python3 -m venv .venv && source .venv/bin/activate && pip install -e . pytest
pytest -q
regybox-mcp setup        # ou REGYBOX_BOX / REGYBOX_EMAIL / REGYBOX_PASSWORD no ambiente (têm prioridade)
regybox-mcp boxes <nome> # lista ids de boxes
```

Configuração em `~/.config/regybox-mcp/config.json` (ou `REGYBOX_CONFIG`); password no keyring
(serviço `regybox-mcp`) ou, sem keyring, no mesmo ficheiro com permissões 600.

Ferramentas MCP: `ver_configuracao`, `procurar_box`, `configurar_box`, `ver_wod`, `listar_aulas`,
`reservar_aula`, `cancelar_reserva` (estas duas só executam com `confirmar=True`).
Detalhes dos endpoints e regras em [CLAUDE.md](CLAUDE.md).
