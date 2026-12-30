"""Configurazione una tantum: salva indirizzo e password nel Gestore credenziali di Windows
e verifica che il login IMAP su Aruba funzioni.

Uso:  uv run setup_account.py
"""

import getpass
import sys

import keyring

from aruba_common import KEYRING_ACCOUNT_KEY, KEYRING_SERVICE, imap_connect, list_folders_raw


def main() -> None:
    current = keyring.get_password(KEYRING_SERVICE, KEYRING_ACCOUNT_KEY)
    prompt = f"Indirizzo email Aruba [{current}]: " if current else "Indirizzo email Aruba: "
    email_addr = input(prompt).strip() or (current or "")
    if "@" not in email_addr:
        sys.exit("Indirizzo non valido.")

    password = getpass.getpass("Password della casella (non viene mostrata): ")
    if not password:
        sys.exit("Password vuota, annullato.")

    print("Verifico il login su imaps.aruba.it ...")
    try:
        with imap_connect(email_addr, password) as conn:
            folders = list_folders_raw(conn)
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"Login fallito: {exc}\nNiente è stato salvato.")

    keyring.set_password(KEYRING_SERVICE, KEYRING_ACCOUNT_KEY, email_addr)
    keyring.set_password(KEYRING_SERVICE, email_addr, password)
    print(f"OK. Credenziali salvate nel Gestore credenziali di Windows (servizio '{KEYRING_SERVICE}').")
    print("Cartelle trovate:", ", ".join(f["name"] for f in folders))


if __name__ == "__main__":
    main()
