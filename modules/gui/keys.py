"""Edição das teclas de ataque pela interface."""

from __future__ import annotations

import re

from modules.gui.base import EditableState, GuiBase

_SEPARADORES = re.compile(r"[\s,;+]+")


def _split_keys(text: str) -> list[str]:
    """Transforma o texto digitado em uma lista de teclas, sem repetições."""
    keys: list[str] = []
    for parte in _SEPARADORES.split(text.strip()):
        if not parte:
            continue
        # Letras ficam minúsculas como no keyboard.press(); nomes como
        # "space", "enter" ou "f1" são mantidos como foram digitados.
        key = parte.lower() if len(parte) == 1 and parte.isalpha() else parte
        if key not in keys:
            keys.append(key)
    return keys


class KeysMixin(GuiBase):
    """Adiciona e remove teclas, mostrando tudo no log da janela."""

    def _refresh_key_list(self) -> None:
        """Redesenha a lista com as teclas em uso."""
        self.key_list.delete(0, "end")
        for key in self.attack_keys:
            self.key_list.insert("end", key)

    def _log_current_keys(self) -> None:
        """Mostra no log a lista completa depois de cada alteração."""
        self._append_log(f"[Teclas] Atuais: {', '.join(self.attack_keys)}\n")

    def _add_keys(self) -> None:
        """Adiciona uma ou mais teclas informadas no campo de texto."""
        keys = _split_keys(self.key_entry.get())
        if not keys:
            self._append_log("[Teclas] Digite uma ou mais teclas (ex.: u i o p a).\n")
            return

        added: list[str] = []
        for key in keys:
            if key in self.attack_keys:
                self._append_log(f"[Teclas] '{key}' já estava na lista.\n")
                continue
            self.attack_keys.append(key)
            added.append(key)

        self.key_entry.delete(0, "end")
        if not added:
            return
        self._refresh_key_list()
        self._append_log(f"[Teclas] Adicionada(s): {', '.join(added)}\n")
        self._log_current_keys()

    def _remove_key(self) -> None:
        """Remove a tecla selecionada na lista (ou as teclas digitadas)."""
        selected = self.key_list.curselection()
        typed = _split_keys(self.key_entry.get())
        if selected:
            names = [
                self.attack_keys[index]
                for index in selected
                if 0 <= index < len(self.attack_keys)
            ]
        elif typed:
            names = typed
        else:
            self._append_log(
                "[Teclas] Selecione uma tecla na lista ou digite no campo para remover.\n"
            )
            return

        removed: list[str] = []
        for name in names:
            if name not in self.attack_keys:
                self._append_log(f"[Teclas] '{name}' não está na lista.\n")
                continue
            if len(self.attack_keys) <= 1:
                self._append_log("[Teclas] Deve restar pelo menos uma tecla.\n")
                continue
            self.attack_keys.remove(name)
            removed.append(name)

        if not removed:
            return
        self.key_entry.delete(0, "end")
        self._refresh_key_list()
        self._append_log(f"[Teclas] Removida(s): {', '.join(removed)}\n")
        self._log_current_keys()

    def _set_key_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita a edição enquanto o bot está rodando."""
        if getattr(self, "_keys_widgets_state", None) == state:
            return
        for widget in (
            self.key_entry,
            self.add_key_button,
            self.remove_key_button,
            self.key_list,
        ):
            widget.configure(state=state)
        self._keys_widgets_state = state
