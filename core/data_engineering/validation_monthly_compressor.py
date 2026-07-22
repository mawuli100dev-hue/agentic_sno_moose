# core/data_engineering/validation_monthly_compressor.py

import xarray as xr
import pandas as pd

ds_source = xr.open_dataset("core/data_engineering/data/totaldust.nc", chunks={"time": 366})
ds_zarr = xr.open_zarr("/mnt/e/Agentic_sno_moose/store_data/totaldust_monthly.zarr")

def verifier_mois(annee, mois):
    periode = f"{annee}-{mois:02d}"

    sous_ensemble = ds_source["totaldust"].sel(time=periode)

    mean_manuel = float(sous_ensemble.mean(dim="time").compute().values[200, 300])
    max_manuel = float(sous_ensemble.max(dim="time").compute().values[200, 300])
    count_manuel = int(sous_ensemble.count(dim="time").compute().values[200, 300])

    idx_mois = pd.Timestamp(f"{annee}-{mois:02d}-01")
    mean_zarr = float(ds_zarr["totaldust_mean"].sel(time=idx_mois, method="nearest").values[200, 300])
    max_zarr = float(ds_zarr["totaldust_max"].sel(time=idx_mois, method="nearest").values[200, 300])
    count_zarr = int(ds_zarr["totaldust_count"].sel(time=idx_mois, method="nearest").values[200, 300])

    print(f"--- {periode}, pixel (200,300) ---")
    print(f"mean:  manuel={mean_manuel:.6e} | zarr={mean_zarr:.6e} | diff={abs(mean_manuel-mean_zarr):.2e}")
    print(f"max:   manuel={max_manuel:.6e} | zarr={max_zarr:.6e} | diff={abs(max_manuel-max_zarr):.2e}")
    print(f"count: manuel={count_manuel} | zarr={count_zarr}")

for annee, mois in [(1959, 1), (1990, 6), (2024, 12)]:
    verifier_mois(annee, mois)