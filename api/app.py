# api/app.py

from contextlib import asynccontextmanager
from fastapi import FastAPI, Query
from services import get_region_map_serie, load_dataset
import services
from fastapi import BackgroundTasks
from services import (
    create_job, get_job, run_custom_percentile, run_custom_threshold,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    ds, lat2d, lon2d = services.load_dataset()
    app.state.ds = ds
    app.state.lat2d = lat2d
    app.state.lon2d = lon2d
    yield
    app.state.ds.close()


app = FastAPI(title="Dust Deposition API", lifespan=lifespan)


@app.get("/region/timeseries")
def route_region_timeseries(
    lat_min: float = Query(...),
    lat_max: float = Query(...),
    lon_min: float = Query(...),
    lon_max: float = Query(...),
    date_debut: str = Query(...),
    date_fin: str = Query(...),
    variable: str = Query("totaldust_mean"),
):
    return services.get_region_timeseries(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable
    )


@app.get("/region/map")
def route_region_map(
    lat_min: float = Query(...),
    lat_max: float = Query(...),
    lon_min: float = Query(...),
    lon_max: float = Query(...),
    date_debut: str = Query(...),
    date_fin: str = Query(...),
    variable: str = Query("totaldust_mean"),
):
    return services.get_region_map(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable
    )


@app.get("/region/seasonal")
def route_seasonal_average(
    lat_min: float = Query(...),
    lat_max: float = Query(...),
    lon_min: float = Query(...),
    lon_max: float = Query(...),
    date_debut: str = Query(...),
    date_fin: str = Query(...),
    saison: str = Query(..., description="DJF, MAM, JJA ou SON"),
    variable: str = Query("totaldust_mean"),
):
    return services.compute_seasonal_average(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, saison, variable
    )

@app.get("/region/map/seasonal")
def route_region_map_seasonal(
    lat_min: float = Query(...),
    lat_max: float = Query(...),
    lon_min: float = Query(...),
    lon_max: float = Query(...),
    date_debut: str = Query(...),
    date_fin: str = Query(...),
    saison: str = Query(..., description="DJF, MAM, JJA ou SON"),
    variable: str = Query("totaldust_mean"),
):
    return services.get_region_map_seasonal(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, saison, variable
    )


@app.get("/domain/coverage")
def route_domain_coverage():
    return services.describe_domain_coverage(app.state.ds, app.state.lat2d, app.state.lon2d)

@app.get("/region/trend")
def route_annual_trend(
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    date_debut: str = Query(...), date_fin: str = Query(...),
    variable: str = Query("totaldust_mean"),
):
    return services.compute_annual_trend(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable
    )


@app.get("/region/std")
def route_std_variance(
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    date_debut: str = Query(...), date_fin: str = Query(...),
    variable: str = Query("totaldust_mean"),
):
    return services.compute_std_or_variance(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, variable
    )


@app.get("/region/extremes")
def route_extremes(
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    date_debut: str = Query(...), date_fin: str = Query(...),
):
    return services.get_extreme_values(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, date_debut, date_fin
    )


@app.get("/region/climatology")
def route_climatology(
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    annee_ref_debut: int = Query(1991), annee_ref_fin: int = Query(2020),
    variable: str = Query("totaldust_mean"),
):
    return services.compute_climatology(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, annee_ref_debut, annee_ref_fin, variable
    )


@app.get("/region/anomaly")
def route_anomaly(
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    annee: int = Query(...), mois: int = Query(...),
    annee_ref_debut: int = Query(1991), annee_ref_fin: int = Query(2020),
    variable: str = Query("totaldust_mean"),
):
    return services.compute_anomaly(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat_min, lat_max, lon_min, lon_max, annee, mois, annee_ref_debut, annee_ref_fin, variable
    )


@app.get("/point/timeseries")
def route_point_timeseries(
    lat: float = Query(...), lon: float = Query(...),
    date_debut: str = Query(...), date_fin: str = Query(...),
    variable: str = Query("totaldust_mean"),
):
    return services.get_point_timeseries(
        app.state.ds, app.state.lat2d, app.state.lon2d,
        lat, lon, date_debut, date_fin, variable
    )


@app.get("/statistics/available")
def route_available_statistics():
    return services.list_available_statistics(app.state.ds)


from fastapi import BackgroundTasks

@app.post("/level3/percentile")
def route_start_percentile(
    background_tasks: BackgroundTasks,
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    date_debut: str = Query(...), date_fin: str = Query(...),
    percentile: float = Query(..., ge=0, le=100),
):
    job_id = services.create_job()
    background_tasks.add_task(
        services.run_custom_percentile,
        job_id, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, percentile
    )
    return {"job_id": job_id, "status": "pending", "message": "Traitement lancé, ce calcul peut prendre plusieurs minutes"}


@app.post("/level3/threshold")
def route_start_threshold(
    background_tasks: BackgroundTasks,
    lat_min: float = Query(...), lat_max: float = Query(...),
    lon_min: float = Query(...), lon_max: float = Query(...),
    date_debut: str = Query(...), date_fin: str = Query(...),
    seuil: float = Query(...),
):
    job_id = services.create_job()
    background_tasks.add_task(
        services.run_custom_threshold,
        job_id, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, seuil
    )
    return {"job_id": job_id, "status": "pending", "message": "Traitement lancé, ce calcul peut prendre plusieurs minutes"}


@app.get("/level3/status/{job_id}")
def route_job_status(job_id: str):
    return services.get_job(job_id)

@app.post("/jobs/percentile")
def lancer_percentile(
    background_tasks: BackgroundTasks,
    lat_min: float, lat_max: float, lon_min: float, lon_max: float,
    date_debut: str, date_fin: str, percentile: float,
):
    job_id = create_job()
    background_tasks.add_task(
        run_custom_percentile, job_id, lat_min, lat_max, lon_min, lon_max,
        date_debut, date_fin, percentile,
    )
    return {"job_id": job_id, "status": "pending"}


@app.post("/jobs/threshold")
def lancer_threshold(
    background_tasks: BackgroundTasks,
    lat_min: float, lat_max: float, lon_min: float, lon_max: float,
    date_debut: str, date_fin: str, seuil: float,
):
    job_id = create_job()
    background_tasks.add_task(
        run_custom_threshold, job_id, lat_min, lat_max, lon_min, lon_max,
        date_debut, date_fin, seuil,
    )
    return {"job_id": job_id, "status": "pending"}


@app.get("/jobs/{job_id}")
def statut_job(job_id: str):
    return get_job(job_id)

@app.get("/region/map/serie")
def region_map_serie(lat_min: float, lat_max: float, lon_min: float, lon_max: float,
                      date_debut: str, date_fin: str, pas: str = "mois"):
    ds, lat2d, lon2d = load_dataset()
    return get_region_map_serie(ds, lat2d, lon2d, lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, pas)