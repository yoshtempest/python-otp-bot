from __future__ import annotations

import cv2
import numpy as np

import config as cfg
from modules.bobby import model as bobby_model
from modules.bot.base import BotBase


class _BobbyDetectMixin(BotBase):
    def _bobby_template(self) -> np.ndarray | None:
        if self.bobby_template is not None or self.bobby_template_warned:
            return self.bobby_template
        template = self.capture.load_template(cfg.BOBBY_CAPTCHA_TEMPLATE)
        if template is None:
            self.bobby_template_warned = True
            print(f"[BobbyFischer] Template não encontrado: {cfg.BOBBY_CAPTCHA_TEMPLATE}")
        else:
            self.bobby_template = template
        return self.bobby_template

    def _bobby_state_template(self, attr: str, path: str, label: str) -> np.ndarray | None:
        template = getattr(self, attr)
        warned = getattr(self, f"{attr}_warned")
        if template is not None or warned:
            return template
        loaded = self.capture.load_template(path)
        if loaded is None:
            setattr(self, f"{attr}_warned", True)
            print(f"[BobbyFischer] Template não encontrado: {path} ({label})")
        else:
            setattr(self, attr, loaded)
        return loaded

    @staticmethod
    def _bobby_diff_score(image: np.ndarray, template: np.ndarray) -> float | None:
        if image.shape[:2] != template.shape[:2]:
            template = cv2.resize(template, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_AREA)
        if image.shape != template.shape:
            return None
        return float(np.mean(cv2.absdiff(image, template)))

    def _bobby_captcha_visible(self, region: tuple[int, int, int, int]) -> bool:
        no_tpl = self._bobby_state_template("bobby_no_captcha_template", cfg.BOBBY_NO_CAPTCHA_TEMPLATE, "sem captcha")
        with_tpl = self._bobby_state_template("bobby_with_captcha_template", cfg.BOBBY_WITH_CAPTCHA_TEMPLATE, "com captcha")
        image = self.capture.grab(region)
        old_visible = False
        old_confidence: float | None = None
        if no_tpl is not None and with_tpl is not None:
            no_score = self._bobby_diff_score(image, no_tpl)
            with_score = self._bobby_diff_score(image, with_tpl)
            if no_score is not None and with_score is not None:
                margin = float(cfg.BOBBY_CAPTCHA_MATCH_MARGIN)
                if with_score + margin < no_score:
                    old_visible = True
                elif no_score + margin < with_score:
                    old_visible = False
                else:
                    old_visible = self.capture.similarity(image, with_tpl) > self.capture.similarity(image, no_tpl)
                old_confidence = abs(no_score - with_score)
            else:
                template = self._bobby_template()
                old_visible = template is not None and self.capture.find_template(image, template, cfg.BOBBY_CAPTCHA_THRESHOLD) is not None
        else:
            template = self._bobby_template()  # fallback legado
            old_visible = template is not None and self.capture.find_template(image, template, cfg.BOBBY_CAPTCHA_THRESHOLD) is not None
        model_decision = bobby_model.classify(image)
        return bobby_model.resolve(model_decision, old_visible, old_confidence)
