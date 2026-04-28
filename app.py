from flask import Flask, render_template, request, redirect, url_for, flash
import pandas as pd
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import base64
from io import BytesIO

app = Flask(__name__)
app.secret_key = "nutristat_secret_2024"   # nécessaire pour flash()

FICHIER_CSV = "donnees.csv"

# ─────────────────────────────────────────
# DONNÉES DE DÉMONSTRATION
# ─────────────────────────────────────────
DEMO_DATA = [
    {"Age": 23, "Sexe": "homme", "Taille_cm": 1.78, "Poids_kg": 72,  "Seances_sport": 3, "Sommeil_h": 7, "Repas_jour": 3, "Fruits_legumes": 4},
    {"Age": 31, "Sexe": "femme", "Taille_cm": 1.65, "Poids_kg": 58,  "Seances_sport": 5, "Sommeil_h": 8, "Repas_jour": 3, "Fruits_legumes": 6},
    {"Age": 19, "Sexe": "homme", "Taille_cm": 1.82, "Poids_kg": 80,  "Seances_sport": 6, "Sommeil_h": 6, "Repas_jour": 4, "Fruits_legumes": 2},
    {"Age": 45, "Sexe": "femme", "Taille_cm": 1.60, "Poids_kg": 65,  "Seances_sport": 2, "Sommeil_h": 7, "Repas_jour": 3, "Fruits_legumes": 5},
    {"Age": 28, "Sexe": "homme", "Taille_cm": 1.75, "Poids_kg": 85,  "Seances_sport": 4, "Sommeil_h": 8, "Repas_jour": 3, "Fruits_legumes": 3},
    {"Age": 36, "Sexe": "femme", "Taille_cm": 1.68, "Poids_kg": 62,  "Seances_sport": 3, "Sommeil_h": 9, "Repas_jour": 4, "Fruits_legumes": 7},
    {"Age": 22, "Sexe": "femme", "Taille_cm": 1.62, "Poids_kg": 54,  "Seances_sport": 1, "Sommeil_h": 6, "Repas_jour": 2, "Fruits_legumes": 1},
    {"Age": 50, "Sexe": "homme", "Taille_cm": 1.70, "Poids_kg": 90,  "Seances_sport": 1, "Sommeil_h": 7, "Repas_jour": 3, "Fruits_legumes": 4},
    {"Age": 27, "Sexe": "autre", "Taille_cm": 1.73, "Poids_kg": 68,  "Seances_sport": 4, "Sommeil_h": 8, "Repas_jour": 3, "Fruits_legumes": 5},
    {"Age": 33, "Sexe": "femme", "Taille_cm": 1.67, "Poids_kg": 60,  "Seances_sport": 2, "Sommeil_h": 7, "Repas_jour": 4, "Fruits_legumes": 6},
    {"Age": 41, "Sexe": "homme", "Taille_cm": 1.80, "Poids_kg": 95,  "Seances_sport": 0, "Sommeil_h": 6, "Repas_jour": 3, "Fruits_legumes": 2},
    {"Age": 25, "Sexe": "femme", "Taille_cm": 1.58, "Poids_kg": 50,  "Seances_sport": 5, "Sommeil_h": 8, "Repas_jour": 3, "Fruits_legumes": 8},
    {"Age": 38, "Sexe": "homme", "Taille_cm": 1.76, "Poids_kg": 78,  "Seances_sport": 3, "Sommeil_h": 7, "Repas_jour": 4, "Fruits_legumes": 3},
    {"Age": 29, "Sexe": "femme", "Taille_cm": 1.63, "Poids_kg": 56,  "Seances_sport": 4, "Sommeil_h": 9, "Repas_jour": 3, "Fruits_legumes": 5},
    {"Age": 55, "Sexe": "homme", "Taille_cm": 1.72, "Poids_kg": 88,  "Seances_sport": 2, "Sommeil_h": 7, "Repas_jour": 3, "Fruits_legumes": 4},
]

def initialiser_demo():
    if not os.path.exists(FICHIER_CSV) or os.path.getsize(FICHIER_CSV) == 0:
        df = pd.DataFrame(DEMO_DATA)
        df["IMC"] = round(df["Poids_kg"] / (df["Taille_cm"] ** 2), 2)
        df.to_csv(FICHIER_CSV, index=False)

initialiser_demo()


# ─────────────────────────────────────────
# UTILITAIRE — Figure → base64
# ─────────────────────────────────────────
def fig_to_base64(fig):
    buf = BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=130,
                facecolor='none', transparent=True)
    buf.seek(0)
    img = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img


# ─────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────
@app.route("/")
def index():
    return redirect(url_for("analyse"))


@app.route("/formulaire")
def formulaire():
    # Récupère le message flash s'il y en a un (doublon détecté)
    return render_template("index.html")


@app.route("/enregistrer", methods=["POST"])
def enregistrer():

    # 1. Récupérer les données du formulaire
    donnee = {
        "Age"           : request.form.get("age"),
        "Sexe"          : request.form.get("sexe"),
        "Taille_cm"     : request.form.get("taille"),
        "Poids_kg"      : request.form.get("poids"),
        "Seances_sport" : request.form.get("seances"),
        "Sommeil_h"     : request.form.get("sommeil"),
        "Repas_jour"    : request.form.get("repas"),
        "Fruits_legumes": request.form.get("fruits"),
    }

    # 2. Calcul IMC
    try:
        taille = float(donnee["Taille_cm"])
        poids  = float(donnee["Poids_kg"])
        donnee["IMC"] = round(poids / (taille ** 2), 2)
    except:
        donnee["IMC"] = None

    # ─────────────────────────────────────────
    #    On compare les colonnes clés (sans IMC qui est calculé)
    #    Si une ligne identique existe déjà → on refuse l'enregistrement
    # ─────────────────────────────────────────
    colonnes_cles = ["Age", "Sexe", "Taille_cm", "Poids_kg",
                     "Seances_sport", "Sommeil_h", "Repas_jour", "Fruits_legumes"]

    if os.path.exists(FICHIER_CSV) and os.path.getsize(FICHIER_CSV) > 0:
        df = pd.read_csv(FICHIER_CSV)

        # Convertir les colonnes numériques pour pouvoir comparer
        est_doublon = False
        for _, ligne in df.iterrows():
            doublon = True
            for col in colonnes_cles:
                val_csv      = str(ligne.get(col, "")).strip()
                val_formulaire = str(donnee.get(col, "")).strip()
                # Comparaison numérique si possible
                try:
                    if round(float(val_csv), 2) != round(float(val_formulaire), 2):
                        doublon = False
                        break
                except:
                    if val_csv.lower() != val_formulaire.lower():
                        doublon = False
                        break
            if doublon:
                est_doublon = True
                break

        if est_doublon:
            #  Doublon détecté → on renvoie vers le formulaire avec un message
            flash(" Ces données ont déjà été enregistrées.")
            return redirect(url_for("formulaire"))

        # Pas de doublon → on ajoute la ligne
        df = pd.concat([df, pd.DataFrame([donnee])], ignore_index=True)
    else:
        df = pd.DataFrame([donnee])

    df.to_csv(FICHIER_CSV, index=False)

    # 4. Redirection vers le dashboard
    return redirect(url_for("analyse"))


# ─────────────────────────────────────────
# ANALYSE / DASHBOARD
# ─────────────────────────────────────────
@app.route("/analyse")
def analyse():
    if not os.path.exists(FICHIER_CSV):
        return render_template("analyse.html", erreur=True, stats=[], graphiques={}, total=0)

    df= pd.read_csv(FICHIER_CSV)
    total = len(df)

    variables = {
        "Age"           : "Âge (ans)",
        "Taille_cm"     : "Taille (cm)",
        "Poids_kg"      : "Poids (kg)",
        "IMC"           : "IMC",
        "Seances_sport" : "Séances sport/sem",
        "Sommeil_h"     : "Sommeil (h/jour)",
        "Repas_jour"    : "Repas/jour",
        "Fruits_legumes": "Fruits & légumes/jour"
    }

    stats = []
    for col, label in variables.items():
        if col in df.columns:
            serie = pd.to_numeric(df[col], errors='coerce').dropna()
            if len(serie) > 0:
                stats.append({
                    "variable"  : label,
                    "n"         : len(serie),
                    "moyenne"   : round(serie.mean(), 2),
                    "mediane"   : round(serie.median(), 2),
                    "variance"  : round(serie.var(), 2),
                    "ecart_type": round(serie.std(), 2),
                    "min"       : round(serie.min(), 2),
                    "max"       : round(serie.max(), 2),
                })

    PALETTE    = ['#6c5ce7', '#0984e3', '#00b894', '#fd9644', '#e17055', '#a29bfe', '#74b9ff']
    PIE_COLORS = ['#6c5ce7', '#0984e3', '#00b894', '#fd9644', '#e17055', '#fdcb6e', '#a29bfe']

    def style_ax(ax):
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#e4e8f0')
        ax.spines['bottom'].set_color('#e4e8f0')
        ax.tick_params(colors='#8892a4', labelsize=9)
        ax.set_facecolor('none')
        ax.yaxis.label.set_color('#8892a4')
        ax.xaxis.label.set_color('#8892a4')
        fig.patch.set_alpha(0)

    graphiques = {}

    # 1. Camembert Sexe
    if "Sexe" in df.columns:
        counts = df["Sexe"].value_counts()
        fig, ax = plt.subplots(figsize=(4.5, 3.5))
        _, _, autotexts = ax.pie(
            counts.values, labels=counts.index, autopct='%1.1f%%',
            colors=PIE_COLORS[:len(counts)],
            wedgeprops=dict(edgecolor='white', linewidth=2.5), startangle=90)
        for t in autotexts: t.set_color('white'); t.set_fontweight('bold')
        ax.set_title("Répartition par sexe", fontweight='bold', color='#1a1d2e', pad=12)
        fig.patch.set_alpha(0)
        graphiques['sexe'] = fig_to_base64(fig)

    # 2. Histogramme Âge
    if "Age" in df.columns:
        serie = pd.to_numeric(df["Age"], errors='coerce').dropna()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        _, _, patches = ax.hist(serie, bins=8, edgecolor='white', linewidth=1.2)
        for patch, color in zip(patches, plt.cm.cool([i/len(patches) for i in range(len(patches))])):
            patch.set_facecolor(color)
        ax.set_xlabel("Âge (ans)"); ax.set_ylabel("Effectif")
        ax.set_title("Distribution des âges", fontweight='bold', color='#1a1d2e')
        style_ax(ax); graphiques['age'] = fig_to_base64(fig)

    # 3. Histogramme IMC
    if "IMC" in df.columns:
        serie = pd.to_numeric(df["IMC"], errors='coerce').dropna()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        _, _, patches = ax.hist(serie, bins=8, edgecolor='white', linewidth=1.2)
        for patch, color in zip(patches, plt.cm.RdYlGn_r([i/len(patches) for i in range(len(patches))])):
            patch.set_facecolor(color)
        ax.axvline(18.5, color='#6c5ce7', linestyle='--', linewidth=1.8, label='Sous-poids < 18.5')
        ax.axvline(25,   color='#e17055', linestyle='--', linewidth=1.8, label='Surpoids > 25')
        ax.set_xlabel("IMC"); ax.set_ylabel("Effectif")
        ax.set_title("Distribution de l'IMC", fontweight='bold', color='#1a1d2e')
        ax.legend(fontsize=8); style_ax(ax); graphiques['imc'] = fig_to_base64(fig)

    # 4. Barres Séances sport
    if "Seances_sport" in df.columns:
        serie  = pd.to_numeric(df["Seances_sport"], errors='coerce').dropna()
        counts = serie.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.bar(counts.index.astype(str), counts.values,
               color=PALETTE[:len(counts)], edgecolor='white', linewidth=1.2, width=0.6)
        ax.set_xlabel("Nombre de séances"); ax.set_ylabel("Effectif")
        ax.set_title("Séances de sport / semaine", fontweight='bold', color='#1a1d2e')
        style_ax(ax); graphiques['sport'] = fig_to_base64(fig)

    # 5. Histogramme Sommeil
    if "Sommeil_h" in df.columns:
        serie = pd.to_numeric(df["Sommeil_h"], errors='coerce').dropna()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        _, _, patches = ax.hist(serie, bins=7, edgecolor='white', linewidth=1.2)
        for patch, color in zip(patches, plt.cm.Blues([0.4 + 0.5*i/len(patches) for i in range(len(patches))])):
            patch.set_facecolor(color)
        ax.axvline(8, color='#fd9644', linestyle='--', linewidth=1.8, label='Recommandé : 8h')
        ax.set_xlabel("Heures de sommeil"); ax.set_ylabel("Effectif")
        ax.set_title("Heures de sommeil / jour", fontweight='bold', color='#1a1d2e')
        ax.legend(fontsize=8); style_ax(ax); graphiques['sommeil'] = fig_to_base64(fig)

    # 6. Barres Repas/jour
    if "Repas_jour" in df.columns:
        serie  = pd.to_numeric(df["Repas_jour"], errors='coerce').dropna()
        counts = serie.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.bar(counts.index.astype(str), counts.values,
               color=PALETTE[1:1+len(counts)], edgecolor='white', linewidth=1.2, width=0.5)
        ax.set_xlabel("Nombre de repas"); ax.set_ylabel("Effectif")
        ax.set_title("Nombre de repas / jour", fontweight='bold', color='#1a1d2e')
        style_ax(ax); graphiques['repas'] = fig_to_base64(fig)

    # 7. Camembert Fruits & légumes
    if "Fruits_legumes" in df.columns:
        serie  = pd.to_numeric(df["Fruits_legumes"], errors='coerce').dropna()
        cats   = pd.cut(serie, bins=[0,2,4,6,100], labels=['0–2','3–4','5–6','7+'])
        counts = cats.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(4.5, 3.5))
        _, _, autotexts = ax.pie(
            counts.values, labels=counts.index, autopct='%1.1f%%',
            colors=PIE_COLORS[:len(counts)],
            wedgeprops=dict(edgecolor='white', linewidth=2.5), startangle=90)
        for t in autotexts: t.set_color('white'); t.set_fontweight('bold')
        ax.set_title("Fruits & légumes / jour", fontweight='bold', color='#1a1d2e', pad=12)
        fig.patch.set_alpha(0)
        graphiques['fruits'] = fig_to_base64(fig)

    return render_template("analyse.html", erreur=False,
                           stats=stats, graphiques=graphiques, total=total)


# ─────────────────────────────────────────
# LANCEMENT
# ─────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)