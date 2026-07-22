# core/data_engineering/monthly_mean.py

import xarray as xr
from numcodecs import Blosc
from dask.diagnostics import ProgressBar

ds = xr.open_dataset(
    "core/data_engineering/data/totaldust.nc",
    chunks={"time": 366, "y": -1, "x": -1}
)

dust = ds["totaldust"]

monthly_mean = dust.resample(time="1MS").mean()
monthly_max = dust.resample(time="1MS").max()
monthly_count = dust.resample(time="1MS").count()
monthly_meansq = (dust ** 2).resample(time="1MS").mean()

out = xr.Dataset({
    "totaldust_mean": monthly_mean,
    "totaldust_max": monthly_max,
    "totaldust_count": monthly_count,
    "totaldust_meansq": monthly_meansq,
})

out = out.assign_coords(lat=ds["lat"], lon=ds["lon"])

out["time"].encoding["units"] = "days since 1959-01-01"
out["time"].encoding["calendar"] = "standard"

# Rechunking obligatoire après resample : chaque mois devient un chunk dask
# de taille 1, il faut regrouper en blocs de 12 pour matcher l'encoding Zarr
out = out.chunk({"time": 12, "y": -1, "x": -1})

compressor = Blosc(cname="zstd", clevel=5, shuffle=Blosc.SHUFFLE)

encoding = {}
for var in out.data_vars:
    if "time" in out[var].dims:
        encoding[var] = {"compressor": compressor, "chunks": (12, 405, 613)}

for coord in ["lat", "lon"]:
    encoding[coord] = {"compressor": compressor, "chunks": (405, 613)}

with ProgressBar():
    out.to_zarr(
        "/mnt/e/Agentic_sno_moose/store_data/totaldust_monthly.zarr",
        mode="w",
        encoding=encoding,
        consolidated=True,
    )