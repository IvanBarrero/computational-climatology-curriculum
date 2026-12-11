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

### Chunking Benchmark Results & Analysis (20 GB RAM + HDD)

| Configuration | Setup (s) | Compute (s) | Total (s) | Peak Mem (MB) | Layers | Tasks | Max Diff vs Ref |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `eager_load` | 1028.794 | 0.103 | 1028.897 | 12318.74 | — | 0 | — |
| `per_file` | 4.817 | 17.711 | 22.528 | 4855.10 | 481 | 6412 | 7.02e-05 |
| `Sub-monthly (168h / 7-day chunk)` | 6.240 | 26.068 | 32.307 | 3363.05 | 505 | 25976 | 8.13e-05 |
| `Yearly (8760h / ~1-year chunk)` | 4.551 | 18.849 | 23.400 | 3666.19 | 481 | 6412 | 7.02e-05 |

#### Key Findings

* **Dask lazy evaluation vs. eager loading:** Using Dask provides a dramatic speedup over `eager_load` (~45× faster total time: `22.528 s` vs. `1028.897 s`). In `eager_load`, `setup_time_s` (`1028.794 s`, ~17.1 min) is heavy because all monthly files are read, decompressed, and loaded into memory upfront, reaching ~14.5 GB RAM in use and `1.3 GB` of swap on a 20 GB RAM + HDD machine. Once loaded into RAM, `compute_time_s` is very fast (`0.103 s`), whereas a dataset exceeding available memory would cause heavy disk I/O and swapping during computation as well.
* **Monthly / per-file chunking (`valid_time: -1`):** `per_file` achieves the best total runtime (`22.528 s`, with `4.817 s` setup and `17.711 s` compute) and a compact Dask graph (`481` layers, `6,412` tasks) with `4855.10 MB` (~4.74 GB) peak memory. Because the input files are already organized per month, `valid_time: -1` aligns naturally with the file layout and avoids extra task splitting or scheduling overhead—though OS page caching from sequential runs can also influence compute times.
* **Sub-monthly chunking (`valid_time: 168`):** The `168h` configuration achieves the lowest peak memory (`3363.05 MB`, ~3.28 GB) because smaller time slices keep less data in memory at once during reductions. The tradeoff is higher graph complexity (`505` layers, `25,976` tasks), longer setup (`6.240 s`), and higher compute time (`26.068 s`, `32.307 s` total) from extra task/scheduling overhead.
* **Yearly chunking (`valid_time: 8760`) vs. monthly files:** Passing `valid_time: 8760` on monthly files produced the exact same graph (`481` layers, `6,412` tasks) and `max_diff_vs_ref` (`7.0245e-05`) as `per_file`, with `23.400 s` total time and `3666.19 MB` (~3.58 GB) peak memory. Small shifts in peak memory (~1.19 GB lower) and compute time (+1.138 s) relative to `per_file` are attributable to run-to-run variance, garbage collection, and OS caching rather than single-year chunking across monthly file boundaries.
* **Numerical agreement & selected script configuration:** All lazy configurations match the `eager_load` reference snapshot closely (`max_diff_vs_ref` between `7.02e-05` and `8.13e-05` K), reflecting minor floating-point and reduction-order differences. **Monthly / per-file chunking (`valid_time: -1`)** is chosen for `process_andes_grid.py` and figure generation because it directly matches the monthly file structure, keeps the Dask graph lean (`6,412` tasks), delivers the fastest total runtime (`22.528 s`), and stays comfortably within the 20 GB RAM budget (`4855.10 MB` peak).

> **[TODO — Document your observations upon completion]**
> * **Topographic & Diurnal Behavior:** Summarize how 24-hour temperature amplitude ($\text{DTR}$) and timing vary across the three elevation tiers on a `0.25°` ERA5 grid.