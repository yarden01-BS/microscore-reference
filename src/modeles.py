"""Les trois algorithmes demandés : régression logistique, KNN, arbre de décision.

Choix méthodologique : on garde des probabilités « honnêtes » (pas de class_weight)
et on règle le seuil de décision par validation croisée en maximisant le F1 sur la
classe « défaut ». Ainsi la probabilité affichée à l'utilisateur reste interprétable.
"""
import numpy as np
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

from src import config as cfg
from src.preprocessing import construire_pipeline

NOM_LOGREG = "Régression logistique"
NOM_KNN = "KNN"
NOM_ARBRE = "Arbre de décision"

GRILLES = {
    NOM_LOGREG: {"clf__C": [0.01, 0.1, 1, 10, 100]},
    NOM_KNN: {"clf__n_neighbors": [5, 11, 21, 31, 51],
              "clf__weights": ["uniform", "distance"]},
    NOM_ARBRE: {"clf__max_depth": [3, 4, 5, 6, 8],
                "clf__min_samples_leaf": [10, 20, 40]},
}


def get_baseline():
    """Modèle de référence : prédit toujours la classe majoritaire."""
    return construire_pipeline(DummyClassifier(strategy="most_frequent"))


def get_modeles():
    """Dictionnaire nom -> pipeline complet (non entraîné)."""
    return {
        NOM_LOGREG: construire_pipeline(
            LogisticRegression(max_iter=2000, random_state=cfg.RANDOM_STATE)),
        NOM_KNN: construire_pipeline(KNeighborsClassifier()),
        NOM_ARBRE: construire_pipeline(
            DecisionTreeClassifier(random_state=cfg.RANDOM_STATE)),
    }


def _validation_croisee():
    return StratifiedKFold(n_splits=cfg.CV_PLIS, shuffle=True,
                           random_state=cfg.RANDOM_STATE)


def optimiser(nom, pipeline, X_train, y_train):
    """Recherche des meilleurs hyperparamètres (critère : AUC-ROC en validation croisée)."""
    recherche = GridSearchCV(
        pipeline, GRILLES[nom], cv=_validation_croisee(),
        scoring="roc_auc", n_jobs=1, refit=True,
    )
    recherche.fit(X_train, y_train)
    return recherche


def choisir_seuil(modele, X_train, y_train):
    """Seuil de décision qui maximise le F1 sur la classe défaut (validation croisée)."""
    probas = cross_val_predict(
        clone(modele), X_train, y_train, cv=_validation_croisee(),
        method="predict_proba",
    )[:, 1]
    seuils = np.linspace(0.05, 0.80, 76)
    scores = [f1_score(y_train, probas >= s, zero_division=0) for s in seuils]
    return float(seuils[int(np.argmax(scores))])


def entrainer_tous(X_train, y_train, verbose=True):
    """Optimise les trois modèles et règle leur seuil. Retourne un dictionnaire de résultats."""
    resultats = {}
    for nom, pipeline in get_modeles().items():
        recherche = optimiser(nom, pipeline, X_train, y_train)
        modele = recherche.best_estimator_
        seuil = choisir_seuil(modele, X_train, y_train)
        resultats[nom] = {
            "modele": modele,
            "params": recherche.best_params_,
            "auc_cv": float(recherche.best_score_),
            "seuil": seuil,
        }
        if verbose:
            print(f"  {nom:<22} AUC (validation croisée) = {recherche.best_score_:.3f}"
                  f" | seuil = {seuil:.2f} | {recherche.best_params_}")
    return resultats
