# Dev Tools for FearClient

A developer-oriented Telegram inspection module for FearClient. It exposes the public fields returned by the Telegram API through Kurigram's Pyrogram-compatible objects.

## Commands

| Command | Description |
|---|---|
| `.inspect` | Reply to a message to dump its complete public API representation. |
| `.info [user ID \| username]` | Fetch a user's profile. Can also be used as a reply to a user's message. |
| `.chat [chat ID \| username]` | Fetch a chat, group, or channel. With no argument, inspects the current chat. |
| `.raw` | Reply to a message to dump its underlying raw Telegram API object. |
| `.media` | Reply to a media message to dump its media metadata, including file identifiers and attributes where available. |
| `.resolve [peer] [access_hash]` | Resolve an ID, username, or Telegram link into an input peer. Can also use a reply; defaults to the current chat. Numeric user/channel IDs can include an access hash. |

All commands are self-only and use the authenticated user client.\n\nNumeric peer IDs are resolved from Kurigram's local peer cache when available. This includes users and chats the account has previously encountered and whose peer data remains stored. Telegram does not allow arbitrary user/channel IDs to be resolved from the ID alone; `.resolve <user_id | -100channel_id> <access_hash>` can be used when the access hash is known. Basic group IDs do not use access hashes.

## Output

Small results are sent as formatted JSON in Telegram. Larger results are attached as `.json` files to avoid Telegram's message length limit.

Kurigram's object representation includes the available public fields and nested API objects. Fields that Telegram does not return or that are unavailable to the current account cannot be displayed. Kurigram's own serializer omits internal/raw fields and masks phone numbers.

## Development

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run build
```

The module uses the FearModule SDK pinned in `pyproject.toml`. No additional runtime dependencies are required.
