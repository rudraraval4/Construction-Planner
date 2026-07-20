# Rates Methodology

## Resolution Order

For any item lookup, the engine tries in order:

1. **Per-project override** — engineer enters actual quoted rate
2. **City rate** — from seed data (Mumbai, Delhi, Bangalore, Hyderabad, Pune, Ahmedabad, Vadodara, Bhavnagar)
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

## Rate Build-up (Analysis of Rates)

Grey-structure BOQ lines are **not** priced from a single composite figure. Each
unit rate is built up from its constituents so that a material *or* labor
override in Customize flows into the headline total:

```
unit rate = Σ(material qty per unit × material rate)   ← from the resolver
          + Σ(labor man-days per unit × day-rate)      ← from the resolver
          + sundries/wastage % (+ fixed allowances)
```

Built up this way (see `app/core/costing/rate_buildup.py`):

| BOQ line | Basis |
|----------|-------|
| Excavation | helper labor + machine allowance |
| PCC (M10) | M10 mix (cement/sand/aggregate) + labor |
| RCC | **site-mix**: grade mix (cement/sand/aggregate) + concreting + formwork labor + shuttering ply; **steel is a separate line** to avoid double-counting |
| Steel | TMT rate + bar-bending labor + binding wire |
| Masonry | bricks/AAC blocks + CM 1:6 mortar (or AAC adhesive) + mason/helper labor |
| Plaster | CM 1:4 / 1:3 mortar + mason/helper labor |

**Finishes (flooring, paint, joinery) and MEP stay composite** — they have no
modeled material take-off; their per-unit/per-sqft rates are overridden directly
via the *Composite (₹/sqft)* and *Fixed items* tabs.

Because build-up reuses the same material quantities as the **Material
Requirements** take-off, the BOQ and the take-off are now consistent. The take-off
remains informational and is never added into the cost total.

### Productivity coefficients (calibration surface)

Labor man-days per unit and the sundry/allowance figures live in
`app/core/constants.py` (`LABOR_COEFF`, `SUNDRY_PCT`, `FORMWORK_PLY_PER_CUM_RCC`,
`EXCAVATION_MACHINE_PER_CUM`, `AAC_ADHESIVE_PER_CUM`, `BINDING_WIRE_PCT`). Defaults
follow the CPWD DSR "analysis of rates" tradition and are the main lever on total
accuracy — calibrate against local quotes. The cost-stack split
(material/labor/equipment) is derived from these build-ups, not a fixed ratio.

## Refresh

Phase 2 will add an admin panel for CSV bulk update of the `rates` table. Each rate row carries `effective_from`/`effective_to` for historical tracking.
