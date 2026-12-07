from pathlib import Path
import numpy as np
import xarray as xr

# Resolve paths relative to the repository root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
FIGURES_DIR = PROJECT_ROOT / "figures"

# Mask name constants
TIER_LOWLANDS = "lowlands"
TIER_MID_ANDES = "mid_andes"
TIER_HIGH_ANDES = "high_andes"

# Physical constants
G0 = 9.80665  # Standard gravity (m s^-2)


def _load_and_validate_static_var(
    data_dir: Path,
    filename: str,
    var_name: str,
    ref_ds: xr.Dataset,
    label: str,
) -> xr.DataArray:
    """Load a static 2D ERA5 variable, strip valid_time, check NaNs, and verify grid alignment."""
    print(f"Loading and validating {label}...")
    ds_static = xr.open_dataset(data_dir / filename)
    ds_static = ds_static.drop_vars(["number", "expver"], errors="ignore")
    if "valid_time" in ds_static.dims:
        ds_static = ds_static.squeeze("valid_time", drop=True)
    elif "valid_time" in ds_static.coords:
        ds_static = ds_static.reset_coords("valid_time", drop=True)

    nan_count = ds_static[var_name].isnull().sum().compute().item()
    assert nan_count == 0, f"Validation Error: Found {nan_count} NaNs in '{var_name}'."

    assert ref_ds["latitude"].equals(ds_static["latitude"]), (
        f"Validation Error: Latitude coordinates do not match between datasets ({label})."
    )
    assert ref_ds["longitude"].equals(ds_static["longitude"]), (
        f"Validation Error: Longitude coordinates do not match between datasets ({label})."
    )

    return ds_static[var_name]


def load_and_validate_data(data_dir: Path) -> tuple[xr.Dataset, xr.DataArray, xr.DataArray]:
    """Load ERA5 hourly 2m temperature, surface geopotential, and land-sea mask."""
    print("Loading hourly 2m temperature dataset...")
    # NOTE: Using chunks={"valid_time": -1, ...} loads all time steps per chunk.
    # For large multi-year datasets, consider tuning time chunks (e.g., {"valid_time": 8760})
    # to monitor RAM usage for Section 6 of your README.
    ds = xr.open_mfdataset(
        str(data_dir / "era5_colombia_2m-temp_2m-dew_*.nc"),
        combine="by_coords",
        chunks={"valid_time": -1, "latitude": -1, "longitude": -1},
        parallel=True,
    )
    ds = ds.drop_vars(["number", "expver", "d2m"], errors="ignore")

    # 1. Validate NaNs in 2m temperature
    nan_count = ds["t2m"].isnull().sum().compute().item()
    assert nan_count == 0, f"Validation Error: Found {nan_count} NaNs in 't2m'."

    # 2. Validate time continuity and uniqueness (2012-2025: 10 non-leap + 4 leap years)
    assert len(ds.valid_time) == len(np.unique(ds.valid_time)), (
        "Validation Error: Duplicate timestamps found in 'valid_time'."
    )
    expected_times = ((365 * 10) + (366 * 4)) * 24
    assert len(ds.valid_time) == expected_times, (
        f"Validation Error: Expected {expected_times} timestamps, found {len(ds.valid_time)}."
    )

    # 3. Validate static surface variables
    z = _load_and_validate_static_var(
        data_dir=data_dir,
        filename="era5_colombia_geopotential.nc",
        var_name="z",
        ref_ds=ds,
        label="geopotential",
    )
    lsm = _load_and_validate_static_var(
        data_dir=data_dir,
        filename="era5_colombia_land_mask.nc",
        var_name="lsm",
        ref_ds=ds,
        label="land_mask",
    )

    print("All data integrity and coordinate checks passed successfully.")
    return ds, z, lsm


# ==============================================================================
# PIPELINE SCHEMA (Next Steps to Implement)
# ==============================================================================


def compute_elevation_masks(
    elevation: xr.DataArray, land_mask: xr.DataArray
) -> dict[str, xr.DataArray]:
    """Build land tier masks."""
    elevation_masks = {}

    elevation_masks[TIER_LOWLANDS] = (land_mask > 0.5) & (elevation < 1000)
    elevation_masks[TIER_MID_ANDES] = (
        (land_mask > 0.5) & (elevation >= 1000) & (elevation <= 2500)
    )
    elevation_masks[TIER_HIGH_ANDES] = (land_mask > 0.5) & (elevation > 2500)

    return elevation_masks


def prepare_temperature_celsius(ds: xr.Dataset) -> xr.Dataset:
    """Convert t2m from Kelvin to degrees Celsius with CF attributes."""
    t_celsius = ds.copy()
    t_celsius["t2m"] = t_celsius["t2m"] - 273.15
    t_celsius["t2m"].attrs["units"] = "degC"
    t_celsius["t2m"].attrs["GRIB_units"] = "degC"
    t_celsius["t2m"].attrs["standard_name"] = "air_temperature"
    return t_celsius


def compute_diurnal_climatology(
    ds: xr.Dataset,
    tier_masks: dict[str, xr.DataArray],
) -> xr.Dataset:
    """Shift UTC to COT (UTC-5) and compute 24-hour hourly means and DTR per tier."""
    
    # Shift valid_time to COT (UTC-5) and extract Colombia Time (COT) hour (0..23)
    ds_cot = ds.copy()
    ds_cot["valid_time"] = ds_cot["valid_time"] - np.timedelta64(5, 'h')
    
    # Group by local hour and compute mean temperature across 2012-2025
    da_hours = ds_cot["t2m"].groupby(ds_cot["valid_time"].dt.hour).mean()
    
    t_hours_tier_avgs = {}
    dtr_tier = {}
    weights = np.cos(np.deg2rad(da_hours["latitude"]))
    
    # Aggregate across each elevation tier mask and compute DTR (max - min)
    for key, mask in tier_masks.items():
        ds_hours_tier = da_hours.where(mask)
        da_t_hours_tier_avg = ds_hours_tier.weighted(weights).mean(
            dim=["latitude", "longitude"])
        t_hours_tier_avgs[key] = da_t_hours_tier_avg
        dtr_tier[key] = da_t_hours_tier_avg.max(dim="hour") - da_t_hours_tier_avg.min(dim="hour")
    
    # Build result DataSet
    hourly_da = xr.concat(list(t_hours_tier_avgs.values()), dim="tier")
    hourly_da = hourly_da.assign_coords(tier=list(tier_masks.keys()))
    hourly_da.attrs["long_name"] = "Mean hourly 2m air temperature (COT)"

    dtr_da = xr.concat(list(dtr_tier.values()), dim="tier")
    dtr_da = dtr_da.assign_coords(tier=list(tier_masks.keys()))
    dtr_da.attrs["long_name"] = "Diurnal temperature range (max - min, COT)"

    diurnal_stats = xr.Dataset({"t2m_hourly_mean": hourly_da, "dtr": dtr_da},
                               attrs={"timezone": "COT", "period": "2012-2025"})
    return diurnal_stats

def generate_figures(
    elevation: xr.DataArray,
    tier_masks: dict[str, xr.DataArray],
    diurnal_stats: xr.Dataset,
    output_dir: Path,
) -> None:
    """Generate and save spatial elevation tier map and 24-hour diurnal cycle plot."""
    output_dir.mkdir(parents=True, exist_ok=True)
    # TODO: Plot and save 'andes_elevation_tiers_map.png'
    # TODO: Plot and save 'diurnal_cycle_by_altitude.png'
    pass


def main() -> None:
    ds, geopotential, land_mask = load_and_validate_data(DATA_DIR)
    # Convert surface geopotential (m^2 s^-2) to geometric height (m)
    elevation = geopotential / G0

    tier_masks = compute_elevation_masks(elevation, land_mask)
    ds = prepare_temperature_celsius(ds)
    diurnal_stats = compute_diurnal_climatology(ds, tier_masks)
    # generate_figures(elevation, tier_masks, diurnal_stats, FIGURES_DIR)


if __name__ == "__main__":
    main()