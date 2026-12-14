"""Interface graphique MicroScore (CustomTkinter).

Trois onglets :
    1. Évaluer un dossier   : formulaire + verdict (risque faible / modéré / élevé)
    2. Performances         : comparaison des modèles et graphiques d'évaluation
    3. Dossiers en lot      : prédictions pour un fichier CSV complet

Lancement : python app.py
"""
import json
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import pandas as pd
from PIL import Image

from src import config as cfg
from src import predire
from src.champs import (CHAMPS, EXEMPLES, SECTIONS, convertir_saisie, pourcentage,
                        valeur_pour_saisie)

# Palette : bleu-vert profond pour l'identité, trois couleurs réservées au verdict.
# Chaque couleur est un couple (mode clair, mode sombre).
COULEURS = {
    "fond": ("#EDF1F4", "#121C25"),
    "carte": ("#FFFFFF", "#1B2835"),
    "bord": ("#D5DDE3", "#2B3B49"),
    "entete": ("#0F4C5C", "#0C3440"),
    "primaire": ("#0F4C5C", "#35AFA8"),
    "primaire_survol": ("#0B3A47", "#2A918B"),
    "texte": ("#15222D", "#E8EEF3"),
    "texte_doux": ("#5A6A77", "#9DB0BF"),
}
COULEUR_NIVEAU = {"faible": "#2E8B57", "modéré": "#D98E04", "élevé": "#C0392B"}
GRIS_ATTENTE = "#7B8B98"
ROUGE_ERREUR = "#C0392B"

ONGLET_EVALUATION = "Évaluer un dossier"
ONGLET_PERFORMANCES = "Performances du modèle"
ONGLET_LOT = "Dossiers en lot"


def police(taille, gras=False):
    return ctk.CTkFont(size=taille, weight="bold" if gras else "normal")


class MicroScoreApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{cfg.NOM_PROJET} - Aide à la décision de crédit")
        self.geometry("1240x800")
        self.minsize(1060, 720)
        self.configure(fg_color=COULEURS["fond"])

        self.bundle = None
        self.erreur_modele = None
        try:
            self.bundle = predire.charger_modele()
        except Exception as erreur:  # modèle absent ou illisible
            self.erreur_modele = str(erreur)

        self.entrees = {}       # clé du champ -> objet qui possède .get()
        self.fichier_lot = None
        self._images = []       # garde une référence aux images affichées

        self._construire_entete()
        self._construire_corps()
        self.reinitialiser()
        self.bind("<Return>", lambda _evenement: self.evaluer_dossier())

    # ------------------------------------------------------------------ cadre
    def _construire_entete(self):
        entete = ctk.CTkFrame(self, fg_color=COULEURS["entete"], corner_radius=0, height=78)
        entete.pack(fill="x")
        entete.pack_propagate(False)

        titres = ctk.CTkFrame(entete, fg_color="transparent")
        titres.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(titres, text=cfg.NOM_PROJET, font=police(28, True),
                     text_color="white").pack(anchor="w")
        ctk.CTkLabel(titres, text="Évaluation du risque de défaut de remboursement",
                     font=police(13), text_color="#BFD8DC").pack(anchor="w")

        self.choix_apparence = ctk.CTkSegmentedButton(
            entete, values=["Clair", "Sombre"], command=self._changer_apparence,
            selected_color="#2A918B", selected_hover_color="#237A75")
        self.choix_apparence.pack(side="right", padx=24)
        self.choix_apparence.set("Clair")

    def _changer_apparence(self, valeur):
        ctk.set_appearance_mode("dark" if valeur == "Sombre" else "light")

    def _construire_corps(self):
        corps = ctk.CTkFrame(self, fg_color="transparent")
        corps.pack(fill="both", expand=True, padx=20, pady=(12, 16))

        if self.erreur_modele:
            bandeau = ctk.CTkFrame(corps, fg_color=ROUGE_ERREUR, corner_radius=8)
            bandeau.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(bandeau, text=self.erreur_modele, text_color="white",
                         font=police(13), anchor="w", justify="left",
                         wraplength=1100).pack(fill="x", padx=14, pady=8)

        # Onglets : texte blanc sur fond moyen (sélectionné = plus foncé / plus saturé).
        self.onglets = ctk.CTkTabview(
            corps, fg_color=COULEURS["fond"],
            segmented_button_fg_color=("#C9D4DB", "#26384A"),
            segmented_button_selected_color=("#0F4C5C", "#1F7A8C"),
            segmented_button_selected_hover_color=("#0B3A47", "#2A8FA3"),
            segmented_button_unselected_color=("#5F7C88", "#34495A"),
            segmented_button_unselected_hover_color=("#4D6874", "#415B6E"),
            text_color="#FFFFFF")
        self.onglets.pack(fill="both", expand=True)
        for nom in (ONGLET_EVALUATION, ONGLET_PERFORMANCES, ONGLET_LOT):
            self.onglets.add(nom)

        self._onglet_evaluation(self.onglets.tab(ONGLET_EVALUATION))
        self._onglet_performances(self.onglets.tab(ONGLET_PERFORMANCES))
        self._onglet_lot(self.onglets.tab(ONGLET_LOT))

    # ------------------------------------------------------------ onglet 1
    def _onglet_evaluation(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=0)
        tab.grid_rowconfigure(0, weight=1)

        gauche = ctk.CTkFrame(tab, fg_color="transparent")
        gauche.grid(row=0, column=0, sticky="nsew")
        gauche.grid_columnconfigure(0, weight=1)
        gauche.grid_rowconfigure(0, weight=1)

        formulaire = ctk.CTkScrollableFrame(gauche, fg_color="transparent")
        formulaire.grid(row=0, column=0, sticky="nsew")
        for titre, champs in SECTIONS:
            self._carte_section(formulaire, titre, champs)

        barre = ctk.CTkFrame(gauche, fg_color="transparent")
        barre.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        ctk.CTkButton(
            barre, text="Évaluer le dossier", height=42, width=190, font=police(14, True),
            fg_color=COULEURS["primaire"], hover_color=COULEURS["primaire_survol"],
            text_color=("#FFFFFF", "#0C1720"), command=self.evaluer_dossier,
        ).pack(side="left", padx=(0, 10))
        for texte, commande in [
            ("Réinitialiser", self.reinitialiser),
            ("Exemple : client sûr", lambda: self.remplir_exemple("Client sûr")),
            ("Exemple : client risqué", lambda: self.remplir_exemple("Client risqué")),
        ]:
            ctk.CTkButton(
                barre, text=texte, height=42, font=police(13), fg_color="transparent",
                border_width=1, border_color=COULEURS["primaire"],
                text_color=COULEURS["primaire"], hover_color=COULEURS["bord"],
                command=commande,
            ).pack(side="left", padx=(0, 8))

        self._construire_resultat(tab)

    def _carte_section(self, parent, titre, champs):
        carte = ctk.CTkFrame(parent, fg_color=COULEURS["carte"], corner_radius=12,
                             border_width=1, border_color=COULEURS["bord"])
        carte.pack(fill="x", padx=(0, 12), pady=(0, 12))
        ctk.CTkLabel(carte, text=titre, font=police(15, True),
                     text_color=COULEURS["primaire"]).pack(anchor="w", padx=16, pady=(12, 4))
        for champ in champs:
            self._ligne_champ(carte, champ)
        ctk.CTkFrame(carte, fg_color="transparent", height=6).pack()

    def _ligne_champ(self, parent, champ):
        ligne = ctk.CTkFrame(parent, fg_color="transparent")
        ligne.pack(fill="x", padx=16, pady=3)
        ligne.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(ligne, text=champ["libelle"], anchor="w", font=police(13),
                     text_color=COULEURS["texte"]).grid(row=0, column=0, sticky="w")

        if champ["type"] == "choix":
            variable = ctk.StringVar(value=champ["options"][0])
            ctk.CTkOptionMenu(
                ligne, values=champ["options"], variable=variable, width=200,
                fg_color=COULEURS["primaire"], button_color=COULEURS["primaire_survol"],
                button_hover_color=COULEURS["primaire_survol"],
                text_color=("#FFFFFF", "#0C1720"),
            ).grid(row=0, column=1, padx=(8, 0))
            self.entrees[champ["cle"]] = variable
        else:
            entree = ctk.CTkEntry(ligne, width=200, placeholder_text=champ["exemple"])
            entree.grid(row=0, column=1, padx=(8, 0))
            self.entrees[champ["cle"]] = entree

        ctk.CTkLabel(ligne, text=champ["unite"], width=56, anchor="w", font=police(12),
                     text_color=COULEURS["texte_doux"]).grid(row=0, column=2, padx=(6, 0))

    def _construire_resultat(self, tab):
        carte = ctk.CTkFrame(tab, width=420, fg_color=COULEURS["carte"], corner_radius=14,
                             border_width=1, border_color=COULEURS["bord"])
        carte.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        carte.pack_propagate(False)

        ctk.CTkLabel(carte, text="Résultat de l'évaluation", font=police(15, True),
                     text_color=COULEURS["primaire"]).pack(anchor="w", padx=18, pady=(14, 8))

        # Le verdict est l'élément le plus visible de l'écran : un bloc coloré.
        self.panneau = ctk.CTkFrame(carte, fg_color=GRIS_ATTENTE, corner_radius=12)
        self.panneau.pack(fill="x", padx=18)
        self.lbl_niveau = ctk.CTkLabel(self.panneau, text="", font=police(30, True),
                                       text_color="white", anchor="w")
        self.lbl_niveau.pack(fill="x", padx=18, pady=(16, 0))
        self.lbl_proba = ctk.CTkLabel(self.panneau, text="", font=police(14),
                                      text_color="white", anchor="w")
        self.lbl_proba.pack(fill="x", padx=18, pady=(0, 16))

        self.barre = ctk.CTkProgressBar(carte, height=12, corner_radius=6,
                                        progress_color=GRIS_ATTENTE)
        self.barre.pack(fill="x", padx=18, pady=(16, 2))
        self.barre.set(0)
        self.lbl_seuil = ctk.CTkLabel(carte, text="", font=police(12), anchor="w",
                                      text_color=COULEURS["texte_doux"])
        self.lbl_seuil.pack(fill="x", padx=18)

        self.lbl_message = ctk.CTkLabel(carte, text="", font=police(13), anchor="w",
                                        justify="left", wraplength=370,
                                        text_color=COULEURS["texte"])
        self.lbl_message.pack(fill="x", padx=18, pady=(14, 8))

        ctk.CTkLabel(carte, text="Facteurs qui augmentent le risque", font=police(13, True),
                     anchor="w", text_color=COULEUR_NIVEAU["élevé"]).pack(fill="x", padx=18)
        self.lbl_hausse = ctk.CTkLabel(carte, text="", font=police(13), anchor="w",
                                       justify="left", wraplength=370,
                                       text_color=COULEURS["texte"])
        self.lbl_hausse.pack(fill="x", padx=18, pady=(2, 10))

        ctk.CTkLabel(carte, text="Facteurs qui réduisent le risque", font=police(13, True),
                     anchor="w", text_color=COULEUR_NIVEAU["faible"]).pack(fill="x", padx=18)
        self.lbl_baisse = ctk.CTkLabel(carte, text="", font=police(13), anchor="w",
                                       justify="left", wraplength=370,
                                       text_color=COULEURS["texte"])
        self.lbl_baisse.pack(fill="x", padx=18, pady=(2, 10))

        self.lbl_note = ctk.CTkLabel(
            carte, text="Outil d'aide à la décision : il ne remplace pas l'analyse de l'agent "
                        "de crédit. Données d'entraînement simulées.",
            font=police(11), anchor="w", justify="left", wraplength=370,
            text_color=COULEURS["texte_doux"])
        self.lbl_note.pack(fill="x", padx=18, pady=(4, 12), side="bottom")

    # ------------------------------------------------------------ actions
    def _lire(self, cle):
        return self.entrees[cle].get()

    def _ecrire(self, champ, valeur):
        objet = self.entrees[champ["cle"]]
        texte = valeur_pour_saisie(champ, valeur)
        if champ["type"] == "choix":
            objet.set(texte)
        else:
            objet.delete(0, "end")
            objet.insert(0, texte)

    def reinitialiser(self):
        for champ in CHAMPS:
            objet = self.entrees[champ["cle"]]
            if champ["type"] == "choix":
                objet.set(champ["options"][0])
            else:
                objet.delete(0, "end")
        self._afficher_attente()

    def remplir_exemple(self, nom):
        for champ in CHAMPS:
            self._ecrire(champ, EXEMPLES[nom][champ["cle"]])
        self.evaluer_dossier()

    def _afficher_attente(self):
        self.panneau.configure(fg_color=GRIS_ATTENTE)
        self.lbl_niveau.configure(text="En attente")
        self.lbl_proba.configure(text="Aucun dossier évalué")
        self.barre.configure(progress_color=GRIS_ATTENTE)
        self.barre.set(0)
        self.lbl_seuil.configure(text="")
        self.lbl_message.configure(
            text="Renseignez le dossier à gauche, puis cliquez sur « Évaluer le dossier ».",
            text_color=COULEURS["texte"])
        self.lbl_hausse.configure(text="-")
        self.lbl_baisse.configure(text="-")

    def _afficher_erreurs(self, erreurs):
        self.panneau.configure(fg_color=GRIS_ATTENTE)
        self.lbl_niveau.configure(text="Dossier incomplet")
        self.lbl_proba.configure(text="Corrigez les champs ci-dessous")
        self.barre.set(0)
        self.lbl_seuil.configure(text="")
        self.lbl_message.configure(text="\n".join(erreurs), text_color=ROUGE_ERREUR)
        self.lbl_hausse.configure(text="-")
        self.lbl_baisse.configure(text="-")

    def _afficher_resultat(self, resultat):
        couleur = COULEUR_NIVEAU[resultat["niveau"]]
        self.panneau.configure(fg_color=couleur)
        self.lbl_niveau.configure(text=f"Risque {resultat['niveau']}")
        self.lbl_proba.configure(
            text=f"Probabilité de défaut estimée : {pourcentage(resultat['probabilite'])}")
        self.barre.configure(progress_color=couleur)
        self.barre.set(min(max(resultat["probabilite"], 0.0), 1.0))
        self.lbl_seuil.configure(
            text=f"Seuil d'alerte du modèle ({resultat['modele']}) : "
                 f"{pourcentage(resultat['seuil'])}")
        self.lbl_message.configure(text=resultat["message"], text_color=COULEURS["texte"])
        self.lbl_hausse.configure(text=self._texte_facteurs(resultat["facteurs_hausse"], "▲"))
        self.lbl_baisse.configure(text=self._texte_facteurs(resultat["facteurs_baisse"], "▼"))

    @staticmethod
    def _texte_facteurs(facteurs, symbole):
        if not facteurs:
            return "Aucun facteur marquant"
        return "\n".join(f"{symbole} {f['libelle']} : {f['valeur_txt']}" for f in facteurs)

    def evaluer_dossier(self):
        if self.bundle is None:
            self._afficher_erreurs([self.erreur_modele or "Modèle indisponible."])
            return
        infos, erreurs = {}, []
        for champ in CHAMPS:
            try:
                infos[champ["cle"]] = convertir_saisie(champ, self._lire(champ["cle"]))
            except ValueError as erreur:
                erreurs.append(f"{champ['libelle']} : {erreur}")
        if erreurs:
            self._afficher_erreurs(erreurs)
            return
        try:
            resultat = predire.predire_client(infos, self.bundle)
        except ValueError as erreur:
            self._afficher_erreurs(str(erreur).split("\n"))
            return
        self._afficher_resultat(resultat)

    # ------------------------------------------------------------ onglet 2
    def _onglet_performances(self, tab):
        zone = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        zone.pack(fill="both", expand=True)

        if not cfg.FICHIER_COMPARAISON.exists():
            ctk.CTkLabel(zone, text="Aucune performance disponible. "
                                    "Lancez d'abord : python run_pipeline.py",
                         font=police(14), text_color=COULEURS["texte"]).pack(pady=30)
            return

        comparaison = pd.read_csv(cfg.FICHIER_COMPARAISON, index_col=0, encoding="utf-8")
        retenu = ""
        if cfg.FICHIER_METRIQUES.exists():
            with open(cfg.FICHIER_METRIQUES, encoding="utf-8") as f:
                retenu = json.load(f).get("modele_retenu", "")

        carte = ctk.CTkFrame(zone, fg_color=COULEURS["carte"], corner_radius=12,
                             border_width=1, border_color=COULEURS["bord"])
        carte.pack(fill="x", padx=(0, 12), pady=(0, 12))
        ctk.CTkLabel(carte, text="Comparaison des modèles", font=police(15, True),
                     text_color=COULEURS["primaire"]).pack(anchor="w", padx=16, pady=(12, 6))

        tableau = ctk.CTkFrame(carte, fg_color="transparent")
        tableau.pack(fill="x", padx=16, pady=(0, 10))
        colonnes = [("auc_cv", "AUC (val. croisée)"), ("seuil", "Seuil"),
                    ("precision", "Précision"), ("rappel", "Rappel"),
                    ("f1", "F1"), ("auc_roc", "AUC (test)")]
        for j, titre in enumerate(["Modèle"] + [t for _, t in colonnes]):
            tableau.grid_columnconfigure(j, weight=1)
            ctk.CTkLabel(tableau, text=titre, font=police(12, True), anchor="w",
                         text_color=COULEURS["texte_doux"]).grid(row=0, column=j, sticky="w",
                                                                  padx=6, pady=4)
        for i, (nom, ligne) in enumerate(comparaison.iterrows(), start=1):
            est_retenu = nom == retenu
            style = dict(font=police(13, est_retenu), anchor="w",
                         text_color=COULEURS["primaire"] if est_retenu else COULEURS["texte"])
            ctk.CTkLabel(tableau, text=nom + ("  (retenu)" if est_retenu else ""),
                         **style).grid(row=i, column=0, sticky="w", padx=6, pady=3)
            for j, (cle, _) in enumerate(colonnes, start=1):
                ctk.CTkLabel(tableau, text=f"{ligne[cle]:.3f}".replace(".", ","),
                             **style).grid(row=i, column=j, sticky="w", padx=6, pady=3)

        ctk.CTkLabel(
            carte, font=police(12), anchor="w", justify="left", wraplength=980,
            text_color=COULEURS["texte_doux"],
            text="Le modèle retenu est choisi sur la validation croisée (jeu d'apprentissage), "
                 "puis évalué sur le jeu de test. Le seuil de décision maximise le F1 sur la "
                 "classe « défaut ». Les données sont simulées : ces scores ne se transposent "
                 "pas tels quels à des données réelles.",
        ).pack(fill="x", padx=16, pady=(0, 12))

        self._carte_image(zone, "Courbes ROC (jeu de test)", "courbes_roc.png", 460)
        self._carte_image(zone, "Matrices de confusion (jeu de test)",
                          "matrices_confusion.png", 900)
        self._carte_image(zone, "Variables les plus influentes (régression logistique)",
                          "coefficients_regression_logistique.png", 560)

    def _carte_image(self, parent, titre, fichier, largeur):
        chemin = cfg.DOSSIER_FIGURES / fichier
        if not chemin.exists():
            return
        carte = ctk.CTkFrame(parent, fg_color=COULEURS["carte"], corner_radius=12,
                             border_width=1, border_color=COULEURS["bord"])
        carte.pack(fill="x", padx=(0, 12), pady=(0, 12))
        ctk.CTkLabel(carte, text=titre, font=police(15, True),
                     text_color=COULEURS["primaire"]).pack(anchor="w", padx=16, pady=(12, 6))
        image = Image.open(chemin).convert("RGB")
        taille = (largeur, int(largeur * image.height / image.width))
        image_ctk = ctk.CTkImage(light_image=image, dark_image=image, size=taille)
        self._images.append(image_ctk)
        ctk.CTkLabel(carte, text="", image=image_ctk).pack(padx=16, pady=(0, 14))

    # ------------------------------------------------------------ onglet 3
    def _onglet_lot(self, tab):
        carte = ctk.CTkFrame(tab, fg_color=COULEURS["carte"], corner_radius=12,
                             border_width=1, border_color=COULEURS["bord"])
        carte.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(carte, text="Évaluer plusieurs dossiers à la fois", font=police(15, True),
                     text_color=COULEURS["primaire"]).pack(anchor="w", padx=16, pady=(12, 4))
        ctk.CTkLabel(
            carte, font=police(13), anchor="w", justify="left", wraplength=1000,
            text_color=COULEURS["texte"],
            text="Choisissez un fichier CSV contenant un dossier par ligne. Colonnes attendues : "
                 + ", ".join(cfg.COLONNES_BRUTES)
                 + ". Le programme crée un nouveau fichier « nom_predictions.csv » avec la "
                   "probabilité de défaut et le niveau de risque de chaque dossier.",
        ).pack(fill="x", padx=16, pady=(0, 10))

        ligne = ctk.CTkFrame(carte, fg_color="transparent")
        ligne.pack(fill="x", padx=16, pady=(0, 10))
        ctk.CTkButton(
            ligne, text="Choisir un fichier CSV…", height=38, font=police(13),
            fg_color="transparent", border_width=1, border_color=COULEURS["primaire"],
            text_color=COULEURS["primaire"], hover_color=COULEURS["bord"],
            command=self.choisir_fichier,
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            ligne, text="Lancer les prédictions", height=38, font=police(13, True),
            fg_color=COULEURS["primaire"], hover_color=COULEURS["primaire_survol"],
            text_color=("#FFFFFF", "#0C1720"), command=self.lancer_lot,
        ).pack(side="left")
        self.lbl_fichier = ctk.CTkLabel(carte, text="Aucun fichier choisi", font=police(13),
                                        anchor="w", text_color=COULEURS["texte_doux"])
        self.lbl_fichier.pack(fill="x", padx=16)
        self.lbl_lot = ctk.CTkLabel(carte, text="", font=police(13), anchor="w",
                                    justify="left", wraplength=1000,
                                    text_color=COULEURS["texte"])
        self.lbl_lot.pack(fill="x", padx=16, pady=(8, 14))

    def choisir_fichier(self):
        chemin = filedialog.askopenfilename(
            title="Choisir un fichier CSV", filetypes=[("Fichiers CSV", "*.csv")])
        if chemin:
            self.fichier_lot = chemin
            self.lbl_fichier.configure(text=Path(chemin).name)
            self.lbl_lot.configure(text="")

    def lancer_lot(self):
        if self.bundle is None:
            self.lbl_lot.configure(text=self.erreur_modele or "Modèle indisponible.",
                                   text_color=ROUGE_ERREUR)
            return
        if not self.fichier_lot:
            self.lbl_lot.configure(text="Choisissez d'abord un fichier CSV.",
                                   text_color=ROUGE_ERREUR)
            return
        try:
            chemin, repartition = predire.predire_fichier(self.fichier_lot, bundle=self.bundle)
        except Exception as erreur:
            self.lbl_lot.configure(text=f"Échec : {erreur}", text_color=ROUGE_ERREUR)
            messagebox.showerror("Erreur", str(erreur))
            return
        total = sum(repartition.values())
        detail = ", ".join(f"{repartition.get(n, 0)} {n}" for n in ("élevé", "modéré", "faible"))
        self.lbl_lot.configure(
            text=f"{total} dossiers évalués (risque : {detail}).\nFichier enregistré : {chemin}",
            text_color=COULEURS["texte"])


def lancer():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    MicroScoreApp().mainloop()
