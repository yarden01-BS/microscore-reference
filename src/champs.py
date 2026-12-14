"""Description des champs d'un dossier de crédit.

Ce module est partagé par l'interface graphique et le mode console : il décrit
chaque champ (libellé, type, unité) et sait convertir une saisie texte en valeur.
"""
from src import config as cfg


def _champ(cle, type_, unite="", exemple=""):
    champ = {
        "cle": cle,
        "libelle": cfg.LIBELLES[cle],
        "type": type_,          # "int", "float", "pct" ou "choix"
        "unite": unite,
        "exemple": exemple,
    }
    if type_ == "choix":
        champ["options"] = cfg.CATEGORIES[cle]
    return champ


SECTIONS = [
    ("Profil du client", [
        _champ("age", "int", "ans", "ex. 35"),
        _champ("situation_matrimoniale", "choix"),
        _champ("nb_personnes_charge", "int", "", "ex. 3"),
        _champ("niveau_etude", "choix"),
        _champ("milieu", "choix"),
    ]),
    ("Activité et revenus", [
        _champ("activite", "choix"),
        _champ("revenu_mensuel", "float", "FCFA", "ex. 150000"),
        _champ("anciennete_activite", "float", "années", "ex. 4"),
        _champ("epargne", "float", "FCFA", "ex. 50000"),
        _champ("taux_endettement", "pct", "%", "ex. 20"),
    ]),
    ("Crédit demandé", [
        _champ("montant_credit", "float", "FCFA", "ex. 400000"),
        _champ("duree_credit", "int", "mois", "ex. 12"),
        _champ("objet_credit", "choix"),
        _champ("garantie", "choix"),
        _champ("groupe_solidaire", "choix"),
    ]),
    ("Historique avec l'institution", [
        _champ("anciennete_client", "int", "mois", "ex. 18"),
        _champ("nb_credits_anterieurs", "int", "", "ex. 2"),
        _champ("nb_retards_anterieurs", "int", "", "ex. 0"),
    ]),
]

CHAMPS = [champ for _, champs in SECTIONS for champ in champs]
CHAMPS_PAR_CLE = {champ["cle"]: champ for champ in CHAMPS}

# Valeurs au format du modèle (taux d'endettement entre 0 et 1)
EXEMPLES = {
    "Client sûr": {
        "age": 45, "situation_matrimoniale": "marié(e)", "nb_personnes_charge": 2,
        "niveau_etude": "secondaire", "milieu": "urbain", "activite": "commerce",
        "revenu_mensuel": 320000, "anciennete_activite": 10, "epargne": 400000,
        "taux_endettement": 0.10, "montant_credit": 400000, "duree_credit": 12,
        "objet_credit": "fonds de roulement", "garantie": "oui",
        "groupe_solidaire": "oui", "anciennete_client": 60,
        "nb_credits_anterieurs": 4, "nb_retards_anterieurs": 0,
    },
    "Client risqué": {
        "age": 24, "situation_matrimoniale": "célibataire", "nb_personnes_charge": 4,
        "niveau_etude": "primaire", "milieu": "rural", "activite": "agriculture",
        "revenu_mensuel": 90000, "anciennete_activite": 1, "epargne": 0,
        "taux_endettement": 0.55, "montant_credit": 600000, "duree_credit": 12,
        "objet_credit": "consommation", "garantie": "non",
        "groupe_solidaire": "non", "anciennete_client": 3,
        "nb_credits_anterieurs": 2, "nb_retards_anterieurs": 2,
    },
}


def convertir_saisie(champ, texte):
    """Convertit le texte saisi en valeur du bon type. Lève ValueError si invalide."""
    if champ["type"] == "choix":
        return str(texte)
    nettoye = (str(texte).strip().replace("\u202f", "").replace("\xa0", "")
               .replace(" ", "").replace(",", "."))
    if nettoye == "":
        raise ValueError("champ vide")
    try:
        valeur = float(nettoye)
    except ValueError:
        raise ValueError("nombre attendu") from None
    if champ["type"] == "int":
        if not valeur.is_integer():
            raise ValueError("nombre entier attendu")
        return int(valeur)
    if champ["type"] == "pct":
        return valeur / 100.0
    return valeur


def valeur_pour_saisie(champ, valeur):
    """Valeur du modèle -> texte à afficher dans le formulaire."""
    if champ["type"] == "choix":
        return str(valeur)
    if champ["type"] == "pct":
        return f"{valeur * 100:g}"
    return f"{valeur:g}"


def pourcentage(x, decimales=1):
    """0.123 -> '12,3 %' (format français)."""
    return f"{x * 100:.{decimales}f} %".replace(".", ",")


def formater_valeur(cle, valeur):
    """Valeur brute -> texte lisible pour l'affichage des facteurs."""
    if valeur is None:
        return "non renseigné"
    if isinstance(valeur, str):
        return valeur
    if cle in ("taux_endettement",):
        return pourcentage(valeur, 0)
    if cle.startswith("ratio_"):
        return f"{valeur:.2f}".replace(".", ",")
    champ = CHAMPS_PAR_CLE.get(cle)
    unite = champ["unite"] if champ else ""
    if float(valeur).is_integer():
        texte = f"{int(valeur):,}".replace(",", " ")
    else:
        texte = f"{valeur:.1f}".replace(".", ",")
    return f"{texte} {unite}".strip() if unite in ("FCFA", "ans", "mois", "années") else texte
