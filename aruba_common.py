"""Funzioni IMAP condivise tra il server MCP e lo script di setup."""

from __future__ import annotations

import base64
import imaplib
import os
import re
import ssl
from contextlib import contextmanager
from typing import Iterator

import keyring

IMAP_HOST = os.environ.get("ARUBA_IMAP_HOST", "imaps.aruba.it")
IMAP_PORT = int(os.environ.get("ARUBA_IMAP_PORT", "993"))

KEYRING_SERVICE = "aruba-mcp"
KEYRING_ACCOUNT_KEY = "__account__"

# Nomi di ripiego se il server non dichiara le cartelle speciali (RFC 6154).
SPECIAL_FALLBACKS = {
    "\\Drafts": ["Drafts", "INBOX.Drafts", "Bozze", "INBOX.Bozze"],
    "\\Trash": ["Trash", "INBOX.Trash", "Cestino", "INBOX.Cestino"],
    "\\Sent": ["Sent", "INBOX.Sent", "Posta inviata", "INBOX.Posta inviata"],
    "\\Junk": ["Spam", "INBOX.Spam", "Junk", "INBOX.Junk"],
}


def get_credentials() -> tuple[str, str]:
    email_addr = keyring.get_password(KEYRING_SERVICE, KEYRING_ACCOUNT_KEY)
    password = keyring.get_password(KEYRING_SERVICE, email_addr) if email_addr else None
    if not email_addr or not password:
        raise RuntimeError(
            "Credenziali Aruba non configurate. Esegui una volta: "
            "uv run setup_account.py"
        )
    return email_addr, password


@contextmanager
def imap_connect(email_addr: str | None = None, password: str | None = None) -> Iterator[imaplib.IMAP4_SSL]:
    if email_addr is None or password is None:
        email_addr, password = get_credentials()
    conn = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT, ssl_context=ssl.create_default_context(), timeout=30)
    try:
        conn.login(email_addr, password)
        yield conn
    finally:
        try:
            conn.logout()
        except Exception:  # noqa: BLE001
            pass


# --- Nomi cartella: UTF-7 modificato (RFC 3501 §5.1.3) -----------------------------------------

def utf7_decode(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        if s[i] == "&":
            j = s.index("-", i)
            if j == i + 1:
                out.append("&")
            else:
                chunk = s[i + 1 : j].replace(",", "/")
                chunk += "=" * (-len(chunk) % 4)
                out.append(base64.b64decode(chunk).decode("utf-16-be"))
            i = j + 1
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def utf7_encode(s: str) -> str:
    out: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            b64 = base64.b64encode("".join(buf).encode("utf-16-be")).decode().rstrip("=")
            out.append("&" + b64.replace("/", ",") + "-")
            buf.clear()

    for ch in s:
        if 0x20 <= ord(ch) <= 0x7E:
            flush()
            out.append("&-" if ch == "&" else ch)
        else:
            buf.append(ch)
    flush()
    return "".join(out)


def quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def mailbox_arg(name: str) -> str:
    """Nome cartella leggibile -> argomento IMAP quotato."""
    return quote(utf7_encode(name))


_LIST_RE = re.compile(rb'\((?P<flags>[^)]*)\) (?P<delim>"[^"]*"|NIL) (?P<name>.*)')


def list_folders_raw(conn: imaplib.IMAP4) -> list[dict]:
    typ, data = conn.list()
    if typ != "OK":
        raise RuntimeError(f"LIST fallito: {data}")
    folders = []
    for item in data:
        if item is None:
            continue
        if isinstance(item, tuple):  # nome inviato come literal
            head, raw_name = item[0], item[1]
        else:
            head, raw_name = item, None
        m = _LIST_RE.match(head)
        if not m:
            continue
        flags = m.group("flags").decode().split()
        if raw_name is None:
            raw_name = m.group("name").strip()
            if raw_name.startswith(b'"') and raw_name.endswith(b'"'):
                raw_name = raw_name[1:-1].replace(b'\\"', b'"').replace(b"\\\\", b"\\")
        folders.append({"name": utf7_decode(raw_name.decode()), "flags": flags})
    return folders


def find_special(conn: imaplib.IMAP4, special: str) -> str:
    """Trova la cartella speciale (\\Drafts, \\Trash, ...) per flag o per nome."""
    folders = list_folders_raw(conn)
    for f in folders:
        if any(fl.lower() == special.lower() for fl in f["flags"]):
            return f["name"]
    names = {f["name"].lower(): f["name"] for f in folders}
    for candidate in SPECIAL_FALLBACKS.get(special, []):
        if candidate.lower() in names:
            return names[candidate.lower()]
    raise RuntimeError(f"Cartella {special} non trovata. Cartelle disponibili: {[f['name'] for f in folders]}")
