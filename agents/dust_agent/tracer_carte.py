# agents/dust_agent/tracer_carte.py

import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.path as mpath
import matplotlib.ticker as mticker
from matplotlib.patches import PathPatch
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from scipy.interpolate import griddata

from agents.base.config import logger

COULEUR_TERRE = "#eef0e5"
COULEUR_MER = "#b8d4e3"


def _chemin_depuis_geometrie(geometrie, tolerance=0.01):
    geometrie = geometrie.simplify(tolerance, preserve_topology=True)
    if geometrie.geom_type == "Polygon":
        polygones = [geometrie]
    else:
        polygones = list(geometrie.geoms)

    chemins = []
    for poly in polygones:
        chemins.append(mpath.Path(np.array(poly.exterior.coords)))
        for interieur in poly.interiors:
            chemins.append(mpath.Path(np.array(interieur.coords)))
    return mpath.Path.make_compound_path(*chemins)


def _appliquer_clip_shapefile(mesh, ax, gdf):
    geometrie_unifiee = gdf.union_all()
    logger.debug("tracer_carte - construction du chemin de découpe, geom_type=%s", geometrie_unifiee.geom_type)
    chemin = _chemin_depuis_geometrie(geometrie_unifiee)
    logger.debug("tracer_carte - chemin de découpe construit avec succès")
    transform = ccrs.PlateCarree()._as_mpl_transform(ax)
    patch = PathPatch(chemin, transform=transform, facecolor="none", edgecolor="none")
    ax.add_patch(patch)
    mesh.set_clip_path(patch)


def _combler_trous(lat, lon, valeurs):
    valides = ~np.isnan(valeurs)
    if valides.all() or not valides.any():
        return valeurs
    points_valides = np.column_stack((lon[valides], lat[valides]))
    valeurs_valides = valeurs[valides]
    comblees = griddata(points_valides, valeurs_valides, (lon, lat), method="nearest")
    return comblees


def tracer_carte(resultat, titre, fichier_sortie, gdf=None):
    try:
        lat = np.array(resultat["lat"])
        lon = np.array(resultat["lon"])
        valeurs = np.array(resultat["valeurs"]) * 1e9

        if gdf is not None:
            valeurs = _combler_trous(lat, lon, valeurs)

        fig = plt.figure(figsize=(8, 6), facecolor="white")
        ax = plt.axes(projection=ccrs.PlateCarree())

        marge = 0.5
        ax.set_extent([lon.min() - marge, lon.max() + marge, lat.min() - marge, lat.max() + marge],
                      crs=ccrs.PlateCarree())

        ax.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor=COULEUR_MER, zorder=0)
        ax.add_feature(cfeature.LAND.with_scale("50m"), facecolor=COULEUR_TERRE, zorder=0)
        ax.add_feature(cfeature.LAKES.with_scale("50m"), facecolor=COULEUR_MER, zorder=0)

        cmap = plt.cm.YlOrRd.copy()
        cmap.set_bad(alpha=0)

        valeurs_masquees = np.ma.masked_invalid(valeurs)

        mesh = ax.pcolormesh(lon, lat, valeurs_masquees, transform=ccrs.PlateCarree(),
                              cmap=cmap, shading="gouraud", zorder=2)

        if gdf is not None:
            _appliquer_clip_shapefile(mesh, ax, gdf)

        ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.6, edgecolor="#555555", zorder=3)
        ax.add_feature(cfeature.BORDERS.with_scale("50m"), linewidth=0.4, edgecolor="#777777", alpha=0.7, zorder=3)

        if gdf is not None:
            ax.add_geometries(gdf.geometry, crs=ccrs.PlateCarree(),
                               facecolor="none", edgecolor="black", linewidth=1.6, zorder=4)

        cbar = plt.colorbar(mesh, ax=ax, orientation="horizontal", pad=0.05, shrink=0.55, aspect=28)
        cbar.ax.tick_params(labelsize=8)
        cbar.locator = mticker.MaxNLocator(nbins=5)
        cbar.update_ticks()
        cbar.set_label("Dépôt de poussière (x1e-9 kg m⁻² s⁻¹)", fontsize=8)

        ax.set_title(titre, fontsize=12, fontweight="bold")

        plt.savefig(fichier_sortie, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return fichier_sortie
    except Exception as e:
        logger.error("Erreur tracer_carte: %s", e, exc_info=True)
        return None