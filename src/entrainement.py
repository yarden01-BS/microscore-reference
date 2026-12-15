"""Chaîne complète : données -> nettoyage -> séparation -> modèles -> évaluation -> sauvegarde."""
import json

import joblib
import pandas as pd

from src import config as cfg
from src import graphiques, interpretation
from src.evaluation import evaluer, tableau_comparatif
from src.generer_donnees import generer_jeu_brut, sauvegarder
from src.modeles import NOM_ARBRE, NOM_LOGREG, entrainer_tous, get_baseline
from src.nettoyage import nettoyer
from src.predire import lire_csv
from src.preprocessing import separer_donnees


def charger_donnees_nettoyees(regenerer=False, verbose=True):
    """Charge (ou génère) les données brutes, les nettoie et sauvegarde le résultat."""
    if regenerer or not cfg.DATA_BRUT.exists():
        sauvegarder(generer_jeu_brut())
    brut = lire_csv(cfg.DATA_BRUT)
    propre = nettoyer(brut, verbose=verbose)
    cfg.DATA_NETTOYE.parent.mkdir(parents=True, exist_ok=True)
    propre.to_csv(cfg.DATA_NETTOYE, index=False, sep=";", decimal=",", encoding="utf-8-sig")
    return brut, propre


def construire_bundle(resultats, nom_retenu, X_train, metriques_test):
    """Regroupe tout ce dont le programme de prédiction a besoin."""
    pipeline_lr = resultats[NOM_LOGREG]["modele"]
    return {
        "nom": nom_retenu,
        "modele": resultats[nom_retenu]["modele"],
        "seuil": resultats[nom_retenu]["seuil"],
        "modele_explication": pipeline_lr,
        "moyennes": interpretation.calculer_moyennes(pipeline_lr, X_train),
        "metriques_test": metriques_test,
    }


def sauvegarder_bundle(bundle, chemin=cfg.MODELE_FINAL):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, chemin)
    return chemin


def lancer_entrainement(figures=True, verbose=True):
    """Exécute tout le projet. Retourne le dictionnaire de résultats."""
    def dire(*args):
        if verbose:
            print(*args)

    dire("1/6 Données")
    brut, propre = charger_donnees_nettoyees(verbose=verbose)
    X_train, X_test, y_train, y_test = separer_donnees(propre)
    dire(f"    apprentissage : {len(X_train)} clients ({y_train.mean():.1%} de défauts)")
    dire(f"    test          : {len(X_test)} clients ({y_test.mean():.1%} de défauts)")

    dire("2/6 Modèle de référence (baseline)")
    baseline = get_baseline().fit(X_train, y_train)
    m_baseline = evaluer(baseline, X_test, y_test, 0.5)
    dire(f"    accuracy = {m_baseline['accuracy']:.3f} mais rappel = {m_baseline['rappel']:.3f}")

    dire("3/6 Entraînement et optimisation des 3 modèles")
    resultats = entrainer_tous(X_train, y_train, verbose=verbose)

    dire("4/6 Choix du meilleur modèle (sur la validation croisée) puis évaluation sur le test")
    nom_retenu = max(resultats, key=lambda nom: resultats[nom]["auc_cv"])
    metriques_test = {
        nom: evaluer(res["modele"], X_test, y_test, res["seuil"])
        for nom, res in resultats.items()
    }
    comparaison = tableau_comparatif(metriques_test)
    comparaison.insert(0, "seuil", [round(resultats[n]["seuil"], 2) for n in comparaison.index])
    comparaison.insert(0, "auc_cv", [round(resultats[n]["auc_cv"], 3) for n in comparaison.index])
    cfg.FICHIER_COMPARAISON.parent.mkdir(parents=True, exist_ok=True)
    comparaison.index.name = "modele"
    comparaison.to_csv(cfg.FICHIER_COMPARAISON, sep=";", decimal=",", encoding="utf-8-sig")
    dire(comparaison.to_string())
    dire(f"    Modèle retenu : {nom_retenu}")

    dire("5/6 Graphiques et interprétation")
    if figures:
        graphiques.tracer_cible(y_train)
        graphiques.tracer_matrices_confusion(resultats, X_test, y_test)
        graphiques.tracer_roc(resultats, X_test, y_test)
        graphiques.tracer_seuils(resultats[nom_retenu]["modele"], X_test, y_test, nom_retenu)
        interpretation.tracer_coefficients(
            interpretation.coefficients_logreg(resultats[NOM_LOGREG]["modele"]))
        interpretation.tracer_importances(
            interpretation.importances_arbre(resultats[NOM_ARBRE]["modele"]))
        interpretation.tracer_arbre(resultats[NOM_ARBRE]["modele"])
        import matplotlib.pyplot as plt
        plt.close("all")

    dire("6/6 Sauvegarde du modèle")
    bundle = construire_bundle(resultats, nom_retenu, X_train, metriques_test)
    chemin = sauvegarder_bundle(bundle)
    with open(cfg.FICHIER_METRIQUES, "w", encoding="utf-8") as f:
        json.dump({
            "modele_retenu": nom_retenu,
            "seuil": resultats[nom_retenu]["seuil"],
            "baseline": m_baseline,
            "test": metriques_test,
            "auc_validation_croisee": {n: r["auc_cv"] for n, r in resultats.items()},
        }, f, ensure_ascii=False, indent=2)
    dire(f"    modèle enregistré : {chemin}")
    return {"resultats": resultats, "retenu": nom_retenu, "comparaison": comparaison,
            "baseline": m_baseline}
