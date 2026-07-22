# core/data_engineering/explore.py

import xarray as xr

ds = xr.open_dataset("core/data_engineering/data/totaldust.nc", chunks={})
print(ds)
print(ds.dims)
print(ds.coords)
print({v: ds[v].attrs for v in ds.data_vars})