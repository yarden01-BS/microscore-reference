"""Configuration centrale du projet MicroScore.

Ce fichier est le « contrat de données » : toutes les autres parties du projet
importent les noms de colonnes, les chemins et les constantes d'ici.
"""
from pathlib import Path

NOM_PROJET = "MicroScore"

# --- Chemins -----------------------------------------------------------------
RACINE = Path(__file__).resolve().parent.parent
DATA_BRUT = RACINE / "data" / "raw" / "clients_credits.csv"
DATA_NETTOYE = RACINE / "data" / "processed" / "clients_nettoyes.csv"
MODELE_FINAL = RACINE / "models" / "microscore_modele.joblib"
DOSSIER_FIGURES = RACINE / "reports" / "figures"
FICHIER_COMPARAISON = RACINE / "reports" / "comparaison_modeles.csv"
FICHIER_METRIQUES = RACINE / "reports" / "metriques.json"

# --- Paramètres généraux -----------------------------------------------------
RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_PLIS = 5
N_CLIENTS = 2000
TAUX_DEFAUT_CIBLE = 0.18  # part de clients en défaut dans les données simulées

# --- Colonnes ----------------------------------------------------------------
CIBLE = "defaut"  # 1 = défaut de remboursement, 0 = remboursé

COLONNES_NUMERIQUES = [
    "age", "nb_personnes_charge", "revenu_mensuel", "anciennete_activite",
    "anciennete_client", "montant_credit", "duree_credit", "taux_endettement",
    "nb_credits_anterieurs", "nb_retards_anterieurs", "epargne",
]
COLONNES_CATEGORIELLES = [
    "situation_matrimoniale", "niveau_etude", "activite", "garantie",
    "objet_credit", "groupe_solidaire", "milieu",
]
# Variables calculées à partir des précédentes (voir src/preprocessing.py)
COLONNES_DERIVEES = [
    "ratio_montant_revenu", "ratio_mensualite_revenu", "ratio_epargne_revenu",
]
COLONNES_BRUTES = COLONNES_NUMERIQUES + COLONNES_CATEGORIELLES

# --- Valeurs autorisées pour les variables catégorielles -----------------------
CATEGORIES = {
    "situation_matrimoniale": ["marié(e)", "célibataire", "divorcé(e)", "veuf(ve)"],
    "niveau_etude": ["aucun", "primaire", "secondaire", "supérieur"],
    "activite": ["commerce", "agriculture", "artisanat", "transport", "services"],
    "garantie": ["oui", "non"],
    "objet_credit": ["fonds de roulement", "investissement", "consommation"],
    "groupe_solidaire": ["oui", "non"],
    "milieu": ["urbain", "rural"],
}

# --- Bornes de plausibilité (hors bornes = valeur aberrante) -------------------
# Montants exprimés en FCFA (données simulées).
LIMITES = {
    "age": (18, 75),
    "nb_personnes_charge": (0, 15),
    "revenu_mensuel": (10_000, 5_000_000),
    "anciennete_activite": (0, 50),
    "anciennete_client": (0, 480),
    "montant_credit": (10_000, 10_000_000),
    "duree_credit": (1, 60),
    "taux_endettement": (0, 1),
    "nb_credits_anterieurs": (0, 30),
    "nb_retards_anterieurs": (0, 60),
    "epargne": (0, 20_000_000),
}

# --- Libellés lisibles (graphiques, interface) ---------------------------------
LIBELLES = {
    "age": "Âge",
    "nb_personnes_charge": "Personnes à charge",
    "revenu_mensuel": "Revenu mensuel",
    "anciennete_activite": "Ancienneté de l'activité",
    "anciennete_client": "Ancienneté comme client",
    "montant_credit": "Montant du crédit",
    "duree_credit": "Durée du crédit",
    "taux_endettement": "Taux d'endettement",
    "nb_credits_anterieurs": "Crédits antérieurs",
    "nb_retards_anterieurs": "Retards antérieurs",
    "epargne": "Épargne",
    "situation_matrimoniale": "Situation matrimoniale",
    "niveau_etude": "Niveau d'études",
    "activite": "Activité",
    "garantie": "Garantie",
    "objet_credit": "Objet du crédit",
    "groupe_solidaire": "Groupe solidaire",
    "milieu": "Milieu",
    "ratio_montant_revenu": "Montant / revenu",
    "ratio_mensualite_revenu": "Mensualité / revenu",
    "ratio_epargne_revenu": "Épargne / revenu",
}
