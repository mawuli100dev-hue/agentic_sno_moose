# api/services.py
import xarray as xr
import numpy as np
from fastapi import HTTPException
from scipy import stats
import uuid
import threading
from datetime import datetime


ZARR_PATH = "data/totaldust_monthly.zarr"

SAISONS_VALIDES = {"DJF", "MAM", "JJA", "SON"}


def load_dataset():
    ds = xr.open_zarr(ZARR_PATH)
    lat2d = ds["lat"].values
    lon2d = ds["lon"].values
    return ds, lat2d, lon2d


def bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max):
    mask = (lat2d >= lat_min) & (lat2d <= lat_max) & (lon2d >= lon_min) & (lon2d <= lon_max)
    if not mask.any():
        raise HTTPException(status_code=400, detail="Aucune donnée dans cette zone")
    ys, xs = np.where(mask)
    return slice(int(ys.min()), int(ys.max()) + 1), slice(int(xs.min()), int(xs.max()) + 1)


def extraire_sous_ensemble(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable):
    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    return ds[variable].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))


def get_region_timeseries(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable):
    sous_ensemble = extraire_sous_ensemble(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable)
    serie = sous_ensemble.mean(dim=["y", "x"]).compute()
    return {
        "dates": [str(t) for t in serie["time"].values],
        "valeurs": serie.values.tolist(),
    }


def get_region_map(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable):
    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    sous_ensemble = ds[variable].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))
    carte = sous_ensemble.mean(dim="time").compute()
    return {
        "lat": lat2d[y_slice, x_slice].tolist(),
        "lon": lon2d[y_slice, x_slice].tolist(),
        "valeurs": carte.values.tolist(),
    }


def describe_domain_coverage(ds, lat2d, lon2d):
    return {
        "lat_min": float(lat2d.min()),
        "lat_max": float(lat2d.max()),
        "lon_min": float(lon2d.min()),
        "lon_max": float(lon2d.max()),
        "date_debut": str(ds["time"].values.min()),
        "date_fin": str(ds["time"].values.max()),
        "variables_disponibles": list(ds.data_vars),
    }


def compute_seasonal_average(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, saison, variable):
    if saison not in SAISONS_VALIDES:
        raise HTTPException(status_code=400, detail=f"Saison invalide, choisir parmi {SAISONS_VALIDES}")

    sous_ensemble = extraire_sous_ensemble(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable)

    month_length = sous_ensemble.time.dt.days_in_month
    weights = month_length.groupby("time.season") / month_length.groupby("time.season").sum()
    ponderee = (sous_ensemble * weights).groupby("time.season").sum(dim="time")

    if saison not in ponderee["season"].values:
        raise HTTPException(status_code=404, detail=f"Aucune donnée pour la saison {saison} dans cette période")

    resultat = ponderee.sel(season=saison).mean(dim=["y", "x"]).compute()

    return {
        "saison": saison,
        "periode": f"{date_debut} à {date_fin}",
        "valeur_moyenne": float(resultat.values),
    }

def get_region_map_seasonal(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, saison, variable="totaldust_mean"):
    if saison not in SAISONS_VALIDES:
        raise HTTPException(status_code=400, detail=f"Saison invalide, choisir parmi {SAISONS_VALIDES}")

    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    sous_ensemble = ds[variable].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))

    sous_ensemble_saison = sous_ensemble.sel(time=sous_ensemble["time.season"] == saison)

    if sous_ensemble_saison.sizes.get("time", 0) == 0:
        raise HTTPException(status_code=404, detail=f"Aucune donnée pour la saison {saison} dans cette période")

    month_length = sous_ensemble_saison.time.dt.days_in_month
    weights = month_length / month_length.sum()
    carte = (sous_ensemble_saison * weights).sum(dim="time").compute()

    return {
        "lat": lat2d[y_slice, x_slice].tolist(),
        "lon": lon2d[y_slice, x_slice].tolist(),
        "valeurs": carte.values.tolist(),
    }

def compute_climatology(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, annee_ref_debut, annee_ref_fin, variable="totaldust_mean"):
    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    sous_ensemble = ds[variable].isel(y=y_slice, x=x_slice).sel(
        time=slice(f"{annee_ref_debut}-01", f"{annee_ref_fin}-12")
    )
    climato = sous_ensemble.groupby("time.month").mean(dim="time").mean(dim=["y", "x"]).compute()
    return {
        "periode_reference": f"{annee_ref_debut}-{annee_ref_fin}",
        "climatologie_mensuelle": {int(m): float(v) for m, v in zip(climato["month"].values, climato.values)},
    }


def compute_anomaly(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, annee, mois, annee_ref_debut, annee_ref_fin, variable="totaldust_mean"):
    climato = compute_climatology(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, annee_ref_debut, annee_ref_fin, variable)
    valeur_ref = climato["climatologie_mensuelle"][mois]

    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    periode = f"{annee}-{mois:02d}"
    sous_ensemble = ds[variable].isel(y=y_slice, x=x_slice).sel(time=periode)

    if sous_ensemble.sizes.get("time", 0) == 0:
        raise HTTPException(status_code=404, detail=f"Aucune donnée pour {periode}")

    valeur_observee = float(sous_ensemble.mean(dim=["y", "x", "time"]).compute().values)

    return {
        "periode": periode,
        "valeur_observee": valeur_observee,
        "climatologie_reference": valeur_ref,
        "anomalie": valeur_observee - valeur_ref,
        "anomalie_relative_pct": (valeur_observee - valeur_ref) / valeur_ref * 100 if valeur_ref != 0 else None,
    }


def compute_annual_trend(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable="totaldust_mean"):
    sous_ensemble = extraire_sous_ensemble(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable)

    month_length = sous_ensemble.time.dt.days_in_month
    weights = month_length.groupby("time.year") / month_length.groupby("time.year").sum()
    annuelle = (sous_ensemble * weights).groupby("time.year").sum(dim="time").mean(dim=["y", "x"]).compute()

    annees = annuelle["year"].values
    valeurs = annuelle.values

    if len(annees) < 3:
        raise HTTPException(status_code=400, detail="Au moins 3 années nécessaires pour une tendance fiable")

    pente, intercept, r_value, p_value, std_err = stats.linregress(annees, valeurs)

    return {
        "periode": f"{date_debut} à {date_fin}",
        "annees": annees.tolist(),
        "valeurs_annuelles": valeurs.tolist(),
        "pente_par_an": float(pente),
        "p_value": float(p_value),
        "r_carre": float(r_value ** 2),
        "significatif_5pct": bool(p_value < 0.05),
    }


def compute_std_or_variance(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable="totaldust_mean"):
    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)

    mean_var = f"{variable}"
    meansq_var = variable.replace("_mean", "_meansq")

    mean_sub = ds[mean_var].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))
    meansq_sub = ds[meansq_var].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))

    mean_val = mean_sub.mean(dim=["y", "x", "time"]).compute()
    meansq_val = meansq_sub.mean(dim=["y", "x", "time"]).compute()

    variance = float(meansq_val.values) - float(mean_val.values) ** 2
    variance = max(variance, 0)

    return {
        "periode": f"{date_debut} à {date_fin}",
        "moyenne": float(mean_val.values),
        "variance": variance,
        "ecart_type": float(np.sqrt(variance)),
    }


def get_extreme_values(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin):
    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    sous_ensemble = ds["totaldust_max"].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))
    max_global = sous_ensemble.max(dim=["y", "x", "time"]).compute()
    max_par_mois = sous_ensemble.max(dim=["y", "x"]).compute()

    return {
        "periode": f"{date_debut} à {date_fin}",
        "max_absolu": float(max_global.values),
        "max_mensuel": {
            str(t): float(v) for t, v in zip(max_par_mois["time"].values, max_par_mois.values)
        },
    }


def get_point_timeseries(ds, lat2d, lon2d, lat, lon, date_debut, date_fin, variable="totaldust_mean"):
    dist = (lat2d - lat) ** 2 + (lon2d - lon) ** 2
    y_idx, x_idx = np.unravel_index(np.argmin(dist), dist.shape)

    serie = ds[variable].isel(y=y_idx, x=x_idx).sel(time=slice(date_debut, date_fin)).compute()

    return {
        "lat_demandee": lat,
        "lon_demandee": lon,
        "lat_reelle": float(lat2d[y_idx, x_idx]),
        "lon_reelle": float(lon2d[y_idx, x_idx]),
        "dates": [str(t) for t in serie["time"].values],
        "valeurs": serie.values.tolist(),
    }


def list_available_statistics(ds):
    return {
        "variables": list(ds.data_vars),
        "endpoints_disponibles": [
            "/region/timeseries", "/region/map", "/region/seasonal",
            "/region/trend", "/region/std", "/region/extremes",
            "/region/anomaly", "/region/climatology", "/point/timeseries",
            "/domain/coverage",
        ],
    }


JOBS = {}
JOBS_LOCK = threading.Lock()

RAW_NC_PATH = "core/data_engineering/data/totaldust.nc"


def create_job():
    job_id = str(uuid.uuid4())
    with JOBS_LOCK:
        JOBS[job_id] = {
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
            "result": None,
            "error": None,
        }
    return job_id


def update_job(job_id, **kwargs):
    with JOBS_LOCK:
        JOBS[job_id].update(kwargs)


def get_job(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job introuvable")
    return job


def run_custom_percentile(job_id, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, percentile):
    try:
        update_job(job_id, status="running")

        ds_raw = xr.open_dataset(RAW_NC_PATH, chunks={"time": 366})
        lat2d = ds_raw["lat"].values
        lon2d = ds_raw["lon"].values

        y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
        sous_ensemble = ds_raw["totaldust"].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))

        resultat = sous_ensemble.quantile(percentile / 100, dim=["time", "y", "x"]).compute()

        update_job(
            job_id,
            status="completed",
            result={
                "percentile": percentile,
                "periode": f"{date_debut} à {date_fin}",
                "valeur": float(resultat.values),
            },
        )
        ds_raw.close()

    except Exception as e:
        update_job(job_id, status="failed", error=str(e))


def run_custom_threshold(job_id, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, seuil):
    try:
        update_job(job_id, status="running")

        ds_raw = xr.open_dataset(RAW_NC_PATH, chunks={"time": 366})
        lat2d = ds_raw["lat"].values
        lon2d = ds_raw["lon"].values

        y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
        sous_ensemble = ds_raw["totaldust"].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))

        depassements = (sous_ensemble > seuil).sum(dim="time").mean(dim=["y", "x"]).compute()

        update_job(
            job_id,
            status="completed",
            result={
                "seuil": seuil,
                "periode": f"{date_debut} à {date_fin}",
                "jours_moyens_depassement": float(depassements.values),
            },
        )
        ds_raw.close()

    except Exception as e:
        update_job(job_id, status="failed", error=str(e))


def get_region_map_serie(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, pas="mois", variable="totaldust_mean"):
    y_slice, x_slice = bbox_to_indices(lat2d, lon2d, lat_min, lat_max, lon_min, lon_max)
    sous_ensemble = ds[variable].isel(y=y_slice, x=x_slice).sel(time=slice(date_debut, date_fin))

    if pas == "annee":
        moyennes = sous_ensemble.resample(time="1YS").mean(dim="time").compute()
        labels = [str(t.year) for t in moyennes.time.values.astype("datetime64[Y]").astype(object)]
    else:
        moyennes = sous_ensemble.resample(time="1MS").mean(dim="time").compute()
        labels = [t.strftime("%Y-%m") for t in moyennes.time.to_index()]

    lat_zone = lat2d[y_slice, x_slice].tolist()
    lon_zone = lon2d[y_slice, x_slice].tolist()

    frames = []
    for i, label in enumerate(labels):
        frames.append({
            "label": label,
            "lat": lat_zone,
            "lon": lon_zone,
            "valeurs": moyennes.isel(time=i).values.tolist(),
        })
    return {"frames": frames}