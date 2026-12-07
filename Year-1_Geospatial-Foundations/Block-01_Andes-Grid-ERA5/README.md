# 🟩 Block 1 Micro-Research: Multidimensional Grid Engineering & Andean Diurnal Thermal Cycles

- **Curriculum Position:** Year 1 — Semester 1, Block 1 (Weeks 1–6)
- **Primary Stack:** Python (`xarray`, `dask`, `numpy`, `netCDF4`, `cdsapi`, `matplotlib`)
- **Dataset:** Copernicus CDS ERA5 Hourly Reanalysis (`0.25° × 0.25°` native grid)
- **Spatial Domain:** Colombian Andes & Surrounding Lowlands (`4°S–13°N`, `79°W–66°W`)
- **Status:** 🔄 In Progress — Data loading and elevation tier masking implemented; working on diurnal climatology, plots, and Dask benchmarks.

---

## 1. Scientific & Engineering Objective

This micro-research applies data-oriented array programming and Climate and Forecast (`CF-1.X`) metadata conventions to analyze the **diurnal (24-hour) 2m surface air temperature cycle** (`t2m`) across Colombia's Andean topography over **2012–2025**.

Rather than looping over latitude, longitude, and time dimensions, this pipeline uses lazy Dask chunking and vectorized Xarray operations to:
1. Extract a regional spatiotemporal subset over Colombia (`2012–2025`) from ERA5 NetCDF4 archives.
2. Convert ERA5 surface geopotential ($\Phi$) into geometric model mesh elevation ($z$) and apply the ERA5 land-sea mask (`lsm > 0.5`) to group terrestrial grid cells into elevation tiers.
3. Shift UTC timestamps to **Colombia Local Solar Time (`COT = UTC-5`)** and compute vectorized 24-hour hourly temperature means and diurnal temperature ranges ($\text{DTR}$) across elevation tiers.

---

## 2. Physical & Mathematical Formulation

### Mesh Elevation & Land-Sea Masking
ERA5 provides time-invariant surface geopotential $\Phi$ (variable `z`, in $\text{m}^2\,\text{s}^{-2}$). Geometric height above sea level is computed using standard gravity ($g_0 = 9.80665\,\text{m}\,\text{s}^{-2}$):

$$z = \frac{\Phi}{g_0}$$

Terrestrial grid cells are selected using the ERA5 land-sea mask (`lsm > 0.5`) without dropping inland cells where spectral-truncation ripples produce $z < 0$:

$$\text{Land Mask}: \quad \text{lsm}(\phi, \lambda) > 0.5$$

### Elevation Tiers
Terrestrial grid cells inside the Colombian domain are grouped into three elevation tiers:
- **Lowlands:** $z < 1000\text{ m}$
- **Mid Andes:** $1000\text{ m} \le z \le 2500\text{ m}$
- **High Andes:** $z > 2500\text{ m}$

### Diurnal Temperature Cycle & Diurnal Temperature Range ($\text{DTR}$)
After shifting timestamps to `COT = UTC-5`, the mean 24-hour temperature cycle $\overline{T}_k(h)$ is computed across local hours $h \in \{0, 1, \dots, 23\}$ for each elevation tier $k$, and diurnal temperature range is defined as:

$$\text{DTR}_k = \max_{h} \overline{T}_k(h) - \min_{h} \overline{T}_k(h)$$

---

## 3. Directory Structure

```text
Block-01_Andes-Grid-ERA5/
├── README.md                  # Methodology, equations, and empirical results (this file)
├── data/                      # [Gitignored] Raw ERA5 NetCDF files (t2m, z, lsm)
├── figures/                   # Generated elevation-tier map and diurnal cycle plots
├── notebooks/                 # Exploratory Dask chunking & metadata inspection notebooks
└── src/
    ├── download_era5.py       # CDS API script to fetch Colombia hourly ERA5 subset
    └── process_andes_grid.py  # Vectorized Xarray/Dask pipeline for diurnal & altitude analysis
```

---

## 4. Reproducibility & Execution Workflow

1. **Activate the repository environment** (from the repository root):
   ```bash
   conda env create -f ../../environment.yml
   conda activate climate-env
   ```
2. **Configure Copernicus CDS Credentials:** Ensure `~/.cdsapirc` is configured with your Copernicus Climate Data Store API key.
3. **Fetch ERA5 Data:**
   ```bash
   python src/download_era5.py
   ```
4. **Run Vectorized Processing & Generate Figures:**
   ```bash
   python src/process_andes_grid.py
   ```

---

## 5. Key Results & Figures *(To Be Completed)*

> **[TODO — Complete after running `process_andes_grid.py`]**
> * Add summary table comparing mean temperature, peak warming hour (COT), and $\text{DTR}$ across the three elevation tiers.
> * Embed generated figures from `figures/`:
>   * `figures/andes_elevation_tiers_map.png` — Spatial distribution of ERA5 `0.25°` elevation tiers over Colombia.
>   * `figures/diurnal_cycle_by_altitude.png` — 24-hour temperature cycle by elevation tier.

---

## 6. Engineering & Physical Takeaways *(To Be Completed)*

> **[TODO — Document your observations upon completion]**
> * **Memory & Chunking Performance:** Document Dask chunk sizes used (`time`, `latitude`, `longitude`), peak RAM usage, and runtime benchmarks.
> * **Topographic & Diurnal Behavior:** Summarize how 24-hour temperature amplitude ($\text{DTR}$) and timing vary across the three elevation tiers on a `0.25°` ERA5 grid.