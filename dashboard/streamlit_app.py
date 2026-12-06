"""FirmFactor — tableau de bord des avis et de la réputation."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psycopg
import streamlit as st
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
# Le fichier du projet est la source de vérité : un ancien terminal peut garder
# une DATABASE_URL obsolète dans son environnement de processus.
load_dotenv(ROOT / ".env", override=True)

SECTOR_LABELS = {
    "commerce_en_ligne": "Commerce en ligne",
    "voyages": "Voyages",
    "livraison_colis": "Livraison & colis",
}
COLORS = {"accent": "#35D0BA", "violet": "#8B7CFF", "orange": "#FFB86B", "red": "#FF6B7A"}


st.set_page_config(
    page_title="FirmFactor · Réputation",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)


def style_app() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
        :root { --ink:#172038; --muted:#75809a; --line:#e7ebf3; --panel:#ffffff; --bg:#f6f8fc; }
        .stApp { background:var(--bg); color:var(--ink); font-family:'DM Sans',sans-serif; }
        h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; color:var(--ink); letter-spacing:-.03em; }
        h1 { font-size:2.35rem !important; margin-bottom:.2rem; }
        h2 { font-size:1.35rem !important; margin-top:1.2rem; }
        [data-testid='stSidebar'] { background:#11182d; border-right:0; }
        [data-testid='stSidebar'] * { color:#e7ebf3 !important; }
        [data-testid='stSidebar'] .stCaption { color:#9aa7c3 !important; }
        [data-testid='stSidebar'] [data-baseweb='select'],
        [data-testid='stSidebar'] [data-baseweb='select'] > div { background:#263b70 !important; border:2px solid #67e4d1 !important; border-radius:10px !important; min-height:46px; }
        [data-testid='stSidebar'] [role='combobox'],
        [data-testid='stSidebar'] [role='combobox'] > div,
        [data-testid='stSidebar'] [data-testid='stSelectbox'] [role='combobox'],
        [data-testid='stSidebar'] .stSelectbox [data-baseweb='select'] > div { background:#263b70 !important; border:2px solid #67e4d1 !important; border-radius:10px !important; color:#ffffff !important; color-scheme:dark; }
        [data-testid='stSidebar'] [data-baseweb='select'] *,
        [data-testid='stSidebar'] [data-baseweb='select'] input,
        [data-testid='stSidebar'] [data-baseweb='select'] input::placeholder,
        [data-testid='stSidebar'] [role='combobox'] * { color:#ffffff !important; -webkit-text-fill-color:#ffffff !important; opacity:1 !important; }
        [data-testid='stSidebar'] [data-baseweb='select'] svg { fill:#ffffff !important; color:#ffffff !important; opacity:1 !important; }
        [data-baseweb='popover'] { background:#17284f !important; border:2px solid #67e4d1 !important; }
        [data-baseweb='popover'] *, [data-baseweb='popover'] [role='option'] { background:#17284f !important; color:#ffffff !important; -webkit-text-fill-color:#ffffff !important; opacity:1 !important; }
        [data-baseweb='popover'] [role='option']:hover { background:#35D0BA !important; color:#102238 !important; -webkit-text-fill-color:#102238 !important; }
        [data-testid='stSidebar'] button[kind='secondary'] { background:#26365f !important; border:1px solid #536a9f !important; }
        .hero { padding:1.3rem 1.5rem; border-radius:22px; background:linear-gradient(115deg,#182343 0%,#263564 56%,#354d8d 100%); color:#fff; margin-bottom:1.15rem; box-shadow:0 12px 30px rgba(31,43,82,.16); }
        .hero h1 { color:#fff !important; margin:0; }
        .hero p { color:#cbd5f1; margin:.4rem 0 0; font-size:1.03rem; }
        .eyebrow { color:#67e4d1; text-transform:uppercase; font-weight:700; letter-spacing:.14em; font-size:.72rem; }
        .kpi { background:var(--panel); border:1px solid var(--line); border-radius:18px; padding:1rem 1.15rem; min-height:130px; box-shadow:0 5px 16px rgba(30,46,87,.045); transition:transform .18s ease, box-shadow .18s ease; }
        .kpi:hover, .metric-card:hover { transform:translateY(-2px); box-shadow:0 12px 26px rgba(30,46,87,.10); }
        .kpi-label { color:var(--muted); font-size:.82rem; font-weight:600; }
        .kpi-value { color:var(--ink); font:700 1.8rem 'Space Grotesk',sans-serif; margin-top:.4rem; }
        .kpi-note { color:#8b96ad; font-size:.75rem; margin-top:.25rem; }
        .section-note { color:var(--muted); font-size:.9rem; margin-top:-.55rem; margin-bottom:.65rem; }
        .badge { display:inline-block; padding:.25rem .55rem; border-radius:99px; font-size:.72rem; font-weight:700; background:#e9fbf7; color:#087c6c; }
        [data-testid='stHorizontalBlock'], [data-testid='column'], [data-testid='stVerticalBlock'], .metric-card { overflow:visible !important; }
        [data-testid='column']:has(.metric-help:hover) { position:relative; z-index:1000; }
        .metric-card:has(.metric-help:hover) { position:relative; z-index:1001; }
        .metric-card { background:white; border:1px solid var(--line); border-radius:16px; padding:14px 16px; min-height:128px; }
        .metric-label { color:var(--ink); font-size:.9rem; font-weight:500; display:flex; align-items:center; gap:.35rem; }
        .metric-help { position:relative; display:inline-flex; align-items:center; justify-content:center; width:18px; height:18px; border:1px solid #75809a; border-radius:50%; color:#66728d; font-size:.72rem; font-weight:700; cursor:help; }
        .metric-help:hover { color:#087c6c; border-color:#35D0BA; background:#e9fbf7; }
        .metric-value { color:var(--ink); font:400 2.15rem 'Space Grotesk',sans-serif; margin-top:.35rem; letter-spacing:-.04em; }
        .metric-chip { position:relative; display:inline-flex; align-items:center; max-width:100%; margin-top:.45rem; padding:.2rem .55rem; border-radius:999px; background:#e9fbf7; color:#087c6c; font-size:.8rem; white-space:nowrap; cursor:help; }
        .metric-tooltip { visibility:hidden; opacity:0; position:absolute; left:0; top:calc(100% + 8px); z-index:99999; width:270px; padding:.7rem .8rem; border:1px solid #35D0BA; border-radius:10px; background:#102238; color:#ffffff; font-size:.78rem; line-height:1.35; white-space:normal; box-shadow:0 10px 24px rgba(16,34,56,.22); transition:opacity .15s ease; pointer-events:none; }
        .metric-chip:hover .metric-tooltip { visibility:visible; opacity:1; }
        .metric-help:hover .metric-tooltip { visibility:visible; opacity:1; }
        div[data-testid='stDataFrame'] { border-radius:14px; overflow:hidden; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def db_url() -> str | None:
    url = os.getenv("DATABASE_URL")
    if not url:
        try:
            url = st.secrets.get("DATABASE_URL")
        except Exception:
            # En local, Streamlit peut ne pas avoir de fichier secrets.toml.
            url = None
    return url if url and "XXXXXXXX" not in url and "MOT_DE_PASSE" not in url else None


def query_frame(conn: psycopg.Connection, query: str, params: tuple | None = None) -> pd.DataFrame:
    """Exécute une requête avec psycopg 3 sans dépendre d'un moteur SQLAlchemy."""
    result = conn.execute(query, params or ())
    rows = result.fetchall()
    return pd.DataFrame(rows, columns=[column.name for column in result.description])


@st.cache_data(ttl=300, show_spinner=False)
def load_company_summary(url: str) -> pd.DataFrame:
    query = """
        SELECT e.id, e.nom, e.domaine, e.secteur, e.note_trustpilot,
               e.nb_avis_affiche, e.derniere_collecte, e.avis_6_mois,
               e.pages_6_mois, e.couverture_complete,
               COUNT(a.id)::int AS nb_avis,
               AVG(a.note)::float AS note_moyenne,
               COUNT(*) FILTER (WHERE a.note <= 2)::int AS nb_negatifs,
               COUNT(*) FILTER (WHERE a.note >= 4)::int AS nb_positifs,
               COUNT(*) FILTER (WHERE a.verifie IS TRUE)::int AS nb_verifies,
               COUNT(*) FILTER (WHERE a.verifie IS FALSE)::int AS nb_non_verifies,
               AVG(a.note) FILTER (WHERE a.verifie IS FALSE)::float AS note_spontanee,
               COUNT(*) FILTER (WHERE a.reponse_texte IS NOT NULL AND a.reponse_texte <> '')::int AS nb_reponses,
               COUNT(*) FILTER (WHERE a.note <= 2 AND a.reponse_texte IS NOT NULL AND a.reponse_texte <> '')::int AS nb_reponses_negatifs,
               PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM (a.reponse_date - a.date_publication)) / 3600)
                 FILTER (WHERE a.reponse_date >= a.date_publication)::float AS delai_median_heures,
               MIN(a.date_publication)::date AS premier_avis,
               MAX(a.date_publication)::date AS dernier_avis
        FROM public.entreprises e
        LEFT JOIN public.avis a ON a.entreprise_id = e.id
        GROUP BY e.id
        ORDER BY nb_avis DESC, e.nom
    """
    with psycopg.connect(url, connect_timeout=15) as conn:
        frame = query_frame(conn, query)
    frame["secteur_label"] = frame["secteur"].map(SECTOR_LABELS).fillna(frame["secteur"])
    frame["part_negatifs"] = (frame["nb_negatifs"] / frame["nb_avis"].replace(0, pd.NA) * 100).fillna(0)
    frame["sentiment_net"] = ((frame["nb_positifs"] - frame["nb_negatifs"]) / frame["nb_avis"].replace(0, pd.NA) * 100).fillna(0)
    frame["part_verifies"] = (frame["nb_verifies"] / frame["nb_avis"].replace(0, pd.NA) * 100).fillna(0)
    frame["taux_reponse"] = (frame["nb_reponses"] / frame["nb_avis"].replace(0, pd.NA) * 100).fillna(0)
    frame["taux_reponse_negatifs"] = (frame["nb_reponses_negatifs"] / frame["nb_negatifs"].replace(0, pd.NA) * 100).fillna(0)
    sector_prior = frame.groupby("secteur", dropna=False).apply(
        lambda group: (group["note_moyenne"] * group["nb_avis"]).sum() / group["nb_avis"].sum()
        if group["nb_avis"].sum() else 0,
        include_groups=False,
    ).to_dict()
    frame["note_secteur"] = frame["secteur"].map(sector_prior).fillna(frame["note_moyenne"])
    frame["note_lissee"] = ((frame["nb_avis"] * frame["note_moyenne"] + 30 * frame["note_secteur"]) / (frame["nb_avis"] + 30)).fillna(0)
    frame["rang_secteur"] = frame.groupby("secteur")["note_lissee"].rank(method="min", ascending=False).astype("Int64")
    frame["taille_secteur"] = frame.groupby("secteur")["nom"].transform("count")
    return frame


@st.cache_data(ttl=300, show_spinner=False)
def load_monthly(url: str, domains: tuple[str, ...]) -> pd.DataFrame:
    if not domains:
        return pd.DataFrame(columns=["mois", "domaine", "nom", "nb_avis", "note_moyenne", "part_negatifs"])
    query = """
        SELECT date_trunc('month', a.date_publication)::date AS mois,
               e.domaine, e.nom, COUNT(*)::int AS nb_avis,
               AVG(a.note)::float AS note_moyenne,
               (COUNT(*) FILTER (WHERE a.note <= 2)::float / NULLIF(COUNT(*),0) * 100)::float AS part_negatifs
        FROM public.avis a JOIN public.entreprises e ON e.id = a.entreprise_id
        WHERE e.domaine = ANY(%s)
        GROUP BY 1, 2, 3 ORDER BY 1, 3
    """
    with psycopg.connect(url, connect_timeout=15) as conn:
        return query_frame(conn, query, (list(domains),))


@st.cache_data(ttl=300, show_spinner=False)
def load_reviews(url: str, domains: tuple[str, ...], limit: int = 20_000) -> pd.DataFrame:
    if not domains:
        return pd.DataFrame()
    query = """
        SELECT a.id, e.nom, e.domaine, e.secteur, a.note, a.titre, a.texte,
               a.date_publication, a.date_experience, a.verifie,
               a.reponse_texte, a.reponse_date, a.auteur_nb_avis,
               at.langue, at.nb_mots, at.est_doublon, at.a_garder
        FROM public.avis a JOIN public.entreprises e ON e.id = a.entreprise_id
        LEFT JOIN public.avis_traites at ON at.avis_id = a.id
        WHERE e.domaine = ANY(%s)
        ORDER BY a.date_publication DESC NULLS LAST LIMIT %s
    """
    with psycopg.connect(url, connect_timeout=15) as conn:
        return query_frame(conn, query, (list(domains), limit))


@st.cache_data(ttl=600, show_spinner=False)
def local_fallback() -> tuple[pd.DataFrame, pd.DataFrame] | None:
    candidates = sorted(ROOT.glob("data/**/avis_6mois.csv"))
    if not candidates:
        return None
    reviews = pd.read_csv(candidates[-1], dtype=str).fillna("")
    if reviews.empty:
        return None
    grouped = reviews.groupby(["domaine", "entreprise", "secteur"], as_index=False).agg(
        nb_avis=("id_externe", "count"), note_moyenne=("note", lambda x: pd.to_numeric(x).mean()),
        nb_negatifs=("note", lambda x: (pd.to_numeric(x) <= 2).sum()),
    )
    grouped = grouped.rename(columns={"entreprise": "nom"})
    grouped["nb_reponses"] = 0
    grouped["nb_positifs"] = grouped["nb_avis"] - grouped["nb_negatifs"]
    grouped["nb_verifies"] = 0
    grouped["nb_non_verifies"] = grouped["nb_avis"]
    grouped["note_spontanee"] = grouped["note_moyenne"]
    grouped["nb_reponses_negatifs"] = 0
    grouped["delai_median_heures"] = pd.NA
    reviews["date_publication"] = pd.to_datetime(reviews.get("date_publication"), errors="coerce")
    dates = reviews.groupby("domaine")["date_publication"].agg(
        premier_avis="min", dernier_avis="max"
    ).reset_index()
    grouped = grouped.merge(dates, on="domaine", how="left")
    grouped["secteur_label"] = grouped["secteur"].map(SECTOR_LABELS).fillna(grouped["secteur"])
    grouped["part_negatifs"] = grouped["nb_negatifs"] / grouped["nb_avis"] * 100
    grouped["sentiment_net"] = (grouped["nb_positifs"] - grouped["nb_negatifs"]) / grouped["nb_avis"] * 100
    grouped["part_verifies"] = 0.0
    grouped["taux_reponse"] = 0.0
    grouped["taux_reponse_negatifs"] = 0.0
    sector_prior = grouped.groupby("secteur", dropna=False).apply(
        lambda group: (group["note_moyenne"] * group["nb_avis"]).sum() / group["nb_avis"].sum(),
        include_groups=False,
    ).to_dict()
    grouped["note_secteur"] = grouped["secteur"].map(sector_prior).fillna(grouped["note_moyenne"])
    grouped["note_lissee"] = (grouped["nb_avis"] * grouped["note_moyenne"] + 30 * grouped["note_secteur"]) / (grouped["nb_avis"] + 30)
    grouped["rang_secteur"] = grouped.groupby("secteur")["note_lissee"].rank(method="min", ascending=False).astype("Int64")
    grouped["taille_secteur"] = grouped.groupby("secteur")["nom"].transform("count")
    grouped["couverture_complete"] = False
    grouped["avis_6_mois"] = grouped["nb_avis"]
    return grouped, reviews


def kpi_card(label: str, value: str, note: str, accent: str = "#35D0BA") -> None:
    st.markdown(
        f"<div class='kpi' style='border-top:4px solid {accent}'><div class='kpi-label'>{label}</div>"
        f"<div class='kpi-value'>{value}</div><div class='kpi-note'>{note}</div></div>",
        unsafe_allow_html=True,
    )


def explained_metric(label: str, value: str, short: str, explanation: str) -> None:
    st.markdown(
        f"<div class='metric-card'><div class='metric-label'>{label}<span class='metric-help'>?<span class='metric-tooltip'>{explanation}</span></span></div>"
        f"<div class='metric-value'>{value}</div>"
        f"<div class='metric-chip'>↑ {short}</div></div>",
        unsafe_allow_html=True,
    )


def format_date(value: object) -> str:
    if pd.isna(value) or value in (None, ""):
        return "—"
    return pd.Timestamp(value).strftime("%d/%m/%Y")


def main() -> None:
    style_app()
    st.markdown(
        "<div class='hero'><div class='eyebrow'>FirmFactor · Intelligence de réputation</div>"
        "<h1>Le baromètre des avis clients</h1>"
        "<p>Une lecture claire de la satisfaction, de la pression négative et de la réactivité des entreprises.</p></div>",
        unsafe_allow_html=True,
    )

    url = db_url()
    fallback = None if url else local_fallback()
    if url:
        try:
            companies = load_company_summary(url)
            source_label = "Supabase · données en direct"
        except Exception as exc:
            st.error(f"Connexion Supabase impossible : {str(exc).splitlines()[0]}")
            fallback = local_fallback()
            companies = fallback[0] if fallback else pd.DataFrame()
            source_label = "Jeu local de secours"
    elif fallback:
        companies = fallback[0]
        source_label = "Jeu local de secours · configure DATABASE_URL pour le direct"
    else:
        st.warning("Aucune donnée disponible. Ajoute DATABASE_URL dans `.env`, puis recharge la page.")
        st.code("streamlit run dashboard/streamlit_app.py")
        return

    if companies.empty:
        st.info("La base ne contient encore aucune entreprise exploitable.")
        return

    with st.sidebar:
        st.markdown("## ◈ FirmFactor")
        st.caption(source_label)
        st.divider()
        st.markdown("### Périmètre")
        sector_options = ["Tous les secteurs"] + sorted(companies["secteur_label"].dropna().unique().tolist())
        selected_sector = st.selectbox("Secteur", sector_options)
        filtered = companies if selected_sector == "Tous les secteurs" else companies[companies["secteur_label"] == selected_sector]
        company_options = ["Toutes les entreprises"] + sorted(filtered["nom"].dropna().unique().tolist())
        selected_company = st.selectbox("Entreprise", company_options)
        if selected_company != "Toutes les entreprises":
            filtered = filtered[filtered["nom"] == selected_company]
        st.divider()
        if st.button("↻ Actualiser les données", width="stretch"):
            st.cache_data.clear()
            st.rerun()
        st.caption(f"Dernier affichage · {date.today().strftime('%d/%m/%Y')}")

    total_reviews = int(filtered["nb_avis"].sum())
    avg_rating = float((filtered["note_moyenne"] * filtered["nb_avis"]).sum() / total_reviews) if total_reviews else 0
    negative_share = float((filtered["nb_negatifs"].sum() / total_reviews) * 100) if total_reviews else 0
    response_rate = float((filtered["nb_reponses"].sum() / total_reviews) * 100) if total_reviews else 0
    coverage = float(filtered["couverture_complete"].fillna(False).astype(bool).mean() * 100) if len(filtered) else 0
    st.markdown("## Vue d’ensemble")
    st.markdown("<div class='section-note'>Le volume collecté, la note moyenne et les premiers signaux de réputation.</div>", unsafe_allow_html=True)
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    with k1:
        kpi_card("Entreprises suivies", f"{len(filtered):,}".replace(",", " "), "entreprises sélectionnées", COLORS["violet"])
    with k2:
        kpi_card("Avis analysés", f"{total_reviews:,}".replace(",", " "), "avis disponibles après filtres", COLORS["accent"])
    with k3:
        kpi_card("Note moyenne", f"{avg_rating:.2f} / 5", "moyenne brute des étoiles", COLORS["orange"])
    with k4:
        kpi_card("Part négative", f"{negative_share:.1f} %", "avis notés 1 ou 2 / total", COLORS["red"])
    with k5:
        kpi_card("Taux de réponse", f"{response_rate:.1f} %", "avis auxquels l’entreprise répond", COLORS["violet"])
    with k6:
        kpi_card("Couverture complète", f"{coverage:.0f} %", "collecte terminée pour l’entreprise", COLORS["accent"])

    weighted_smoothed = float((filtered["note_lissee"] * filtered["nb_avis"]).sum() / total_reviews) if total_reviews else 0
    net_sentiment = float((filtered["nb_positifs"].sum() - filtered["nb_negatifs"].sum()) / total_reviews * 100) if total_reviews else 0
    verified_share = float(filtered["nb_verifies"].sum() / total_reviews * 100) if total_reviews else 0
    negative_response = float(filtered["nb_reponses_negatifs"].sum() / filtered["nb_negatifs"].sum() * 100) if filtered["nb_negatifs"].sum() else 0
    median_delay = filtered["delai_median_heures"].dropna().median()
    st.markdown("## Qualité et engagement client")
    st.markdown("<div class='section-note'>Des indicateurs complémentaires pour interpréter la robustesse des notes et la réactivité des entreprises.</div>", unsafe_allow_html=True)
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        explained_metric("Note lissée", f"{weighted_smoothed:.2f} / 5", "comparaison plus équitable", "Formule : (avis × note de l’entreprise + 30 × note moyenne du secteur) / (avis + 30). Elle limite les classements trompeurs quand une entreprise possède peu d’avis.")
    with m2:
        explained_metric("Sentiment net", f"{net_sentiment:+.1f} pts", "positifs moins négatifs", "Formule : (avis 4–5 étoiles − avis 1–2 étoiles) / tous les avis × 100. Les avis 3 étoiles sont neutres. Résultat de −100 à +100 ; ce n’est pas encore une analyse du texte.")
    with m3:
        explained_metric("Avis vérifiés", f"{verified_share:.1f} %", "part des avis vérifiés", "Formule : avis marqués vérifiés / tous les avis × 100. Cet indicateur donne une idée de la part des expériences confirmées par Trustpilot.")
    with m4:
        explained_metric("Réponse aux négatifs", f"{negative_response:.1f} %", "négatifs ayant une réponse", "Formule : avis notés 1–2 étoiles avec réponse / tous les avis notés 1–2 étoiles × 100.")
    with m5:
        delay_label = f"{median_delay:.1f} h" if pd.notna(median_delay) else "—"
        explained_metric("Délai médian", delay_label, "temps avant réponse", "Formule : médiane de (date de réponse − date de publication), en heures, uniquement pour les avis dont les deux dates sont disponibles.")

    st.markdown("## Comparaison des entreprises")
    st.markdown("<div class='section-note'>Comparer les entreprises sur le volume, la note et les signaux de risque.</div>", unsafe_allow_html=True)
    left, right = st.columns([1.45, 1])
    with left:
        chart = filtered.sort_values("note_lissee", ascending=True)
        fig = px.bar(chart, x="note_lissee", y="nom", orientation="h", color="part_negatifs",
                     color_continuous_scale=["#35D0BA", "#FFB86B", "#FF6B7A"],
                     hover_data={"note_lissee": ":.2f", "nb_avis": True, "part_negatifs": ":.1f"})
        fig.update_layout(height=430, margin=dict(l=0, r=10, t=15, b=0), xaxis_title="Note lissée / 5", yaxis_title="",
                          coloraxis_colorbar_title="Négatifs %", plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig, width="stretch")
    with right:
        sector = filtered.groupby("secteur_label", as_index=False).agg(nb_avis=("nb_avis", "sum"), note=("note_moyenne", "mean"))
        fig = px.pie(sector, values="nb_avis", names="secteur_label", hole=.66, color_discrete_sequence=["#35D0BA", "#8B7CFF", "#FFB86B"])
        fig.update_layout(height=380, margin=dict(l=0, r=0, t=15, b=0), legend_title="", showlegend=True)
        st.plotly_chart(fig, width="stretch")
        st.caption("Répartition du volume d’avis par secteur")

    risk_left, risk_right = st.columns([1.25, 1])
    with risk_left:
        st.markdown("### Carte des signaux de risque")
        st.markdown("<div class='section-note'>Plus une entreprise est à droite et haut, plus la pression négative est forte.</div>", unsafe_allow_html=True)
        risk = filtered.copy()
        risk["taille"] = risk["nb_avis"].clip(lower=1)
        fig = px.scatter(
            risk, x="note_lissee", y="part_negatifs", size="taille", color="secteur_label",
            hover_name="nom", hover_data={"note_lissee": ":.2f", "part_negatifs": ":.1f", "nb_avis": True},
            color_discrete_sequence=["#35D0BA", "#8B7CFF", "#FFB86B"],
        )
        fig.update_layout(height=360, margin=dict(l=0, r=10, t=10, b=0), xaxis_title="Note lissée", yaxis_title="Avis négatifs (%)", xaxis=dict(range=[1, 5]), plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig, width="stretch")
    with risk_right:
        st.markdown("### Points d’attention")
        attention = filtered.copy()
        attention["Risque"] = attention["part_negatifs"] + (100 - attention["taux_reponse"]) * 0.15
        attention = attention.sort_values("Risque", ascending=False).head(6)
        attention["Signal"] = attention.apply(lambda row: "Négativité élevée" if row["part_negatifs"] >= 25 else "Réponses faibles", axis=1)
        attention["Entreprise"] = attention["nom"]
        attention["Négatifs"] = attention["part_negatifs"].map(lambda v: f"{v:.1f} %")
        attention["Réponses"] = attention["taux_reponse"].map(lambda v: f"{v:.1f} %")
        st.dataframe(attention[["Entreprise", "Signal", "Négatifs", "Réponses"]], width="stretch", hide_index=True, height=310)

    st.markdown("## Évolution mensuelle")
    domains = tuple(filtered["domaine"].dropna().unique())
    monthly = pd.DataFrame()
    if url:
        try:
            monthly = load_monthly(url, domains)
        except Exception as exc:
            st.warning(f"Évolution indisponible : {str(exc).splitlines()[0]}")
    elif fallback:
        raw = fallback[1].copy()
        raw["date_publication"] = pd.to_datetime(raw.get("date_publication"), errors="coerce")
        raw["note"] = pd.to_numeric(raw["note"], errors="coerce")
        monthly = raw.dropna(subset=["date_publication"]).assign(mois=lambda x: x["date_publication"].dt.to_period("M").dt.to_timestamp()).groupby("mois", as_index=False).agg(nb_avis=("id_externe", "count"), note_moyenne=("note", "mean"))
    if not monthly.empty:
        monthly["mois"] = pd.to_datetime(monthly["mois"])
        if len(domains) > 8 and "nom" in monthly:
            monthly_plot = monthly.assign(weighted=monthly["note_moyenne"] * monthly["nb_avis"]).groupby("mois", as_index=False).agg(
                nb_avis=("nb_avis", "sum"), weighted=("weighted", "sum")
            )
            monthly_plot["note_moyenne"] = monthly_plot["weighted"] / monthly_plot["nb_avis"].replace(0, pd.NA)
        else:
            monthly_plot = monthly
        trend_left, trend_right = st.columns(2)
        with trend_left:
            fig = go.Figure()
            if len(domains) <= 8 and "nom" in monthly_plot:
                for name, group in monthly_plot.groupby("nom"):
                    fig.add_trace(go.Scatter(x=group["mois"], y=group["note_moyenne"], mode="lines+markers", name=name))
            else:
                fig.add_trace(go.Scatter(x=monthly_plot["mois"], y=monthly_plot["note_moyenne"], mode="lines+markers", name="Note moyenne"))
            fig.update_layout(height=330, yaxis=dict(range=[1, 5], title="Note"), xaxis_title="", margin=dict(l=0, r=10, t=15, b=0), hovermode="x unified", plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, width="stretch")
        with trend_right:
            volume = monthly.groupby("mois", as_index=False)["nb_avis"].sum()
            fig = px.area(volume, x="mois", y="nb_avis", color_discrete_sequence=[COLORS["violet"]])
            fig.update_layout(height=330, yaxis_title="Avis collectés", xaxis_title="", margin=dict(l=0, r=10, t=15, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, width="stretch")
    else:
        st.info("Les dates de publication permettront d’afficher la tendance après import.")

    st.markdown("## Classement et couverture")
    ranking = filtered.copy().sort_values(["note_lissee", "nb_avis"], ascending=[False, False])
    ranking["Rang"] = range(1, len(ranking) + 1)
    ranking["Entreprise"] = ranking["nom"]
    ranking["Note lissée"] = ranking["note_lissee"].map(lambda v: f"{v:.2f} ⭐")
    ranking["Avis"] = ranking["nb_avis"].map(lambda v: f"{int(v):,}".replace(",", " "))
    ranking["Négatifs"] = ranking["part_negatifs"].map(lambda v: f"{v:.1f} %")
    ranking["Réponses"] = ranking["taux_reponse"].map(lambda v: f"{v:.1f} %")
    ranking["Rang secteur"] = ranking.apply(lambda row: f"{int(row['rang_secteur'])} / {int(row['taille_secteur'])}", axis=1)
    ranking["Dernier avis"] = ranking["dernier_avis"].map(format_date)
    st.dataframe(ranking[["Rang", "Entreprise", "secteur_label", "Note lissée", "Rang secteur", "Avis", "Négatifs", "Réponses", "Dernier avis"]].rename(columns={"secteur_label": "Secteur"}), width="stretch", hide_index=True)

    st.markdown("## Explorer les avis")
    if url:
        try:
            reviews = load_reviews(url, domains)
        except Exception:
            reviews = pd.DataFrame()
    else:
        reviews = fallback[1] if fallback else pd.DataFrame()
    if not reviews.empty:
        min_rating, max_rating = st.slider("Notes", 1, 5, (1, 5))
        reviews["note_num"] = pd.to_numeric(reviews["note"], errors="coerce")
        review_view = reviews[reviews["note_num"].between(min_rating, max_rating)].copy()
        search = st.text_input("Rechercher dans le titre ou le texte", placeholder="ex. livraison, remboursement, service client…")
        if search:
            mask = review_view["titre"].fillna("").str.contains(search, case=False, na=False) | review_view["texte"].fillna("").str.contains(search, case=False, na=False)
            review_view = review_view[mask]
        review_view["Date"] = pd.to_datetime(review_view["date_publication"], errors="coerce").dt.strftime("%d/%m/%Y")
        review_view["Note"] = review_view["note_num"].map(lambda value: "★" * int(value) if pd.notna(value) else "—")
        review_view["Avis"] = review_view["texte"].fillna("").str.slice(0, 180).replace("", "(sans texte)")
        st.dataframe(review_view[["nom", "Date", "Note", "titre", "Avis", "verifie"]].rename(columns={"nom": "Entreprise", "titre": "Titre", "verifie": "Vérifié"}), width="stretch", hide_index=True, height=440)
        st.caption(f"{len(review_view):,} avis affichés · les 20 000 avis les plus récents sont chargés pour garder l’interface fluide")
    else:
        st.info("Aucun avis ne correspond au périmètre sélectionné.")


if __name__ == "__main__":
    main()
