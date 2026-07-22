# agents/dust_agent/tools.py

import json
import os

import requests

from agents.base.config import BASE_URL, OUTPUT_DIR, TEMP_DIR, logger
from agents.dust_agent.prompts import SHAPEFILE_CONTEXT_PROMPT
from services.services_shp import appliquer_masque_shapefile, charger_shapefile
from agents.dust_agent.tracer_carte import tracer_carte


def build_tool_schemas():
    return [
        {
            "type": "function",
            "function": {
                "name": "get_dust_region_map",
                "description": (
                    "Récupère une carte du dépôt moyen de poussière sur une bbox rectangulaire et une "
                    "période données, avec filtre saisonnier optionnel. Domaine disponible: "
                    "lat 9.5 à 59, lon -44.5 à 64.5. Données de 1959 à 2024."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {
                            "type": "number",
                            "description": (
                                "Latitude minimale en degrés décimaux (9.5 à 59). "
                                "Exemples pour zones sans frontières politiques: "
                                "Sahara lat_min=15, Sahel lat_min=10, Méditerranée lat_min=30."
                            ),
                        },
                        "lat_max": {
                            "type": "number",
                            "description": (
                                "Latitude maximale en degrés décimaux (9.5 à 59). "
                                "Exemples: Sahara lat_max=32, Sahel lat_max=20, Méditerranée lat_max=46."
                            ),
                        },
                        "lon_min": {
                            "type": "number",
                            "description": (
                                "Longitude minimale en degrés décimaux (-44.5 à 64.5). "
                                "Exemples: Sahara lon_min=-17, Sahel lon_min=-17, Méditerranée lon_min=-6."
                            ),
                        },
                        "lon_max": {
                            "type": "number",
                            "description": (
                                "Longitude maximale en degrés décimaux (-44.5 à 64.5). "
                                "Exemples: Sahara lon_max=34, Sahel lon_max=40, Méditerranée lon_max=36."
                            ),
                        },
                        "date_debut": {"type": "string", "description": "Format AAAA-MM-JJ ou AAAA-MM, entre 1959 et 2024."},
                        "date_fin": {"type": "string", "description": "Format AAAA-MM-JJ ou AAAA-MM, entre 1959 et 2024."},
                        "saison": {
                            "type": "string",
                            "enum": ["DJF", "MAM", "JJA", "SON"],
                            "description": "Filtre saisonnier optionnel: DJF=hiver, MAM=printemps, JJA=été, SON=automne. Omettre si moyenne annuelle demandée.",
                        },
                        "titre_carte": {
                            "type": "string",
                            "description": "Titre concis (max 8 mots) incluant la zone géographique, la saison et la période.",
                        },
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin", "titre_carte"],
                },
            },
        },
    ]


def get_dust_region_map(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, saison=None):
    try:
        params = {
            "lat_min": lat_min, "lat_max": lat_max,
            "lon_min": lon_min, "lon_max": lon_max,
            "date_debut": date_debut, "date_fin": date_fin,
        }
        if saison:
            params["saison"] = saison
            r = requests.get(f"{BASE_URL}/region/map/seasonal", params=params, timeout=30)
        else:
            r = requests.get(f"{BASE_URL}/region/map", params=params, timeout=30)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.HTTPError as e:
        detail = ""
        try:
            detail = e.response.json().get("detail", "")
        except Exception:
            pass
        logger.error("Erreur get_dust_region_map (%s): %s", e.response.status_code, detail)
        return {"error": f"requete_rejetee: {detail}"}
    except Exception as e:
        logger.error("Erreur get_dust_region_map: %s", e)
        return {"error": "zone_ou_periode_invalide"}
    

def get_dust_map_masked_by_shapefile(date_debut, date_fin, gdf=None, saison=None):
    if gdf is None:
        return {"error": "aucun_shapefile"}
    try:
        bounds = gdf.total_bounds
        params = {
            "lat_min": bounds[1],
            "lat_max": bounds[3],
            "lon_min": bounds[0],
            "lon_max": bounds[2],
            "date_debut": date_debut,
            "date_fin": date_fin,
        }
        if saison:
            params["saison"] = saison
            r = requests.get(f"{BASE_URL}/region/map/seasonal", params=params, timeout=30)
        else:
            r = requests.get(f"{BASE_URL}/region/map", params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        return appliquer_masque_shapefile(data, gdf)
    except Exception as e:
        logger.error("Erreur get_dust_map_masked_by_shapefile: %s", e)
        return {"error": "traitement_shapefile_echoue"}

FUNCTION_MAP = {
    "get_dust_region_map": get_dust_region_map,
    "get_dust_map_masked_by_shapefile": get_dust_map_masked_by_shapefile,
}


def load_uploaded_shapefile(fichier_shp_uploade):
    return charger_shapefile(fichier_shp_uploade, TEMP_DIR)


def prepare_messages(historique, fichier_shp_uploade):
    messages = []
    if fichier_shp_uploade is not None:
        nom_fichier = getattr(fichier_shp_uploade, "name", "shapefile")
        contexte = SHAPEFILE_CONTEXT_PROMPT + f"\n\nNom du fichier joint : {nom_fichier}. Utilise ce nom pour déduire la zone géographique dans le titre de la carte."
        messages.append({"role": "system", "content": contexte})
    messages += [{"role": m["role"], "content": m["content"]} for m in historique]
    return messages


def execute_tool_call(tool_call, context=None):
    nom = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments)
    except Exception as e:
        logger.error("Erreur parsing arguments (%s): %s", nom, e)
        args = {}

    titre_carte = args.pop("titre_carte", "Dépôt de poussière atmosphérique")
    if nom == "get_dust_map_masked_by_shapefile":
        args["gdf"] = context

    try:
        resultat = FUNCTION_MAP.get(nom, lambda **_: {"error": "outil_inconnu"})(**args)
    except Exception as e:
        logger.error("Erreur execute_tool_call (%s): %s", nom, e, exc_info=True)
        return "Les paramètres fournis pour cette carte n'étaient pas exploitables.", None

    if "error" in resultat:
        return "La zone ou la période demandée n'a pas donné de résultat exploitable.", None

    chemin_image = os.path.join(OUTPUT_DIR, f"carte_{tool_call.id}.png")
    gdf_pour_trace = context if nom == "get_dust_map_masked_by_shapefile" else None
    chemin_image = tracer_carte(resultat, titre=titre_carte, fichier_sortie=chemin_image, gdf=gdf_pour_trace)
    if chemin_image is None:
        return "La carte n'a pas pu être générée.", None
    return "carte générée avec succès", chemin_image