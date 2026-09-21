# QSX-AOS Core

**Alfa Ômega Quantitative Autonomous Operating System**

O núcleo soberano do ecossistema Alfa Ômega: research, inteligência/IA,
alpha governance, portfolio, risco, governança, execução e auditoria.
Toda decisão de trading do ecossistema passa por este projeto — nenhuma
interface executa direto na exchange.

> Dashboard de interface: [Agente-Zeus](https://github.com/issisbrasil18-star/Agente-Zeus)
> (semente da camada ZeusTrade / Alfa Ômega Control, Projeto 2).

## Estrutura

```
qsx-aos-core/
├── core/            # eventos, event store, replay, snapshots, lineage
├── research/        # engine, validação, walk-forward, stress, cost model
├── intelligence/    # swarm, institucional, features, consenso
├── strategies/      # estratégias oficiais (TriBot: trend_hunter, scalper, mean_reversion)
├── alpha/           # passport, registry, champion/challenger, lifecycle
├── portfolio/       # brain, allocator, state
├── risk/            # governor, guardrails, attribution, state machine
├── governance/      # supervisor, circuit breaker, authorization, policies
├── execution/       # gateway, paper, testnet, live, reconciliation
├── market/          # data, ticks, orderbook, regimes
├── observability/   # métricas, health checks, tracing
├── config/          # configuração de ambientes
├── contracts/       # contratos versionados (signal.v1, risk.v1, ...)
├── archive/         # RCs antigos como referência histórica (não operacionais)
└── tests/
```

## Princípios

| Função | Autoridade única |
|---|---|
| Research | QSX Research |
| Estratégias | Strategy Layer |
| Alpha validation | Alpha Governance |
| Portfolio | Portfolio Brain |
| Risk | Risk Governor |
| Kill switch | Circuit Breaker |
| Veto operacional | Supervisor |
| Estado | State Engine |
| Verdade histórica | Event Store |
| Execução | Execution Gateway |

- **Uma autoridade por função.** Nenhuma estratégia (nem o TriBot) mantém
  risco, portfolio ou executor próprios.
- **Risco e execução são determinísticos.** A IA atua em research e na
  geração/avaliação de oportunidades; nunca na decisão final de risco ou
  execução.
- **Control Plane** (config, research, governance, policies) separado do
  **Trading Plane** (market data, sinais, portfolio, risco, execução, estado).
- **Nenhuma etapa do fluxo pode ser pulada:**
  Signal → Alpha validation → Portfolio proposal → RiskSnapshot →
  Risk Governor → Supervisor → ExecutionIntent → Gateway → Fill →
  Event Store → State Engine → Reconciliation.

## Comunicação com a interface (Projeto 2)

ZeusTrade / Alfa Ômega Control conversa com este núcleo **somente** via
REST/WebSocket/eventos usando os contratos versionados em `contracts/`.
Nunca por imports internos, e nunca executa direto na exchange.

## Status da migração

- [x] Estrutura soberana criada, contratos v1 definidos
- [x] **RC 1.7 — Strategy Observability** (gate STRATEGY-01: TEST → FAILURE TEST
      → INTEGRITY TEST → PASS, 28 testes): StrategyMonitor + HealthMonitor +
      EventStore com hash chain, idempotência determinística, detecção de
      corrupção e API read-only `GET /strategy/health` (PAPER_ONLY)
- [ ] **Fase 1** — fusão controlada do QSX v5.1 MARKET RC 1.6 com os
      componentes ainda superiores dos RC 0.1 / 1.0 / 1.4
- [ ] **Fase 2** — implementação dos contratos nos componentes
- [ ] **Fase 3** — TriBot como estratégias oficiais (controller reduzido a
      strategy coordinator)
- [ ] **Fase 4** — ligar ZeusTrade (FastAPI → QSX Core)

Correções obrigatórias na fusão: RiskSnapshot real (medido, não placeholder),
lineage Alpha/Signal/Order ponta a ponta, decisão única do swarm.

## Como rodar (RC 1.7 — telemetria)

```bash
pip install -r requirements.txt
uvicorn observability.api:app --port 8000   # GET /strategy/health
pytest tests/                               # gate STRATEGY-01
```

Ver [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) para o desenho completo e
[docs/ROADMAP_INSTITUCIONAL.md](docs/ROADMAP_INSTITUCIONAL.md) para o roteiro
de nível máximo (paper trading institucional: gates G0–G4, incrementos e
sequência de 90 dias).
