"""Programme de prédiction : analyse un dossier de crédit et estime le risque de défaut.

Utilisation en console (depuis la racine du projet) :
    python -m src.predire                       saisie guidée d'un dossier
    python -m src.predire dossiers.csv          prédictions pour un fichier de dossiers
"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src import config as cfg
from src import interpretation
from src.champs import (CHAMPS, convertir_saisie, formater_valeur, pourcentage)
from src.nettoyage import normaliser_texte, traiter_aberrations

_BUNDLE = None

MESSAGES = {
    "élevé": "Dossier à risque : examen approfondi recommandé (garanties, montant, durée).",
    "modéré": "Dossier à surveiller : un accord sous conditions peut être envisagé.",
    "faible": "Dossier favorable au regard des informations fournies.",
}


def charger_modele(chemin=cfg.MODELE_FINAL, forcer=False):
    """Charge le modèle sauvegardé (une seule fois)."""
    global _BUNDLE
    if _BUNDLE is None or forcer:
        if not Path(chemin).exists():
            raise FileNotFoundError(
                "Modèle introuvable. Lancez d'abord : python run_pipeline.py")
        _BUNDLE = joblib.load(chemin)
    return _BUNDLE


# ---------------------------------------------------------------- un dossier
def valider_infos(infos):
    """Vérifie un dossier (types, bornes, modalités). Retourne le dossier nettoyé.

    Lève ValueError avec la liste des problèmes, un par ligne.
    """
    erreurs = []
    propre = {}
    for colonne in cfg.COLONNES_NUMERIQUES:
        libelle = cfg.LIBELLES[colonne]
        valeur = infos.get(colonne)
        if valeur is None or (isinstance(valeur, float) and np.isnan(valeur)):
            erreurs.append(f"{libelle} : valeur manquante")
            continue
        try:
            valeur = float(valeur)
        except (TypeError, ValueError):
            erreurs.append(f"{libelle} : nombre attendu")
            continue
        bas, haut = cfg.LIMITES[colonne]
        if not bas <= valeur <= haut:
            erreurs.append(f"{libelle} : valeur attendue entre {bas:g} et {haut:g}")
            continue
        propre[colonne] = valeur
    for colonne in cfg.COLONNES_CATEGORIELLES:
        libelle = cfg.LIBELLES[colonne]
        valeur = infos.get(colonne)
        if valeur is None or str(valeur).strip() == "":
            erreurs.append(f"{libelle} : valeur manquante")
            continue
        valeur = str(valeur).strip().lower()
        if valeur not in cfg.CATEGORIES[colonne]:
            erreurs.append(f"{libelle} : choisir parmi {', '.join(cfg.CATEGORIES[colonne])}")
            continue
        propre[colonne] = valeur
    if erreurs:
        raise ValueError("\n".join(erreurs))
    return propre


def niveau_risque(probabilite, seuil):
    """élevé si p >= seuil ; modéré si p >= seuil/2 ; faible sinon."""
    if probabilite >= seuil:
        return "élevé"
    if probabilite >= seuil / 2:
        return "modéré"
    return "faible"


def _facteurs(contributions, nombre_hausse=4, nombre_baisse=3):
    def mise_en_forme(c):
        return {"libelle": c["libelle"],
                "valeur_txt": formater_valeur(c["variable"], c["valeur"]),
                "contribution": c["contribution"]}
    seuil_affichage = 0.15  # on ignore les contributions négligeables
    hausse = [mise_en_forme(c) for c in contributions
              if c["contribution"] > seuil_affichage][:nombre_hausse]
    baisse = [mise_en_forme(c) for c in reversed(contributions)
              if c["contribution"] < -seuil_affichage][:nombre_baisse]
    return hausse, baisse


def resultat_depuis_ligne(ligne, bundle=None):
    """Résultat détaillé pour un dossier déjà préparé (DataFrame d'une ligne)."""
    bundle = bundle or charger_modele()
    probabilite = float(bundle["modele"].predict_proba(ligne)[0, 1])
    niveau = niveau_risque(probabilite, bundle["seuil"])
    contributions = interpretation.contributions(
        bundle["modele_explication"], bundle["moyennes"], ligne)
    hausse, baisse = _facteurs(contributions)
    return {
        "probabilite": probabilite,
        "seuil": bundle["seuil"],
        "niveau": niveau,
        "message": MESSAGES[niveau],
        "facteurs_hausse": hausse,
        "facteurs_baisse": baisse,
        "modele": bundle["nom"],
    }


def predire_client(infos, bundle=None):
    """Prédit le risque de défaut d'un dossier (dictionnaire de colonnes -> valeurs)."""
    bundle = bundle or charger_modele()
    dossier = valider_infos(infos)
    ligne = pd.DataFrame([dossier])[cfg.COLONNES_BRUTES]
    return resultat_depuis_ligne(ligne, bundle)


# ---------------------------------------------------------------- plusieurs dossiers
def lire_csv(chemin):
    """Lit un fichier CSV de dossiers, qu'il vienne d'Excel (point-virgule, virgule
    décimale, éventuellement encodage Windows) ou d'un export classique (virgule, point)."""
    chemin = Path(chemin)
    entete = chemin.read_bytes().split(b"\n", 1)[0]
    separateur = ";" if entete.count(b";") > entete.count(b",") else ","
    decimal = "," if separateur == ";" else "."
    for encodage in ("utf-8-sig", "cp1252"):
        try:
            return pd.read_csv(chemin, sep=separateur, decimal=decimal, encoding=encodage)
        except UnicodeDecodeError:
            continue
    raise ValueError("Encodage du fichier non reconnu : l'enregistrer au format CSV UTF-8.")


def preparer_lot(donnees):
    """Normalise le texte et convertit les valeurs aberrantes en valeurs manquantes."""
    manquantes = [c for c in cfg.COLONNES_BRUTES if c not in donnees.columns]
    if manquantes:
        raise ValueError("Colonnes absentes du fichier : " + ", ".join(manquantes))
    return traiter_aberrations(normaliser_texte(donnees[cfg.COLONNES_BRUTES]))


def predire_lot(donnees, bundle=None):
    """Prédit tous les dossiers. Retourne (résultats, dossiers préparés), même index."""
    bundle = bundle or charger_modele()
    pret = preparer_lot(donnees)
    probas = bundle["modele"].predict_proba(pret)[:, 1]
    resultats = pd.DataFrame({
        "probabilite_defaut": np.round(probas, 4),
        "niveau_risque": [niveau_risque(p, bundle["seuil"]) for p in probas],
    }, index=donnees.index)
    return resultats, pret


def assembler_sortie(donnees, resultats):
    """Tableau ordonné : identifiants du fichier, résultat, puis les 18 informations du dossier."""
    colonnes_resultat = {"niveau_risque", "probabilite_defaut", "probabilite_defaut_pct"}
    autres = [c for c in donnees.columns
              if c not in cfg.COLONNES_BRUTES and c not in colonnes_resultat]
    resultat = pd.DataFrame({
        "niveau_risque": resultats["niveau_risque"],
        "probabilite_defaut_pct": (resultats["probabilite_defaut"] * 100).round(1),
    }, index=donnees.index)
    return pd.concat([donnees[autres], resultat, donnees[cfg.COLONNES_BRUTES]], axis=1)


def enregistrer_resultats(sortie, chemin):
    """CSV lisible directement dans Excel en français (point-virgule, virgule décimale)."""
    sortie.to_csv(chemin, index=False, sep=";", decimal=",", encoding="utf-8-sig")
    return Path(chemin)


def predire_fichier(chemin_entree, chemin_sortie=None, bundle=None):
    """Prédit chaque dossier d'un fichier CSV et enregistre un fichier de résultats ordonné."""
    bundle = bundle or charger_modele()
    chemin_entree = Path(chemin_entree)
    donnees = lire_csv(chemin_entree)
    resultats, _ = predire_lot(donnees, bundle)
    sortie = assembler_sortie(donnees, resultats)
    chemin_sortie = Path(chemin_sortie) if chemin_sortie else \
        chemin_entree.with_name(chemin_entree.stem + "_predictions.csv")
    enregistrer_resultats(sortie, chemin_sortie)
    return chemin_sortie, resultats["niveau_risque"].value_counts().to_dict()


# ---------------------------------------------------------------- console
def _saisie_console():
    """Demande les informations d'un dossier au clavier."""
    infos = {}
    print(f"=== {cfg.NOM_PROJET} : saisie d'un dossier de crédit ===")
    for champ in CHAMPS:
        while True:
            if champ["type"] == "choix":
                invite = f"{champ['libelle']} ({' / '.join(champ['options'])}) : "
            else:
                unite = f" [{champ['unite']}]" if champ["unite"] else ""
                invite = f"{champ['libelle']}{unite} : "
            try:
                infos[champ["cle"]] = convertir_saisie(champ, input(invite))
                if champ["type"] == "choix" and infos[champ["cle"]] not in champ["options"]:
                    raise ValueError("choisir une des modalités proposées")
                break
            except ValueError as erreur:
                print(f"   Saisie invalide : {erreur}")
    return infos


def main():
    bundle = charger_modele()
    if len(sys.argv) > 1:
        chemin, repartition = predire_fichier(sys.argv[1], bundle=bundle)
        print(f"Prédictions enregistrées dans {chemin}")
        print("Répartition :", repartition)
        return
    resultat = predire_client(_saisie_console(), bundle)
    print("\n--- Résultat ---")
    print(f"Risque {resultat['niveau']} - probabilité de défaut : "
          f"{pourcentage(resultat['probabilite'])}")
    print(resultat["message"])
    if resultat["facteurs_hausse"]:
        print("Facteurs qui augmentent le risque :")
        for f in resultat["facteurs_hausse"]:
            print(f"  + {f['libelle']} ({f['valeur_txt']})")
    if resultat["facteurs_baisse"]:
        print("Facteurs qui réduisent le risque :")
        for f in resultat["facteurs_baisse"]:
            print(f"  - {f['libelle']} ({f['valeur_txt']})")


if __name__ == "__main__":
    main()
