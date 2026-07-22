import xarray as xr
import numpy as np

path = "/mnt/e/DATA/data/wetdust/wetdust_MED-12_ERA5_evaluation_r1i1p1f1_CNRM-MF_CNRM-ALADIN64M1-SN_v1-r1_day_19590101-19601231.nc"

ds = xr.open_dataset(path, chunks={})
print("=== Structure du fichier ===")
print(ds)

lat2d = ds["lat"].values
lon2d = ds["lon"].values

print("\n=== Domaine réel du fichier brut primaire ===")
print(f"lat: {lat2d.min():.4f} à {lat2d.max():.4f}")
print(f"lon: {lon2d.min():.4f} à {lon2d.max():.4f}")

print("\n=== Attributs globaux clés ===")
for key in ["domain_id", "grid", "source", "source_id", "description"]:
    if key in ds.attrs:
        print(f"{key}: {ds.attrs[key]}")

print("\n=== Bord sud réel (médiane par colonne) ===")
lat_min_par_colonne = lat2d.min(axis=0)
print(f"Latitude minimale absolue: {lat_min_par_colonne.min():.4f}")
print(f"Latitude minimale médiane: {np.median(lat_min_par_colonne):.4f}")

print("\n=== Comparaison avec le fichier combiné (totaldust.nc) ===")
print("Domaine du combiné attendu: lat 9.50 à 59.08, lon -44.54 à 64.54")