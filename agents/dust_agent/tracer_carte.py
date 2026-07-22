# agent/tracer_carte.py

import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.path as mpath
from matplotlib.patches import PathPatch
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from scipy.interpolate import griddata


def _chemin_depuis_geometrie(geometrie):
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


def tracer_carte(data, titre, fichier_sortie, gdf=None):
    if not isinstance(data, dict) or "lat" not in data or "lon" not in data or "valeurs" not in data:
        return None

    os.makedirs(os.path.dirname(fichier_sortie), exist_ok=True)

    lat = np.array(data["lat"])
    lon = np.array(data["lon"])
    valeurs = np.array(data["valeurs"]) * 1e9

    if lat.size == 0 or np.all(np.isnan(valeurs)):
        return None

    fig = plt.figure(figsize=(10, 8), facecolor="white")
    ax = plt.axes(projection=ccrs.PlateCarree())

    marge = 0.5
    ax.set_extent([lon.min() - marge, lon.max() + marge, lat.min() - marge, lat.max() + marge],
                  crs=ccrs.PlateCarree())

    if gdf is not None:
        points = np.column_stack([lon.ravel(), lat.ravel()])
        vals = valeurs.ravel()
        valides = ~np.isnan(vals)

        lon_fin = np.linspace(lon.min(), lon.max(), 400)
        lat_fin = np.linspace(lat.min(), lat.max(), 400)
        lon_grille, lat_grille = np.meshgrid(lon_fin, lat_fin)

        valeurs_fines = griddata(
            points[valides], vals[valides],
            (lon_grille, lat_grille),
            method="linear",
        )

        mesh = ax.pcolormesh(lon_grille, lat_grille, valeurs_fines, transform=ccrs.PlateCarree(),
                              cmap="YlOrRd", shading="gouraud")

        geometrie_unifiee = gdf.union_all()
        chemin_clip = _chemin_depuis_geometrie(geometrie_unifiee)
        patch_clip = PathPatch(chemin_clip, transform=ax.transData, facecolor="none", edgecolor="none")
        ax.add_patch(patch_clip)
        mesh.set_clip_path(patch_clip)

        gdf.boundary.plot(ax=ax, transform=ccrs.PlateCarree(), edgecolor="#000000", linewidth=1.6, zorder=5)
    else:
        mesh = ax.pcolormesh(lon, lat, valeurs, transform=ccrs.PlateCarree(),
                              cmap="YlOrRd", shading="gouraud")

    ax.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor="#dbe9f4", zorder=0)
    ax.add_feature(cfeature.LAND.with_scale("50m"), facecolor="#f2f0eb", zorder=0)
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.8, edgecolor="black")
    ax.add_feature(cfeature.BORDERS.with_scale("50m"), linestyle="-", linewidth=0.5, edgecolor="black", alpha=0.6)

    gl = ax.gridlines(draw_labels=True, linewidth=0.4, color="gray", alpha=0.3, linestyle="--")
    gl.top_labels = False
    gl.right_labels = False

    cbar = plt.colorbar(mesh, ax=ax, orientation="horizontal", pad=0.06, shrink=0.8, aspect=35)
    cbar.set_label("Flux moyen (×10⁻⁹ kg m⁻² s⁻¹)", fontsize=10)

    ax.set_title(titre, fontsize=13, fontweight="bold", pad=12)

    plt.tight_layout()
    plt.savefig(fichier_sortie, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return fichier_sortie