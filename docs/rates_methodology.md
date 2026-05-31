# Rates Methodology

## Resolution Order

For any item lookup, the engine tries in order:

1. **Per-project override** — engineer enters actual quoted rate
2. **City rate** — from seed data (Mumbai, Delhi, Bangalore, Hyderabad, Pune in MVP)
3. **State rate** — averaged state PWD SOR
4. **Pan-India default** — always present, derived from CPWD DSR + market escalation

Resolved rate is **snapshotted** into the BOQ at calculation time so historical reports never drift.

## Sources

- **CPWD DSR** — Delhi Schedule of Rates, public reference for central works
- **State PWD SOR** — Maharashtra, Karnataka, etc.
- **MES SSR** — Military Engineer Services
- **Market escalation:** SOR rates are typically 20–30% below actual market; escalation factor applied per city.

## City Fallback Behaviour

If user enters a city not in the database, the report displays a notice:
> Rates not available for this city. Using pan-India defaults with regional adjustment.

## Material Rate Tracking (pan-India 2026 reference)

| Material | Unit | Range (₹) |
|----------|------|-----------|
| OPC 53 cement | 50 kg bag | 380–420 |
| TMT Fe500 steel | kg | 65–75 |
| River sand | cum | 1,800–3,500 |
| M-sand | cum | 1,200–1,800 |
| 20 mm aggregate | cum | 1,200–1,500 |
| Red bricks | 1000 nos | 8,000–12,000 |
| AAC blocks | cum | 3,000–3,800 |
| RMC M20 | cum | 5,500–6,500 |
| Skilled mason | day | 900–1,200 |
| Helper | day | 600–800 |

## Refresh

Phase 2 will add an admin panel for CSV bulk update of the `rates` table. Each rate row carries `effective_from`/`effective_to` for historical tracking.
