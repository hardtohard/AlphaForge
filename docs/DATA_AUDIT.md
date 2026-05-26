# Data Audit Workflow

AlphaForge must make the data visible before the investment conclusion. Every research run should be auditable through four layers:

1. Source lineage
2. Raw sample
3. Derived metric trace
4. Control checks

## API

Research with conclusion:

```text
GET /api/research?symbol=TSLA&query=分析 TSLA 未来半年走势
```

Audit without committee conclusion:

```text
GET /api/audit?symbol=TSLA&query=分析 TSLA 未来半年走势
```

## Audit Payload

The audit object lives under:

```text
response.context.audit
```

Important fields:

- `market.latest_bars`: recent daily bars used for price-based metrics.
- `market.derived`: market metric formulas and values.
- `fundamentals.facts`: SEC facts used for valuation and quality metrics.
- `fundamentals.derived`: derived fundamental metrics.
- `calculations`: metrics passed into the agents.
- `checks`: control checks that must pass or warn.

## Control Checks

Current checks:

- Market data availability
- Market data recency
- SEC fact availability
- Explicit data gap marking
- Overall data quality

## Rule

Agents may interpret data, but they may not silently invent missing data. Any unavailable field must be neutralized, downgraded, or marked in `warnings`.

