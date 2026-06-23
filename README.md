# Ecommerce Funnel Analysis

End-to-end analysis of a 5-stage ecommerce funnel (visit → product view → add to cart → checkout → purchase) across 5,000 users over 90 days.

## What's inside

| File | Description |
|------|-------------|
| `funnel_analysis.py` | Generates synthetic event data, computes funnel metrics, cohort retention, and segment breakdown. Outputs a chart. |
| `queries.sql` | Production-ready SQL for the same analyses — drop-off per step, segment conversion, monthly cohort retention, cart-abandonment recovery list. |

## Key findings (from the synthetic dataset)

- **Overall visit-to-purchase rate: ~19%** — biggest drop happens at add-to-cart → checkout (41% → 28%)
- **Referral segment converts 2× better** than paid on the same funnel
- **Cohort retention drops ~60% by month 2** — the classic SaaS/ecommerce retention cliff
- **~1,200 users** added to cart in the last 30 days and never purchased — prime re-engagement list

## Run it

```bash
pip install pandas numpy matplotlib
python funnel_analysis.py
```

## Skills demonstrated

`pandas` · `numpy` · `matplotlib` · `SQL window functions` · `cohort analysis` · `funnel metrics` · `segment analysis`
