# agents/jobs_agent/tools.py

import json

import requests

from agents.base.config import BASE_URL, logger


def build_tool_schemas():
    return [
        {
            "type": "function",
            "function": {
                "name": "lancer_calcul_percentile",
                "description": (
                    "Lance un calcul de percentile exact (ex: 95e percentile) sur les données brutes "
                    "de poussière. Calcul potentiellement long (plusieurs minutes), renvoie un identifiant "
                    "de job à consulter ensuite avec verifier_statut_job."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {"type": "number"},
                        "lat_max": {"type": "number"},
                        "lon_min": {"type": "number"},
                        "lon_max": {"type": "number"},
                        "date_debut": {"type": "string"},
                        "date_fin": {"type": "string"},
                        "percentile": {"type": "number", "description": "Entre 0 et 100"},
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin", "percentile"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "lancer_calcul_depassement_seuil",
                "description": (
                    "Compte le nombre de jours où le dépôt de poussière dépasse un seuil donné, sur "
                    "les données brutes. Calcul potentiellement long, renvoie un identifiant de job."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {"type": "number"},
                        "lat_max": {"type": "number"},
                        "lon_min": {"type": "number"},
                        "lon_max": {"type": "number"},
                        "date_debut": {"type": "string"},
                        "date_fin": {"type": "string"},
                        "seuil": {"type": "number", "description": "Seuil en kg m-2 s-1"},
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin", "seuil"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "verifier_statut_job",
                "description": "Vérifie l'état d'avancement d'un job précédemment lancé (pending, running, completed, failed)",
                "parameters": {
                    "type": "object",
                    "properties": {"job_id": {"type": "string"}},
                    "required": ["job_id"],
                },
            },
        },
    ]


def lancer_calcul_percentile(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, percentile):
    try:
        params = {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min, "lon_max": lon_max,
                   "date_debut": date_debut, "date_fin": date_fin, "percentile": percentile}
        r = requests.post(f"{BASE_URL}/jobs/percentile", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Erreur lancer_calcul_percentile: %s", e)
        return {"error": "lancement_job_echoue"}


def lancer_calcul_depassement_seuil(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, seuil):
    try:
        params = {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min, "lon_max": lon_max,
                   "date_debut": date_debut, "date_fin": date_fin, "seuil": seuil}
        r = requests.post(f"{BASE_URL}/jobs/threshold", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Erreur lancer_calcul_depassement_seuil: %s", e)
        return {"error": "lancement_job_echoue"}


def verifier_statut_job(job_id):
    try:
        r = requests.get(f"{BASE_URL}/jobs/{job_id}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Erreur verifier_statut_job: %s", e)
        return {"error": "job_introuvable"}


FUNCTION_MAP = {
    "lancer_calcul_percentile": lancer_calcul_percentile,
    "lancer_calcul_depassement_seuil": lancer_calcul_depassement_seuil,
    "verifier_statut_job": verifier_statut_job,
}


def execute_tool_call(tool_call, context=None):
    nom = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments)
    except Exception as e:
        logger.error("Erreur parsing arguments (%s): %s", nom, e)
        args = {}

    try:
        resultat = FUNCTION_MAP.get(nom, lambda **_: {"error": "outil_inconnu"})(**args)
    except Exception as e:
        logger.error("Erreur execute_tool_call (%s): %s", nom, e, exc_info=True)
        return "Les paramètres fournis n'étaient pas exploitables.", None

    return json.dumps(resultat, ensure_ascii=False), None