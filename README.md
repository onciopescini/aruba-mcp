# aruba-mcp

[![CI](https://github.com/onciopescini/aruba-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/onciopescini/aruba-mcp/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A **safe-by-design Model Context Protocol (MCP) server** for managing an **Aruba** email mailbox (`imaps.aruba.it:993`) from Claude Code, Claude Desktop, or any MCP-compatible AI client.

*(Versione in italiano più sotto)*

---

## Security by design

Giving an AI agent unrestricted SMTP and IMAP delete access to a business mailbox is a prompt-injection disaster waiting to happen. `aruba-mcp` enforces three hard architectural boundaries:

1. **No plaintext passwords on disk** — `setup_account.py` verifies login over TLS and stores credentials directly in the OS credential vault via `keyring` (**Windows Credential Manager**, **macOS Keychain**, or **Freedesktop Secret Service**). Nothing is ever written to `.env` or JSON config files.
2. **No autonomous sending (Draft-only)** — There is no `send_email` tool. Replies and new messages are saved to the IMAP **Drafts (`Bozze`)** folder with proper `In-Reply-To` / `References` threading so a human reviews and clicks Send in webmail or their mail client.
3. **No permanent deletion** — There is no `EXPUNGE` / hard-delete tool. Moving unwanted messages only routes them to `Trash` (`Cestino`) or `Spam`, and `read_email` opens folders `readonly=True` by default unless `mark_as_read=True` is explicitly requested.
4. **Prompt-injection framing** — The MCP server instructions explicitly classify email subjects, bodies, and attachments as untrusted external data.

 Also supports full **RFC 3501 §5.1.3 modified UTF-7** folder name encoding/decoding and Italian/English special-folder aliases (`bozze`, `cestino`, `posta inviata`, `spam`).

---

## Quick start (English)

Requires Python 3.11+ and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/onciopescini/aruba-mcp.git
cd aruba-mcp

# 1. One-time setup: verifies login and stores credentials in OS Keyring
uv run setup_account.py

# 2. Register with Claude Code
claude mcp add --scope user aruba-mail -- uv --directory /path/to/aruba-mcp run server.py
```

*(Custom IMAP host/port can be overridden via `ARUBA_IMAP_HOST` and `ARUBA_IMAP_PORT` if needed).*

---

## Guida rapida (Italiano)

Server MCP per gestire in sicurezza una casella email **Aruba** via IMAP (`imaps.aruba.it:993`) da Claude Code o Claude Desktop.

### Setup (una volta sola)

```bash
uv --directory C:\percorso\aruba-mcp run setup_account.py
```

Chiede indirizzo e password, verifica il login TLS su Aruba e salva tutto nel **Gestore credenziali di Windows** (servizio `aruba-mcp`, o Keychain su macOS/Linux). Nessuna password viene salvata su file. Per aggiornare la password basta rilanciarlo.

Registrazione in Claude Code:

```bash
claude mcp add --scope user aruba-mail -- uv --directory C:\percorso\aruba-mcp run server.py
```

### Strumenti esposti (MCP Tools)

| Tool | Cosa fa / Description |
| :--- | :--- |
| `list_folders` | Elenca le cartelle IMAP con conteggio totale e non lette / Lists folders with total & unread counts |
| `search_emails` | Cerca per non lette, importanti, mittente, destinatario, oggetto, testo, intervallo date / Filtered IMAP search |
| `read_email` | Legge testo completo + elenco allegati (`readonly` di default, salvo `mark_as_read=True`) / Reads message & attachment metadata |
| `save_attachment` | Salva un allegato in `~/Downloads/aruba-mcp` con protezione traversal / Downloads attachment safely |
| `save_draft` | Crea una bozza in `Bozze` (`Drafts`), anche come risposta con thread + citazione / Creates threaded reply draft |
| `mark_email` | Imposta o rimuove flag letta/non letta, importante/non importante / Toggles `\Seen` and `\Flagged` |
| `move_email` | Sposta tra cartelle (alias: `cestino`, `spam`, `bozze`, `inviata`, `inbox`) / Moves messages across folders |

Scelte di sicurezza non negoziabili: **nessun invio automatico** (le risposte restano in Bozze e si inviano a mano) e **nessuna cancellazione definitiva** (al massimo si sposta nel Cestino).

## License

MIT — see [LICENSE](LICENSE).
