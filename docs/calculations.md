# Calculation Reference

Thumb rules and formulas the calculation engine uses. Sources: IS 456:2000, IS 1200, CPWD DSR, NBC 2016, standard industry practice.

> All quantities computed are **preliminary estimates** for planning. Final design must be done by a licensed structural engineer.

## Units

Internal storage: SI (meters, cubic meters, kg). UI displays imperial (ft, sqft) per Indian industry convention. Conversion: 1 m = 3.2808 ft, 1 sqm = 10.764 sqft, 1 cum = 35.315 cft.

## 1. Excavation

| Item | Formula |
|------|---------|
| Footing | `(L+0.3) × (B+0.3) × Depth × N_columns` (incl. working space) |
| Plinth beam trench | `Perimeter × 0.3 × 0.6` |

## 2. PCC (M10, 1:3:6)

- Under footings: `(L+0.15) × (B+0.15) × 0.1 × N_columns`
- Under plinth beams: `Perimeter × Width × 0.1`

## 3. RCC

| Element | Formula | Defaults |
|---------|---------|----------|
| Column count | `BUA_sqm / 16` | 4m × 4m grid |
| Column volume | `N × 0.23 × 0.45 × (3.0 × N_floors + 0.6)` | 230×450mm |
| Beam volume | `Beam_length × 0.23 × 0.45` | beam length ≈ 2.5 × perimeter per floor |
| Slab volume | `BUA × 0.125 × N_floors` | 125mm thick |
| Staircase | `2 cum × N_floors` | lump sum |

## 4. Steel (kg per cum of concrete)

| Element | kg/cum | Min % (IS 456) |
|---------|--------|----------------|
| Footings | 75 | 0.12% |
| Columns | 200 | 0.8% |
| Beams | 150 | 0.85% |
| Slabs | 90 | 0.12% |
| Staircase | 120 | — |

Overall thumb rule: **4 kg/sqft of BUA** for residential RCC frame.

## 5. Cement & Aggregate per cum of Concrete

| Mix | Bags (50kg) | Cement kg | Sand cum | Aggregate cum |
|-----|------------|-----------|----------|---------------|
| M10 | 4.4 | 220 | 0.46 | 0.92 |
| M15 | 6.4 | 320 | 0.42 | 0.84 |
| M20 | 7.87 | 393 | 0.41 | 0.82 |
| M25 | 8.65 | 432 | 0.40 | 0.80 |
| M30 | 9.50 | 475 | 0.39 | 0.78 |

Mortar:
- CM 1:4 (plaster): 6.0 bags + 1.0 cum sand per cum
- CM 1:6 (brickwork): 4.4 bags + 1.0 cum sand per cum

## 6. Brickwork

- External: `Perimeter × Floor_height × 0.23 × N_floors − openings × 0.23`
- Internal: `Internal_wall_length × Floor_height × 0.115 × N_floors − openings × 0.115`
- Internal wall length estimation: `BUA_sqm × 0.5` (when not user-supplied)
- Bricks/cum: 500 nos (modular 230×115×75 + 10mm mortar)
- Mortar/cum: 0.3 cum CM 1:6

## 7. Plaster

| Surface | Thickness | Mix |
|---------|-----------|-----|
| Internal (both sides) | 12 mm | CM 1:4 |
| External | 20 mm | CM 1:4 |
| Ceiling | 6 mm | CM 1:3 |

Dry mortar volume = wet × 1.33.

## 8. Flooring (incl. labor)

| Tier | Material | ₹/sqft |
|------|----------|--------|
| Basic | Ceramic | 60–90 |
| Standard | Vitrified | 90–150 |
| Premium | Italian marble | 200–400 |
| Luxury | Imported | 400+ |

## 9. Painting

100 sqft per litre per coat. Internal: primer + 2 finish coats. External: weatherproof emulsion, primer + 2 coats.

## 10. Doors & Windows (count estimation)

- Main door: 1
- Internal doors: `1 + rooms + baths`
- Windows: 1 per habitable room
- Ventilators: 1 per bath + 1 kitchen

Standard sizes: Main 0.9×2.1, Internal 0.75×2.1, Window 1.2×1.2, Vent 0.6×0.45 m.

Room estimation from BUA: 1BHK ≈ 600 sqft, 2BHK ≈ 900, 3BHK ≈ 1200+, 4BHK ≈ 1800+.

## 11. MEP (₹/sqft of BUA)

| Tier | Electrical | Plumbing |
|------|-----------|----------|
| Basic | 120 | 80 |
| Standard | 180 | 130 |
| Premium | 280 | 220 |
| Luxury | 400+ | 350+ |

## 12. Cost Stack

```
Σ Material + Σ Labor + Equipment (~2-3% of subtotal)
= Direct Cost (DC)
+ Contractor Overhead & Profit (15-20% of DC)
+ Contingency (5-10%)
+ GST 18% (works contract)
= Total Project Cost

Cost/sqft = Total / Built-up area
```
