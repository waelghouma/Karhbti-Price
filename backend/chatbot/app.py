from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "data_karhbti_model_ready.csv"

sys.path.insert(0, str(ROOT))
from chatbot.chatbot import create_state, introduction, process_message
from chatbot.predict import predict


st.set_page_config(
    page_title="Karhbti Price",
    page_icon="🚘",
    layout="wide",
)


@st.cache_data
def charger_donnees():
    return pd.read_csv(DATA, sep=";", encoding="utf-8-sig")


df = charger_donnees()
marques = sorted(df["marque"].dropna().unique())
carburants = sorted(df["carburant"].dropna().unique())
boites = sorted(df["boite"].dropna().unique())
villes = sorted(df["ville"].dropna().unique())
modeles = (
    df.groupby("marque")["modele"]
    .apply(lambda series: sorted(series.dropna().unique()))
    .to_dict()
)

annee_min = int(df["annee"].min())
annee_max = int(df["annee"].max())
km_max = int(df["kilometrage"].max())
cv_min = int(df["puissance_fiscale"].min())
cv_max = int(df["puissance_fiscale"].max())
cv_median = int(df["puissance_fiscale"].median())

catalog = {
    "marques": marques,
    "modeles": modeles,
    "carburants": carburants,
    "boites": boites,
    "villes": villes,
    "bounds": {
        "annee_min": annee_min,
        "annee_max": annee_max,
        "km_max": km_max,
        "cv_min": cv_min,
        "cv_max": cv_max,
    },
}

if "chatbot_language" not in st.session_state:
    st.session_state.chatbot_language = "EN"
if "chatbot_dark" not in st.session_state:
    st.session_state.chatbot_dark = False
if "chatbot_state" not in st.session_state:
    st.session_state.chatbot_state = create_state()
if "chatbot_messages" not in st.session_state:
    language = "en" if st.session_state.chatbot_language == "EN" else "fr"
    st.session_state.chatbot_messages = [
        {"role": "assistant", "content": introduction(language)}
    ]
if "chatbot_result" not in st.session_state:
    st.session_state.chatbot_result = None

language = "en" if st.session_state.chatbot_language == "EN" else "fr"
if (
    not st.session_state.chatbot_state["features"]
    and len(st.session_state.chatbot_messages) == 1
):
    st.session_state.chatbot_messages[0]["content"] = introduction(language)
dark = st.session_state.chatbot_dark
page_bg = "#101a2b" if dark else "#eaf3fb"
surface = "#17253a" if dark else "#ffffff"
text = "#edf4ff" if dark else "#102b4e"
muted = "#a9bad0" if dark else "#657891"
bot_bubble = "#26384e" if dark else "#eaf1f8"

st.markdown(
    f"""
    <style>
    :root {{
        color-scheme: {"dark" if dark else "light"};
    }}
    [data-testid="stAppViewContainer"] {{
        background: {page_bg};
    }}
    [data-testid="stHeader"] {{
        background: transparent;
    }}
    .block-container {{
        max-width: 1040px;
        padding: 18px 22px 110px;
        background: {surface};
        border: 1px solid {"#31445d" if dark else "#d7e3ef"};
        border-radius: 26px;
        box-shadow: 0 18px 48px rgba(34, 74, 120, 0.12);
        margin-top: 12px;
    }}
    [data-testid="stVerticalBlock"] {{
        gap: 0.65rem;
    }}
    .chat-brand {{
        display: flex;
        align-items: center;
        gap: 11px;
        color: {text};
        font-size: 24px;
        font-weight: 750;
        letter-spacing: -0.5px;
        line-height: 1.15;
    }}
    .chat-brand span {{
        font-size: 27px;
    }}
    .chat-subtitle {{
        color: {muted};
        font-size: 14px;
        margin: 4px 0 0 38px;
    }}
    [data-testid="stChatMessage"] {{
        border: 0;
        padding: 0.55rem 0.2rem;
    }}
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {{
        background: {bot_bubble};
        color: {text};
        border-radius: 20px;
        padding: 13px 17px;
        line-height: 1.55;
        max-width: min(760px, 85%);
    }}
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"])
    [data-testid="stMarkdownContainer"] {{
        background: #104a9e;
        color: white;
        margin-left: auto;
    }}
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {{
        flex-direction: row-reverse;
    }}
    [data-testid="stChatInput"] {{
        border-radius: 26px;
    }}
    [data-testid="stChatInput"] textarea {{
        background: {"#21334b" if dark else "#f0f5fb"};
        color: {text};
        border-radius: 26px;
    }}
    div.stButton > button {{
        border-radius: 24px;
        border-color: {"#405773" if dark else "#c4d5e8"};
        color: {text};
        background: {surface};
        font-weight: 600;
        min-height: 40px;
    }}
    div.stButton > button:hover {{
        color: #104a9e;
        border-color: #104a9e;
    }}
    .estimate-card {{
        border: 1px solid {"#426b76" if dark else "#b8d7dc"};
        border-radius: 22px;
        padding: 24px;
        margin: 8px 0 18px 46px;
        color: {text};
        box-shadow: 0 10px 24px rgba(20, 70, 95, 0.08);
    }}
    .estimate-kicker {{
        color: #087c83;
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 0.2px;
        text-transform: uppercase;
    }}
    .estimate-caption {{
        color: {muted};
        font-size: 14px;
        margin-top: 20px;
    }}
    .estimate-price {{
        color: #087c83;
        font-size: clamp(36px, 6vw, 52px);
        font-weight: 800;
        line-height: 1.2;
        margin: 0 0 18px;
    }}
    .estimate-price small {{
        font-size: 25px;
    }}
    .estimate-range {{
        font-weight: 700;
        margin-bottom: 14px;
    }}
    .range-track {{
        background: #e7eef5;
        border-radius: 10px;
        height: 8px;
        position: relative;
    }}
    .range-track span {{
        background: #4a9da1;
        border-radius: 10px;
        display: block;
        height: 8px;
        width: 50%;
    }}
    .range-track i {{
        background: #087c83;
        border: 3px solid white;
        border-radius: 50%;
        box-shadow: 0 0 0 1px #087c83;
        height: 18px;
        left: 50%;
        position: absolute;
        top: -5px;
        width: 18px;
    }}
    .range-labels {{
        color: {muted};
        display: flex;
        font-size: 12px;
        justify-content: space-between;
        margin-top: 9px;
    }}
    .estimate-note {{
        background: {bot_bubble};
        border-radius: 18px;
        color: {muted};
        font-size: 13px;
        line-height: 1.6;
        margin-top: 21px;
        padding: 14px 16px;
    }}
    .estimate-note strong {{
        color: {text};
        display: block;
        margin-bottom: 3px;
    }}
    @media (max-width: 640px) {{
        .block-container {{ border-radius: 18px; padding: 12px 10px 100px; }}
        .chat-brand {{ font-size: 19px; }}
        .chat-subtitle {{ font-size: 12px; margin-left: 0; }}
        .estimate-card {{ margin-left: 0; padding: 18px; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

header_left, language_col, theme_col, reset_col = st.columns(
    [5.4, 1.25, 0.8, 1.9],
    vertical_alignment="center",
)
with header_left:
    st.markdown(
        '<div class="chat-brand"><span>🚘</span> Karhbti Price</div>'
        f'<div class="chat-subtitle">{"Estimate the price of your used car in Tunisia" if language == "en" else "Estimez le prix de votre voiture d’occasion en Tunisie"}</div>',
        unsafe_allow_html=True,
    )
with language_col:
    st.segmented_control(
        "Language",
        options=["FR", "EN"],
        key="chatbot_language",
        label_visibility="collapsed",
    )
with theme_col:
    if st.button("☀️" if dark else "☾", key="chatbot_theme", help="Toggle theme"):
        st.session_state.chatbot_dark = not dark
        st.rerun()
with reset_col:
    if st.button(
        "↻  New conversation" if language == "en" else "↻  Nouvelle conversation",
        key="chatbot_reset",
        use_container_width=True,
    ):
        st.session_state.chatbot_state = create_state()
        st.session_state.chatbot_messages = [
            {"role": "assistant", "content": introduction(language)}
        ]
        st.session_state.chatbot_result = None
        st.rerun()

st.divider()

with st.container(height=570, border=False):
    for message in st.session_state.chatbot_messages:
        avatar = "🚘" if message["role"] == "assistant" else None
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    chatbot_result = st.session_state.chatbot_result
    if chatbot_result:
        price = f"{chatbot_result['prix']:,.0f}".replace(",", " ")
        low = f"{chatbot_result['borne_basse']:,.0f}".replace(",", " ")
        high = f"{chatbot_result['borne_haute']:,.0f}".replace(",", " ")
        st.markdown(
            f"""
            <div class="estimate-card">
              <div class="estimate-kicker">✧ &nbsp;{"Your estimate is ready" if language == "en" else "Votre estimation est prête"}</div>
              <div class="estimate-caption">{"Estimated price" if language == "en" else "Prix estimé"}</div>
              <div class="estimate-price">{price} <small>TND</small></div>
              <div class="estimate-range">{("From " + low + " to " + high + " TND") if language == "en" else ("De " + low + " à " + high + " TND")}</div>
              <div class="range-track"><span></span><i></i></div>
              <div class="range-labels">
                <span>{"Low price" if language == "en" else "Prix minimum"} · {low}</span>
                <span>{"High price" if language == "en" else "Prix maximum"} · {high}</span>
              </div>
              <div class="estimate-note">
                <strong>ⓘ &nbsp;{"Important information" if language == "en" else "Information importante"}</strong>
                {"This estimate is for guidance only. The actual price may vary depending on the vehicle’s condition, history, and local market." if language == "en" else "Cette estimation est indicative. Le prix réel peut varier selon l’état du véhicule, son historique et le marché local."}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander(
            "Factors influencing the estimate"
            if language == "en"
            else "Facteurs influençant l’estimation"
        ):
            for factor in chatbot_result["facteurs"]:
                st.write(
                    f"**{factor['variable']}** : {factor['valeur']} — "
                    f"{factor['impact']:+,.0f} TND ({factor['effet']})"
                )
        if st.button(
            "↻  Start again" if language == "en" else "↻  Recommencer",
            type="primary",
            key="chatbot_start_again",
            use_container_width=True,
        ):
            st.session_state.chatbot_state = create_state()
            st.session_state.chatbot_messages = [
                {"role": "assistant", "content": introduction(language)}
            ]
            st.session_state.chatbot_result = None
            st.rerun()

    pending = st.session_state.chatbot_state["pending"]
    suggestions = []
    if pending == "marque":
        suggestions = df["marque"].value_counts().head(4).index.tolist()
    elif pending == "modele":
        make = st.session_state.chatbot_state["features"].get("marque")
        if make:
            suggestions = (
                df.loc[df["marque"] == make, "modele"]
                .value_counts()
                .head(4)
                .index.tolist()
            )
    elif pending == "carburant":
        suggestions = df["carburant"].value_counts().head(4).index.tolist()
    elif pending == "boite":
        suggestions = df["boite"].value_counts().head(4).index.tolist()
    elif pending == "ville":
        suggestions = df["ville"].value_counts().head(4).index.tolist()
    elif pending == "annee":
        suggestions = [str(year) for year in range(annee_max, max(annee_min, annee_max - 3) - 1, -1)]

    if suggestions and not st.session_state.chatbot_result:
        option_columns = st.columns(len(suggestions))
        for index, option in enumerate(suggestions):
            with option_columns[index]:
                if st.button(
                    str(option).title(),
                    key=f"chatbot_suggestion_{pending}_{index}",
                    use_container_width=True,
                ):
                    st.session_state.chatbot_messages.append(
                        {"role": "user", "content": str(option)}
                    )
                    reply, features = process_message(
                        str(option),
                        st.session_state.chatbot_state,
                        catalog,
                        language,
                    )
                    st.session_state.chatbot_messages.append(
                        {"role": "assistant", "content": reply}
                    )
                    if features is not None:
                        st.session_state.chatbot_result = predict(features)
                    st.rerun()

prompt = st.chat_input(
    "Write your answer here..."
    if language == "en"
    else "Écrivez votre réponse ici...",
    key="chatbot_input",
)

if prompt:
    st.session_state.chatbot_messages.append({"role": "user", "content": prompt})
    reply, features = process_message(
        prompt,
        st.session_state.chatbot_state,
        catalog,
        language,
    )
    st.session_state.chatbot_messages.append(
        {"role": "assistant", "content": reply}
    )
    if features is not None:
        st.session_state.chatbot_result = predict(features)
    elif not st.session_state.chatbot_state["completed"]:
        st.session_state.chatbot_result = None
    st.rerun()

with st.expander(
    "Classic estimate form" if language == "en" else "Formulaire d’estimation classique"
):
    st.subheader(
        "Vehicle details" if language == "en" else "Caractéristiques du véhicule"
    )
    col1, col2 = st.columns(2)
    with col1:
        marque = st.selectbox("Make" if language == "en" else "Marque", marques)
        modele = st.selectbox(
            "Model" if language == "en" else "Modèle",
            modeles.get(marque, []),
        )
        annee = st.number_input(
            "Year" if language == "en" else "Année",
            min_value=annee_min,
            max_value=annee_max,
            value=min(2017, annee_max),
        )
        carburant = st.selectbox(
            "Fuel type" if language == "en" else "Carburant",
            carburants,
        )
    with col2:
        boite = st.selectbox(
            "Transmission" if language == "en" else "Boîte de vitesses",
            boites,
        )
        km = st.number_input(
            "Mileage (km)" if language == "en" else "Kilométrage (km)",
            min_value=0,
            max_value=km_max,
            value=min(110000, km_max),
            step=1000,
        )
        ville = st.selectbox("City" if language == "en" else "Ville", villes)
        cv = st.number_input(
            "Fiscal horsepower (CV)" if language == "en" else "Puissance fiscale (CV)",
            min_value=cv_min,
            max_value=cv_max,
            value=max(cv_min, min(cv_median, cv_max)),
        )
    if st.button("Estimate price" if language == "en" else "Estimer le prix"):
        features = {
            "marque": marque,
            "modele": modele,
            "annee": int(annee),
            "kilometrage": int(km),
            "carburant": carburant,
            "boite": boite,
            "puissance_fiscale": int(cv),
            "ville": ville,
        }
        try:
            resultat = predict(features)
            st.metric(
                "Estimated price" if language == "en" else "Prix estimé",
                f"{resultat['prix']:,.0f} TND".replace(",", " "),
            )
            st.write(
                f"{'Indicative range' if language == 'en' else 'Fourchette indicative'}: "
                f"{resultat['borne_basse']:,.0f} – "
                f"{resultat['borne_haute']:,.0f} TND".replace(",", " ")
            )
            st.subheader(
                "Factors influencing the estimate"
                if language == "en"
                else "Facteurs influençant l'estimation"
            )
            for factor in resultat["facteurs"]:
                st.write(
                    f"**{factor['variable']}** : {factor['valeur']} — "
                    f"{factor['impact']:+,.0f} TND ({factor['effet']})"
                )
        except Exception as error:
            st.error(
                f"{'Estimation error' if language == 'en' else 'Erreur lors de l’estimation'}: {error}"
            )
