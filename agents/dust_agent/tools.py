# agents/dust_agent/tools.py

import gc
import json
import os


import requests
import numpy as np


from agents.base.config import BASE_URL, OUTPUT_DIR, TEMP_DIR, logger
from agents.dust_agent.prompts import SHAPEFILE_CONTEXT_PROMPT
from services.services_shp import appliquer_masque_shapefile, charger_shapefile
from agents.dust_agent.tracer_carte import tracer_carte
from agents.dust_agent.tracer_animation import tracer_animation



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
        {
            "type": "function",
            "function": {
                "name": "get_dust_map_masked_by_shapefile",
                "description": (
                    "Génère UNE SEULE carte statique (image PNG) du dépôt moyen de poussière découpée "
                    "précisément selon les contours d'un shapefile joint, plutôt que sur une bbox "
                    "rectangulaire. À utiliser par défaut pour toute demande de carte/image/visualisation "
                    "sur la zone du shapefile, SAUF si une animation ou un GIF est explicitement demandé."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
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
                    "required": ["date_debut", "date_fin", "titre_carte"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_dust_animation",
                "description": (
                    "Génère une animation GIF montrant l'évolution du dépôt de poussière sur une bbox "
                    "rectangulaire et une période données, pas de temps mensuel ou annuel. Domaine "
                    "disponible: lat 9.5 à 59, lon -44.5 à 64.5. Données de 1959 à 2024."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "lat_min": {"type": "number", "description": "Latitude minimale en degrés décimaux (9.5 à 59)."},
                        "lat_max": {"type": "number", "description": "Latitude maximale en degrés décimaux (9.5 à 59)."},
                        "lon_min": {"type": "number", "description": "Longitude minimale en degrés décimaux (-44.5 à 64.5)."},
                        "lon_max": {"type": "number", "description": "Longitude maximale en degrés décimaux (-44.5 à 64.5)."},
                        "date_debut": {"type": "string", "description": "Format AAAA-MM-JJ ou AAAA-MM, entre 1959 et 2024."},
                        "date_fin": {"type": "string", "description": "Format AAAA-MM-JJ ou AAAA-MM, entre 1959 et 2024."},
                        "pas": {
                            "type": "string",
                            "enum": ["mois", "annee"],
                            "description": "Granularité de l'animation: mois ou annee.",
                        },
                        "titre_carte": {
                            "type": "string",
                            "description": "Titre concis (max 8 mots) incluant la zone géographique et la période.",
                        },
                    },
                    "required": ["lat_min", "lat_max", "lon_min", "lon_max", "date_debut", "date_fin", "pas", "titre_carte"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_dust_animation_masked_by_shapefile",
                "description": (
                    "Génère une animation GIF de l'évolution du dépôt de poussière découpée précisément "
                    "selon les contours d'un shapefile joint, plutôt que sur une bbox rectangulaire. "
                    "À utiliser uniquement si un fichier shapefile a été fourni ET qu'une animation/GIF est demandé."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "date_debut": {"type": "string"},
                        "date_fin": {"type": "string"},
                        "pas": {"type": "string", "enum": ["mois", "annee"]},
                        "titre_carte": {"type": "string"},
                    },
                    "required": ["date_debut", "date_fin", "pas", "titre_carte"],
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



def get_dust_animation(lat_min, lat_max, lon_min, lon_max, date_debut, date_fin, pas="mois"):
    try:
        params = {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min, "lon_max": lon_max,
                   "date_debut": date_debut, "date_fin": date_fin, "pas": pas}
        r = requests.get(f"{BASE_URL}/region/map/serie", params=params, timeout=300)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Erreur get_dust_animation: %s", e)
        return {"error": "zone_ou_periode_invalide"}



def get_dust_animation_masked_by_shapefile(date_debut, date_fin, gdf=None, pas="mois"):
    if gdf is None:
        return {"error": "aucun_shapefile"}
    try:
        bounds = gdf.total_bounds
        params = {
            "lat_min": bounds[1], "lat_max": bounds[3],
            "lon_min": bounds[0], "lon_max": bounds[2],
            "date_debut": date_debut, "date_fin": date_fin, "pas": pas,
        }
        logger.debug("get_dust_animation_masked_by_shapefile - params envoyés: %s", params)
        r = requests.get(f"{BASE_URL}/region/map/serie", params=params, timeout=300)
        r.raise_for_status()
        resultat = r.json()
        frames = resultat.pop("frames", [])
        del resultat
        logger.debug("get_dust_animation_masked_by_shapefile - nombre de frames reçues de l'API: %d", len(frames))

        if not frames:
            return {"frames": []}

        lat_premiere = np.array(frames[0]["lat"])
        lon_premiere = np.array(frames[0]["lon"])
        from services.services_shp import calculer_masque_grille
        masque = calculer_masque_grille(lat_premiere, lon_premiere, gdf)
        logger.debug("get_dust_animation_masked_by_shapefile - masque calculé une seule fois")

        frames_masquees = []
        nb_frames = len(frames)
        for i in range(nb_frames):
            frame = frames[i]
            masque_frame = appliquer_masque_shapefile(
                {"lat": frame["lat"], "lon": frame["lon"], "valeurs": frame["valeurs"]}, gdf,
                masque_precalcule=masque,
            )
            masque_frame["label"] = frame["label"]
            frames_masquees.append(masque_frame)
            frames[i] = None
            if i % 10 == 0:
                logger.debug("get_dust_animation_masked_by_shapefile - frame %d/%d masquée", i + 1, nb_frames)

        del frames
        gc.collect()
        logger.debug("get_dust_animation_masked_by_shapefile - nombre de frames après masquage: %d", len(frames_masquees))
        return {"frames": frames_masquees}
    except Exception as e:
        logger.error("Erreur get_dust_animation_masked_by_shapefile: %s", e, exc_info=True)
        return {"error": "traitement_shapefile_echoue"}

FUNCTION_MAP = {
    "get_dust_region_map": get_dust_region_map,
    "get_dust_map_masked_by_shapefile": get_dust_map_masked_by_shapefile,
    "get_dust_animation": get_dust_animation,
    "get_dust_animation_masked_by_shapefile": get_dust_animation_masked_by_shapefile,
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
    if nom in ("get_dust_map_masked_by_shapefile", "get_dust_animation_masked_by_shapefile"):
        args["gdf"] = context
        logger.debug(
            "execute_tool_call - outil=%s, gdf reçu=%s, bounds=%s",
            nom,
            context is not None,
            context.total_bounds.tolist() if context is not None else None,
        )

    try:
        resultat = FUNCTION_MAP.get(nom, lambda **_: {"error": "outil_inconnu"})(**args)
    except Exception as e:
        logger.error("Erreur execute_tool_call (%s): %s", nom, e, exc_info=True)
        return "Les paramètres fournis pour cette carte n'étaient pas exploitables.", None

    if "error" in resultat:
        logger.debug("execute_tool_call - erreur retournée par l'outil %s: %s", nom, resultat.get("error"))
        return "La zone ou la période demandée n'a pas donné de résultat exploitable.", None

    if nom in ("get_dust_animation", "get_dust_animation_masked_by_shapefile"):
        chemin_gif = os.path.join(OUTPUT_DIR, f"anim_{tool_call.id}.gif")
        gdf_pour_trace = context if nom == "get_dust_animation_masked_by_shapefile" else None
        frames_data = [
            {"lat": f["lat"], "lon": f["lon"], "valeurs": f["valeurs"],
             "titre": f"{titre_carte} — {f['label']}"}
            for f in resultat.get("frames", [])
        ]
        logger.debug("execute_tool_call - frames_data construites: %d, chemin cible: %s", len(frames_data), chemin_gif)
        chemin_gif = tracer_animation(frames_data, chemin_gif, gdf=gdf_pour_trace)
        logger.debug("execute_tool_call - retour de tracer_animation: %s, fichier existe=%s", chemin_gif, os.path.exists(chemin_gif) if chemin_gif else False)
        if chemin_gif is None:
            return "L'animation n'a pas pu être générée.", None
        return "animation générée avec succès", chemin_gif

    chemin_image = os.path.join(OUTPUT_DIR, f"carte_{tool_call.id}.png")
    gdf_pour_trace = context if nom == "get_dust_map_masked_by_shapefile" else None
    chemin_image = tracer_carte(resultat, titre=titre_carte, fichier_sortie=chemin_image, gdf=gdf_pour_trace)
    if chemin_image is None:
        return "La carte n'a pas pu être générée.", None
    return "carte générée avec succès", chemin_image