from __future__ import annotations

import html
from io import BytesIO

from fearModule import Command, Module
from pyrogram import Client, raw, utils
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import Message


_MAX_MESSAGE_LENGTH = 3_500


class _NamedBytesIO(BytesIO):
    def __init__(self, content: bytes, name: str) -> None:
        super().__init__(content)
        self.name = name


def _parse_identifier(value: str) -> int | str:
    value = value.strip()
    try:
        return int(value)
    except ValueError:
        return value


async def _send_object(
    client: Client,
    message: Message,
    value: object,
    *,
    filename: str,
    title: str,
) -> None:
    """Send a Kurigram API object's complete public representation."""
    payload = str(value)
    chat_id = message.chat.id

    if len(payload) <= _MAX_MESSAGE_LENGTH:
        await client.send_message(
            chat_id=chat_id,
            text=f"<b>{html.escape(title)}</b>\n<pre>{html.escape(payload)}</pre>",
            parse_mode=ParseMode.HTML,
            reply_to_message_id=message.id,
        )
        return

    document = _NamedBytesIO(payload.encode("utf-8"), filename)
    await client.send_document(
        chat_id=chat_id,
        document=document,
        file_name=filename,
        caption=title,
        reply_to_message_id=message.id,
    )


async def _send_api_error(
    client: Client,
    message: Message,
    error: Exception,
) -> None:
    error_text = str(error)
    if "PEER_ID_INVALID" in error_text or "PeerIdInvalid" in error_text:
        error_text = (
            "Telegram does not know this numeric peer ID yet. Kurigram checks "
            "the account's local peer cache first, so IDs from users/chats this "
            "account has encountered should resolve. Otherwise, Telegram needs "
            "the peer's access_hash. Use "
            "<code>.resolve &lt;user_id | -100channel_id&gt; &lt;access_hash&gt;</code> "
            "when you have it."
        )
    else:
        error_text = f"Telegram API error: {html.escape(error_text)}"

    await client.send_message(
        chat_id=message.chat.id,
        text=error_text,
        parse_mode=ParseMode.HTML,
        reply_to_message_id=message.id,
    )


inspect_command = Command.user(
    "inspect",
    "Dump every available public field of a replied message",
    usage="(reply to a message)",
)


@inspect_command.on_message(me_only=True)
async def inspect_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)
    target = message.reply_to_message
    if target is None:
        await message.edit_text("Reply to a message with <code>.inspect</code>.")
        return

    try:
        await _send_object(
            client,
            message,
            target,
            filename=(
                f"message-{target.chat.id}-{target.id}.json"
                if target.chat is not None
                else f"message-{target.id}.json"
            ),
            title=(
                f"Message {target.id} in chat {target.chat.id}"
                if target.chat is not None
                else f"Message {target.id}"
            ),
        )
    except RPCError as error:
        await _send_api_error(client, message, error)


info_command = Command.user(
    "info",
    "Get a user's full profile information",
    usage="[user ID | username] (or reply)",
)


@info_command.on_message(me_only=True)
async def info_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)
    target_message = message.reply_to_message
    identifier = Command.arg_text(message)

    try:
        if target_message is not None:
            if target_message.from_user is not None:
                target = await client.get_users(target_message.from_user.id)
                if target is None:
                    await message.edit_text(
                        "Telegram did not return this user profile."
                    )
                    return
                target_name = (
                    f"@{target.username}" if target.username else str(target.id)
                )
                filename = f"user-{target.id}.json"
            elif target_message.sender_chat is not None:
                target = await client.get_chat(target_message.sender_chat.id)
                if target is None:
                    await message.edit_text("Telegram did not return this chat.")
                    return
                target_name = target.title or str(target.id)
                filename = f"chat-{target.id}.json"
            else:
                await message.edit_text(
                    "The replied message has no accessible user or sender chat."
                )
                return
        elif identifier:
            target = await client.get_users(_parse_identifier(identifier.split()[0]))
            if target is None:
                await message.edit_text(
                    "Telegram did not return this user profile."
                )
                return
            target_name = (
                f"@{target.username}" if target.username else str(target.id)
            )
            filename = f"user-{target.id}.json"
        else:
            await message.edit_text(
                "Usage: <code>.info [user ID | username]</code> or reply to a user's message."
            )
            return

        await _send_object(
            client,
            message,
            target,
            filename=filename,
            title=f"Profile: {target_name}",
        )
    except RPCError as error:
        await _send_api_error(client, message, error)


chat_command = Command.user(
    "chat",
    "Get full information about a chat, group or channel",
    usage="[chat ID | username] (defaults to current chat)",
)


@chat_command.on_message(me_only=True)
async def chat_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)
    identifier = Command.arg_text(message)
    peer = _parse_identifier(identifier.split()[0]) if identifier else message.chat.id

    try:
        target = await client.get_chat(peer)
        if target is None:
            await message.edit_text("Telegram did not return this chat.")
            return
        title = target.title or target.first_name or str(target.id)
        await _send_object(
            client,
            message,
            target,
            filename=f"chat-{target.id}.json",
            title=f"Chat: {title}",
        )
    except RPCError as error:
        await _send_api_error(client, message, error)


raw_command = Command.user(
    "raw",
    "Dump the underlying raw Telegram object of a replied message",
    usage="(reply to a message)",
)


@raw_command.on_message(me_only=True)
async def raw_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)
    target = message.reply_to_message
    if target is None:
        await message.edit_text("Reply to a message with <code>.raw</code>.")
        return

    raw = target.raw
    if raw is None:
        await message.edit_text("The raw Telegram object is not available.")
        return

    try:
        await _send_object(
            client,
            message,
            raw,
            filename=f"raw-message-{target.id}.json",
            title=f"Raw Telegram message {target.id}",
        )
    except RPCError as error:
        await _send_api_error(client, message, error)


media_command = Command.user(
    "media",
    "Dump the media metadata of a replied message",
    usage="(reply to a media message)",
)


@media_command.on_message(me_only=True)
async def media_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)
    target = message.reply_to_message
    if target is None:
        await message.edit_text("Reply to a media message with <code>.media</code>.")
        return

    media_type = target.media
    if media_type is None:
        await message.edit_text("The replied message does not contain media.")
        return

    media_name = media_type.value
    media_object = getattr(target, media_name, None)
    if media_object is None:
        await message.edit_text(
            f"No parsed <code>{html.escape(media_name)}</code> metadata is available."
        )
        return

    try:
        await _send_object(
            client,
            message,
            media_object,
            filename=f"{media_name}-{target.id}.json",
            title=(
                f"{media_name.replace('_', ' ').title()} "
                f"metadata for message {target.id}"
            ),
        )
    except RPCError as error:
        await _send_api_error(client, message, error)


resolve_command = Command.user(
    "resolve",
    "Resolve a Telegram peer into its input peer representation",
    usage=(
        "[user ID | chat ID | username | t.me link] [access_hash] "
        "(or reply; defaults to current chat)"
    ),
)


@resolve_command.on_message(me_only=True)
async def resolve_handler(client: Client, message: Message) -> None:
    client = Module.castUser(client)
    identifier = Command.arg_text(message)

    if identifier:
        parts = identifier.split()
        if len(parts) > 2:
            await message.edit_text(
                "Usage: <code>.resolve [peer] [access_hash]</code>."
            )
            return

        peer_value = _parse_identifier(parts[0])
        if len(parts) == 2:
            if not isinstance(peer_value, int):
                await message.edit_text(
                    "An access hash can only be used with a numeric user or channel ID."
                )
                return
            try:
                access_hash = int(parts[1])
                peer_type = utils.get_peer_type(peer_value)
            except ValueError:
                await message.edit_text("The peer ID or access hash is invalid.")
                return

            if peer_type == "user":
                peer = raw.types.InputPeerUser(
                    user_id=peer_value,
                    access_hash=access_hash,
                )
            elif peer_type == "channel":
                peer = raw.types.InputPeerChannel(
                    channel_id=utils.get_channel_id(peer_value),
                    access_hash=access_hash,
                )
            else:
                await message.edit_text(
                    "Access hashes are supported for user IDs and -100 channel IDs, "
                    "not basic group IDs."
                )
                return
        else:
            peer = peer_value
    elif message.reply_to_message is not None:
        replied = message.reply_to_message
        if replied.from_user is not None:
            peer = replied.from_user.id
        elif replied.sender_chat is not None:
            peer = replied.sender_chat.id
        elif replied.chat is not None:
            peer = replied.chat.id
        else:
            await message.edit_text("The replied message has no resolvable peer.")
            return
    else:
        peer = message.chat.id

    try:
        resolved = (
            peer
            if isinstance(peer, (raw.types.InputPeerUser, raw.types.InputPeerChannel))
            else await client.resolve_peer(peer)
        )
        peer_label = str(peer_value) if identifier else str(peer)
        await _send_object(
            client,
            message,
            resolved,
            filename=(
                f"peer-{abs(peer_value)}.json"
                if identifier and isinstance(peer_value, int)
                else f"peer-{abs(peer)}.json"
                if isinstance(peer, int)
                else "resolved-peer.json"
            ),
            title=f"Resolved peer: {peer_label}",
        )
    except (RPCError, ValueError) as error:
        await _send_api_error(client, message, error)
