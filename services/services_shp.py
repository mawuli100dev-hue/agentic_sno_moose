# services/services_shp.py

import os
import zipfile
import tempfile
import numpy as np
import geopandas as gpd
from shapely.geometry import Point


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


def appliquer_masque_shapefile(data, gdf):
    lat = np.array(data["lat"])
    lon = np.array(data["lon"])
    valeurs = np.array(data["valeurs"])

    geometrie_unifiee = gdf.union_all()

    points = gpd.GeoSeries(
        [Point(x, y) for x, y in zip(lon.ravel(), lat.ravel())],
        crs="EPSG:4326",
    )
    masque_plat = points.within(geometrie_unifiee).to_numpy()
    masque = masque_plat.reshape(lat.shape)

    valeurs_masquees = np.where(masque, valeurs, np.nan)

    return {"lat": lat.tolist(), "lon": lon.tolist(), "valeurs": valeurs_masquees.tolist()}