from saga_orchestrator.order_fulfillment_example import (
    InventoryService,
    PaymentService,
    ShippingService,
    run_order_fulfillment,
)


def test_successful_order_fulfillment():
    inventory = InventoryService(stock={"camiseta-m": 10})
    payment = PaymentService(approve=True)
    shipping = ShippingService()

    result = run_order_fulfillment(
        inventory, payment, shipping,
        order_id="pedido-1", customer_id="cliente-1", sku="camiseta-m", quantity=2, amount=99.90,
    )

    assert result.success is True
    assert inventory.stock["camiseta-m"] == 8
    assert payment.charges == [("cliente-1", 99.90)]
    assert shipping.shipments == ["pedido-1"]


def test_payment_decline_rolls_back_inventory_reservation():
    inventory = InventoryService(stock={"camiseta-m": 10})
    payment = PaymentService(approve=False)  # pagamento sera recusado
    shipping = ShippingService()

    result = run_order_fulfillment(
        inventory, payment, shipping,
        order_id="pedido-1", customer_id="cliente-1", sku="camiseta-m", quantity=2, amount=99.90,
    )

    assert result.success is False
    assert result.failed_step == "cobrar_pagamento"
    # o estoque reservado foi devolvido:
    assert inventory.stock["camiseta-m"] == 10
    assert payment.charges == []
    assert shipping.shipments == []  # nunca chegou a criar o envio


def test_insufficient_stock_fails_before_charging_payment():
    inventory = InventoryService(stock={"camiseta-m": 1})
    payment = PaymentService(approve=True)
    shipping = ShippingService()

    result = run_order_fulfillment(
        inventory, payment, shipping,
        order_id="pedido-1", customer_id="cliente-1", sku="camiseta-m", quantity=5, amount=99.90,
    )

    assert result.success is False
    assert result.failed_step == "reservar_estoque"
    assert payment.charges == []  # pagamento nunca foi tentado
