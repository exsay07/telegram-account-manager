"""
Terminal UI for Telegram Multi-Account Manager.
Uses simple input() prompts — works everywhere without extra deps.
"""
import asyncio
import os
import sys
from core.accounts import (
    login_account, confirm_code, confirm_2fa,
    list_accounts, get_connected_client, remove_account
)
from actions.library import ACTIONS

# ─── COLORS ────────────────────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
DIM    = "\033[2m"
BLUE   = "\033[94m"

def c(text, color): return f"{color}{text}{RESET}"
def clear(): os.system("cls" if os.name == "nt" else "clear")

# ─── BANNER ────────────────────────────────────────────────────────────────────

BANNER = f"""
{CYAN}{BOLD}╔══════════════════════════════════════════╗
║    🚀  TG Multi-Account Manager         ║
║    Manage multiple Telegram accounts    ║
╚══════════════════════════════════════════╝{RESET}
"""

# ─── HELPERS ───────────────────────────────────────────────────────────────────

def print_banner():
    clear()
    print(BANNER)

def prompt(text, default=""):
    val = input(f"{CYAN}➤{RESET} {text}: ").strip()
    return val if val else default

def print_menu(title: str, options: list[str]):
    print(f"\n{BOLD}{YELLOW}── {title} ──{RESET}")
    for i, opt in enumerate(options, 1):
        print(f"  {DIM}{i}.{RESET} {opt}")
    print(f"  {DIM}0.{RESET} ◀ Back")

def pick(options: list[str]) -> int:
    """Returns 1-based index, or 0 for back."""
    while True:
        raw = input(f"\n{CYAN}Choice{RESET} [0-{len(options)}]: ").strip()
        if raw.isdigit():
            n = int(raw)
            if 0 <= n <= len(options):
                return n
        print(c("  Invalid choice", RED))

def success(msg): print(f"\n{GREEN}✓ {msg}{RESET}")
def error(msg):   print(f"\n{RED}✗ {msg}{RESET}")
def info(msg):    print(f"\n{BLUE}ℹ {msg}{RESET}")
def warn(msg):    print(f"\n{YELLOW}⚠ {msg}{RESET}")

def pause():
    input(f"\n{DIM}[Press Enter to continue]{RESET}")

# ─── LOGIN FLOW ────────────────────────────────────────────────────────────────

async def login_flow():
    print_banner()
    print(f"{BOLD}🔑 Add new account{RESET}\n")
    print(f"{DIM}Get your API ID and API Hash at https://my.telegram.org{RESET}\n")

    phone    = prompt("Phone number (e.g. +380991234567)")
    api_id   = prompt("API ID")
    api_hash = prompt("API Hash")

    if not phone or not api_id or not api_hash:
        error("All fields are required")
        pause()
        return

    try:
        api_id_int = int(api_id)
    except ValueError:
        error("API ID must be a number")
        pause()
        return

    info("Connecting...")
    client, status = await login_account(phone, api_id_int, api_hash)

    if status == "already_authorized":
        success("Account already authorized and saved!")
        pause()
        return

    if status.startswith("error:"):
        error(status[6:])
        pause()
        return

    info("Code sent to your Telegram")
    code = prompt("Enter confirmation code")

    ok, msg = await confirm_code(client, phone, code, api_id_int, api_hash)

    if ok:
        success(msg)
        pause()
        return

    if msg == "2fa_required":
        warn("2FA password required")
        password = prompt("2FA Password")
        ok2, msg2 = await confirm_2fa(client, phone, password, api_id_int, api_hash)
        if ok2:
            success(msg2)
        else:
            error(msg2)
        pause()
        return

    error(msg)
    pause()

# ─── ACCOUNTS LIST ─────────────────────────────────────────────────────────────

async def accounts_menu():
    while True:
        print_banner()
        accounts = list_accounts()

        if not accounts:
            info("No saved accounts. Add your first one!")
            pause()
            return

        print(f"{BOLD}📱 Saved accounts:{RESET}\n")
        for i, acc in enumerate(accounts, 1):
            print(f"  {DIM}{i}.{RESET} {GREEN}{acc['name']}{RESET}  {DIM}{acc['phone']}{RESET}")

        print(f"\n  {DIM}d.{RESET} Delete account")
        print(f"  {DIM}0.{RESET} ◀ Back")

        choice = input(f"\n{CYAN}Choice{RESET}: ").strip().lower()

        if choice == "0":
            return
        if choice == "d":
            await delete_account_flow(accounts)
            continue
        if choice.isdigit():
            n = int(choice)
            if 1 <= n <= len(accounts):
                await account_actions_menu(accounts[n - 1])

async def delete_account_flow(accounts):
    print_banner()
    print(f"{BOLD}🗑 Delete account{RESET}\n")
    for i, acc in enumerate(accounts, 1):
        print(f"  {i}. {acc['name']} ({acc['phone']})")
    print("  0. Back")

    choice = input(f"\n{CYAN}Choice{RESET}: ").strip()
    if choice.isdigit():
        n = int(choice)
        if 1 <= n <= len(accounts):
            acc = accounts[n - 1]
            confirm = input(f"{YELLOW}Delete {acc['name']} ({acc['phone']})? [y/N]{RESET}: ").strip().lower()
            if confirm == "y":
                await remove_account(acc["phone"])
                success(f"Account {acc['phone']} removed")
                pause()

# ─── ACTIONS MENU ──────────────────────────────────────────────────────────────

async def account_actions_menu(acc: dict):
    action_names = list(ACTIONS.keys())

    while True:
        print_banner()
        print(f"{BOLD}Account: {GREEN}{acc['name']}{RESET}  {DIM}{acc['phone']}{RESET}\n")

        print_menu("Actions library", action_names)
        choice = pick(action_names)

        if choice == 0:
            return

        action_name = action_names[choice - 1]
        action = ACTIONS[action_name]

        await run_action(acc, action_name, action)

async def run_action(acc: dict, action_name: str, action: dict):
    print_banner()
    print(f"{BOLD}{action_name}{RESET}")
    print(f"{DIM}{action['desc']}{RESET}\n")

    params = {}
    for param_key, param_label in action["params"]:
        val = prompt(param_label)
        params[param_key] = val

    info("Running...")

    client = await get_connected_client(acc["phone"])
    if not client:
        error("Could not connect to account. Session may have expired.")
        pause()
        return

    try:
        result = await action["fn"](client, **params)
        print(f"\n{result}")
    except Exception as e:
        error(f"Error: {e}")
    finally:
        await client.disconnect()

    pause()

# ─── BATCH ACTIONS ─────────────────────────────────────────────────────────────

async def batch_actions_menu():
    """Run one action on multiple selected accounts."""
    accounts = list_accounts()
    if not accounts:
        info("No accounts found")
        pause()
        return

    print_banner()
    print(f"{BOLD}⚡ Batch — Run action on multiple accounts{RESET}\n")
    print("Select accounts (comma-separated, e.g. 1,2,3 or 'all'):\n")

    for i, acc in enumerate(accounts, 1):
        print(f"  {i}. {acc['name']} ({acc['phone']})")

    raw = input(f"\n{CYAN}Accounts{RESET}: ").strip()
    if raw.lower() == "all":
        selected = accounts
    else:
        indices = [int(x.strip()) - 1 for x in raw.split(",") if x.strip().isdigit()]
        selected = [accounts[i] for i in indices if 0 <= i < len(accounts)]

    if not selected:
        error("No accounts selected")
        pause()
        return

    action_names = list(ACTIONS.keys())
    print_menu("Select action", action_names)
    choice = pick(action_names)
    if choice == 0:
        return

    action_name = action_names[choice - 1]
    action = ACTIONS[action_name]

    print_banner()
    print(f"{BOLD}Batch: {action_name}{RESET}\n")

    params = {}
    for param_key, param_label in action["params"]:
        val = prompt(param_label)
        params[param_key] = val

    info(f"Running on {len(selected)} account(s)...\n")

    delay_raw = prompt("Delay between accounts in seconds (0 = no delay)", "0")
    try:
        delay = float(delay_raw)
    except ValueError:
        delay = 0.0

    for acc in selected:
        print(f"\n{CYAN}▶ {acc['name']} ({acc['phone']}){RESET}")
        client = await get_connected_client(acc["phone"])
        if not client:
            error("  Could not connect")
            continue
        try:
            result = await action["fn"](client, **params)
            print(f"  {result}")
        except Exception as e:
            error(f"  Error: {e}")
        finally:
            await client.disconnect()

        if delay > 0:
            await asyncio.sleep(delay)

    success("Batch completed!")
    pause()

# ─── MAIN MENU ─────────────────────────────────────────────────────────────────

async def run_ui():
    while True:
        print_banner()

        accounts = list_accounts()
        acc_count = len(accounts)
        acc_label = f"{GREEN}{acc_count} account(s){RESET}" if acc_count else f"{RED}no accounts{RESET}"

        print(f"  Accounts: {acc_label}\n")

        options = [
            "➕ Add account",
            "📱 My accounts / Account actions",
            "⚡ Batch — action on multiple accounts",
            "❌ Exit",
        ]
        print_menu("Main menu", options)
        choice = pick(options)

        if choice == 1:
            await login_flow()
        elif choice == 2:
            await accounts_menu()
        elif choice == 3:
            await batch_actions_menu()
        elif choice == 4 or choice == 0:
            print(c("\nGoodbye! 👋\n", CYAN))
            sys.exit(0)
