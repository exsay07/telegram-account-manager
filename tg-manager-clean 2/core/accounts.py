"""
Account management: login, session persistence, multi-account handling.
"""
import os
import json
import asyncio
from pathlib import Path
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError

SESSIONS_DIR = Path(__file__).parent.parent / "sessions"
ACCOUNTS_FILE = SESSIONS_DIR / "accounts.json"
SESSIONS_DIR.mkdir(exist_ok=True)


def load_accounts() -> dict:
    if ACCOUNTS_FILE.exists():
        with open(ACCOUNTS_FILE, "r") as f:
            return json.load(f)
    return {}


def save_accounts(accounts: dict):
    with open(ACCOUNTS_FILE, "w") as f:
        json.dump(accounts, f, indent=2)


def get_client(phone: str, api_id: int, api_hash: str) -> TelegramClient:
    session_path = str(SESSIONS_DIR / phone.replace("+", ""))
    return TelegramClient(session_path, api_id, api_hash)


async def login_account(phone: str, api_id: int, api_hash: str) -> tuple[TelegramClient, str]:
    """
    Login a Telegram account. Returns (client, status).
    status: 'ok' | 'already_authorized' | 'error'
    """
    client = get_client(phone, api_id, api_hash)
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        accounts = load_accounts()
        accounts[phone] = {"api_id": api_id, "api_hash": api_hash, "name": me.first_name}
        save_accounts(accounts)
        return client, "already_authorized"

    try:
        await client.send_code_request(phone)
        return client, "code_sent"
    except Exception as e:
        await client.disconnect()
        return None, f"error:{e}"


async def confirm_code(client: TelegramClient, phone: str, code: str, api_id: int, api_hash: str) -> tuple[bool, str]:
    """Confirm login code. Returns (success, message)."""
    try:
        await client.sign_in(phone, code)
        me = await client.get_me()
        accounts = load_accounts()
        accounts[phone] = {"api_id": api_id, "api_hash": api_hash, "name": me.first_name}
        save_accounts(accounts)
        await client.disconnect()
        return True, f"Success! Hello, {me.first_name}!"
    except SessionPasswordNeededError:
        return False, "2fa_required"
    except PhoneCodeInvalidError:
        return False, "Invalid code. Please try again."
    except Exception as e:
        return False, f"Error: {e}"


async def confirm_2fa(client: TelegramClient, phone: str, password: str, api_id: int, api_hash: str) -> tuple[bool, str]:
    """Confirm 2FA password."""
    try:
        await client.sign_in(password=password)
        me = await client.get_me()
        accounts = load_accounts()
        accounts[phone] = {"api_id": api_id, "api_hash": api_hash, "name": me.first_name}
        save_accounts(accounts)
        await client.disconnect()
        return True, f"Success! Hello, {me.first_name}!"
    except Exception as e:
        return False, f"2FA Error: {e}"


async def get_connected_client(phone: str) -> TelegramClient | None:
    """Returns a connected and authorized client for the given phone."""
    accounts = load_accounts()
    if phone not in accounts:
        return None
    acc = accounts[phone]
    client = get_client(phone, acc["api_id"], acc["api_hash"])
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        return None
    return client


def list_accounts() -> list[dict]:
    accounts = load_accounts()
    result = []
    for phone, data in accounts.items():
        result.append({"phone": phone, "name": data.get("name", "?")})
    return result


async def remove_account(phone: str):
    accounts = load_accounts()
    if phone in accounts:
        del accounts[phone]
        save_accounts(accounts)
    session_file = SESSIONS_DIR / f"{phone.replace('+', '')}.session"
    if session_file.exists():
        session_file.unlink()
