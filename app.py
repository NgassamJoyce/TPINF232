from flask import Flask, render_template, request, redirect, url_for, flash, session
import pandas as pd
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import base64
from io import BytesIO

app = Flask(__name__)
app.secret_key = "nutristat_secret_2024"

FICHIER_CSV = "donnees.csv"

def fig_to_base64(fig):
    buf = BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=130, facecolor='none', transparent=True)
    buf.seek(0)
    img = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img


# ════════════════════════════════════════════
# ROUTES
# ════════════════════════════════════════════

@app.route("/")
def index():
    return redirect(url_for("analyse"))

@app.route("/formulaire")
def formulaire():
    return render_template("index.html")


# ── Enregistrer ─────────────────────────────────────────────────────
@app.route("/enregistrer", methods=["POST"])
def enregistrer():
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

    try:
        taille = float(donnee["Taille_cm"])
        poids  = float(donnee["Poids_kg"])
        donnee["IMC"] = round(poids / (taille ** 2), 2)
    except:
        donnee["IMC"] = None

    colonnes_cles = ["Age", "Sexe", "Taille_cm", "Poids_kg",
                     "Seances_sport", "Sommeil_h", "Repas_jour", "Fruits_legumes"]

    if os.path.exists(FICHIER_CSV) and os.path.getsize(FICHIER_CSV) > 0:
        df = pd.read_csv(FICHIER_CSV)
        est_doublon = False
        for _, ligne in df.iterrows():
            match = True
            for col in colonnes_cles:
                val_csv  = str(ligne.get(col, "")).strip()
                val_form = str(donnee.get(col, "")).strip()
                try:
                    if round(float(val_csv), 2) != round(float(val_form), 2):
                        match = False; break
                except:
                    if val_csv.lower() != val_form.lower():
                        match = False; break
            if match:
                est_doublon = True; break

        if est_doublon:
            flash(
                "Cet utilisateur existe déjà dans la base de données. "
                "Veuillez modifier au moins une information pour participer à nouveau.",
                "warning"
            )
            return redirect(url_for("formulaire"))

        df = pd.concat([df, pd.DataFrame([donnee])], ignore_index=True)
    else:
        df = pd.DataFrame([donnee])

    df.to_csv(FICHIER_CSV, index=False)
    

    #  On récupère l'index de la ligne qu'on vient d'enregistrer (dernière ligne)
    df = pd.read_csv(FICHIER_CSV)
    index_nouvelle_ligne = len(df) - 1
    

    # On redirige vers la page de confirmation avec l'index
    return redirect(url_for("confirmation", index_ligne=index_nouvelle_ligne))



# ──  PAGE CONFIRMATION après enregistrement ────────────────────────
@app.route("/confirmation/<int:index_ligne>")
def confirmation(index_ligne):
    if not os.path.exists(FICHIER_CSV):
        return redirect(url_for("formulaire"))


    df = pd.read_csv(FICHIER_CSV)
    if index_ligne < 0 or index_ligne >= len(df):
        return redirect(url_for("analyse"))


    # On récupère les données de la ligne pour les afficher
    ligne = df.iloc[index_ligne].to_dict()
    return render_template("confirmation.html", ligne=ligne, index=index_ligne)


# ──  SUPPRIMER depuis la page confirmation ─────────────────────────
@app.route("/supprimer/<int:index_ligne>", methods=["POST"])
def supprimer(index_ligne):
    if os.path.exists(FICHIER_CSV):
        df = pd.read_csv(FICHIER_CSV)
        if 0 <= index_ligne < len(df):
            df = df.drop(index=index_ligne).reset_index(drop=True)
            df.to_csv(FICHIER_CSV, index=False)
            
    #  Retour au dashboard après suppression
    return redirect(url_for("analyse"))


# ──  PAGE MODIFIER — formulaire pré-rempli ─────────────────────────
@app.route("/modifier/<int:index_ligne>")
def modifier(index_ligne):
    if not os.path.exists(FICHIER_CSV):
        return redirect(url_for("formulaire"))

    df = pd.read_csv(FICHIER_CSV)
    if index_ligne < 0 or index_ligne >= len(df):
        return redirect(url_for("analyse"))

    ligne = df.iloc[index_ligne].to_dict()
    return render_template("modifier.html", ligne=ligne, index=index_ligne)


# ──  ENREGISTRER la modification ───────────────────────────────────
@app.route("/enregistrer_modification/<int:index_ligne>", methods=["POST"])
def enregistrer_modification(index_ligne):
    if not os.path.exists(FICHIER_CSV):
        return redirect(url_for("analyse"))

    df = pd.read_csv(FICHIER_CSV)
    if index_ligne < 0 or index_ligne >= len(df):
        return redirect(url_for("analyse"))

    try:
        taille = float(request.form.get("taille"))
        poids  = float(request.form.get("poids"))
        imc    = round(poids / (taille ** 2), 2)
    except:
        imc = None

    df.at[index_ligne, "Age"]            = request.form.get("age")
    df.at[index_ligne, "Sexe"]           = request.form.get("sexe")
    df.at[index_ligne, "Taille_cm"]      = request.form.get("taille")
    df.at[index_ligne, "Poids_kg"]       = request.form.get("poids")
    df.at[index_ligne, "Seances_sport"]  = request.form.get("seances")
    df.at[index_ligne, "Sommeil_h"]      = request.form.get("sommeil")
    df.at[index_ligne, "Repas_jour"]     = request.form.get("repas")
    df.at[index_ligne, "Fruits_legumes"] = request.form.get("fruits")
    df.at[index_ligne, "IMC"]            = imc

    df.to_csv(FICHIER_CSV, index=False)


    #  Après modification → retour à la page confirmation
    return redirect(url_for("confirmation", index_ligne=index_ligne))



# ════════════════════════════════════════════
# ANALYSE / DASHBOARD
# ════════════════════════════════════════════
@app.route("/analyse")
def analyse():
    if not os.path.exists(FICHIER_CSV):
        return render_template("analyse.html", erreur=True, stats=[], graphiques={}, total=0, donnees=[])

    df    = pd.read_csv(FICHIER_CSV)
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

    PALETTE    = ['#6c5ce7','#0984e3','#00b894','#fd9644','#e17055','#a29bfe','#74b9ff']
    PIE_COLORS = ['#6c5ce7','#0984e3','#00b894','#fd9644','#e17055','#fdcb6e','#a29bfe']

    def style_ax(ax):
        ax.spines['top'].set_visible(False);   ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#e4e8f0'); ax.spines['bottom'].set_color('#e4e8f0')
        ax.tick_params(colors='#8892a4', labelsize=9)
        ax.set_facecolor('none')
        ax.yaxis.label.set_color('#8892a4'); ax.xaxis.label.set_color('#8892a4')
        fig.patch.set_alpha(0)

    graphiques = {}

    if "Sexe" in df.columns:
        counts = df["Sexe"].value_counts()
        fig, ax = plt.subplots(figsize=(4.5, 3.5))
        _, _, at = ax.pie(counts.values, labels=counts.index, autopct='%1.1f%%',
            colors=PIE_COLORS[:len(counts)], wedgeprops=dict(edgecolor='white', linewidth=2.5), startangle=90)
        for t in at: t.set_color('white'); t.set_fontweight('bold')
        ax.set_title("Répartition par sexe", fontweight='bold', color='#1a1d2e', pad=12)
        fig.patch.set_alpha(0); graphiques['sexe'] = fig_to_base64(fig)

    if "Age" in df.columns:
        serie = pd.to_numeric(df["Age"], errors='coerce').dropna()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        _, _, patches = ax.hist(serie, bins=8, edgecolor='white', linewidth=1.2)
        for p, c in zip(patches, plt.cm.cool([i/len(patches) for i in range(len(patches))])): p.set_facecolor(c)
        ax.set_xlabel("Âge (ans)"); ax.set_ylabel("Effectif")
        ax.set_title("Distribution des âges", fontweight='bold', color='#1a1d2e')
        style_ax(ax); graphiques['age'] = fig_to_base64(fig)

    if "IMC" in df.columns:
        serie = pd.to_numeric(df["IMC"], errors='coerce').dropna()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        _, _, patches = ax.hist(serie, bins=8, edgecolor='white', linewidth=1.2)
        for p, c in zip(patches, plt.cm.RdYlGn_r([i/len(patches) for i in range(len(patches))])): p.set_facecolor(c)
        ax.axvline(18.5, color='#6c5ce7', linestyle='--', linewidth=1.8, label='Sous-poids < 18.5')
        ax.axvline(25,   color='#e17055', linestyle='--', linewidth=1.8, label='Surpoids > 25')
        ax.set_xlabel("IMC"); ax.set_ylabel("Effectif")
        ax.set_title("Distribution de l'IMC", fontweight='bold', color='#1a1d2e')
        ax.legend(fontsize=8); style_ax(ax); graphiques['imc'] = fig_to_base64(fig)

    if "Seances_sport" in df.columns:
        serie  = pd.to_numeric(df["Seances_sport"], errors='coerce').dropna()
        counts = serie.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.bar(counts.index.astype(str), counts.values, color=PALETTE[:len(counts)], edgecolor='white', linewidth=1.2, width=0.6)
        ax.set_xlabel("Nombre de séances"); ax.set_ylabel("Effectif")
        ax.set_title("Séances de sport / semaine", fontweight='bold', color='#1a1d2e')
        style_ax(ax); graphiques['sport'] = fig_to_base64(fig)

    if "Sommeil_h" in df.columns:
        serie = pd.to_numeric(df["Sommeil_h"], errors='coerce').dropna()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        _, _, patches = ax.hist(serie, bins=7, edgecolor='white', linewidth=1.2)
        for p, c in zip(patches, plt.cm.Blues([0.4+0.5*i/len(patches) for i in range(len(patches))])): p.set_facecolor(c)
        ax.axvline(8, color='#fd9644', linestyle='--', linewidth=1.8, label='Recommandé : 8h')
        ax.set_xlabel("Heures de sommeil"); ax.set_ylabel("Effectif")
        ax.set_title("Heures de sommeil / jour", fontweight='bold', color='#1a1d2e')
        ax.legend(fontsize=8); style_ax(ax); graphiques['sommeil'] = fig_to_base64(fig)

    if "Repas_jour" in df.columns:
        serie  = pd.to_numeric(df["Repas_jour"], errors='coerce').dropna()
        counts = serie.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.bar(counts.index.astype(str), counts.values, color=PALETTE[1:1+len(counts)], edgecolor='white', linewidth=1.2, width=0.5)
        ax.set_xlabel("Nombre de repas"); ax.set_ylabel("Effectif")
        ax.set_title("Nombre de repas / jour", fontweight='bold', color='#1a1d2e')
        style_ax(ax); graphiques['repas'] = fig_to_base64(fig)

    if "Fruits_legumes" in df.columns:
        serie  = pd.to_numeric(df["Fruits_legumes"], errors='coerce').dropna()
        cats   = pd.cut(serie, bins=[0,2,4,6,100], labels=['0–2','3–4','5–6','7+'])
        counts = cats.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(4.5, 3.5))
        _, _, at = ax.pie(counts.values, labels=counts.index, autopct='%1.1f%%',
            colors=PIE_COLORS[:len(counts)], wedgeprops=dict(edgecolor='white', linewidth=2.5), startangle=90)
        for t in at: t.set_color('white'); t.set_fontweight('bold')
        ax.set_title("Fruits & légumes / jour", fontweight='bold', color='#1a1d2e', pad=12)
        fig.patch.set_alpha(0); graphiques['fruits'] = fig_to_base64(fig)

    return render_template("analyse.html", erreur=False,
                           stats=stats, graphiques=graphiques, total=total)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)