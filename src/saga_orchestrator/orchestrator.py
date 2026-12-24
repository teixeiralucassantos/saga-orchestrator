"""Orquestrador de saga: executa uma sequencia de passos; se algum
passo falhar, desfaz (compensa) todos os passos ja executados com
sucesso, na ordem inversa -- o padrao saga para transacoes distribuidas
sem um coordenador 2PC.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .step import SagaStep


@dataclass
class SagaResult:
    success: bool
    completed_steps: list[str] = field(default_factory=list)
    compensated_steps: list[str] = field(default_factory=list)
    failed_step: str | None = None
    error: Exception | None = None


class CompensationError(RuntimeError):
    """Levantado quando a propria compensacao de um passo falha."""


class SagaOrchestrator:
    def run(self, steps: list[SagaStep]) -> SagaResult:
        completed: list[SagaStep] = []

        for step in steps:
            try:
                step.action()
            except Exception as error:  # noqa: BLE001 - precisa capturar qualquer falha de acao
                compensated_names = self._compensate(completed)
                return SagaResult(
                    success=False,
                    completed_steps=[s.name for s in completed],
                    compensated_steps=compensated_names,
                    failed_step=step.name,
                    error=error,
                )
            completed.append(step)

        return SagaResult(success=True, completed_steps=[s.name for s in completed])

    def _compensate(self, completed_steps: list[SagaStep]) -> list[str]:
        compensated_names: list[str] = []
        for step in reversed(completed_steps):
            try:
                step.compensate()
            except Exception as compensation_error:  # noqa: BLE001
                raise CompensationError(
                    f"falha ao compensar o passo '{step.name}': {compensation_error}"
                ) from compensation_error
            compensated_names.append(step.name)
        return compensated_names
