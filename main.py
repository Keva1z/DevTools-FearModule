from typing import TYPE_CHECKING

from fearModule import FearClient, Module

if TYPE_CHECKING:
    from handlers import devtools

from .handlers import devtools  # ty: ignore[import-not-found]


class DevTools(Module):
    name: str = "Dev Tools"
    version: str = "1.0.2"
    author: str = "Keva1z"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        self.add_commands(
            [
                devtools.inspect_command,
                devtools.info_command,
                devtools.chat_command,
                devtools.raw_command,
                devtools.media_command,
                devtools.resolve_command,
            ]
        )
