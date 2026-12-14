"""Interprétation des modèles : pourquoi un client est-il classé « à risque » ?"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.tree import plot_tree

from src import config as cfg
from src.graphiques import _sauver
from src.preprocessing import ajouter_variables


def _colonne_origine(nom_transforme):
    """'num__age' -> 'age' ; 'cat__activite_commerce' -> 'activite'."""
    if nom_transforme.startswith("num__"):
        return nom_transforme[5:]
    reste = nom_transforme[5:]
    for colonne in cfg.COLONNES_CATEGORIELLES:
        if reste.startswith(colonne + "_"):
            return colonne
    return reste


def _nom_lisible(nom_transforme):
    colonne = _colonne_origine(nom_transforme)
    libelle = cfg.LIBELLES.get(colonne, colonne)
    if nom_transforme.startswith("cat__"):
        modalite = nom_transforme[5 + len(colonne) + 1:]
        return f"{libelle} : {modalite}"
    return libelle


def noms_variables(pipeline):
    return list(pipeline.named_steps["prep"].get_feature_names_out())


def coefficients_logreg(pipeline):
    """Coefficients de la régression logistique (variables standardisées)."""
    coef = pipeline.named_steps["clf"].coef_[0]
    df = pd.DataFrame({
        "variable": [_nom_lisible(n) for n in noms_variables(pipeline)],
        "coefficient": coef,
    })
    return df.sort_values("coefficient", ascending=False).reset_index(drop=True)


def importances_arbre(pipeline):
    """Importance des variables d'un arbre de décision."""
    importances = pipeline.named_steps["clf"].feature_importances_
    df = pd.DataFrame({
        "variable": [_nom_lisible(n) for n in noms_variables(pipeline)],
        "importance": importances,
    })
    return df.sort_values("importance", ascending=False).reset_index(drop=True)


def tracer_coefficients(df_coef, top=10, nom_fichier="coefficients_regression_logistique.png"):
    """Variables qui augmentent (rouge) ou réduisent (vert) le risque de défaut."""
    ordre = df_coef.reindex(df_coef["coefficient"].abs().sort_values(ascending=False).index)
    selection = ordre.head(top).sort_values("coefficient")
    couleurs = ["#9E2A2B" if c > 0 else "#5B8E7D" for c in selection["coefficient"]]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.barh(selection["variable"], selection["coefficient"], color=couleurs)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Coefficient (positif = augmente le risque de défaut)")
    ax.set_title("Régression logistique : variables les plus influentes")
    sns.despine()
    _sauver(fig, nom_fichier)
    return fig


def tracer_importances(df_importance, top=10, nom_fichier="importance_arbre.png"):
    selection = df_importance.head(top).sort_values("importance")
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.barh(selection["variable"], selection["importance"], color="#0F4C5C")
    ax.set_xlabel("Importance")
    ax.set_title("Arbre de décision : importance des variables")
    sns.despine()
    _sauver(fig, nom_fichier)
    return fig


def tracer_arbre(pipeline, profondeur=3, nom_fichier="arbre_decision.png"):
    """Visualisation des premiers niveaux de l'arbre de décision."""
    fig, ax = plt.subplots(figsize=(16, 7))
    plot_tree(
        pipeline.named_steps["clf"], max_depth=profondeur,
        feature_names=[_nom_lisible(n) for n in noms_variables(pipeline)],
        class_names=["sain", "défaut"], filled=True, rounded=True,
        fontsize=8, ax=ax,
    )
    ax.set_title(f"Arbre de décision (affiché sur {profondeur} niveaux)")
    _sauver(fig, nom_fichier)
    return fig


# --- Explication d'un client précis ---------------------------------------------

def calculer_moyennes(pipeline, X_train):
    """Moyenne des variables transformées sur le jeu d'apprentissage (client « moyen »)."""
    return pipeline[:-1].transform(X_train).mean(axis=0)


def contributions(pipeline, moyennes, ligne):
    """Contribution de chaque variable au score d'un client (régression logistique).

    contribution = coefficient x (valeur du client - valeur moyenne).
    Positive = augmente le risque par rapport à un client moyen.
    Retourne une liste de dictionnaires triée du plus risqué au plus protecteur.
    """
    transforme = pipeline[:-1].transform(ligne)[0]
    coef = pipeline.named_steps["clf"].coef_[0]
    delta = coef * (transforme - moyennes)
    par_colonne = {}
    for nom, valeur in zip(noms_variables(pipeline), delta):
        colonne = _colonne_origine(nom)
        par_colonne[colonne] = par_colonne.get(colonne, 0.0) + float(valeur)

    enrichie = ajouter_variables(ligne).iloc[0]
    resultat = []
    for colonne, contribution in par_colonne.items():
        valeur = enrichie[colonne] if colonne in enrichie.index else None
        resultat.append({
            "variable": colonne,
            "libelle": cfg.LIBELLES.get(colonne, colonne),
            "valeur": None if pd.isna(valeur) else valeur,
            "contribution": contribution,
        })
    return sorted(resultat, key=lambda d: d["contribution"], reverse=True)
