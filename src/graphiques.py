"""Graphiques du projet (matplotlib / seaborn). Chaque fonction peut sauvegarder sa figure."""
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import roc_curve

from src import config as cfg
from src.evaluation import evaluer, matrice_confusion

COULEURS_MODELES = ["#0F4C5C", "#E09F3E", "#9E2A2B", "#5B8E7D"]


def _sauver(fig, nom):
    if nom:
        cfg.DOSSIER_FIGURES.mkdir(parents=True, exist_ok=True)
        fig.savefig(cfg.DOSSIER_FIGURES / nom, dpi=140, bbox_inches="tight")


def tracer_cible(y, nom_fichier="distribution_cible.png"):
    """Répartition des clients : remboursé / défaut."""
    fig, ax = plt.subplots(figsize=(5, 3.6))
    comptes = y.value_counts().sort_index()
    barres = ax.bar(["Remboursé", "Défaut"], comptes.values, color=["#5B8E7D", "#9E2A2B"])
    for barre, valeur in zip(barres, comptes.values):
        ax.text(barre.get_x() + barre.get_width() / 2, valeur,
                f"{valeur} ({valeur / comptes.sum():.1%})", ha="center", va="bottom")
    ax.set_ylabel("Nombre de clients")
    ax.set_title("Répartition de la variable cible")
    ax.set_ylim(0, comptes.max() * 1.15)
    sns.despine()
    _sauver(fig, nom_fichier)
    return fig


def tracer_matrices_confusion(resultats, X_test, y_test, nom_fichier="matrices_confusion.png"):
    """Une matrice de confusion par modèle (au seuil réglé de chaque modèle)."""
    n = len(resultats)
    fig, axes = plt.subplots(1, n, figsize=(4.2 * n, 3.8))
    axes = np.atleast_1d(axes)
    for ax, (nom, res) in zip(axes, resultats.items()):
        matrice = matrice_confusion(res["modele"], X_test, y_test, res["seuil"])
        sns.heatmap(matrice, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
                    xticklabels=["Prédit sain", "Prédit défaut"],
                    yticklabels=["Réel sain", "Réel défaut"])
        ax.set_title(f"{nom}\n(seuil {res['seuil']:.2f})")
    fig.tight_layout()
    _sauver(fig, nom_fichier)
    return fig


def tracer_roc(resultats, X_test, y_test, nom_fichier="courbes_roc.png"):
    """Courbes ROC des modèles sur un même graphique."""
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    for couleur, (nom, res) in zip(COULEURS_MODELES, resultats.items()):
        proba = res["modele"].predict_proba(X_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, proba)
        auc = evaluer(res["modele"], X_test, y_test, res["seuil"])["auc_roc"]
        ax.plot(fpr, tpr, color=couleur, lw=2, label=f"{nom} (AUC = {auc:.3f})")
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1, label="Hasard")
    ax.set_xlabel("Taux de faux positifs")
    ax.set_ylabel("Taux de vrais positifs (rappel)")
    ax.set_title("Courbes ROC (jeu de test)")
    ax.legend(loc="lower right")
    sns.despine()
    _sauver(fig, nom_fichier)
    return fig


def tracer_seuils(modele, X, y, nom_modele="", nom_fichier="analyse_seuils.png"):
    """Précision, rappel et F1 en fonction du seuil de décision."""
    seuils = np.linspace(0.05, 0.80, 40)
    metriques = [evaluer(modele, X, y, s) for s in seuils]
    fig, ax = plt.subplots(figsize=(6, 4))
    for cle, etiquette, couleur in [("precision", "Précision", "#0F4C5C"),
                                    ("rappel", "Rappel", "#9E2A2B"),
                                    ("f1", "F1", "#E09F3E")]:
        ax.plot(seuils, [m[cle] for m in metriques], label=etiquette, color=couleur, lw=2)
    ax.set_xlabel("Seuil de décision")
    ax.set_ylabel("Score")
    ax.set_title(f"Effet du seuil {('- ' + nom_modele) if nom_modele else ''}".strip())
    ax.legend()
    sns.despine()
    _sauver(fig, nom_fichier)
    return fig
