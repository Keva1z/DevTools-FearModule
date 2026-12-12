from __future__ import annotations

import html
from io import BytesIO

from fearModule import Command, Module
from pyrogram import Client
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
    await client.send_message(
        chat_id=message.chat.id,
        text=f"Telegram API error: <code>{html.escape(str(error))}</code>",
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
