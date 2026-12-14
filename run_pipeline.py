"""Exécute tout le projet MicroScore d'un coup :
génération des données, nettoyage, entraînement des 3 modèles, évaluation,
graphiques et sauvegarde du modèle retenu.

Utilisation :
    python run_pipeline.py
"""
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : les graphiques sont enregistrés en fichiers
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.entrainement import lancer_entrainement  # noqa: E402

if __name__ == "__main__":
    lancer_entrainement()
    print("\nTerminé. Lancez l'interface avec : python app.py")
