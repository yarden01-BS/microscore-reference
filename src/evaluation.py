"""Évaluation des modèles : métriques et tableau comparatif."""
import pandas as pd
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)


def evaluer(modele, X, y, seuil=0.5):
    """Métriques d'un modèle sur (X, y) pour un seuil de décision donné."""
    proba = modele.predict_proba(X)[:, 1]
    prediction = (proba >= seuil).astype(int)
    return {
        "accuracy": float(accuracy_score(y, prediction)),
        "precision": float(precision_score(y, prediction, zero_division=0)),
        "rappel": float(recall_score(y, prediction, zero_division=0)),
        "f1": float(f1_score(y, prediction, zero_division=0)),
        "auc_roc": float(roc_auc_score(y, proba)),
    }


def matrice_confusion(modele, X, y, seuil=0.5):
    proba = modele.predict_proba(X)[:, 1]
    return confusion_matrix(y, (proba >= seuil).astype(int), labels=[0, 1])


def tableau_comparatif(metriques_par_modele):
    """DataFrame : une ligne par modèle, une colonne par métrique."""
    return pd.DataFrame(metriques_par_modele).T.round(3)


def tableau_seuils(modele, X, y, seuils=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7)):
    """Précision, rappel et F1 pour plusieurs seuils de décision."""
    lignes = {}
    for seuil in seuils:
        m = evaluer(modele, X, y, seuil)
        lignes[seuil] = {"precision": m["precision"], "rappel": m["rappel"], "f1": m["f1"]}
    return pd.DataFrame(lignes).T.round(3)
