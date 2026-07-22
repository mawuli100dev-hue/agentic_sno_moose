# agents/stats_agent/tools.py

import json
import os

import requests

from agents.base.config import BASE_URL, OUTPUT_DIR, logger
from agents.stats_agent.tracer_graphique import tracer_serie_temporelle, tracer_tendance_annuelle


def build_tool_schemas():
    return [
        {
            "type": "function",
            "function": {
                "name": "get_dust_timeseries",
                "description": "Renvoie et trace la série temporelle mensuelle du dépôt de poussière sur une bbox et une période données",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {"type": "number"},
                        "lat_max": {"type": "number"},
                        "lon_min": {"type": "number"},
                        "lon_max": {"type": "number"},
                        "date_debut": {"type": "string"},
                        "date_fin": {"type": "string"},
                        "titre_graphique": {"type": "string", "description": "Titre concis (max 8 mots)"},
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin", "titre_graphique"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_dust_annual_trend",
                "description": "Calcule et trace la tendance annuelle (régression linéaire) du dépôt de poussière sur une bbox et une période",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {"type": "number"},
                        "lat_max": {"type": "number"},
                        "lon_min": {"type": "number"},
                        "lon_max": {"type": "number"},
                        "date_debut": {"type": "string"},
                        "date_fin": {"type": "string"},
                        "titre_graphique": {"type": "string", "description": "Titre concis (max 8 mots)"},
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin", "titre_graphique"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_dust_statistics",
                "description": "Renvoie moyenne, écart-type, variance et extrêmes du dépôt de poussière sur une bbox et une période, sans graphique",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {"type": "number"},
                        "lat_max": {"type": "number"},
                        "lon_min": {"type": "number"},
                        "lon_max": {"type": "number"},
                        "date_debut": {"type": "string"},
                        "date_fin": {"type": "string"},
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin"],
                },
            },
        },
    ]


def get_dust_timeseries(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin):
    try:
        params = {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min,
                   "lon_max": lon_max, "date_debut": date_debut, "date_fin": date_fin}
        r = requests.get(f"{BASE_URL}/region/timeseries", params=params, timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Erreur get_dust_timeseries: %s", e)
        return {"error": "zone_ou_periode_invalide"}


def get_dust_annual_trend(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin):
    try:
        params = {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min,
                   "lon_max": lon_max, "date_debut": date_debut, "date_fin": date_fin}
        r = requests.get(f"{BASE_URL}/region/trend", params=params, timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Erreur get_dust_annual_trend: %s", e)
        return {"error": "zone_ou_periode_invalide"}


def get_dust_statistics(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin):
    try:
        params = {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min,
                   "lon_max": lon_max, "date_debut": date_debut, "date_fin": date_fin}
        r_std = requests.get(f"{BASE_URL}/region/std", params=params, timeout=30)
        r_ext = requests.get(f"{BASE_URL}/region/extremes", params=params, timeout=30)
        r_std.raise_for_status()
        r_ext.raise_for_status()
        return {"std": r_std.json(), "extremes": r_ext.json()}
    except Exception as e:
        logger.error("Erreur get_dust_statistics: %s", e)
        return {"error": "zone_ou_periode_invalide"}


FUNCTION_MAP = {
    "get_dust_timeseries": get_dust_timeseries,
    "get_dust_annual_trend": get_dust_annual_trend,
    "get_dust_statistics": get_dust_statistics,
}


def execute_tool_call(tool_call, context=None):
    nom = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments)
    except Exception as e:
        logger.error("Erreur parsing arguments (%s): %s", nom, e)
        args = {}

    titre_graphique = args.pop("titre_graphique", "Statistiques de poussière")

    try:
        resultat = FUNCTION_MAP.get(nom, lambda **_: {"error": "outil_inconnu"})(**args)
    except Exception as e:
        logger.error("Erreur execute_tool_call (%s): %s", nom, e, exc_info=True)
        return "Les paramètres fournis n'étaient pas exploitables.", None

    if "error" in resultat:
        return "La zone ou la période demandée n'a pas donné de résultat exploitable.", None

    if nom == "get_dust_statistics":
        return json.dumps(resultat, ensure_ascii=False), None

    chemin_image = os.path.join(OUTPUT_DIR, f"graph_{tool_call.id}.png")
    if nom == "get_dust_timeseries":
        chemin_image = tracer_serie_temporelle(resultat, titre_graphique, chemin_image)
    elif nom == "get_dust_annual_trend":
        chemin_image = tracer_tendance_annuelle(resultat, titre_graphique, chemin_image)

    if chemin_image is None:
        return "Le graphique n'a pas pu être généré.", None
    return "graphique généré avec succès", chemin_image