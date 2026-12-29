"""Tableau de bord des rappels de produits. — Lot C, Adam.

Commanditaire : association de défense des consommateurs. Le lecteur visé est
un consommateur, pas un responsable qualité : les titres énoncent un constat en
français courant et chaque limite est affichée dans la page, pas reléguée au
notebook (TB-04, TB-05).

Lancement, depuis la racine du dépôt :

    streamlit run app/dashboard.py

Ce module n'effectue aucun calcul : il appelle `src/indicators.py` (QC-03) et
filtre une seule fois en amont, de sorte que les filtres s'appliquent à toutes
les vues (TB-02). Le contrat d'interface est dans docs/contrat-de-donnees.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle
import seaborn as sns
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from src import indicators  # noqa: E402  (après l'ajout de la racine au chemin)

SOURCE = "RappelConso V2 — DGCCRF, DGAL, DGEC, DGPR — Licence Ouverte Etalab 2.0"

LIMITES = [
    "On mesure les rappels **publiés**, pas les défauts réels : une hausse peut "
    "venir d'un renforcement des contrôles.",
    "RappelConso a ouvert en **avril 2021**. Les 238 fiches antérieures sont "
    "écartées ; janvier 2021 n'en compte que 8, juillet 2021 en compte 964 — "
    "une reprise de stock, pas un pic saisonnier.",
    "L'année en cours est **incomplète** : la comparer aux années pleines "
    "fabrique une baisse qui n'existe pas.",
    "Cinq champs (nature juridique, compensation, conduites, distributeurs, "
    "zone) sont vides pour **1 954 des 19 025 fiches** retenues. Les "
    "indicateurs qui les utilisent affichent leur propre dénominateur.",
    "Un rappel peut citer **plusieurs risques** : les parts du graphique des "
    "risques s'additionnent à plus de 100 %.",
    "Un classement de marques nomme des entreprises réelles. Une marque très "
    "présente en rayon a mécaniquement plus de rappels : ce n'est **pas** un "
    "palmarès de la dangerosité.",
    "Les graphies d'une même enseigne sont **regroupées** (Carrefour en comptait "
    "52, Leclerc 96). Sans ce traitement le classement mesurait la tenue du "
    "formulaire : Carrefour, première marque du jeu, n'y figurait pas. Le "
    "regroupement ne couvre que les enseignes connues ; une marque de fabricant "
    "éclatée reste sous-comptée.",
]

#: Abréviations des libellés de risque, pour le bandeau d'indicateurs où la
#: place manque. Ce sont des raccourcis du libellé source, pas des
#: reformulations : le libellé complet reste affiché dans les graphiques.
NOMS_COURTS = {
    "listeria monocytogenes": "Listeria",
    "salmonella spp": "Salmonella",
    "autres contaminants chimiques": "Contaminants chimiques",
    "dépassement des limites autorisées de pesticides": "Pesticides",
    "substances allergisantes non déclarées": "Allergènes",
}

# --------------------------------------------------------------------------
# Palette
#
# Valeurs issues d'une palette de référence validée : bande de luminosité,
# plancher de saturation, séparation pour les daltonismes (protanopie,
# deutéranopie, tritanopie) et contraste sur le fond. Les trois teintes
# employées sont vérifiées sur le fond retenu.
#
# Le contrôle « toutes paires » de la palette ne s'applique pas ici : ces
# trois teintes ne partagent jamais un même graphique. La seule paire qui
# coexiste réellement est bleu / orange, dans la vue temporelle, et elle est
# validée (ΔE 27,5 sous protanopie). La teinte du treemap n'a donc à répondre
# que des contrôles individuels — bande, saturation, contraste sur le fond.
#
# Règle tenue dans les graphiques à barres : une série, une couleur. Sur des
# catégories nominales, foncer la plus grande barre doublerait la longueur par
# la teinte et gaspillerait le seul canal libre. Les teintes changent d'un
# graphique à l'autre, jamais d'une barre à l'autre.
#
# Le treemap fait exception, et c'est un choix, pas un oubli. Il n'a ni axe ni
# ligne de base : l'œil compare mal deux surfaces de formes différentes —
# « adelie » est un rectangle large, « mercedes-benz » un rectangle haut, et
# rien ne dit lequel est le plus grand. Le dégradé rend ce classement lisible
# là où la seule aire ne suffit pas. La rampe est à cinq paliers, d'une seule
# teinte, claire vers foncée, vérifiée sur le fond retenu.
# --------------------------------------------------------------------------

FOND = "#0b0b0b"          # plan de la page, et fond des figures
ENCRE = "#efefef"         # texte principal
ENCRE_DOUCE = "#9c9c9c"   # axes, légendes, étiquettes secondaires
GRILLE = "#303030"
AXE = "#474747"

BLEU = "#338ced"          # créneau 1 — familles, et volume total
ORANGE = "#e76624"        # créneau 2 — risques, et part listeria

#: Rampe du treemap des marques, du palier le plus clair au plus foncé.
#:
#: C'est le bleu de la page décliné en clarté : même teinte à quatre degrés
#: près, et un palier médian qui vaut `BLEU`. Le treemap n'introduit donc pas
#: une quatrième couleur, il prolonge celle des familles — le lien est juste,
#: les deux vues répondent à « ce qui est rappelé », quand l'orange répond à
#: « pourquoi ». L'orange était d'ailleurs exclu : il porte le danger dans
#: cette page, et peindre les marques en danger contredirait la limite
#: affichée sous le graphique, qui dit que ce classement n'en mesure pas.
#:
#: Cinq paliers et pas dix : à dix nuances, l'écart de luminosité entre deux
#: voisines tombe sous le seuil de perception et le dégradé ne dit plus rien.
#: Le palier le plus foncé reste à 2,50:1 sur le fond, donc visible.
RAMPE_MARQUES = ["#c7dffa", "#85baf4", "#3f93ee", "#1371d8", "#0e519b"]


def encre_sur(aplat: str) -> str:
    """Encre lisible sur un aplat donné : sombre sur les paliers clairs.

    Sans ce calcul, le blanc écrit sur les deux premiers paliers de la rampe
    serait illisible. La luminance est celle de la recommandation WCAG, pour
    que le choix suive le seuil normalisé et non une impression.
    """
    rouge, vert, bleu = to_rgb(aplat)
    luminance = 0.2126 * rouge + 0.7152 * vert + 0.0722 * bleu
    return "#101010" if luminance > 0.5 else "#ffffff"


def applique_style(figure: plt.Figure, axe: plt.Axes) -> None:
    """Pose le fond, les encres et la grille communs à toutes les figures.

    Le fond de la figure vaut celui de la page : une figure laissée blanche
    apparaîtrait comme un cadre clair posé sur la page sombre.
    """
    figure.patch.set_facecolor(FOND)
    axe.set_facecolor(FOND)
    axe.tick_params(colors=ENCRE_DOUCE, labelsize=9)
    axe.xaxis.label.set_color(ENCRE_DOUCE)
    axe.yaxis.label.set_color(ENCRE_DOUCE)
    for bord in ("top", "right"):
        axe.spines[bord].set_visible(False)
    for bord in ("left", "bottom"):
        axe.spines[bord].set_color(AXE)


# --------------------------------------------------------------------------
# Rendu
# --------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def charge() -> pd.DataFrame:
    """Lit la table nettoyée une seule fois par session.

    Sans ce cache, chaque mouvement d'un filtre relit le fichier Parquet. La
    page resterait sous la seconde aujourd'hui, mais l'exigence TB-06
    (affichage en moins de dix secondes) ne tiendrait plus si la table grossit.
    """
    return indicators.charge_rappels()


def nom_court(risque: str) -> str:
    """Abrège un libellé de risque pour le bandeau ; le rend tel quel sinon."""
    return NOMS_COURTS.get(risque, risque.capitalize())


def figure_barres(donnees: pd.DataFrame, colonne_libelle: str, colonne_valeur: str,
                  axe_x: str, couleur: str = BLEU) -> plt.Figure:
    """Barres horizontales triées, toutes de la même couleur.

    Une seule série, donc une seule teinte : foncer la plus longue
    reviendrait à encoder la valeur deux fois, par la longueur et par la
    couleur. Le titre désigne déjà l'élément de tête.
    """
    donnees = donnees.iloc[::-1]
    hauteur = max(2.2, 0.38 * len(donnees))
    figure, axe = plt.subplots(figsize=(7, hauteur))
    axe.barh(donnees[colonne_libelle].astype(str), donnees[colonne_valeur],
             color=couleur, height=0.72)
    axe.set_xlabel(axe_x)
    axe.grid(axis="x", color=GRILLE, linewidth=0.8)
    axe.set_axisbelow(True)
    for i, valeur in enumerate(donnees[colonne_valeur]):
        axe.text(valeur, i, f" {valeur:,.0f}".replace(",", " "),
                 va="center", fontsize=9, color=ENCRE)
    axe.margins(x=0.19)
    applique_style(figure, axe)
    axe.tick_params(axis="y", length=0, labelcolor=ENCRE)
    figure.tight_layout()
    return figure


def _pose_rangee(tailles: list[float], x: float, y: float,
                 dx: float, dy: float) -> list[tuple]:
    """Range une série de parts le long du côté le plus court du rectangle."""
    if dx >= dy:
        largeur = sum(tailles) / dy
        curseur, rects = y, []
        for taille in tailles:
            rects.append((x, curseur, largeur, taille / largeur))
            curseur += taille / largeur
    else:
        hauteur = sum(tailles) / dx
        curseur, rects = x, []
        for taille in tailles:
            rects.append((curseur, y, taille / hauteur, hauteur))
            curseur += taille / hauteur
    return rects


def _reste(tailles: list[float], x: float, y: float,
           dx: float, dy: float) -> tuple:
    """Rectangle restant une fois la rangée posée."""
    if dx >= dy:
        largeur = sum(tailles) / dy
        return (x + largeur, y, dx - largeur, dy)
    hauteur = sum(tailles) / dx
    return (x, y + hauteur, dx, dy - hauteur)


def _pire_rapport(tailles: list[float], x: float, y: float,
                  dx: float, dy: float) -> float:
    """Rapport hauteur/largeur du rectangle le plus allongé de la rangée."""
    return max(max(w / h, h / w) for _, _, w, h in _pose_rangee(tailles, x, y, dx, dy))


def decoupe_rectangles(valeurs, dx: float = 100.0, dy: float = 100.0) -> list[tuple]:
    """Découpe un rectangle en parts d'aire proportionnelle aux valeurs.

    Algorithme « squarified » : on allonge une rangée tant que cela rend les
    rectangles moins étirés, puis on recommence sur ce qui reste. Écrit ici
    plutôt qu'importé, pour ne pas ajouter au socle une dépendance que le
    cahier des charges ne nomme pas (ET-02).
    """
    tailles = [float(v) for v in valeurs]
    facteur = dx * dy / sum(tailles)
    tailles = [t * facteur for t in tailles]

    def recurse(restantes, x, y, dx, dy):
        if not restantes:
            return []
        if len(restantes) == 1:
            return _pose_rangee(restantes, x, y, dx, dy)
        i = 1
        while (i < len(restantes)
               and _pire_rapport(restantes[:i], x, y, dx, dy)
               >= _pire_rapport(restantes[:i + 1], x, y, dx, dy)):
            i += 1
        return (_pose_rangee(restantes[:i], x, y, dx, dy)
                + recurse(restantes[i:], *_reste(restantes[:i], x, y, dx, dy)))

    return recurse(tailles, 0.0, 0.0, dx, dy)


def figure_rectangles(donnees: pd.DataFrame, colonne_libelle: str,
                      colonne_valeur: str,
                      rampe: list[str] | None = None) -> plt.Figure:
    """Rectangles proportionnels : la surface porte la valeur, sans axe à lire.

    La teinte fonce avec la valeur. C'est le seul graphique de la page où le
    dégradé est justifié : les rectangles n'ont pas de ligne de base commune,
    et deux surfaces de formes différentes ne se comparent pas à l'œil. Les
    données arrivant déjà triées, le rang suffit à choisir le palier.

    Les rectangles sont séparés par un filet de la couleur du fond, qui tient
    lieu d'espacement.

    Aucun pourcentage n'est écrit dedans : rapporté aux seules marques
    affichées il vaudrait « 19 % » pour un dixième des rappels, et serait lu
    comme une part de l'ensemble. Le cadrage est donné en sous-titre.
    """
    rampe = rampe or RAMPE_MARQUES
    valeurs = donnees[colonne_valeur].tolist()
    libelles = donnees[colonne_libelle].astype(str).tolist()
    # Du plus foncé au plus clair : le rang 0 est le plus gros rectangle.
    paliers = list(reversed(rampe))

    figure, axe = plt.subplots(figsize=(7, 4.4))
    decoupe = zip(decoupe_rectangles(valeurs), libelles, valeurs)
    for rang, ((x, y, dx, dy), nom, valeur) in enumerate(decoupe):
        couleur = paliers[min(rang * len(paliers) // max(len(valeurs), 1),
                              len(paliers) - 1)]
        axe.add_patch(Rectangle((x, y), dx, dy, facecolor=couleur,
                                edgecolor=FOND, linewidth=2.5))
        if dx * dy < 24:                          # trop petit pour accueillir un texte
            continue
        axe.text(x + dx / 2, y + dy / 2,
                 f"{nom}\n{valeur:,.0f}".replace(",", " "),
                 ha="center", va="center",
                 fontsize=10.5 if dx * dy > 220 else 8.5,
                 color=encre_sur(couleur))
    axe.set_xlim(0, 100)
    axe.set_ylim(0, 100)
    axe.invert_yaxis()
    axe.axis("off")
    figure.patch.set_facecolor(FOND)
    figure.tight_layout()
    return figure


def figure_annees(donnees: pd.DataFrame) -> plt.Figure:
    """Courbes du volume annuel et de la part qui revient à la listeria.

    Une courbe, et non des barres : c'est la seule vue temporelle de la page
    (TB-03), et la dessiner comme les comparaisons par catégorie effaçait la
    différence. Deux séries, donc deux teintes et une légende.

    Le dernier segment est tracé en pointillés : l'année en cours est arrêtée
    à la date d'extraction, et un trait plein suggérerait une baisse réelle là
    où il n'y a qu'une année incomplète.
    """
    libelles = {"rappels": "tous rappels", "listeria": "dont listeria"}
    couleurs = {"rappels": BLEU, "listeria": ORANGE}
    long = donnees.melt(
        id_vars="annee",
        value_vars=["rappels", "listeria"],
        var_name="serie",
        value_name="fiches",
    )
    long["serie"] = long["serie"].map(libelles)

    figure, axe = plt.subplots(figsize=(7, 3.4))
    sns.lineplot(
        data=long, x="annee", y="fiches", hue="serie",
        palette=[BLEU, ORANGE], marker="o", linewidth=2.4, ax=axe,
    )

    if len(donnees) > 1:
        for colonne, couleur in couleurs.items():
            x = donnees["annee"].iloc[-2:]
            y = donnees[colonne].iloc[-2:]
            # Le trait plein de Seaborn est d'abord masqué par le fond : sans
            # cela il transparaît entre les tirets et le pointillé disparaît.
            axe.plot(x, y, color=FOND, linewidth=4.5, zorder=3)
            axe.plot(x, y, color=couleur, linestyle=(0, (3, 2)),
                     linewidth=2.4, zorder=4)
            axe.plot(x, y, color=couleur, linestyle="none", marker="o",
                     markersize=6, zorder=5)

    axe.set_ylabel("rappels publiés (nombre de fiches)")
    axe.set_xlabel("année de publication")
    axe.set_xticks(donnees["annee"])
    axe.set_ylim(bottom=0)
    axe.grid(axis="y", color=GRILLE, linewidth=0.8)
    axe.set_axisbelow(True)
    legende = axe.legend(title="", frameon=False, fontsize=9, loc="center left")
    for etiquette in legende.get_texts():
        etiquette.set_color(ENCRE_DOUCE)

    # Valeurs aux extrémités seulement : une étiquette par point surchargerait
    # la courbe sans rien apprendre sur les années intermédiaires.
    for colonne in ("rappels", "listeria"):
        for position in (0, -1):
            x = donnees["annee"].iloc[position]
            y = donnees[colonne].iloc[position]
            axe.annotate(f"{y:,.0f}".replace(",", " "), (x, y),
                         textcoords="offset points", xytext=(0, 8),
                         ha="center", fontsize=9, color=ENCRE)

    applique_style(figure, axe)
    figure.tight_layout()
    return figure


# --------------------------------------------------------------------------
# Page
# --------------------------------------------------------------------------


def main() -> None:
    st.set_page_config(page_title="Rappels de produits en France", layout="wide")

    # Le titre ne porte ni chiffre ni constat, à la différence de ceux des
    # graphiques : il est le seul élément de la page qui ne se recalcule pas
    # sous les filtres. « 19 025 alertes » ou « trois rappels sur quatre »
    # deviendraient faux dès la première sélection de période.
    st.title("Rappels de produits en France : l'état des lieux")
    st.caption(f"Préparé pour une association de défense des consommateurs — source : {SOURCE}")

    try:
        rappels = charge()
    except FileNotFoundError:
        st.warning(
            "**La table nettoyée n'existe pas encore.** "
            "Elle est produite par `src/cleaning.py`, dont le contrat est fixé "
            "dans `docs/contrat-de-donnees.md`.",
            icon="⚠️",
        )
        st.code("python src/download.py\npython src/cleaning.py", language="bash")
        st.stop()

    # --- Filtres, appliqués une seule fois pour toutes les vues (TB-02) ---
    with st.sidebar:
        st.header("Filtres")
        annees = sorted(rappels["annee"].unique())
        debut, fin = st.select_slider(
            "Période de publication",
            options=annees,
            value=(annees[0], annees[-1]),
        )
        categories = sorted(rappels["categorie_produit"].dropna().unique())
        retenues = st.multiselect(
            "Familles de produits",
            options=categories,
            default=[],
            placeholder="Toutes les familles",
            help="Aucune sélection = toutes les familles.",
        )
        st.caption("Les deux filtres s'appliquent à l'ensemble des vues.")

    filtre = rappels["annee"].between(debut, fin)
    if retenues:
        filtre &= rappels["categorie_produit"].isin(retenues)
    vue = rappels[filtre]

    if vue.empty:
        st.warning("Aucun rappel ne correspond à ces filtres.", icon="🔍")
        st.stop()

    # --- Indicateurs clés en tête (TB-01) ---
    #
    # Chaque libellé dit ce que le chiffre signifie pour un consommateur, et
    # non le nom du champ source. Il reste vrai sous filtre : « dont produits
    # alimentaires » se lit encore quand la sélection n'en contient aucun,
    # alors qu'une formule comme « dans votre assiette » devenait absurde
    # au-dessus d'un 0 % obtenu en filtrant sur l'automobile.
    #
    # L'infobulle porte ce que le libellé ne peut pas dire sans s'allonger :
    # le dénominateur réel, les libellés source, et la limite de lecture.
    # Elle n'est pas un confort : sur cinq colonnes, Streamlit tronque un
    # libellé au-delà d'environ vingt-cinq caractères, en coupant la fin.
    # Un libellé qui portait « — 19 % des rappels » perdait sa part à
    # l'affichage. Les cinq tiennent donc sous cette limite, mesurée.
    cles = indicators.indicateurs_cles(vue).iloc[0]
    colonnes = st.columns(5)
    colonnes[0].metric(
        "Alertes publiées", f"{cles['total']:,.0f}".replace(",", " "),
        f"{cles['evolution_12_mois']:+.0f} % sur 12 mois",
        help="Une fiche de rappel, un décompte. On mesure les alertes "
             "publiées, pas les produits défectueux : une hausse peut venir "
             "d'un renforcement des contrôles.",
    )
    colonnes[1].metric(
        "Rappels alimentaires", f"{cles['part_alimentaire']:.0f} %",
        help="Part des rappels qui portent sur un aliment. Les autres "
             "familles sont l'automobile, les appareils électriques, les "
             "articles pour enfants, l'hygiène et les produits d'entretien.",
    )
    colonnes[2].metric(
        f"Danger n° 1 — {cles['part_risque_n1']:.0f} %",
        nom_court(str(cles["risque_n1"])),
        help=f"Libellé source : {cles['risque_n1']}. Un rappel peut citer "
             "plusieurs dangers ; la part se lit sur le nombre de rappels.",
    )
    colonnes[3].metric(
        "Remboursement proposé", f"{cles['part_rembourse']:.0f} %",
        help="La fiche prévoit un remboursement. Elle peut aussi proposer un "
             "échange ou une réparation, et plusieurs à la fois.",
    )
    colonnes[4].metric(
        "Alerte après la vente", f"{cles['part_tardif']:.0f} %",
        help=f"Publiée plus de {indicators.SEUIL_TARDIF_JOURS} jours après la "
             "date de fin de commercialisation : le produit avait eu le temps "
             "d'être acheté, et souvent consommé.",
    )

    # Les deux derniers taux n'ont pas le total pour dénominateur (TB-05).
    base_metier = f"{cles['base_metier']:,}".replace(",", " ")
    base_delai = f"{cles['base_delai']:,}".replace(",", " ")
    st.caption(
        f"Le remboursement est calculé sur les {base_metier} rappels dont les champs "
        f"métier sont renseignés, l'alerte après la vente sur les {base_delai} rappels "
        "qui portent une date de fin de vente exploitable — pas sur le total affiché."
    )

    st.divider()

    gauche, droite = st.columns(2)

    # --- Q1 : familles de produits (comparaison entre catégories, TB-03) ---
    #
    # Les titres de cette page sont calculés à partir des données affichées, et
    # non écrits en dur. Un filtre peut renverser le constat — « trois rappels
    # sur quatre concernent un aliment » devient faux dès qu'on ne regarde que
    # l'automobile — et un titre figé mentirait alors sur son propre graphique.
    with gauche:
        par_categorie = indicators.rappels_par_categorie(vue)
        tete = par_categorie.iloc[0]
        if len(par_categorie) == 1:
            titre = f"Une seule famille retenue : {tete['categorie']}"
        else:
            titre = (f"{tete['categorie'].capitalize()} concentre "
                     f"{tete['part']:.0f} % des rappels affichés")
        st.markdown(f"#### {titre}")
        st.caption("Part de chaque famille dans les rappels retenus — Q1")
        st.pyplot(figure_barres(par_categorie, "categorie", "rappels",
                                "rappels publiés (nombre de fiches)", couleur=BLEU))
        st.caption(f"Source : {SOURCE}")

    # --- Q2 : risques ---
    with droite:
        risques = indicators.risques_dominants(vue, n=8)
        premier = risques.iloc[0]
        st.markdown(f"#### {nom_court(premier['risque'])} est le risque le plus "
                    f"fréquent : {premier['part']:.0f} % des rappels")
        st.caption("Risques encourus les plus fréquents — un rappel peut en citer plusieurs — Q2")
        st.pyplot(figure_barres(risques, "risque", "rappels",
                                "rappels publiés (nombre de fiches)", couleur=ORANGE))
        st.caption(
            "Les parts s'additionnent à plus de 100 % : un même rappel peut "
            f"citer plusieurs risques. Source : {SOURCE}"
        )

    gauche, droite = st.columns(2)

    # --- Q3 : marques ---
    with gauche:
        marques = indicators.marques_recurrentes(vue, n=10)
        if marques.empty:
            st.markdown("#### Aucune marque nommée dans cette sélection")
            st.caption("Les mentions vides de la source sont exclues — Q3")
        else:
            premiere = marques.iloc[0]
            st.markdown(f"#### {premiere['marque'].capitalize()} est la marque la "
                        f"plus souvent rappelée : {premiere['rappels']} fois")
            distinctes = indicators.nombre_de_marques(vue)
            cumul = int(marques["rappels"].sum())
            # Les nombres sont mis en forme un par un : appliquer le
            # remplacement à la phrase entière effacerait ses virgules.
            st.caption(
                f"Sur {distinctes:,} marques citées".replace(",", " ")
                + " — ces dix-là totalisent "
                + f"{cumul:,} rappels".replace(",", " ")
                + f", soit {100 * cumul / len(vue):.0f} % de l'ensemble. "
                "La surface de chaque rectangle est proportionnelle au nombre "
                "de rappels, et la teinte fonce avec lui — Q3"
            )
            st.pyplot(figure_rectangles(marques, "marque", "rappels"))
            st.caption(
                "Une enseigne rappelle pour toute sa gamme : un rang élevé signale "
                "une forte présence en rayon, pas une marque plus dangereuse. "
                f"Source : {SOURCE}"
            )

    # --- Q4 : évolution dans le temps (TB-03) ---
    with droite:
        par_annee = indicators.rappels_par_annee(vue)
        premiere_annee = int(par_annee["annee"].iloc[0])
        derniere_annee = int(par_annee["annee"].iloc[-1])
        if par_annee["listeria"].sum() > 0 and len(par_annee) > 1:
            st.markdown(f"#### La listeria est passée de "
                        f"{par_annee['part_listeria'].iloc[0]:.0f} % des rappels "
                        f"en {premiere_annee} à "
                        f"{par_annee['part_listeria'].iloc[-1]:.0f} % en "
                        f"{derniere_annee}")
        else:
            st.markdown("#### Le volume annuel des rappels, de "
                        f"{premiere_annee} à {derniere_annee}")
        st.caption("Rappels par année, et part due à la listeria — Q4")
        st.pyplot(figure_annees(par_annee))
        st.caption(
            f"Le segment en pointillés mène à {derniere_annee}, année **en "
            "cours** arrêtée à la dernière extraction : ce point ne se compare "
            f"pas aux années pleines. Source : {SOURCE}"
        )

    # --- Q5 : le détail sous la famille dominante ---
    #
    # La famille suit le filtre : regarder le détail de l'alimentaire alors que
    # l'utilisateur n'a retenu que l'automobile afficherait un bloc vide.
    famille = tete["categorie"]
    detail = indicators.sous_categories(vue, categorie=famille, n=8)
    if not detail.empty:
        sommet = detail.iloc[0]
        volume = f"{int(sommet['rappels']):,}".replace(",", " ")
        st.markdown(f"#### Dans « {famille} », {sommet['sous_categorie']} arrive en "
                    f"tête : {volume} rappels")
        st.caption("Sous-catégories de la famille la plus rappelée — Q5")
        gauche, _ = st.columns(2)
        with gauche:
            # Même teinte que les familles : ce bloc est un zoom du premier.
            st.pyplot(figure_barres(detail, "sous_categorie", "rappels",
                                    "rappels publiés (nombre de fiches)", couleur=BLEU))
            st.caption(f"Source : {SOURCE}")

    st.divider()

    # --- Limites, dans la page et non dans le notebook (TB-05) ---
    with st.expander("Ce que ces chiffres ne disent pas", expanded=True):
        for limite in LIMITES:
            st.markdown(f"- {limite}")

    # --- Export des données filtrées (TB-08, souhaité) ---
    st.download_button(
        "Télécharger les rappels affichés (CSV)",
        data=vue.to_csv(index=False).encode("utf-8"),
        file_name="rappels_filtres.csv",
        mime="text/csv",
    )


if __name__ == "__main__":
    main()
