from fearModule import FearClient, Module

from .handlers import devtools


class DevTools(Module):
    name: str = "Dev Tools"
    version: str = "1.0.1"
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
