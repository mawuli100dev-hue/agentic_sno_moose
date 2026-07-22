# core/data_engineering/bbox_to_indices.py

import numpy as np
import xarray as xr

ds_zarr = xr.open_zarr("/mnt/e/Agentic_sno_moose/store_data/totaldust_monthly.zarr")
lat2d = ds_zarr["lat"].values
lon2d = ds_zarr["lon"].values

print("Domaine réel de la grille:")
print(f"  lat: {lat2d.min():.2f} à {lat2d.max():.2f}")
print(f"  lon: {lon2d.min():.2f} à {lon2d.max():.2f}")

def bbox_to_indices(lat_min, lat_max, lon_min, lon_max):
    mask = (lat2d >= lat_min) & (lat2d <= lat_max) & (lon2d >= lon_min) & (lon2d <= lon_max)
    print(f"Nombre de points trouvés dans la bbox: {mask.sum()}")
    if not mask.any():
        raise ValueError("Aucun point de la grille ne tombe dans cette bbox")
    ys, xs = np.where(mask)
    y_slice = slice(int(ys.min()), int(ys.max()) + 1)
    x_slice = slice(int(xs.min()), int(xs.max()) + 1)
    return y_slice, x_slice

lat_min, lat_max = 6.0, 7.0
lon_min, lon_max = 0.5, 1.9

try:
    y_slice, x_slice = bbox_to_indices(lat_min, lat_max, lon_min, lon_max)
    region = ds_zarr["totaldust_mean"].isel(y=y_slice, x=x_slice)
    print("Togo:", region.shape)
except ValueError as e:
    print("Togo a échoué:", e)