# Data Dictionary & Conceptual ERD — Zippto Night Owl

**Phase:** Phase 2 — Dataset Understanding (read-only audit of `data/raw/`)  
**Notebook:** `notebooks/01_dataset_understanding.ipynb`  
**Important:** All counts, types, and ranges below reflect the **raw unmodified files** in `data/raw/`. Cleaning and standardization happen in Phase 3.

---

## 1. File Inventory (`data/raw/`)

| File | Format | Size (bytes) | Rows | Columns | Primary / Candidate Key | Granularity (1 Row Represents) |
|---|---|---:|---:|---:|---|---|
| `orders.csv` | CSV | 36,922,116 | 340,249 | 15 | `order_id` *(NOT unique raw: 336,547 unique)* | One raw order or event record (includes duplicates/refund rows to audit in Phase 3) |
| `customers.csv` | CSV | 1,172,579 | 42,000 | 3 | `customer_id` *(unique)* | One registered customer |
| `experiment_assignment.csv` | CSV | 1,260,629 | 42,000 | 3 | `customer_id` *(unique)* | One customer's A/B experiment assignment |
| `riders.csv` | CSV | 4,094 | 240 | 2 | `rider_id` *(unique)* | One delivery rider |
| `stores.csv` | CSV | 628 | 28 | 3 | `store_id` *(unique)* | One dark store / fulfillment hub |
| `cost_rider_by_hour.csv` | CSV | 208 | 24 | 2 | `hour` *(unique, 0–23)* | Rider delivery cost per order for one hour of day |
| `cost_sheet.json` | JSON | 324 | — | 4 keys | — | Global unit-economics rule definitions |

*Backup archive preserved untouched:* `zippto_night_owl_v1.zip` (`8,810,856` bytes, SHA-256: `57DF4D32CC335AAA863A57275528AC7064254C6E3CB27083420D1763CEDC02F7`).

---

## 2. Conceptual Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    CUSTOMERS ||--|| EXPERIMENT_ASSIGNMENT : "assigned 1-to-1"
    CUSTOMERS ||--o{ ORDERS : "places"
    STORES ||--o{ ORDERS : "fulfills"
    RIDERS ||--o{ ORDERS : "delivers"
    COST_RIDER_BY_HOUR ||--o{ ORDERS : "cost lookup by IST hour"

    CUSTOMERS {
        string customer_id PK
        string city
        date signup_date
    }

    EXPERIMENT_ASSIGNMENT {
        string customer_id PK_FK
        string experiment_group
        date assigned_at
    }

    STORES {
        string store_id PK
        string city
        bool night_enabled
    }

    RIDERS {
        string rider_id PK
        string city
    }

    COST_RIDER_BY_HOUR {
        int hour PK
        float rider_cost_per_order
    }

    ORDERS {
        string order_id "Not unique in raw (336,547 unique / 340,249 rows)"
        string customer_id FK "917 raw rows not in customers"
        string store_id FK
        string rider_id FK
        string city "13 raw spellings"
        string created_at "Mixed formats: app vs legacy_pos (Z)"
        string source_system
        string status
        float gmv "Min -3166.67, Max 4088.40"
        float discount
        float delivery_fee
        string promo_code "Nullable"
        int promised_minutes
        float delivered_minutes "Nullable"
        bool is_test
    }
```

### Verified Referential Integrity (Raw)

- `experiment_assignment.customer_id` ↔ `customers.customer_id`: **0** missing in either direction (exact 1-to-1 across all 42,000 customers).
- `orders.customer_id` not in `customers`: **917** raw rows *(exact same count as `is_test == True`; to verify row-by-row in Phase 3)*.
- `orders.store_id` not in `stores`: **0**.
- `orders.rider_id` not in `riders`: **0**.
- Customers with 0 raw rows in `orders`: **1,598** (critical to retain in Phase 8 intention-to-treat experiment analysis!).
- Stores with 0 orders: **0**. Riders with 0 orders: **0**.

---

## 3. Data Dictionary (All 7 Files)

### `orders.csv` (340,249 rows × 15 columns)

| Column | Raw Dtype | Nulls | Unique (non-null) | Description & Raw Observations |
|---|---|---:|---:|---|
| `order_id` | `str` | 0 | 336,547 | Order identifier. **3,702** IDs appear multiple times (`7,404` total rows; `1,133` exact duplicates). Audit before removing anything! |
| `customer_id` | `str` | 0 | 40,403 | FK → `customers.customer_id`. **917** raw rows do not match `customers`. |
| `store_id` | `str` | 0 | 28 | FK → `stores.store_id`. 0 orphans. |
| `rider_id` | `str` | 0 | 240 | FK → `riders.rider_id`. 0 orphans. |
| `city` | `str` | 0 | 13 | City name on the raw order. Contains **13** spelling/case variants (e.g., `BLR`, `Bangalore`, `bengaluru`, `Bombay`, `Gurgaon`, `Hyd`) vs. 4 canonical cities. |
| `created_at` | `str` | 0 | 333,070 | Raw order timestamp string. `legacy_pos` (`102,224` rows): ISO UTC ending in `Z` (`2026-08-03T00:30:34Z` to `2026-11-22T23:33:47Z`). `app` (`238,025` rows): space-separated naive timestamp (`2026-08-03 06:00:31` to `2026-11-23 04:33:26`). |
| `source_system` | `str` | 0 | 2 | Source platform: `app` (`238,025`), `legacy_pos` (`102,224`). |
| `status` | `str` | 0 | 3 | `DELIVERED` (`321,328`), `REFUNDED` (`10,128`), `CANCELLED` (`8,793`). |
| `gmv` | `float64` | 0 | 105,242 | Gross Merchandise Value (INR). Raw range: `-3,166.67` to `4,088.40` (mean `538.10`). Negative values suggest refund entries — audit in Phase 3! |
| `discount` | `float64` | 0 | 5,120 | Promotional discount (INR). Raw range: `0.00` to `75.00` (mean `11.35`). |
| `delivery_fee` | `float64` | 0 | 3 | Delivery fee charged (INR): `15.0` (`299,102`), `0.0` (`26,806`), `25.0` (`14,341`). |
| `promo_code` | `str` | 280,899 | 2 | Applied promo code: `SAVE15` (`53,726`), `NIGHT15` (`5,624`), or null (`280,899` — no promo used). |
| `promised_minutes` | `int64` | 0 | 2 | Promised delivery SLA: `10` (`307,854`), `15` (`32,395`). |
| `delivered_minutes` | `float64` | 18,921 | 24 | Actual delivery time (minutes). Raw range: `4.0` to `27.0` (mean `9.44`). Null count (`18,921`) equals `REFUNDED + CANCELLED` (`10,128 + 8,793`). |
| `is_test` | `bool` | 0 | 2 | Test-order flag: `False` (`339,332`), `True` (`917`). |

### `customers.csv` (42,000 rows × 3 columns)

| Column | Raw Dtype | Nulls | Unique | Description & Raw Observations |
|---|---|---:|---:|---|
| `customer_id` | `str` | 0 | 42,000 | Primary key. |
| `city` | `str` | 0 | 4 | Canonical city: Bengaluru (`14,374`), Mumbai (`12,641`), Gurugram (`7,527`), Hyderabad (`7,458`). |
| `signup_date` | `str` | 0 | 400 | Customer registration date (`2025-06-30` to `2026-08-03`). Parse to `datetime` in Phase 3/4. |

### `stores.csv` (28 rows × 3 columns)

| Column | Raw Dtype | Nulls | Unique | Description & Raw Observations |
|---|---|---:|---:|---|
| `store_id` | `str` | 0 | 28 | Primary key (`SBEN00–06`, `SMUM00–06`, `SGUR00–06`, `SHYD00–06`). |
| `city` | `str` | 0 | 4 | Canonical city — exactly **7 stores per city**. |
| `night_enabled` | `bool` | 0 | 2 | **16 `True`** (4 per city) and **12 `False`** (3 per city). |

### `riders.csv` (240 rows × 2 columns)

| Column | Raw Dtype | Nulls | Unique | Description & Raw Observations |
|---|---|---:|---:|---|
| `rider_id` | `str` | 0 | 240 | Primary key. |
| `city` | `str` | 0 | 4 | Canonical city — exactly **60 riders per city**. |

### `experiment_assignment.csv` (42,000 rows × 3 columns)

| Column | Raw Dtype | Nulls | Unique | Description & Raw Observations |
|---|---|---:|---:|---|
| `customer_id` | `str` | 0 | 42,000 | Primary key & FK → `customers.customer_id`. |
| `experiment_group` | `str` | 0 | 2 | `free_delivery` (`21,098`, 50.23%) vs. `control` (`20,902`, 49.77%). |
| `assigned_at` | `str` | 0 | 1 | Single value: `2026-09-28` (experiment / Night Owl launch date). |

### `cost_rider_by_hour.csv` (24 rows × 2 columns)

| Column | Raw Dtype | Nulls | Unique | Description & Raw Observations |
|---|---|---:|---:|---|
| `hour` | `int64` | 0 | 24 | Hour of day (`0` to `23`). |
| `rider_cost_per_order` | `float64` | 0 | 3 | `₹58.0` for hours `0–3`; `₹42.0` for hours `4–5` and `22–23`; `₹34.0` for hours `6–21`. |

### `cost_sheet.json` (verbatim definitions)

```json
{
 "gross_margin_on_goods": 0.22,
 "packaging_cost_per_order": 7.0,
 "night_store_cost_per_store_per_night_inr": 2300.0,
 "notes": "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."
}
```

---

## 4. Differences Between Competition Brief and Supplied Files

1. **Missing 12 business questions file (M3):** The ZIP contains only the 7 data files above; there is no document listing the exact 12 official questions. Must obtain before Phase 7.
2. **No session / app-visit / impression data:** Only `customers`, `experiment_assignment`, and `orders` exist. Therefore, "conversion" in Phase 8 must be measured as **ordering rate among assigned customers** (not website/app session conversion).
3. **16 weeks of order history (not just 8):** Raw order dates span `2026-08-03` to `2026-11-23` (~16 weeks: 8 weeks before `2026-09-28` + 8 weeks from `2026-09-28` onward). Confirm exact boundary after UTC→IST conversion in Phase 3.
4. **Raw `orders.csv` is not strictly 1 row = 1 order:** `3,702` repeated `order_id`s exist (`1,133` exact duplicates + `2,569` non-exact pairs to audit in Phase 3).
5. **100% of customers appear in the experiment:** `experiment_assignment.csv` assigns all `42,000` customers on `2026-09-28` (all signed up on or before `2026-08-03`).
6. **Note on `cost_sheet.json` phrasing:** Net revenue is explicitly defined as `22% * (GMV - discount) + delivery_fee`, and `night_store_cost_per_store_per_night_inr = ₹2,300` applies to all **16 night-enabled stores** every night since launch (`16 × ₹2,300 = ₹36,800/night`).
