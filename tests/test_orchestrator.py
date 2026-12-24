import pytest

from saga_orchestrator import SagaOrchestrator, SagaStep
from saga_orchestrator.orchestrator import CompensationError


def test_all_steps_succeed():
    log = []
    steps = [
        SagaStep("a", action=lambda: log.append("a"), compensate=lambda: log.append("compensa-a")),
        SagaStep("b", action=lambda: log.append("b"), compensate=lambda: log.append("compensa-b")),
    ]
    result = SagaOrchestrator().run(steps)
    assert result.success is True
    assert result.completed_steps == ["a", "b"]
    assert log == ["a", "b"]  # nenhuma compensacao executada


def test_failure_in_second_step_compensates_first_in_reverse_order():
    log = []

    def falha():
        raise RuntimeError("servico externo indisponivel")

    steps = [
        SagaStep("reservar", action=lambda: log.append("reservar"), compensate=lambda: log.append("liberar")),
        SagaStep("cobrar", action=falha, compensate=lambda: log.append("estornar")),
    ]
    result = SagaOrchestrator().run(steps)

    assert result.success is False
    assert result.failed_step == "cobrar"
    assert result.completed_steps == ["reservar"]
    assert result.compensated_steps == ["reservar"]
    assert log == ["reservar", "liberar"]
    assert isinstance(result.error, RuntimeError)


def test_failure_in_third_step_compensates_two_previous_in_reverse_order():
    order = []
    steps = [
        SagaStep("a", action=lambda: order.append("a"), compensate=lambda: order.append("des-a")),
        SagaStep("b", action=lambda: order.append("b"), compensate=lambda: order.append("des-b")),
        SagaStep("c", action=lambda: (_ for _ in ()).throw(RuntimeError("falhou")), compensate=lambda: order.append("des-c")),
    ]
    result = SagaOrchestrator().run(steps)

    assert result.compensated_steps == ["b", "a"]  # ordem inversa: b antes de a
    assert order == ["a", "b", "des-b", "des-a"]


def test_first_step_failure_compensates_nothing():
    def falha():
        raise RuntimeError("falhou de cara")

    steps = [SagaStep("a", action=falha, compensate=lambda: pytest.fail("nao deveria compensar"))]
    result = SagaOrchestrator().run(steps)
    assert result.completed_steps == []
    assert result.compensated_steps == []


def test_compensation_failure_raises_compensation_error():
    def falha():
        raise RuntimeError("falhou")

    def compensacao_que_tambem_falha():
        raise RuntimeError("compensacao tambem falhou")

    steps = [
        SagaStep("a", action=lambda: None, compensate=compensacao_que_tambem_falha),
        SagaStep("b", action=falha, compensate=lambda: None),
    ]
    with pytest.raises(CompensationError):
        SagaOrchestrator().run(steps)
