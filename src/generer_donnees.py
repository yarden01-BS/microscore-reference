"""Génération d'un jeu de données simulé de clients d'une institution de microfinance.

Les données sont simulées (les vraies données bancaires sont confidentielles).
Le défaut de remboursement est généré à partir d'un score de risque réaliste :
revenu faible, montant élevé par rapport au revenu, retards passés, fort
endettement... augmentent la probabilité de défaut ; garantie, groupe solidaire,
épargne et ancienneté la réduisent.

Toutes les variables sont connues AVANT l'octroi du crédit (pas de fuite de données).
Des défauts de qualité sont injectés volontairement (valeurs manquantes, aberrations,
doublons, incohérences de casse) pour que l'étape de nettoyage ait un vrai travail à faire.

Utilisation (depuis la racine du projet) :
    python -m src.generer_donnees
"""
import numpy as np
import pandas as pd

from src import config as cfg


def _sigmoide(z):
    return 1.0 / (1.0 + np.exp(-z))


def _calibrer_constante(z, taux_cible):
    """Trouve la constante b telle que la moyenne de sigmoide(z + b) vaut taux_cible."""
    bas, haut = -20.0, 20.0
    for _ in range(80):
        milieu = (bas + haut) / 2
        if _sigmoide(z + milieu).mean() > taux_cible:
            haut = milieu
        else:
            bas = milieu
    return (bas + haut) / 2


def generer_clients(n=cfg.N_CLIENTS, seed=cfg.RANDOM_STATE):
    """Retourne un DataFrame propre (sans défauts de qualité) de n clients."""
    rng = np.random.default_rng(seed)
    cat = cfg.CATEGORIES

    # --- Profil -------------------------------------------------------------
    age = np.clip(rng.normal(38, 10, n), 18, 70).round().astype(int)
    situation = rng.choice(cat["situation_matrimoniale"], n, p=[0.55, 0.28, 0.10, 0.07])
    nb_charge = np.clip(rng.poisson(2.2, n) + (situation == "marié(e)").astype(int), 0, 10)
    niveau = rng.choice(cat["niveau_etude"], n, p=[0.12, 0.33, 0.40, 0.15])
    activite = rng.choice(cat["activite"], n, p=[0.40, 0.20, 0.15, 0.10, 0.15])
    milieu = np.where(
        activite == "agriculture",
        rng.choice(cat["milieu"], n, p=[0.15, 0.85]),
        rng.choice(cat["milieu"], n, p=[0.70, 0.30]),
    )

    # --- Revenus et épargne (FCFA) ------------------------------------------
    base_revenu = {"commerce": 180_000, "agriculture": 110_000, "artisanat": 140_000,
                   "transport": 200_000, "services": 190_000}
    base = np.array([base_revenu[a] for a in activite], dtype=float)
    rang_etude = np.array([cat["niveau_etude"].index(x) for x in niveau])
    revenu = base * (1 + 0.12 * rang_etude) * rng.lognormal(0, 0.35, n)
    revenu = (np.round(revenu / 1000) * 1000).clip(30_000, 1_500_000)

    epargne = np.where(rng.random(n) < 0.20, 0.0, revenu * rng.exponential(0.8, n))
    epargne = (np.round(epargne / 1000) * 1000).clip(0, 10_000_000)

    anciennete_activite = np.minimum(rng.gamma(2.0, 3.0, n), age - 18).round(1)
    taux_endettement = np.clip(rng.beta(2, 6, n) * 1.2, 0, 0.8).round(2)

    # --- Historique avec l'institution --------------------------------------
    anciennete_client = np.minimum(rng.exponential(24, n), 120).round().astype(int)
    nb_credits = np.clip(rng.poisson(np.minimum(anciennete_client / 18, 4)), 0, 8)
    nb_retards = rng.binomial(nb_credits, 0.22)

    # --- Crédit demandé -----------------------------------------------------
    objet = rng.choice(cat["objet_credit"], n, p=[0.55, 0.30, 0.15])
    garantie = rng.choice(cat["garantie"], n, p=[0.45, 0.55])
    groupe = rng.choice(cat["groupe_solidaire"], n, p=[0.35, 0.65])
    montant = revenu * rng.uniform(1.0, 6.0, n)
    montant = (np.round(montant / 5000) * 5000).clip(50_000, 3_000_000)
    duree = rng.choice([6, 12, 18, 24, 36], n, p=[0.15, 0.35, 0.20, 0.20, 0.10])

    # --- Score de risque (log-odds) -----------------------------------------
    ratio = montant / revenu
    ratio_mensualite = ratio / duree
    effet_activite = np.array(
        [{"commerce": -0.10, "agriculture": 0.35, "artisanat": 0.0,
          "transport": 0.15, "services": -0.05}[a] for a in activite]
    )
    z = (
        0.30 * (ratio - 3.5)
        + 2.5 * (ratio_mensualite - 0.20)
        + 0.60 * np.minimum(nb_retards, 4)
        + 2.0 * (taux_endettement - 0.25)
        - 0.09 * np.minimum(anciennete_activite, 12)
        - 0.010 * anciennete_client
        - 0.55 * (garantie == "oui")
        - 0.50 * (groupe == "oui")
        + 0.55 * (objet == "consommation")
        + 0.12 * nb_charge
        - 0.45 * np.minimum(epargne / revenu, 2)
        + effet_activite
        + 0.25 * (milieu == "rural")
        - 0.30 * (niveau == "supérieur")
        + 0.50 * ((age - 40) / 20) ** 2
        + rng.normal(0, 0.6, n)
    )
    z = z + _calibrer_constante(z, cfg.TAUX_DEFAUT_CIBLE)
    defaut = rng.binomial(1, _sigmoide(z))

    df = pd.DataFrame({
        "age": age,
        "nb_personnes_charge": nb_charge,
        "revenu_mensuel": revenu,
        "anciennete_activite": anciennete_activite,
        "anciennete_client": anciennete_client,
        "montant_credit": montant,
        "duree_credit": duree,
        "taux_endettement": taux_endettement,
        "nb_credits_anterieurs": nb_credits,
        "nb_retards_anterieurs": nb_retards,
        "epargne": epargne,
        "situation_matrimoniale": situation,
        "niveau_etude": niveau,
        "activite": activite,
        "garantie": garantie,
        "objet_credit": objet,
        "groupe_solidaire": groupe,
        "milieu": milieu,
        cfg.CIBLE: defaut,
    })
    return df


def _bruiter_casse(serie, rng, taux=0.04):
    """Introduit des incohérences de saisie (majuscules, espaces) sur quelques lignes."""
    s = serie.astype(object).copy()
    positions = rng.choice(len(s), int(len(s) * taux), replace=False)
    for i in positions:
        valeur = s.iloc[i]
        if isinstance(valeur, str):
            variantes = [valeur.upper(), valeur.capitalize(), f" {valeur} "]
            s.iloc[i] = variantes[int(rng.integers(0, 3))]
    return s


def injecter_defauts_qualite(df, seed=cfg.RANDOM_STATE):
    """Ajoute des valeurs manquantes, aberrations, incohérences de casse et doublons."""
    rng = np.random.default_rng(seed + 1)
    df = df.copy()
    n = len(df)

    # 1. Valeurs manquantes
    taux_manquants = {"revenu_mensuel": 0.06, "anciennete_activite": 0.05,
                      "niveau_etude": 0.07, "epargne": 0.04, "activite": 0.02}
    for colonne, taux in taux_manquants.items():
        positions = rng.choice(n, int(n * taux), replace=False)
        if colonne in ("niveau_etude", "activite"):
            df[colonne] = df[colonne].astype(object)
        df.iloc[positions, df.columns.get_loc(colonne)] = np.nan

    # 2. Valeurs aberrantes
    positions = rng.choice(n, 14, replace=False)
    ages_faux = [150, 5, 99, 120, 3, 200]
    for pos, valeur in zip(positions[:6], ages_faux):
        df.iloc[pos, df.columns.get_loc("age")] = valeur
    for pos in positions[6:11]:
        revenu = df.iloc[pos, df.columns.get_loc("revenu_mensuel")]
        if pd.notna(revenu):
            df.iloc[pos, df.columns.get_loc("revenu_mensuel")] = -abs(revenu)
    for pos in positions[11:14]:
        df.iloc[pos, df.columns.get_loc("montant_credit")] = 50_000_000

    # 3. Incohérences de casse et d'espaces
    for colonne in ["activite", "garantie", "groupe_solidaire", "milieu"]:
        df[colonne] = _bruiter_casse(df[colonne], rng)

    # 4. Doublons exacts
    doublons = df.iloc[rng.choice(n, 25, replace=False)]
    df = pd.concat([df, doublons], ignore_index=True)
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)
    return df


def generer_jeu_brut(n=cfg.N_CLIENTS, seed=cfg.RANDOM_STATE):
    """Jeu de données brut, avec les défauts de qualité à corriger."""
    return injecter_defauts_qualite(generer_clients(n, seed), seed)


def sauvegarder(df, chemin=cfg.DATA_BRUT):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    # Format compatible Excel (FR) : séparateur point-virgule, virgule décimale, BOM UTF-8.
    df.to_csv(chemin, index=False, sep=";", decimal=",", encoding="utf-8-sig")
    return chemin


def main():
    df = generer_jeu_brut()
    chemin = sauvegarder(df)
    print(f"{len(df)} lignes enregistrées dans {chemin}")
    print(f"Taux de défaut : {df[cfg.CIBLE].mean():.1%}")
    print(f"Valeurs manquantes : {int(df.isna().sum().sum())}")
    print(f"Doublons : {int(df.duplicated().sum())}")


if __name__ == "__main__":
    main()
