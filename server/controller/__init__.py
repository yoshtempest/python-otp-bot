"""Controlador compartilhado pela API (pacote)."""

from server.controller.app import AppController
from server.controller.errors import ControllerError

__all__ = ["AppController", "ControllerError"]
