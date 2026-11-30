# Power Usage Effectiveness (PUE) and Load Basis Audit Summary

**Date:** 2026-11-30  
**Dataset Audited:** `data_centres_final_v1_2.csv` (118 records, 33 columns)  
**Location:** `c:\Users\rajch\Desktop\SEM 7\Dissertation\pue_audit_v1.csv`  

---

## 1. Inventory Columns Relating to PUE, Cooling, and Load Overhead

In the 118-record master inventory `data_centres_final_v1_2.csv`, no standalone column named `pue`, `power_usage_effectiveness`, `wue`, `overhead`, or `design_efficiency` exists. Instead, information regarding load basis, capacity, cooling architecture, and PUE specifications is distributed across the following 7 columns:

| Column Name | Relevance (Name / Content) | Data Type | Non-Empty Records (out of 118) | Summary Statistics (Min / Median / Max or Categories) |
| :--- | :--- | :--- | :---: | :--- |
| `capacity_basis` | **Name & Content**: Identifies whether MW represents IT load or Facility/grid load | Categorical | 118 (100.0%) | **IT load**: 91 records (77.1%)<br>**Facility/grid load**: 27 records (22.9%) |
| `operational_mw` | **Content**: Live operational power capacity (in MW) | Numeric | 106 (89.8%) | **Min**: 0.00 MW<br>**Median**: 6.00 MW<br>**Max**: 96.94 MW<br>*(Sum IT: 1,380.54 MW; Sum Facility: 37.00 MW)* |
| `planned_ultimate_mw` | **Content**: Planned ultimate power capacity (in MW) | Numeric | 103 (87.3%) | **Min**: 5.40 MW<br>**Median**: 60.00 MW<br>**Max**: 2,000.00 MW<br>*(Sum IT: 9,362.90 MW; Sum Facility: 9,641.00 MW)* |
| `cooling` | **Name & Content**: Cooling system design; includes design PUE values | Text | 70 (59.3%) | 11 records disclose design/target PUE values (e.g., PUE 1.35, PUE < 1.55, PUE < 1.4, target PUE 1.3) |
| `power_procurement` | **Content**: Substation, grid voltage, and power sourcing details | Text | 72 (61.0%) | 1 record discloses PUE (`CORE67`: "PUE < 1.55") |
| `sources` | **Content**: Evidentiary quotes and URLs from primary datasheets/press | Text | 118 (100.0%) | 7 records quote PUE in source text snippets (`CORE22`, `CORE74`, `CORE86`, `CORE93`, `CORE100`, `CORE103`, `CORE104`) |
| `gaps_or_conflicts` | **Content**: Methodological notes on capacity basis, nested campus phases, and parent hubs | Text | 118 (100.0%) | Documents campus hierarchies, unbundled parcel splits, and basis ambiguities |

---

## 2. PUE Disclosures Audit (13 Facilities)

Across all 118 records, exactly **13 facilities** mention a PUE value in their attributes (`cooling`, `power_procurement`, or `sources`).

### Nature and Source Types of PUE Disclosures:
- **Design vs. Measured:** **100% of reported PUE values are design or target figures** (13 of 13). Not a single facility in the inventory discloses measured, actual, or third-party audited operational PUE.
- **Source Tiers:** **100% of PUE citations come from primary sources (`[P]`)** (official operator specification sheets, technical datasheets, or corporate portal pages).
- **Metric Values:**
  - `CORE35` (Techno Digital Siruseri): **1.35** (water-cooled chillers + adiabatic cooling towers)
  - `CORE107` (RackBank Mumbai WST1): **1.3** (target PUE, direct-to-chip liquid cooling)
  - `CORE103` (AirTrunk BOM1/BOM2): **< 1.4** (design PUE, liquid cooling ready)
  - `CORE104` (AirTrunk BOM3): **< 1.4** (design PUE)
  - `CORE22` (Colt DCS Navi Mumbai): **1.45** (official datasheet for Mumbai 1 & 2)
  - `CORE74` (Nxtra Hyderabad Kokapet): **< 1.5** (company release)
  - `CORE47`, `CORE54`, `CORE67`, `CORE68`, `CORE86`, `CORE93`, `CORE100` (Nxtra campuses): **< 1.55** (standard Nxtra design envelope)

---

## 3. Recomputed Inventory Counts (Step 4)

All counts below are recomputed directly from the generated and saved audit file `pue_audit_v1.csv` and source inventory `data_centres_final_v1_2.csv`:

### 1. Total Records & Capacity Basis:
- **Total Records:** `118` (matches expected: 118)
- **IT-Basis Records:** `91` (matches expected: 91)
- **Facility-Basis Records:** `27` (matches expected: 27)

### 2. PUE Disclosure Counts by Basis:
- **Total Records with PUE Disclosed:** `13` (11.0% of inventory)
- **IT-Basis Records with PUE:** `12`
- **Facility-Basis Records with PUE:** `1` (`CORE107`, RackBank Mumbai WST1)
- **Records with No PUE Disclosed:** `105` (89.0% of inventory)

### 3. Dual Reporting Check:
- **Records where both IT MW and Facility MW appear:** `0` (matches expected: 0).
  - The inventory enforces a strictly partitioned structure where each facility is classified as either `"IT load"` or `"Facility/grid load"`. No facility has dual reporting columns for both IT and facility power.

### 4. Planned MW Sums by Basis (Strictly Disaggregated):
> [!IMPORTANT]
> IT load and facility load represent fundamentally different physical boundaries. IT load measures power consumed directly by compute/server hardware, whereas facility load includes electrical transformation losses, UPS, power distribution, and cooling overhead. **They must never be summed together.**

- **Sum IT-Basis Planned MW (all 91 rows):** `9,362.90 MW`
- **Sum Facility-Basis Planned MW (all 27 rows):** `9,641.00 MW`

### 5. Nested Sub-Phase Rows Audit:
There are exactly **4 nested sub-phase rows** in the inventory (`parent_id` is populated):
1. `CORE01a` (Tarluvada campus, parent `CORE01`): `planned_ultimate_mw = NaN`, `operational_mw = 0.0`
2. `CORE01b` (Adavivaram campus, parent `CORE01`): `planned_ultimate_mw = NaN`, `operational_mw = 0.0`
3. `CORE01c` (Rambilli campus, parent `CORE01`): `planned_ultimate_mw = NaN`, `operational_mw = 0.0`
4. `CORE02a` (Reliance Vizag Phase 1 Polipalli, parent `CORE02`): `planned_ultimate_mw = 500.0 MW`, `operational_mw = 0.0`

#### Impact of Sub-Phases on Planned Totals:
- For `CORE01a`, `CORE01b`, and `CORE01c`, their planned MW is left as `NaN` (the full 1,000 MW is captured at the parent `CORE01` level), so excluding them does not change the IT planned sum.
- For `CORE02a`, the planned MW is explicitly reported as `500.0 MW` while the parent `CORE02` already reports the total cluster capacity of `1,500.0 MW`. Both rows share the `"Facility/grid load"` basis.
  - **Including CORE02a in totals:** Sum Facility Planned MW = `9,641.00 MW` (contains 500 MW double-count).
  - **Excluding CORE02a (clean deduplicated campus totals, n=26):** Sum Facility Planned MW = `9,141.00 MW`.
  - **IT-Basis Clean Total (n=88 campus/standalone facilities):** Sum IT Planned MW = `9,362.90 MW`.

### 6. Operational MW by Basis (Contextual Check):
- **Sum IT-Basis Operational MW:** `1,380.54 MW`
- **Sum Facility-Basis Operational MW:** `37.00 MW`
