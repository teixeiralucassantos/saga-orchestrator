"""Um passo de saga: uma acao e sua compensacao -- a operacao que
desfaz a acao caso um passo posterior da saga falhe."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class SagaStep:
    name: str
    action: Callable[[], None]
    compensate: Callable[[], None]
