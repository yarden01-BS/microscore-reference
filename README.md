# MicroScore - Prédiction des défauts de remboursement

MicroScore estime le risque qu'un client d'une institution de microfinance ne rembourse pas
son crédit, à partir de ses caractéristiques (âge, revenu, activité, ancienneté, montant du
crédit, historique...). Le projet couvre toute la chaîne : données, nettoyage, trois
algorithmes de classification, évaluation, interprétation, et une application graphique.

> Les données sont **simulées** (les vraies données bancaires sont confidentielles). Montants en FCFA.

## Définition du défaut
Un crédit est en défaut lorsque le client n'a pas remboursé (`defaut = 1`). À préciser dans le
rapport (par exemple : retard de plus de 30 jours).

## Installation

Prérequis : Git, Python 3.10 ou plus récent, VS Code (extensions Python et Jupyter).

```bash
git clone https://github.com/yarden01-BS/microscore-reference.git
cd microscore-reference
python -m venv .venv
```

Activer l'environnement :

```bash
source .venv/bin/activate              # Mac / Linux
source .venv/Scripts/activate          # Windows, Git Bash
.\.venv\Scripts\Activate.ps1           # Windows, PowerShell
.venv\Scripts\activate.bat             # Windows, CMD
```

Puis :

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python verifier_installation.py      # doit afficher « Installation OK »
```

Sous Linux, si `tkinter` manque : `sudo apt install python3-tk`.

## Utilisation

```bash
python run_pipeline.py     # génère les données, entraîne et évalue les modèles (environ 10 s)
python app.py              # lance l'interface graphique
```

`run_pipeline.py` doit être lancé **une fois** avant `app.py` : il crée le modèle sauvegardé
(`models/microscore_modele.joblib`), les graphiques (`reports/figures/`) et le tableau de
comparaison (`reports/comparaison_modeles.csv`).

### Prédire plusieurs dossiers (onglet « Dossiers en lot »)

1. Choisir un fichier CSV (un dossier par ligne, les 18 colonnes du modèle ; une colonne
   d'identifiant comme `reference` est facultative et conservée).
2. Cliquer sur « Lancer les prédictions » : les résultats s'affichent dans l'application,
   classés du plus risqué au moins risqué, avec le nombre de dossiers par niveau de risque.
3. « Détail » ouvre un dossier dans l'onglet d'évaluation (verdict et facteurs).
4. « Enregistrer les résultats (CSV) » exporte un tableau ordonné : identifiant, niveau de
   risque, probabilité (en %), puis les 18 informations du dossier. Le fichier s'ouvre
   directement dans Excel en français (séparateur point-virgule).

Le fichier d'entrée peut venir d'Excel (point-virgule, virgule décimale) ou d'un export
classique (virgule, point décimal) : le format est détecté automatiquement. Les valeurs
vides ou aberrantes sont gérées (imputation).

### Autres modes de prédiction

```bash
python -m src.predire                    # saisie guidée d'un dossier dans la console
python -m src.predire mes_dossiers.csv   # crée mes_dossiers_predictions.csv à côté du fichier
```

## Notebooks (à exécuter dans l'ordre)

| Notebook | Contenu |
|---|---|
| `01_exploration.ipynb` | Structure, valeurs manquantes, doublons, aberrations, déséquilibre de la cible |
| `02_facteurs_influence.ipynb` | Facteurs qui influencent le remboursement, tests statistiques |
| `03_nettoyage_preparation.ipynb` | Nettoyage, séparation apprentissage/test, imputation, encodage |
| `04_modelisation_evaluation.ipynb` | Trois modèles, comparaison, interprétation, sauvegarde |

Dans VS Code, choisir le noyau `.venv` (bouton « Select Kernel »). Avant de commiter un
notebook : « Restart & Clear All Outputs ».

## Structure

```
microscore-reference/
├── app.py                      lance l'interface graphique
├── run_pipeline.py             exécute toute la chaîne
├── verifier_installation.py    contrôle l'environnement
├── requirements.txt
├── notebooks/                  analyses (01 à 04)
├── src/
│   ├── config.py               chemins, colonnes, bornes, libellés (contrat de données)
│   ├── generer_donnees.py      jeu de données simulé
│   ├── nettoyage.py            doublons, aberrations, casse
│   ├── preprocessing.py        variables dérivées, séparation, pipeline
│   ├── modeles.py              régression logistique, KNN, arbre, optimisation, seuil
│   ├── evaluation.py           métriques et tableau comparatif
│   ├── graphiques.py           matrices de confusion, ROC, seuils
│   ├── interpretation.py       coefficients, importances, arbre, facteurs d'un client
│   ├── entrainement.py         enchaînement complet et sauvegarde
│   ├── predire.py              programme de prédiction (console et fichiers)
│   ├── champs.py               champs du formulaire, exemples, conversions
│   └── interface.py            interface CustomTkinter
├── data/raw  data/processed    données brutes et nettoyées
├── models/                     modèle sauvegardé
└── reports/                    comparaison des modèles et figures
```

## Choix méthodologiques

- **Pas de fuite de données :** la séparation apprentissage/test se fait avant l'imputation et la
  standardisation, qui sont apprises dans un `Pipeline` sur le seul jeu d'apprentissage.
- **Variables connues avant l'octroi du crédit uniquement** (aucune information postérieure).
- **Classes déséquilibrées (environ 18 % de défauts) :** l'accuracy est trompeuse (la baseline
  atteint plus de 80 % sans détecter aucun défaut). On suit l'AUC-ROC, le rappel et le F1.
- **Probabilités conservées telles quelles** (pas de `class_weight`) : le seuil de décision est
  réglé par validation croisée en maximisant le F1 sur la classe défaut.
- **Choix du modèle** sur la validation croisée, puis évaluation sur le jeu de test.
- **Niveaux de risque :** élevé si la probabilité dépasse le seuil du modèle, modéré au-dessus de
  la moitié du seuil, faible sinon.
- **Explication d'un client :** contribution de chaque variable (régression logistique) par rapport
  au client moyen.

## Limites

- Données simulées : les modèles retrouvent en partie la règle qui a servi à les générer, les
  scores ne se transposent pas tels quels à des données réelles.
- Biais de sélection : en réel, on ne connaît le remboursement que des clients à qui un crédit a
  été accordé.
- Équité : la situation matrimoniale, le niveau d'études ou l'âge peuvent introduire des
  discriminations dans une décision de crédit ; leur usage doit être discuté.
- L'outil aide à la décision, il ne remplace pas l'analyse de l'agent de crédit.
