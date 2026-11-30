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
    .block-container {max-width: 1400px; padding-top: 2rem;}
    .atlas-kicker {color: #51d6b1; font-size: .78rem; letter-spacing: .16em; font-weight: 700;}
    div[data-testid="stMetric"] {background: rgba(90,110,130,.10); border: 1px solid rgba(140,160,180,.18); padding: 14px; border-radius: 12px;}
    .atlas-note {border-left: 3px solid #51d6b1; padding: .65rem .9rem; background: rgba(81,214,177,.07); border-radius: 4px 10px 10px 4px;}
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
    st.markdown('<div class="atlas-kicker">ГЛОБАЛЬНАЯ СВЯЗНОСТЬ · ИССЛЕДОВАТЕЛЬСКИЙ ПРОЕКТ</div>', unsafe_allow_html=True)
    st.title("Internet Atlas")
    st.write("Исследуйте инфраструктуру интернета: сети, маршрутизацию, онлайн-сервисы и причины перебоев связи.")

    try:
        data = country_data("uz")
        values = counts(data)
        cols = st.columns(3)
        for col, (label, value) in zip(cols, values.items()):
            display_label = {
                "ASNs": "Автономные системы (ASN)",
                "IPv4 prefixes": "Префиксы IPv4",
                "IPv6 prefixes": "Префиксы IPv6",
            }[label]
            col.metric(display_label, f"{value:,}")
        st.caption(f"Снимок данных по стране: {data.get('query_time', 'последние доступные данные')} · Узбекистан")
    except RIPEstatError as exc:
        st.warning(f"Данные RIPEstat временно недоступны: {exc}")

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Разделы")
        st.markdown(
            "- **Обзор стран:** сравнение зарегистрированных интернет-ресурсов.\n"
            "- **Обзор ASN:** изучение сетей и обнаруженных соседей BGP.\n"
            "- **Сервисы:** как приложения и игры подключаются к интернет-инфраструктуре.\n"
            "- **Сбои:** повреждения кабелей, сбои маршрутизации, киберинциденты и ограничения."
        )
    with right:
        st.subheader("Сначала факты")
        st.markdown(
            '<div class="atlas-note"><b>Важно:</b> связь BGP не является физическим маршрутом кабеля. '
            'Схема работы сервиса не подтверждает расположение частных серверов. '
            'Измеренные факты, официальные заявления и гипотезы рассматриваются отдельно.</div>',
            unsafe_allow_html=True,
        )
        st.write("Основной регион исследования: **Узбекистан и Центральная Азия**.")
    source_note()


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
        fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), geo=dict(showframe=False, showcoastlines=True))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        melted = frame.melt(id_vars="Country", value_vars=["ASNs", "IPv4 prefixes", "IPv6 prefixes"], var_name="Ресурс", value_name="Количество")
        melted = melted.rename(columns={"Country": "Страна"})
        fig = px.bar(melted, x="Страна", y="Количество", color="Ресурс", barmode="group", title="Количество интернет-ресурсов")
        fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), legend_title_text="")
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
