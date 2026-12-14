"""Nettoyage des données brutes.

Règles :
- le texte est normalisé (minuscules, espaces retirés) ;
- les doublons exacts sont supprimés ;
- les valeurs impossibles (hors bornes de config.LIMITES) deviennent des valeurs
  manquantes (NaN) ;
- les modalités inconnues deviennent des valeurs manquantes.

L'imputation des valeurs manquantes N'est PAS faite ici : elle est faite dans le
pipeline (src/preprocessing.py), après la séparation apprentissage/test, afin
d'éviter toute fuite de données.
"""
import numpy as np
import pandas as pd

from src import config as cfg


def normaliser_texte(df):
    """Minuscules et suppression des espaces autour des variables catégorielles."""
    df = df.copy()
    for colonne in cfg.COLONNES_CATEGORIELLES:
        if colonne in df.columns:
            s = df[colonne].astype(object)
            nettoye = s.map(lambda v: v.strip().lower() if isinstance(v, str) else v)
            df[colonne] = nettoye.replace("", np.nan)
    return df


def supprimer_doublons(df):
    return df.drop_duplicates().reset_index(drop=True)


def traiter_aberrations(df):
    """Remplace par NaN les valeurs hors bornes et les modalités inconnues."""
    df = df.copy()
    for colonne, (bas, haut) in cfg.LIMITES.items():
        if colonne in df.columns:
            df[colonne] = pd.to_numeric(df[colonne], errors="coerce").astype(float)
            hors_bornes = (df[colonne] < bas) | (df[colonne] > haut)
            df.loc[hors_bornes, colonne] = np.nan
    for colonne, modalites in cfg.CATEGORIES.items():
        if colonne in df.columns:
            df[colonne] = df[colonne].astype(object)
            inconnues = df[colonne].notna() & ~df[colonne].isin(modalites)
            df.loc[inconnues, colonne] = np.nan
    return df


def nettoyer(df, verbose=True):
    """Enchaîne toutes les étapes de nettoyage et affiche un petit bilan."""
    avant = len(df)
    manquants_avant = int(df.isna().sum().sum())

    df = normaliser_texte(df)
    df = supprimer_doublons(df)
    apres_doublons = len(df)

    manquants_mi = int(df.isna().sum().sum())
    df = traiter_aberrations(df)
    manquants_apres = int(df.isna().sum().sum())

    if verbose:
        print("Bilan du nettoyage")
        print(f"  Lignes avant / après : {avant} / {apres_doublons}"
              f" ({avant - apres_doublons} doublons supprimés)")
        print(f"  Valeurs aberrantes ou inconnues converties en NaN : {manquants_apres - manquants_mi}")
        print(f"  Valeurs manquantes : {manquants_avant} au départ, {manquants_apres} à imputer dans le pipeline")
    return df
