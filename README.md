# Saga Orchestrator

Orquestrador do **padrão saga** para transações distribuídas: executa
uma sequência de passos em sistemas diferentes e, se algum passo
falhar, desfaz (compensa) todos os passos já concluídos, na ordem
inversa — sem exigir um coordenador de duas fases (2PC) entre os
sistemas.

## Problema resolvido

Quando uma operação de negócio precisa coordenar vários serviços
independentes (reservar estoque, cobrar pagamento, criar envio), uma
transação de banco de dados tradicional não serve — cada serviço tem
seu próprio armazenamento. O padrão saga resolve isso executando os
passos em sequência e definindo, para cada um, como desfazê-lo caso um
passo posterior falhe.

## Funcionalidades

- **`SagaOrchestrator.run`** (`orchestrator.py`): executa os passos em
  ordem; ao primeiro erro, compensa (na ordem inversa) apenas os
  passos que já tinham sido concluídos com sucesso.
- **`SagaResult`**: relata quais passos foram concluídos, quais foram
  compensados, qual falhou e o erro original — útil para log/auditoria.
- **`CompensationError`**: levantado se a própria compensação de um
  passo falhar (situação que exige intervenção manual em produção).
- **Exemplo real** (`order_fulfillment_example.py`): a saga clássica de
  fulfillment de pedido — reservar estoque, cobrar pagamento, criar
  envio — com três serviços em memória simulando sistemas distintos.

## Arquitetura

```
src/saga_orchestrator/
├── step.py                         # modelo do passo (acao + compensacao)
├── orchestrator.py                    # execucao e compensacao
└── order_fulfillment_example.py           # exemplo real de dominio
```

Zero dependências.

## Instalação

```bash
pip install -r requirements.txt
```

## Uso

```python
from saga_orchestrator import SagaOrchestrator, SagaStep

saga = [
    SagaStep("reservar_estoque", action=reservar, compensate=liberar),
    SagaStep("cobrar_pagamento", action=cobrar, compensate=estornar),
    SagaStep("criar_envio", action=criar_envio, compensate=cancelar_envio),
]
resultado = SagaOrchestrator().run(saga)
if not resultado.success:
    print(f"falhou em '{resultado.failed_step}', compensados: {resultado.compensated_steps}")
```

## Testes

```bash
pytest
```

Os testes cobrem: todos os passos bem-sucedidos (nenhuma compensação
executada), falha no segundo passo compensando o primeiro, falha no
terceiro passo compensando os dois anteriores na ordem inversa correta
(`b` antes de `a`), falha já no primeiro passo (nada a compensar),
falha da própria compensação levantando `CompensationError`, e o
cenário real completo de fulfillment de pedido tanto no caminho feliz
quanto com pagamento recusado (confirmando que o estoque reservado
volta exatamente à quantidade original) e com estoque insuficiente
(confirmando que o pagamento nunca chega a ser tentado).

## Limitações conhecidas

- Orquestração síncrona e em memória — uma saga de produção real
  tipicamente roda de forma assíncrona, com os passos disparados por
  eventos e persistidos entre eles (fora do escopo de infraestrutura
  aqui; ver o projeto `event-sourcing-store` para a parte de
  persistência de eventos).
- Não há retry automático de passo individual antes de disparar a
  compensação — cada ação já deve encapsular seu próprio retry, se
  necessário.

## Licença

MIT — ver [LICENSE](LICENSE).
