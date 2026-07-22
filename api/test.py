# api/test.py
import requests
import json

BASE_URL = "http://localhost:8000"

BBOX = {"lat_min": 10, "lat_max": 25, "lon_min": -20, "lon_max": -5}
PERIODE = {"date_debut": "2020-01", "date_fin": "2024-12"}


def afficher(nom, reponse):
    print(f"\n{'='*60}")
    print(f"{nom} — status {reponse.status_code}")
    print(f"{'='*60}")
    try:
        print(json.dumps(reponse.json(), indent=2, ensure_ascii=False)[:1000])
    except Exception:
        print(reponse.text[:500])


def test_domain_coverage():
    r = requests.get(f"{BASE_URL}/domain/coverage")
    afficher("GET /domain/coverage", r)


def test_region_timeseries():
    params = {**BBOX, "date_debut": "2020-01", "date_fin": "2020-12"}
    r = requests.get(f"{BASE_URL}/region/timeseries", params=params)
    afficher("GET /region/timeseries", r)


def test_region_map():
    params = {**BBOX, "date_debut": "2020-01", "date_fin": "2020-12"}
    r = requests.get(f"{BASE_URL}/region/map", params=params)
    afficher("GET /region/map", r)


def test_region_seasonal():
    params = {**BBOX, "date_debut": "2020-01", "date_fin": "2020-12", "saison": "JJA"}
    r = requests.get(f"{BASE_URL}/region/seasonal", params=params)
    afficher("GET /region/seasonal", r)


def test_region_trend():
    params = {**BBOX, **PERIODE}
    r = requests.get(f"{BASE_URL}/region/trend", params=params)
    afficher("GET /region/trend", r)


def test_region_std():
    params = {**BBOX, **PERIODE}
    r = requests.get(f"{BASE_URL}/region/std", params=params)
    afficher("GET /region/std", r)


def test_region_extremes():
    params = {**BBOX, **PERIODE}
    r = requests.get(f"{BASE_URL}/region/extremes", params=params)
    afficher("GET /region/extremes", r)


def test_region_climatology():
    params = {**BBOX, "annee_ref_debut": 1991, "annee_ref_fin": 2020}
    r = requests.get(f"{BASE_URL}/region/climatology", params=params)
    afficher("GET /region/climatology", r)


def test_region_anomaly():
    params = {**BBOX, "annee": 2023, "mois": 6, "annee_ref_debut": 1991, "annee_ref_fin": 2020}
    r = requests.get(f"{BASE_URL}/region/anomaly", params=params)
    afficher("GET /region/anomaly", r)


def test_point_timeseries():
    params = {"lat": 15.0, "lon": -15.0, "date_debut": "2020-01", "date_fin": "2020-12"}
    r = requests.get(f"{BASE_URL}/point/timeseries", params=params)
    afficher("GET /point/timeseries", r)


def test_statistics_available():
    r = requests.get(f"{BASE_URL}/statistics/available")
    afficher("GET /statistics/available", r)


if __name__ == "__main__":
    test_domain_coverage()
    test_region_timeseries()
    test_region_map()
    test_region_seasonal()
    test_region_trend()
    test_region_std()
    test_region_extremes()
    test_region_climatology()
    test_region_anomaly()
    test_point_timeseries()
    test_statistics_available()