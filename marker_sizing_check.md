# Audit of Dashboard Marker Sizing and Load Basis Logic (`map.js`)

**Date:** 2026-11-30  
**Target File:** `c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\map.js` (Size: 36,162 bytes; Last Modified: 2026-11-28 11:14:06)  
**Investigation Scope:** Audit of marker size scaling, load metric toggle mechanics, treatment of facility-basis versus IT-basis records, and PUE calculations.

---

## 1. Field Selection for Planned vs. Live Sizing

In `map.js`, marker scaling is evaluated dynamically inside `MapView.renderMarkers()` (lines 351–434).

When determining the numerical capacity for each data centre marker, the code executes:

```javascript
// Line 403 in DASHBOARD/map.js
const mw = self.currentMetric === 'live' ? (dc.operational_mw || 0) : (dc.planned_ultimate_mw || dc.operational_mw || 0);
```

### Explanation:
- **Live Operational Size (`currentMetric === 'live'`):**
  Uses the `dc.operational_mw` field. If `dc.operational_mw` is null, undefined, or 0, it defaults to `0`.
- **Planned Capacity Size (`currentMetric === 'planned'`):**
  Uses `dc.planned_ultimate_mw`. If `dc.planned_ultimate_mw` is null or 0, it falls back to `dc.operational_mw`, and finally to `0`.

The numerical value `mw` is then passed into `getMarkerSize(mw)` and `createShapeIcon(mw, isFallback)`:

```javascript
// Lines 281–285 in DASHBOARD/map.js
getMarkerSize: function (mw) {
  const safeMw = (!mw || mw <= 0) ? 5 : mw;
  const s = Math.sqrt(safeMw) * 0.65 + 8;
  return Math.min(Math.max(s, 11), 30);
},
```

The toggle buttons (`#btn-size-planned` and `#btn-size-live`) update `self.currentMetric` directly (lines 776, 784):
```javascript
// Lines 776–786 in DASHBOARD/map.js
self.currentMetric = 'planned';
if (labelSize) labelSize.textContent = 'Size: Planned MW';
self.renderMarkers();
...
self.currentMetric = 'live';
if (labelSize) labelSize.textContent = 'Size: Live MW';
self.renderMarkers();
```

---

## 2. Treatment of Facility-Basis Records (27 Facilities)

### Plain-Language Finding:
**Facility-basis records are treated identically to IT-basis records.** In `map.js`, facility MW is directly treated as IT MW without any conversion, adjustment, or flag check.

Specifically:
1. `map.js` does **not** check `capacity_basis`, `load_basis`, or any equivalent field.
2. The 27 facilities reported on a facility/grid load basis (such as Reliance 1,500 MW in Vizianagaram or Sify facilities) have their raw facility MW passed directly into `mw = (dc.planned_ultimate_mw || dc.operational_mw || 0)`.
3. In `data_centres_processed.json` (the frontend data payload consumed by `map.js`), the `capacity_basis` column was entirely omitted during preprocessing, meaning the dashboard frontend has no awareness of whether a number represents IT load or facility/grid load.
4. As a result, facility-basis facilities are scaled alongside IT-basis facilities on the same numerical axis, effectively equating 1 MW of facility/substation connection to 1 MW of server IT load.

### Quoted Code:
```javascript
// Lines 402–412 in DASHBOARD/map.js
// Determine capacity metric
const mw = self.currentMetric === 'live' ? (dc.operational_mw || 0) : (dc.planned_ultimate_mw || dc.operational_mw || 0);

// Marker Styling — SVG shape icon based on MW tier (Triangle/Square/Hexagon/Circle)
const isFallback = dc.is_centroid_fallback;
const shapeIcon = self.createShapeIcon(mw, isFallback);

const marker = L.marker([dc.lat, dc.lng], {
  pane: 'dcMarkersPane',
  icon: shapeIcon
});
```

---

## 3. Presence of PUE Multiplication, Division, or Logic

### Case-Insensitive Search for "pue" in `map.js`:
A full line-by-line regex search for `\bpue\b` (case-insensitive) across all 865 lines of `map.js` returned:
**0 matching lines.**

### Plain-Language Finding:
- **No multiplication or division by PUE is present anywhere in `map.js`.**
- There is no conversion factor applied to translate facility load into IT load (e.g., $\text{IT MW} = \text{Facility MW} / \text{PUE}$), nor to translate IT load into total grid load (e.g., $\text{Facility MW} = \text{IT MW} \times \text{PUE}$).
- Neither `map.js` nor `dashboard.js` references PUE, overhead, or power usage effectiveness.
