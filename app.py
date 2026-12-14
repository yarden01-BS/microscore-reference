"""Lance l'interface graphique MicroScore.

Utilisation :
    python app.py

Si le message « Modèle introuvable » s'affiche dans l'application,
lancez d'abord : python run_pipeline.py
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.interface import lancer  # noqa: E402

if __name__ == "__main__":
    lancer()
