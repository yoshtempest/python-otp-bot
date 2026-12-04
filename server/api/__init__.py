"""API HTTP/WebSocket que serve a interface React (pacote)."""

from server.api.app import app, create_app

__all__ = ["app", "create_app"]
