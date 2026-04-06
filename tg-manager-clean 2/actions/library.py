"""
Library of Telegram actions that can be executed on accounts.
Each action is an async function: action(client, **params) -> str (result message)
"""
from telethon import TelegramClient
from telethon.tl.functions.channels import JoinChannelRequest, LeaveChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest
from telethon.errors import UserAlreadyParticipantError, InviteHashExpiredError


# ─── ACCOUNT INFO ──────────────────────────────────────────────────────────────

async def get_account_info(client: TelegramClient, **_) -> str:
    me = await client.get_me()
    lines = [
        f"👤 Name:     {me.first_name or ''} {me.last_name or ''}".strip(),
        f"📱 Phone:    {me.phone}",
        f"🔖 Username: @{me.username}" if me.username else "🔖 Username: none",
        f"🆔 ID:       {me.id}",
        f"🤖 Bot:      {'Yes' if me.bot else 'No'}",
        f"✅ Verified: {'Yes' if me.verified else 'No'}",
    ]
    return "\n".join(lines)


# ─── GROUPS / CHANNELS ─────────────────────────────────────────────────────────

async def join_by_username(client: TelegramClient, username: str = "", **_) -> str:
    if not username:
        return "❌ Please provide a username or link"
    username = username.strip().lstrip("@").replace("https://t.me/", "")
    try:
        await client(JoinChannelRequest(username))
        return f"✅ Joined @{username}"
    except UserAlreadyParticipantError:
        return f"ℹ️ Already a member of @{username}"
    except Exception as e:
        return f"❌ Error: {e}"


async def join_by_invite_link(client: TelegramClient, invite_hash: str = "", **_) -> str:
    if not invite_hash:
        return "❌ Please provide an invite hash (part after t.me/+ or t.me/joinchat/)"
    invite_hash = invite_hash.strip().replace("https://t.me/+", "").replace("https://t.me/joinchat/", "")
    try:
        await client(ImportChatInviteRequest(invite_hash))
        return "✅ Joined via invite link"
    except UserAlreadyParticipantError:
        return "ℹ️ Already a member of this group"
    except InviteHashExpiredError:
        return "❌ Invite link expired or invalid"
    except Exception as e:
        return f"❌ Error: {e}"


async def leave_group(client: TelegramClient, username: str = "", **_) -> str:
    if not username:
        return "❌ Please provide a group/channel username"
    username = username.strip().lstrip("@").replace("https://t.me/", "")
    try:
        entity = await client.get_entity(username)
        await client(LeaveChannelRequest(entity))
        return f"✅ Left @{username}"
    except Exception as e:
        return f"❌ Error: {e}"


async def list_my_groups(client: TelegramClient, **_) -> str:
    dialogs = await client.get_dialogs()
    groups = [d for d in dialogs if d.is_group or d.is_channel]
    if not groups:
        return "ℹ️ No groups or channels found"
    lines = []
    for g in groups[:30]:
        t = "📢" if g.is_channel else "👥"
        username = f"@{g.entity.username}" if getattr(g.entity, "username", None) else "(no username)"
        lines.append(f"{t} {g.name} — {username}")
    if len(groups) > 30:
        lines.append(f"... and {len(groups) - 30} more")
    return "\n".join(lines)


# ─── MESSAGING ─────────────────────────────────────────────────────────────────

async def send_message(client: TelegramClient, target: str = "", text: str = "", **_) -> str:
    if not target or not text:
        return "❌ Recipient and message text are required"
    target = target.strip().lstrip("@")
    try:
        await client.send_message(target, text)
        return f"✅ Message sent to @{target}"
    except Exception as e:
        return f"❌ Error: {e}"


async def send_message_to_group(client: TelegramClient, group: str = "", text: str = "", **_) -> str:
    if not group or not text:
        return "❌ Group and message text are required"
    group = group.strip().lstrip("@")
    try:
        await client.send_message(group, text)
        return f"✅ Message sent to @{group}"
    except Exception as e:
        return f"❌ Error: {e}"


# ─── PROFILE ───────────────────────────────────────────────────────────────────

async def change_username(client: TelegramClient, new_username: str = "", **_) -> str:
    if not new_username:
        return "❌ Please provide a new username"
    new_username = new_username.strip().lstrip("@")
    try:
        from telethon.tl.functions.account import UpdateUsernameRequest
        await client(UpdateUsernameRequest(new_username))
        return f"✅ Username changed to @{new_username}"
    except Exception as e:
        return f"❌ Error: {e}"


async def change_bio(client: TelegramClient, bio: str = "", **_) -> str:
    try:
        from telethon.tl.functions.account import UpdateProfileRequest
        await client(UpdateProfileRequest(about=bio))
        return "✅ Bio updated"
    except Exception as e:
        return f"❌ Error: {e}"


async def change_name(client: TelegramClient, first_name: str = "", last_name: str = "", **_) -> str:
    try:
        from telethon.tl.functions.account import UpdateProfileRequest
        await client(UpdateProfileRequest(first_name=first_name, last_name=last_name))
        return f"✅ Name changed to {first_name} {last_name}"
    except Exception as e:
        return f"❌ Error: {e}"


# ─── CONTACTS / USERS ──────────────────────────────────────────────────────────

async def get_user_info(client: TelegramClient, username: str = "", **_) -> str:
    if not username:
        return "❌ Please provide a username"
    username = username.strip().lstrip("@")
    try:
        entity = await client.get_entity(username)
        lines = [
            f"👤 Name:     {entity.first_name or ''} {entity.last_name or ''}".strip(),
            f"🔖 Username: @{entity.username}" if entity.username else "🔖 Username: none",
            f"🆔 ID: {entity.id}",
            f"🤖 Bot: {'Yes' if entity.bot else 'No'}",
        ]
        return "\n".join(lines)
    except Exception as e:
        return f"❌ Error: {e}"


async def get_chat_members(client: TelegramClient, group: str = "", limit: str = "20", **_) -> str:
    if not group:
        return "❌ Please provide a group username"
    group = group.strip().lstrip("@")
    try:
        limit_int = int(limit)
        members = await client.get_participants(group, limit=limit_int)
        lines = [f"👥 Members of @{group} (first {limit_int}):"]
        for m in members:
            uname = f"@{m.username}" if m.username else "(no username)"
            lines.append(f"  • {m.first_name or ''} {uname}")
        return "\n".join(lines)
    except Exception as e:
        return f"❌ Error: {e}"


# ─── TELEGRAM CODE ─────────────────────────────────────────────────────────────

async def get_telegram_code(client: TelegramClient, **_) -> str:
    """Read the latest message from Telegram system (777000) — login codes live there."""
    try:
        messages = await client.get_messages(777000, limit=3)
        if not messages:
            return "ℹ️ No messages from Telegram"

        lines = ["📨 Latest messages from Telegram:\n"]
        for msg in messages:
            import datetime
            ts = msg.date.strftime("%d.%m.%Y %H:%M:%S")
            lines.append(f"🕐 {ts}")
            lines.append(f"   {msg.text}\n")

        return "\n".join(lines)
    except Exception as e:
        return f"❌ Error: {e}"


# ─── ACTION REGISTRY ───────────────────────────────────────────────────────────

ACTIONS = {
    "📋 Account info": {
        "fn": get_account_info,
        "params": [],
        "desc": "Show information about the selected account",
    },
    "✅ Join (username)": {
        "fn": join_by_username,
        "params": [("username", "Username or link (e.g. @durov or https://t.me/durov)")],
        "desc": "Join a group or channel by username",
    },
    "🔗 Join (invite link)": {
        "fn": join_by_invite_link,
        "params": [("invite_hash", "Invite hash (part after t.me/+ or t.me/joinchat/)")],
        "desc": "Join a private group via invite link",
    },
    "🚪 Leave group/channel": {
        "fn": leave_group,
        "params": [("username", "Group/channel username")],
        "desc": "Leave a group or channel",
    },
    "📋 My groups and channels": {
        "fn": list_my_groups,
        "params": [],
        "desc": "Show list of account groups and channels",
    },
    "💬 Send message to user": {
        "fn": send_message,
        "params": [
            ("target", "Recipient username"),
            ("text", "Message text"),
        ],
        "desc": "Send a private message",
    },
    "📢 Send message to group": {
        "fn": send_message_to_group,
        "params": [
            ("group", "Group username"),
            ("text", "Message text"),
        ],
        "desc": "Send a message to a group/channel",
    },
    "🔖 Change username": {
        "fn": change_username,
        "params": [("new_username", "New username (without @)")],
        "desc": "Change account username",
    },
    "📝 Change bio": {
        "fn": change_bio,
        "params": [("bio", "New bio (can be empty)")],
        "desc": "Change profile bio",
    },
    "👤 Change name": {
        "fn": change_name,
        "params": [
            ("first_name", "First name"),
            ("last_name", "Last name (optional)"),
        ],
        "desc": "Change account first and last name",
    },
    "🔍 User info": {
        "fn": get_user_info,
        "params": [("username", "User username")],
        "desc": "Get public information about any user",
    },
    "👥 Group members": {
        "fn": get_chat_members,
        "params": [
            ("group", "Group username"),
            ("limit", "Limit (default 20)"),
        ],
        "desc": "Get list of group members",
    },
    "🔑 Get Telegram code": {
        "fn": get_telegram_code,
        "params": [],
        "desc": "Show latest messages from Telegram (login codes from new devices)",
    },
}
