# services/services_shp.py

import os
import zipfile
import tempfile
import time
import numpy as np
import geopandas as gpd
from shapely.geometry import Point
from shapely.prepared import prep

from agents.base.config import logger


def charger_shapefile(fichier_uploade, temp_dir):
    zip_path = os.path.join(temp_dir, fichier_uploade.name)
    with open(zip_path, "wb") as f:
        f.write(fichier_uploade.getbuffer())

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(tmpdir)

            chemin_shp = None
            for racine, _dirs, fichiers in os.walk(tmpdir):
                for f in fichiers:
                    if f.lower().endswith(".shp"):
                        chemin_shp = os.path.join(racine, f)
                        break
                if chemin_shp:
                    break

            if chemin_shp is None:
                raise ValueError("Aucun fichier .shp trouvé dans l'archive, même dans les sous-dossiers")

            gdf = gpd.read_file(chemin_shp)
            gdf = gdf.set_crs("EPSG:4326") if gdf.crs is None else gdf.to_crs("EPSG:4326")
    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)

    return gdf


def calculer_masque_grille(lat, lon, gdf):
    t0 = time.time()
    geometrie_unifiee = gdf.union_all()
    geometrie_simplifiee = geometrie_unifiee.simplify(0.01, preserve_topology=True)
    geometrie_preparee = prep(geometrie_simplifiee)

    lat_flat = lat.ravel()
    lon_flat = lon.ravel()
    logger.debug("calculer_masque_grille - nombre de points à tester: %d", len(lat_flat))

    masque_plat = np.array([
        geometrie_preparee.contains(Point(x, y)) for x, y in zip(lon_flat, lat_flat)
    ])

    logger.debug(
        "calculer_masque_grille - terminé en %.2f secondes, points dans la zone: %d",
        time.time() - t0, masque_plat.sum(),
    )

    return masque_plat.reshape(lat.shape)


def appliquer_masque_shapefile(data, gdf, masque_precalcule=None):
    lat = np.array(data["lat"])
    lon = np.array(data["lon"])
    valeurs = np.array(data["valeurs"])

    masque = masque_precalcule if masque_precalcule is not None else calculer_masque_grille(lat, lon, gdf)

    valeurs_masquees = np.where(masque, valeurs, np.nan)

    return {"lat": lat.tolist(), "lon": lon.tolist(), "valeurs": valeurs_masquees.tolist()}