from typing import Protocol


class Notifier(Protocol):
    def notify(self, title: str, message: str) -> None:
        """Deliver a notification through a platform-specific channel."""


class ConsoleNotifier:
    """Development notifier; replace with Android or e-paper later."""

    def notify(self, title: str, message: str) -> None:
        print(f"{title}: {message}", flush=True)
