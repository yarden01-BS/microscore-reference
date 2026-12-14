"""Vérifie que l'environnement est prêt pour le projet MicroScore."""
import sys

BIBLIOTHEQUES = ["pandas", "numpy", "sklearn", "matplotlib", "seaborn",
                 "scipy", "joblib", "customtkinter", "PIL", "tkinter"]

print(f"Python {sys.version.split()[0]}")
manquantes = []
for nom in BIBLIOTHEQUES:
    try:
        module = __import__(nom)
        print(f"  {nom} {getattr(module, '__version__', '')}")
    except ImportError:
        manquantes.append(nom)
        print(f"  {nom} MANQUANT")

if sys.prefix == sys.base_prefix:
    print("Attention : l'environnement virtuel (.venv) n'est pas activé.")
if "tkinter" in manquantes:
    print("tkinter manquant : sous Linux, installer avec « sudo apt install python3-tk ».")
if manquantes:
    print("Installation incomplète. Relancer : python -m pip install -r requirements.txt")
else:
    print("Installation OK")
