# agents/stats_agent/tracer_graphique.py

import os
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def tracer_serie_temporelle(data, titre, fichier_sortie):
    if not isinstance(data, dict) or "dates" not in data or "valeurs" not in data:
        return None

    os.makedirs(os.path.dirname(fichier_sortie), exist_ok=True)

    dates = [d for d in data["dates"]]
    valeurs = data["valeurs"]

    if not dates or all(v is None for v in valeurs):
        return None

    fig, ax = plt.subplots(figsize=(10, 5), facecolor="white")
    ax.plot(range(len(dates)), valeurs, color="#c0392b", linewidth=1.4)
    ax.set_title(titre, fontsize=13, fontweight="bold")
    ax.set_ylabel("Flux moyen (kg m⁻² s⁻¹)")
    ax.grid(alpha=0.3, linestyle="--")

    pas = max(1, len(dates) // 12)
    ax.set_xticks(range(0, len(dates), pas))
    ax.set_xticklabels([dates[i][:7] for i in range(0, len(dates), pas)], rotation=45, ha="right")

    plt.tight_layout()
    plt.savefig(fichier_sortie, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return fichier_sortie


def tracer_tendance_annuelle(data, titre, fichier_sortie):
    if not isinstance(data, dict) or "annees" not in data or "valeurs_annuelles" not in data:
        return None

    os.makedirs(os.path.dirname(fichier_sortie), exist_ok=True)

    annees = data["annees"]
    valeurs = data["valeurs_annuelles"]
    pente = data.get("pente_par_an", 0)
    p_value = data.get("p_value", 1)

    fig, ax = plt.subplots(figsize=(10, 5), facecolor="white")
    ax.bar(annees, valeurs, color="#e67e22", alpha=0.8)

    if len(annees) >= 2:
        intercept = valeurs[0] - pente * annees[0]
        ligne_tendance = [pente * a + intercept for a in annees]
        ax.plot(annees, ligne_tendance, color="#2c3e50", linewidth=2, linestyle="--",
                 label=f"Tendance : {pente:.2e}/an (p={p_value:.3f})")
        ax.legend()

    ax.set_title(titre, fontsize=13, fontweight="bold")
    ax.set_ylabel("Flux moyen annuel (kg m⁻² s⁻¹)")
    ax.grid(alpha=0.3, linestyle="--", axis="y")

    plt.tight_layout()
    plt.savefig(fichier_sortie, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return fichier_sortie