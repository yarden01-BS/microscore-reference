"""Préparation des données pour la modélisation.

Tout est regroupé dans un Pipeline scikit-learn :
    ajout de variables dérivées -> imputation + encodage + standardisation -> modèle
L'imputation et la standardisation sont donc « apprises » uniquement sur le jeu
d'apprentissage (aucune fuite de données), et le même pipeline sert à prédire
un nouveau dossier.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src import config as cfg


def ajouter_variables(df):
    """Ajoute des ratios financiers (variables dérivées)."""
    df = df.copy()
    revenu = pd.to_numeric(df["revenu_mensuel"], errors="coerce").astype(float)
    revenu = revenu.where(revenu > 0)
    montant = pd.to_numeric(df["montant_credit"], errors="coerce").astype(float)
    duree = pd.to_numeric(df["duree_credit"], errors="coerce").astype(float)
    duree = duree.where(duree > 0)
    epargne = pd.to_numeric(df["epargne"], errors="coerce").astype(float)

    df["ratio_montant_revenu"] = montant / revenu
    df["ratio_mensualite_revenu"] = (montant / duree) / revenu
    df["ratio_epargne_revenu"] = epargne / revenu
    return df.replace([np.inf, -np.inf], np.nan)


def separer_donnees(df):
    """Séparation stratifiée apprentissage / test (même taux de défaut dans les deux)."""
    X = df.drop(columns=[cfg.CIBLE])
    y = df[cfg.CIBLE].astype(int)
    return train_test_split(
        X, y, test_size=cfg.TEST_SIZE, stratify=y, random_state=cfg.RANDOM_STATE
    )


def construire_preprocesseur():
    """Imputation + standardisation (numériques) ; imputation + one-hot (catégorielles)."""
    numerique = Pipeline([
        ("imputation", SimpleImputer(strategy="median")),
        ("standardisation", StandardScaler()),
    ])
    categoriel = Pipeline([
        ("imputation", SimpleImputer(strategy="most_frequent")),
        ("encodage", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", numerique, cfg.COLONNES_NUMERIQUES + cfg.COLONNES_DERIVEES),
        ("cat", categoriel, cfg.COLONNES_CATEGORIELLES),
    ])


def construire_pipeline(classifieur):
    """Pipeline complet : variables dérivées -> préprocesseur -> classifieur."""
    return Pipeline([
        ("variables", FunctionTransformer(ajouter_variables)),
        ("prep", construire_preprocesseur()),
        ("clf", classifieur),
    ])
