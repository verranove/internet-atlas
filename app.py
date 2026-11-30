from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from atlas.graph import build_asn_graph
from atlas.ripe import (
    RIPEstatError,
    fetch_asn_neighbours,
    fetch_as_overview,
    fetch_country_resources,
    normalize_asn,
)

st.set_page_config(page_title="Internet Atlas", page_icon="🌐", layout="wide")

COUNTRIES = {
    "Uzbekistan": ("uz", "UZB"),
    "Kazakhstan": ("kz", "KAZ"),
    "Kyrgyzstan": ("kg", "KGZ"),
    "Tajikistan": ("tj", "TJK"),
    "Afghanistan": ("af", "AFG"),
    "Russia": ("ru", "RUS"),
    "Türkiye": ("tr", "TUR"),
    "Germany": ("de", "DEU"),
    "United States": ("us", "USA"),
    "China": ("cn", "CHN"),
    "India": ("in", "IND"),
    "Iran": ("ir", "IRN"),
}

st.markdown(
    """
    <style>
    :root {
        --atlas-bg: #07111d;
        --atlas-panel: #0d1b2a;
        --atlas-panel-2: #102235;
        --atlas-line: rgba(143, 180, 207, .15);
        --atlas-text: #e8f1f8;
        --atlas-muted: #91a8ba;
        --atlas-cyan: #54d6e8;
        --atlas-teal: #56e0bd;
    }
    .stApp {
        background:
            radial-gradient(ellipse at 82% 0%, rgba(20, 104, 137, .17), transparent 34%),
            radial-gradient(ellipse at 5% 24%, rgba(39, 94, 133, .13), transparent 28%),
            var(--atlas-bg);
        color: var(--atlas-text);
    }
    [data-testid="stHeader"] {background: rgba(7, 17, 29, .72);}
    .block-container {max-width: 1460px; padding-top: 1.6rem; padding-bottom: 3.5rem;}
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a1725 0%, #091421 100%);
        border-right: 1px solid var(--atlas-line);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color: var(--atlas-muted);}
    h1, h2, h3 {color: var(--atlas-text) !important; letter-spacing: -.025em;}
    h1 {font-weight: 720 !important;}
    p, li, label {color: #c4d3df;}
    .atlas-kicker, .section-eyebrow {
        color: var(--atlas-teal); font-size: .72rem; letter-spacing: .17em;
        font-weight: 800; text-transform: uppercase;
    }
    .hero-shell {
        position: relative; overflow: hidden; display: grid;
        grid-template-columns: minmax(0, 1.12fr) minmax(260px, .88fr);
        align-items: center; gap: 1.3rem; min-height: 340px;
        padding: clamp(1.5rem, 4vw, 3.3rem);
        border: 1px solid rgba(100, 200, 220, .22); border-radius: 26px;
        background:
            radial-gradient(circle at 78% 46%, rgba(29, 142, 173, .23), transparent 34%),
            linear-gradient(115deg, #0d2031 0%, #0a1928 55%, #0a1d2c 100%);
        box-shadow: 0 24px 70px rgba(0, 0, 0, .2), inset 0 1px rgba(255,255,255,.035);
        margin-bottom: 1.7rem;
    }
    .hero-copy {position: relative; z-index: 2; max-width: 680px;}
    .hero-label {color: #70e4d0; font-size: .72rem; font-weight: 800; letter-spacing: .2em; text-transform: uppercase;}
    .hero-title {font-size: clamp(2.25rem, 4.4vw, 4.1rem); font-weight: 760; line-height: 1.03; letter-spacing: -.055em; color: #f1f7fb; margin: .85rem 0 1rem;}
    .hero-description {font-size: 1.04rem; line-height: 1.7; max-width: 610px; color: #a9bfce;}
    .hero-tags {display: flex; flex-wrap: wrap; gap: .55rem; margin-top: 1.55rem;}
    .hero-tag {font-size: .67rem; letter-spacing: .1em; color: #b7dce2; border: 1px solid rgba(91, 211, 216, .24); border-radius: 99px; padding: .42rem .7rem; background: rgba(61, 167, 177, .07);}
    .hero-art {min-width: 0; opacity: .96; filter: drop-shadow(0 0 25px rgba(45, 193, 216, .12));}
    .hero-art svg {display: block; width: 100%; max-height: 330px;}
    .section-eyebrow {margin: .5rem 0 .45rem;}
    .section-heading {font-size: 1.55rem; font-weight: 700; color: var(--atlas-text); margin: 0 0 1rem;}
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(18, 43, 62, .92), rgba(10, 27, 42, .95));
        border: 1px solid var(--atlas-line); padding: 18px 20px; border-radius: 17px;
        box-shadow: 0 12px 30px rgba(0,0,0,.12); min-height: 112px;
    }
    div[data-testid="stMetricLabel"] {color: #9bb4c5 !important; font-size: .83rem;}
    div[data-testid="stMetricValue"] {color: #effaff !important; font-weight: 730;}
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(145deg, rgba(16, 36, 54, .72), rgba(10, 25, 39, .75));
        border: 1px solid var(--atlas-line); border-radius: 17px;
    }
    .atlas-note {
        border: 1px solid rgba(85, 216, 191, .2); border-left: 3px solid var(--atlas-teal);
        padding: 1rem 1.1rem; background: rgba(53, 173, 148, .07); border-radius: 8px 14px 14px 8px;
        color: #bdd4df; line-height: 1.65;
    }
    .stButton > button {
        background: linear-gradient(105deg, #1b9eaa, #32bca3); color: #04151b;
        border: 0; border-radius: 10px; font-weight: 750; min-height: 2.7rem;
        box-shadow: 0 8px 22px rgba(25, 177, 170, .16);
    }
    .stButton > button:hover {background: linear-gradient(105deg, #36b8c5, #5be0bf); color: #04151b; border: 0;}
    [data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-baseweb="textarea"] > div {
        background: #0d1d2c; border-color: rgba(145, 180, 205, .22); border-radius: 10px;
    }
    [data-testid="stDataFrame"], [data-testid="stPlotlyChart"] {
        border: 1px solid var(--atlas-line); border-radius: 15px; overflow: hidden;
    }
    [data-testid="stAlert"] {border-radius: 13px;}
    hr {border-color: var(--atlas-line);}
    @media (max-width: 760px) {
        .block-container {padding-top: 1rem;}
        .hero-shell {grid-template-columns: 1fr; min-height: 0; padding: 1.4rem;}
        .hero-art {max-width: 420px; margin: 0 auto; width: 100%;}
        .hero-title {font-size: 2.35rem;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=900, show_spinner=False)
def country_data(code: str) -> dict:
    return fetch_country_resources(code)


@st.cache_data(ttl=900, show_spinner=False)
def asn_overview(asn: str) -> dict:
    return fetch_as_overview(asn)


@st.cache_data(ttl=900, show_spinner=False)
def asn_neighbours(asn: str) -> dict:
    return fetch_asn_neighbours(asn)


def counts(data: dict) -> dict[str, int]:
    resources = data.get("resources", {})
    return {
        "ASNs": len(resources.get("asn", [])),
        "IPv4 prefixes": len(resources.get("ipv4", [])),
        "IPv6 prefixes": len(resources.get("ipv6", [])),
    }


def source_note() -> None:
    st.caption(
        "Источник: RIPE NCC RIPEstat. Количество ресурсов в реестре не отражает скорость, "
        "использование или качество интернет-соединения."
    )


def overview_page() -> None:
    st.markdown(
        """
        <section class="hero-shell">
          <div class="hero-copy">
            <div class="hero-label">GLOBAL CONNECTIVITY · OPEN NETWORK DATA</div>
            <div class="hero-title">Исследуйте инфраструктуру глобального интернета</div>
            <div class="hero-description">
              От подводных кабелей и автономных систем до маршрутизации, онлайн-сервисов
              и причин перебоев связи. Данные, визуализации и объяснения — в одном месте.
            </div>
            <div class="hero-tags">
              <span class="hero-tag">NETWORKS</span>
              <span class="hero-tag">BGP & ASN</span>
              <span class="hero-tag">GLOBAL CONNECTIVITY</span>
              <span class="hero-tag">OPEN DATA</span>
            </div>
          </div>
          <div class="hero-art" aria-hidden="true">
            <svg viewBox="0 0 560 390" role="img">
              <defs>
                <radialGradient id="orbFill" cx="42%" cy="35%" r="70%">
                  <stop offset="0%" stop-color="#1e7186" stop-opacity=".33"/>
                  <stop offset="100%" stop-color="#0a2233" stop-opacity=".04"/>
                </radialGradient>
                <linearGradient id="orbStroke" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stop-color="#6ce8d0" stop-opacity=".8"/>
                  <stop offset="100%" stop-color="#45a9ef" stop-opacity=".38"/>
                </linearGradient>
                <filter id="orbGlow"><feGaussianBlur stdDeviation="3.5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
              </defs>
              <circle cx="282" cy="190" r="145" fill="url(#orbFill)" stroke="url(#orbStroke)" stroke-width="1.5"/>
              <ellipse cx="282" cy="190" rx="145" ry="52" fill="none" stroke="#55c9d7" stroke-opacity=".36"/>
              <ellipse cx="282" cy="190" rx="145" ry="102" fill="none" stroke="#55c9d7" stroke-opacity=".22"/>
              <ellipse cx="282" cy="190" rx="60" ry="145" fill="none" stroke="#55c9d7" stroke-opacity=".28"/>
              <ellipse cx="282" cy="190" rx="108" ry="145" fill="none" stroke="#55c9d7" stroke-opacity=".2"/>
              <path d="M159 132 C203 91 224 116 248 141 S305 173 350 121 S402 109 417 143" fill="none" stroke="#55d9c8" stroke-opacity=".65" stroke-width="1.6"/>
              <path d="M155 224 C205 190 222 240 264 232 S324 179 371 218 S403 260 420 235" fill="none" stroke="#55b8ef" stroke-opacity=".7" stroke-width="1.6"/>
              <path d="M205 67 C231 121 256 126 282 190 S337 265 355 313" fill="none" stroke="#55d9c8" stroke-opacity=".42" stroke-width="1.4"/>
              <path d="M118 190 L202 143 L282 190 L366 150 L454 184" fill="none" stroke="#50bfe1" stroke-opacity=".5" stroke-width="1.3"/>
              <path d="M177 277 L241 235 L282 190 L342 244 L401 292" fill="none" stroke="#50bfe1" stroke-opacity=".45" stroke-width="1.3"/>
              <g filter="url(#orbGlow)" fill="#8af4dc">
                <circle cx="202" cy="143" r="5"/><circle cx="248" cy="141" r="4"/><circle cx="350" cy="121" r="5"/>
                <circle cx="417" cy="143" r="4"/><circle cx="155" cy="224" r="4"/><circle cx="264" cy="232" r="5"/>
                <circle cx="371" cy="218" r="5"/><circle cx="454" cy="184" r="4"/><circle cx="241" cy="235" r="3.5"/>
                <circle cx="342" cy="244" r="4"/><circle cx="282" cy="190" r="7" fill="#d2fff3"/>
              </g>
              <g fill="none" stroke="#69d8ed" stroke-opacity=".5">
                <circle cx="202" cy="143" r="11"/><circle cx="350" cy="121" r="12"/>
                <circle cx="371" cy="218" r="11"/><circle cx="282" cy="190" r="17"/>
              </g>
              <g fill="#7fa7bd" fill-opacity=".25">
                <circle cx="84" cy="111" r="2"/><circle cx="468" cy="92" r="2"/><circle cx="480" cy="280" r="2"/>
                <circle cx="130" cy="320" r="2"/><circle cx="425" cy="335" r="2"/><circle cx="92" cy="250" r="2"/>
              </g>
            </svg>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-eyebrow">NETWORK SNAPSHOT · UZBEKISTAN</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-heading">Интернет-ресурсы страны</div>', unsafe_allow_html=True)
    try:
        data = country_data("uz")
        values = counts(data)
        cols = st.columns(3)
        labels = {
            "ASNs": "Автономные системы (ASN)",
            "IPv4 prefixes": "Префиксы IPv4",
            "IPv6 prefixes": "Префиксы IPv6",
        }
        for col, (label, value) in zip(cols, values.items()):
            col.metric(labels[label], f"{value:,}")
        st.caption(f"Последний снимок RIPEstat: {data.get('query_time', 'время не указано')} · Значения относятся к реестру, а не к скорости соединения.")
    except RIPEstatError as exc:
        st.warning(f"Данные RIPEstat временно недоступны: {exc}")

    st.markdown('<div class="section-eyebrow">EXPLORE THE ATLAS</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-heading">Что можно исследовать</div>', unsafe_allow_html=True)
    cards = st.columns(3)
    sections = [
        ("01", "Страны и регионы", "Сравнивайте зарегистрированные интернет-ресурсы разных стран и регионов."),
        ("02", "Провайдеры и ASN", "Изучайте автономные системы и обнаруженные связи между сетями через BGP."),
        ("03", "Онлайн-сервисы", "Разбирайтесь, как приложения, игры и облачные платформы используют интернет."),
        ("04", "Сбои и устойчивость", "Изучайте причины перебоев: кабели, маршрутизация, DDoS и ограничения."),
        ("05", "Диагностика сети", "Используйте базовые инструменты для проверки DNS, доступности и маршрута."),
        ("06", "Источники и методы", "Проверяйте происхождение данных, ограничения и методологию проекта."),
    ]
    for index, (number, title, description) in enumerate(sections):
        with cards[index % 3]:
            with st.container(border=True):
                st.markdown(f'<div class="section-eyebrow">ATLAS MODULE {number}</div>', unsafe_allow_html=True)
                st.markdown(f"**{title}**")
                st.caption(description)

    st.markdown(
        '<div class="atlas-note"><b>Как читать данные:</b> BGP-связь не означает прямое физическое соединение кабелем. '
        'Схема сервиса не подтверждает расположение его частных серверов. В проекте важно различать измеренные факты, '
        'официальные заявления и гипотезы.</div>',
        unsafe_allow_html=True,
    )
    st.caption("Основной регион исследования — Узбекистан и Центральная Азия. Данные RIPE NCC RIPEstat обновляются по мере доступности источника.")


def country_page() -> None:
    st.title("Обзор стран")
    st.write("Сравнение зарегистрированных интернет-ресурсов выбранных стран.")
    selected = st.multiselect(
        "Страны",
        list(COUNTRIES),
        default=["Uzbekistan", "Kazakhstan", "Kyrgyzstan", "Tajikistan"],
        format_func=lambda name: {
            "Uzbekistan": "Узбекистан", "Kazakhstan": "Казахстан",
            "Kyrgyzstan": "Кыргызстан", "Tajikistan": "Таджикистан",
            "Afghanistan": "Афганистан", "Russia": "Россия",
            "Türkiye": "Турция", "Germany": "Германия",
            "United States": "США", "China": "Китай",
            "India": "Индия", "Iran": "Иран",
        }[name],
        max_selections=8,
    )
    if not selected:
        st.info("Выберите хотя бы одну страну.")
        return

    rows = []
    progress = st.progress(0, text="Загрузка данных RIPEstat…")
    for index, name in enumerate(selected, start=1):
        code, iso3 = COUNTRIES[name]
        try:
            data = country_data(code)
            country_ru = {
                "Uzbekistan": "Узбекистан", "Kazakhstan": "Казахстан",
                "Kyrgyzstan": "Кыргызстан", "Tajikistan": "Таджикистан",
                "Afghanistan": "Афганистан", "Russia": "Россия",
                "Türkiye": "Турция", "Germany": "Германия",
                "United States": "США", "China": "Китай",
                "India": "Индия", "Iran": "Иран",
            }[name]
            rows.append({"Country": country_ru, "ISO-3": iso3, **counts(data), "Snapshot": data.get("query_time", "Последние данные")})
        except RIPEstatError as exc:
            st.warning(f"{name}: {exc}")
        progress.progress(index / len(selected), text=f"Проверена страна: {name}")
    progress.empty()

    if not rows:
        st.error("Данные не получены. Попробуйте позже.")
        return

    frame = pd.DataFrame(rows)
    metric = st.selectbox(
        "Показатель на карте",
        ["ASNs", "IPv4 prefixes", "IPv6 prefixes"],
        format_func=lambda value: {
            "ASNs": "Номера автономных систем (ASN)",
            "IPv4 prefixes": "Префиксы IPv4",
            "IPv6 prefixes": "Префиксы IPv6",
        }[value],
    )
    left, right = st.columns([1.2, 1])
    with left:
        fig = px.choropleth(
            frame, locations="ISO-3", color=metric, hover_name="Country",
            color_continuous_scale="Tealgrn", title=f"{ {'ASNs': 'Количество ASN', 'IPv4 prefixes': 'Количество префиксов IPv4', 'IPv6 prefixes': 'Количество префиксов IPv6'}[metric] } по выбранным странам",
        )
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#d5e4ee"), margin=dict(l=0, r=0, t=50, b=0), geo=dict(showframe=False, showcoastlines=True, bgcolor="rgba(0,0,0,0)"))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        melted = frame.melt(id_vars="Country", value_vars=["ASNs", "IPv4 prefixes", "IPv6 prefixes"], var_name="Ресурс", value_name="Количество")
        melted = melted.rename(columns={"Country": "Страна"})
        fig = px.bar(melted, x="Страна", y="Количество", color="Ресурс", barmode="group", title="Количество интернет-ресурсов")
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#d5e4ee"), margin=dict(l=0, r=0, t=50, b=0), legend_title_text="")
        st.plotly_chart(fig, use_container_width=True)

    display_frame = frame.drop(columns=["ISO-3"]).rename(columns={
        "Country": "Страна", "ASNs": "Автономные системы (ASN)",
        "IPv4 prefixes": "Префиксы IPv4", "IPv6 prefixes": "Префиксы IPv6",
        "Snapshot": "Дата снимка",
    })
    st.dataframe(display_frame, use_container_width=True, hide_index=True)
    st.info("Это количество ресурсов в реестрах. Оно не отражает объём трафика, скорость и качество интернета или маршрут конкретного пользователя.")
    source_note()


def asn_page() -> None:
    st.title("Обзор ASN")
    st.write("Изучите автономную систему и соседние сети, обнаруженные в данных маршрутизации RIPE.")
    raw_asn = st.text_input("ASN", value="3333", placeholder="Например: AS3333")
    limit = st.slider("Количество соседних сетей", 5, 30, 15)

    if st.button("Исследовать ASN", type="primary"):
        try:
            asn = normalize_asn(raw_asn)
            details = asn_overview(asn)
            peers = asn_neighbours(asn)
            st.session_state["asn_result"] = (asn, details, peers, limit)
        except (ValueError, RIPEstatError) as exc:
            st.error(str(exc))

    result = st.session_state.get("asn_result")
    if not result:
        st.caption("Введите ASN и нажмите «Исследовать ASN».")
        return

    asn, details, peers, shown = result
    col1, col2 = st.columns(2)
    col1.metric("Сеть", asn)
    col1.write(f"**Владелец:** {details.get('holder') or 'Не указан'}")
    col1.write(f"**Анонсируется:** {'Да' if details.get('announced') else 'Нет / нет данных'}")
    neighbour_counts = peers.get("neighbour_counts", {})
    col2.metric("Уникальные обнаруженные соседи", neighbour_counts.get("unique", "—"))
    col2.write(f"**Слева:** {neighbour_counts.get('left', '—')} · **Справа:** {neighbour_counts.get('right', '—')}")

    records = peers.get("neighbours", [])
    if not records:
        st.info("Для этого ASN данные о соседних сетях не найдены.")
        return

    graph = build_asn_graph(asn, records, max_nodes=shown)
    if graph["nodes"]:
        fig = go.Figure()
        for first, second in graph["edges"]:
            fig.add_trace(go.Scatter(
                x=[first[0], second[0]], y=[first[1], second[1]], mode="lines",
                line=dict(width=1, color="rgba(90,160,170,.5)"), hoverinfo="skip", showlegend=False,
            ))
        fig.add_trace(go.Scatter(
            x=[node["x"] for node in graph["nodes"]],
            y=[node["y"] for node in graph["nodes"]],
            mode="markers+text",
            text=[node["label"] for node in graph["nodes"]],
            textposition="top center",
            marker=dict(size=[27 if node["central"] else 17 for node in graph["nodes"]],
                        color=["#51d6b1" if node["central"] else "#4d8ecb" for node in graph["nodes"]]),
            hovertext=[node["hover"] for node in graph["nodes"]],
            hoverinfo="text", showlegend=False,
        ))
        fig.update_layout(title="Обнаруженные связи между автономными системами", height=500,
                          xaxis=dict(visible=False), yaxis=dict(visible=False),
                          margin=dict(l=5, r=5, t=50, b=5),
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    table = []
    for item in records[:shown]:
        table.append({
            "ASN соседней сети": f"AS{item.get('asn', '—')}",
            "Положение": item.get("type", item.get("position", "—")),
            "Количество маршрутов": item.get("power", item.get("path_count", "—")),
            "Соседи IPv4": item.get("v4_peers", "—"),
            "Соседи IPv6": item.get("v6_peers", "—"),
        })
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)
    st.caption("Соседи BGP определяются по маршрутам передачи данных. Это не доказывает наличие прямого физического кабельного соединения.")


SERVICE_FLOWS = {
    "Telegram": ["Ваше устройство", "Wi-Fi / мобильный оператор", "DNS и маршрутизация интернета", "Инфраструктура Telegram"],
    "Call of Duty: Mobile": ["Ваше устройство", "Wi-Fi / мобильный оператор", "Сервисы входа и подбора игроков", "Региональный игровой сервер"],
    "Mobile Legends: Bang Bang": ["Ваше устройство", "Wi-Fi / мобильный оператор", "Сервисы входа и подбора игроков", "Региональный игровой сервер"],
    "Microsoft Word / Excel": ["Ваше устройство", "Wi-Fi / мобильный оператор", "Сервисы входа Microsoft и облачные службы", "OneDrive / SharePoint при работе с облачными файлами"],
    "YouTube": ["Ваше устройство", "Wi-Fi / мобильный оператор", "Серверы сервисов Google", "CDN или ближайший кэш видеоконтента"],
}


def services_page() -> None:
    st.title("Как работают сервисы")
    st.write("Упрощённая схема этапов соединения между вашим устройством и онлайн-сервисом.")
    service = st.selectbox("Выберите сервис", list(SERVICE_FLOWS))
    for index, stage in enumerate(SERVICE_FLOWS[service], start=1):
        st.container(border=True).markdown(f"**{index}. {stage}**")
    st.warning(
        "Это концептуальная схема, а не подтверждённый список расположения частных серверов. "
        "Игровые серверы и регионы могут меняться. Сведения о конкретных провайдерах "
        "будут публиковаться только при наличии официальной документации или повторяемых измерений."
    )
    if service == "Telegram":
        st.markdown("[Технический FAQ Telegram](https://core.telegram.org/techfaq)")
    elif service.startswith("Microsoft"):
        st.markdown("[Принципы сетевого подключения Microsoft 365](https://learn.microsoft.com/en-us/microsoft-365/enterprise/microsoft-365-network-connectivity-principles)")


def outages_page() -> None:
    st.title("Сбои, устойчивость и геополитика")
    scenario = st.selectbox("Сценарий сбоя", [
        "Повреждение подводного или наземного оптоволоконного кабеля", "Сбой маршрутизации BGP", "DDoS-атака",
        "Отключение питания или сбой дата-центра", "Ограничения со стороны государства",
        "Физические или киберинциденты, связанные с войной",
    ])
    explanations = {
        "Повреждение подводного или наземного оптоволоконного кабеля": "Повреждается кабель или береговая станция. Трафик может пойти обходным маршрутом, но оставшиеся каналы могут быть перегружены.",
        "Сбой маршрутизации BGP": "Маршруты могут быть отозваны или ошибочно объявлены. Некоторые ресурсы становятся недоступны, хотя локальное подключение продолжает работать.",
        "DDoS-атака": "Целевая система или вышестоящая сеть перегружается потоком запросов. Защита фильтрует трафик, что может увеличить задержку или временно нарушить работу сервисов.",
        "Отключение питания или сбой дата-центра": "Отключение электричества, охлаждения или связи в дата-центре может повлиять на серверы и сетевое оборудование.",
        "Ограничения со стороны государства": "Блокировки, ограничение скорости или распоряжения об отключении могут затронуть отдельные сервисы, протоколы или доступ к интернету в целом.",
        "Физические или киберинциденты, связанные с войной": "Военные конфликты повышают риски для кабелей, энергосистем, дата-центров, спутников и операторов связи. Совпадение по времени само по себе не доказывает причинно-следственную связь.",
    }
    st.info(explanations[scenario])
    st.subheader("Базовая диагностика на компьютере")
    st.code("ping 1.1.1.1 -n 20\ntracert 1.1.1.1\nnslookup telegram.org", language="powershell")
    st.caption("Эти команды помогают проверить доступность узла, маршрут и работу DNS. Одного теста недостаточно, чтобы определить причину сбоя.")
    st.subheader("Источники данных о сбоях")
    st.markdown(
        "- [IODA](https://ioda.inetintel.cc.gatech.edu/) — наблюдение за перебоями в работе интернета.\n"
        "- [OONI](https://ooni.org/) — измерения цензуры и сетевых ограничений.\n"
        "- [RIPE Atlas](https://atlas.ripe.net/) — распределённые активные измерения интернета."
    )


def sources_page() -> None:
    st.title("Источники и методология")
    st.markdown(
        """
        **Данные в реальном времени в версии 0.1**
        - [API данных RIPEstat](https://stat.ripe.net/docs/data-api/ripestat-data-api)
        - [Список ресурсов страны](https://stat.ripe.net/docs/data-api/api-endpoints/country-resource-list.html)
        - [Обзор автономной системы](https://stat.ripe.net/docs/data-api/api-endpoints/as-overview.html)
        - [Соседние автономные системы](https://stat.ripe.net/docs/data-api/api-endpoints/asn-neighbours.html)

        **Дополнительные источники для исследования**
        - [RIPE Atlas](https://atlas.ripe.net/)
        - [PeeringDB](https://www.peeringdb.com/)
        - [CAIDA](https://www.caida.org/)
        - [IODA](https://ioda.inetintel.cc.gatech.edu/)
        - [OONI](https://ooni.org/)
        - [TeleGeography Submarine Cable Map](https://www.submarinecablemap.com/)
        """
    )
    st.caption("Internet Atlas — независимый образовательный проект, не связанный с перечисленными организациями.")


with st.sidebar:
    st.markdown("## 🌐 Internet Atlas")
    st.caption("Карта инфраструктуры глобального интернета")
    page = st.radio("Разделы", [
        "Главная", "Обзор стран", "Обзор ASN",
        "Как работают сервисы", "Сбои и геополитика", "Источники и методология",
    ], label_visibility="collapsed")
    st.divider()
    st.caption("Версия 0.1 · Исследовательский прототип")
    st.caption(f"{datetime.now(timezone.utc).date().isoformat()} UTC")

if page == "Главная":
    overview_page()
elif page == "Обзор стран":
    country_page()
elif page == "Обзор ASN":
    asn_page()
elif page == "Как работают сервисы":
    services_page()
elif page == "Сбои и геополитика":
    outages_page()
else:
    sources_page()

st.divider()
st.subheader("Как читать данные: короткий справочник")
st.markdown(
    """
    **Что показывает каждый раздел**
    - **Обзор стран** — сколько интернет-сетей и IP-диапазонов зарегистрировано в стране. Это не показатель скорости интернета.
    - **Обзор ASN** — информация об отдельной сети и о том, с какими сетями она обменивается маршрутами.
    - **Как работают сервисы** — упрощённый путь от вашего устройства до приложения или сайта.
    - **Сбои и геополитика** — возможные причины отключений и способы проверить проблему.
    - **Источники и методология** — откуда берутся данные и насколько им можно доверять.

    **Основные термины**
    - **ASN** — номер автономной системы: идентификатор сети оператора, компании или организации.
    - **IPv4 / IPv6** — версии интернет-адресов, по которым устройства и серверы находят друг друга.
    - **Префикс IP** — диапазон адресов, который объявляет сеть. Больше префиксов не означает более быстрый интернет.
    - **BGP** — протокол, с помощью которого большие сети сообщают друг другу, куда направлять интернет-трафик.
    - **BGP-сосед** — сеть, с которой обнаружен обмен маршрутами. Это не обязательно прямое кабельное соединение.
    - **DNS** — система, которая переводит имя сайта (например, youtube.com) в IP-адрес.
    - **CDN / кэш** — серверы, которые хранят копии контента ближе к пользователям, чтобы быстрее загружать видео и файлы.
    - **Ping** — проверка доступности узла и времени ответа. Чем меньше задержка, тем обычно отзывчивее соединение.
    - **Потеря пакетов** — доля данных, которые не дошли до адресата. Высокая потеря может вызывать зависания и разрывы.
    - **Traceroute / tracert** — показывает промежуточные узлы на пути к адресу; часть узлов может не отвечать на проверку.

    **Как делать выводы**
    Сравнивайте данные за одинаковый период и проверяйте несколько независимых источников. Один график или один неудачный тест не доказывает причину сбоя. Если сайт не открывается, проверьте отдельно DNS, доступность IP и маршрут.
    """
)
