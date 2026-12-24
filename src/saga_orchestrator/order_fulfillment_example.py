"""Exemplo real de uso: a saga classica de fulfillment de pedido
(reservar estoque -> cobrar pagamento -> criar envio), com servicos em
memoria simulando os 3 sistemas distintos que um saga tipicamente
coordena."""
from __future__ import annotations

from .orchestrator import SagaOrchestrator
from .step import SagaStep


class InsufficientStockError(RuntimeError):
    pass


class PaymentDeclinedError(RuntimeError):
    pass


class InventoryService:
    def __init__(self, stock: dict[str, int]):
        self.stock = dict(stock)
        self.reservations: dict[str, int] = {}

    def reserve(self, sku: str, quantity: int) -> None:
        if self.stock.get(sku, 0) < quantity:
            raise InsufficientStockError(f"estoque insuficiente de '{sku}'")
        self.stock[sku] -= quantity
        self.reservations[sku] = self.reservations.get(sku, 0) + quantity

    def release(self, sku: str, quantity: int) -> None:
        self.stock[sku] = self.stock.get(sku, 0) + quantity
        self.reservations[sku] = self.reservations.get(sku, 0) - quantity


class PaymentService:
    def __init__(self, approve: bool = True):
        self.approve = approve
        self.charges: list[tuple[str, float]] = []

    def charge(self, customer_id: str, amount: float) -> None:
        if not self.approve:
            raise PaymentDeclinedError(f"pagamento recusado para o cliente '{customer_id}'")
        self.charges.append((customer_id, amount))

    def refund(self, customer_id: str, amount: float) -> None:
        self.charges = [c for c in self.charges if c != (customer_id, amount)]


class ShippingService:
    def __init__(self):
        self.shipments: list[str] = []

    def create_shipment(self, order_id: str) -> None:
        self.shipments.append(order_id)

    def cancel_shipment(self, order_id: str) -> None:
        if order_id in self.shipments:
            self.shipments.remove(order_id)


def build_order_fulfillment_saga(
    inventory: InventoryService,
    payment: PaymentService,
    shipping: ShippingService,
    order_id: str,
    customer_id: str,
    sku: str,
    quantity: int,
    amount: float,
) -> list[SagaStep]:
    return [
        SagaStep(
            name="reservar_estoque",
            action=lambda: inventory.reserve(sku, quantity),
            compensate=lambda: inventory.release(sku, quantity),
        ),
        SagaStep(
            name="cobrar_pagamento",
            action=lambda: payment.charge(customer_id, amount),
            compensate=lambda: payment.refund(customer_id, amount),
        ),
        SagaStep(
            name="criar_envio",
            action=lambda: shipping.create_shipment(order_id),
            compensate=lambda: shipping.cancel_shipment(order_id),
        ),
    ]


def run_order_fulfillment(
    inventory: InventoryService,
    payment: PaymentService,
    shipping: ShippingService,
    order_id: str,
    customer_id: str,
    sku: str,
    quantity: int,
    amount: float,
):
    saga = build_order_fulfillment_saga(inventory, payment, shipping, order_id, customer_id, sku, quantity, amount)
    return SagaOrchestrator().run(saga)
