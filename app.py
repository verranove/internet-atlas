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
        "Source: RIPE NCC RIPEstat. Registry resource counts are not internet-speed, "
        "usage or service-quality measurements."
    )


def overview_page() -> None:
    st.markdown('<div class="atlas-kicker">GLOBAL CONNECTIVITY · RESEARCH PROJECT</div>', unsafe_allow_html=True)
    st.title("Internet Atlas")
    st.write("Explore the infrastructure behind the internet — networks, routing, services and connectivity disruptions.")

    try:
        data = country_data("uz")
        values = counts(data)
        cols = st.columns(3)
        for col, (label, value) in zip(cols, values.items()):
            col.metric(label, f"{value:,}")
        st.caption(f"Country snapshot: {data.get('query_time', 'latest available data')} · Uzbekistan")
    except RIPEstatError as exc:
        st.warning(f"RIPEstat data is temporarily unavailable: {exc}")

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Explore")
        st.markdown(
            "- **Country Explorer:** compare registered internet resources.\n"
            "- **ASN Explorer:** inspect networks and observed BGP neighbours.\n"
            "- **Services:** understand how apps and games reach online infrastructure.\n"
            "- **Outages:** study cable cuts, routing failures, cyber incidents and restrictions."
        )
    with right:
        st.subheader("Evidence first")
        st.markdown(
            '<div class="atlas-note"><b>Important:</b> a BGP relationship is not a physical cable route. '
            'A service-flow diagram is not a verified map of private server locations. '
            'We label measured facts, official statements and hypotheses separately.</div>',
            unsafe_allow_html=True,
        )
        st.write("Initial regional focus: **Uzbekistan and Central Asia**.")
    source_note()


def country_page() -> None:
    st.title("Country Explorer")
    st.write("Compare the internet number resources associated with selected countries.")
    selected = st.multiselect(
        "Countries",
        list(COUNTRIES),
        default=["Uzbekistan", "Kazakhstan", "Kyrgyzstan", "Tajikistan"],
        max_selections=8,
    )
    if not selected:
        st.info("Select at least one country.")
        return

    rows = []
    progress = st.progress(0, text="Loading RIPEstat data…")
    for index, name in enumerate(selected, start=1):
        code, iso3 = COUNTRIES[name]
        try:
            data = country_data(code)
            rows.append({"Country": name, "ISO-3": iso3, **counts(data), "Snapshot": data.get("query_time", "Latest")})
        except RIPEstatError as exc:
            st.warning(f"{name}: {exc}")
        progress.progress(index / len(selected), text=f"Checked {name}")
    progress.empty()

    if not rows:
        st.error("No data returned. Please try again later.")
        return

    frame = pd.DataFrame(rows)
    metric = st.selectbox("Map metric", ["ASNs", "IPv4 prefixes", "IPv6 prefixes"])
    left, right = st.columns([1.2, 1])
    with left:
        fig = px.choropleth(
            frame, locations="ISO-3", color=metric, hover_name="Country",
            color_continuous_scale="Tealgrn", title=f"{metric} in selected countries",
        )
        fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), geo=dict(showframe=False, showcoastlines=True))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        melted = frame.melt(id_vars="Country", value_vars=["ASNs", "IPv4 prefixes", "IPv6 prefixes"], var_name="Resource", value_name="Count")
        fig = px.bar(melted, x="Country", y="Count", color="Resource", barmode="group", title="Resource counts")
        fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), legend_title_text="")
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(frame.drop(columns=["ISO-3"]), use_container_width=True, hide_index=True)
    st.info("These are registry counts. They do not show traffic volume, internet speed, quality or the route taken by a particular user.")
    source_note()


def asn_page() -> None:
    st.title("ASN Explorer")
    st.write("Inspect an Autonomous System and the neighbours observed in RIPE routing data.")
    raw_asn = st.text_input("ASN", value="3333", placeholder="Example: AS3333")
    limit = st.slider("Neighbours to display", 5, 30, 15)

    if st.button("Explore ASN", type="primary"):
        try:
            asn = normalize_asn(raw_asn)
            details = asn_overview(asn)
            peers = asn_neighbours(asn)
            st.session_state["asn_result"] = (asn, details, peers, limit)
        except (ValueError, RIPEstatError) as exc:
            st.error(str(exc))

    result = st.session_state.get("asn_result")
    if not result:
        st.caption("Enter an ASN and select Explore ASN.")
        return

    asn, details, peers, shown = result
    col1, col2 = st.columns(2)
    col1.metric("Network", asn)
    col1.write(f"**Holder:** {details.get('holder') or 'Not listed'}")
    col1.write(f"**Announced:** {'Yes' if details.get('announced') else 'No / not visible'}")
    neighbour_counts = peers.get("neighbour_counts", {})
    col2.metric("Observed unique neighbours", neighbour_counts.get("unique", "—"))
    col2.write(f"**Left:** {neighbour_counts.get('left', '—')} · **Right:** {neighbour_counts.get('right', '—')}")

    records = peers.get("neighbours", [])
    if not records:
        st.info("No neighbour observations were returned for this ASN.")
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
        fig.update_layout(title="Observed AS-neighbour relationships", height=500,
                          xaxis=dict(visible=False), yaxis=dict(visible=False),
                          margin=dict(l=5, r=5, t=50, b=5),
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    table = []
    for item in records[:shown]:
        table.append({
            "Neighbour ASN": f"AS{item.get('asn', '—')}",
            "Position": item.get("type", item.get("position", "—")),
            "Path count": item.get("power", item.get("path_count", "—")),
            "IPv4 peers": item.get("v4_peers", "—"),
            "IPv6 peers": item.get("v6_peers", "—"),
        })
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)
    st.caption("BGP neighbours are observed in routing paths. They do not prove a direct physical cable connection.")


SERVICE_FLOWS = {
    "Telegram": ["Your device", "Wi-Fi / mobile operator", "DNS and internet routing", "Telegram service infrastructure"],
    "Call of Duty: Mobile": ["Your device", "Wi-Fi / mobile operator", "Login and matchmaking services", "Regional game session server"],
    "Mobile Legends: Bang Bang": ["Your device", "Wi-Fi / mobile operator", "Login and matchmaking services", "Regional game session server"],
    "Microsoft Word / Excel": ["Your device", "Wi-Fi / mobile operator", "Microsoft sign-in and cloud services", "OneDrive / SharePoint when cloud files are used"],
    "YouTube": ["Your device", "Wi-Fi / mobile operator", "Google service endpoints", "CDN or nearby video cache"],
}


def services_page() -> None:
    st.title("How Services Connect")
    st.write("A simplified model of the stages between your device and an online service.")
    service = st.selectbox("Choose a service", list(SERVICE_FLOWS))
    for index, stage in enumerate(SERVICE_FLOWS[service], start=1):
        st.container(border=True).markdown(f"**{index}. {stage}**")
    st.warning(
        "This is a conceptual flow, not a verified list of private server locations. "
        "Game endpoints and regions can change. We will publish provider-specific details "
        "only when supported by official documentation or repeatable measurements."
    )
    if service == "Telegram":
        st.markdown("[Telegram technical FAQ](https://core.telegram.org/techfaq)")
    elif service.startswith("Microsoft"):
        st.markdown("[Microsoft 365 network connectivity principles](https://learn.microsoft.com/en-us/microsoft-365/enterprise/microsoft-365-network-connectivity-principles)")


def outages_page() -> None:
    st.title("Outages, Resilience & Geopolitics")
    scenario = st.selectbox("Disruption scenario", [
        "Submarine or terrestrial fibre cut", "BGP routing incident", "DDoS attack",
        "Power or data-centre outage", "Government-imposed restrictions",
        "War-related physical or cyber disruption",
    ])
    explanations = {
        "Submarine or terrestrial fibre cut": "A cable or landing facility is damaged. Traffic may reroute, but remaining paths can become congested.",
        "BGP routing incident": "Routes can be withdrawn or incorrectly announced. Some destinations may become unreachable while local access still works.",
        "DDoS attack": "A target or upstream network is flooded. Mitigation can filter traffic, add latency or temporarily affect services.",
        "Power or data-centre outage": "Loss of power, cooling or facility connectivity can affect servers and network equipment.",
        "Government-imposed restrictions": "Blocking, throttling or shutdown orders can affect selected services, protocols or wider connectivity.",
        "War-related physical or cyber disruption": "Conflict can increase risks to cables, power systems, data centres, satellites and network operators. Timing alone does not prove causation.",
    }
    st.info(explanations[scenario])
    st.subheader("Basic checks on your own computer")
    st.code("ping 1.1.1.1 -n 20\ntracert 1.1.1.1\nnslookup telegram.org", language="powershell")
    st.caption("These checks help examine reachability, route visibility and DNS. One test cannot identify the cause of an outage.")
    st.subheader("Future incident data")
    st.markdown(
        "- [IODA](https://ioda.inetintel.cc.gatech.edu/) — internet outage observations.\n"
        "- [OONI](https://ooni.org/) — measurements of censorship and network interference.\n"
        "- [RIPE Atlas](https://atlas.ripe.net/) — distributed active internet measurements."
    )


def sources_page() -> None:
    st.title("Sources & Methodology")
    st.markdown(
        """
        **Live data in version 0.1**
        - [RIPEstat Data API](https://stat.ripe.net/docs/data-api/ripestat-data-api)
        - [Country Resource List](https://stat.ripe.net/docs/data-api/api-endpoints/country-resource-list.html)
        - [AS Overview](https://stat.ripe.net/docs/data-api/api-endpoints/as-overview.html)
        - [ASN Neighbours](https://stat.ripe.net/docs/data-api/api-endpoints/asn-neighbours.html)

        **Planned research sources**
        - [RIPE Atlas](https://atlas.ripe.net/)
        - [PeeringDB](https://www.peeringdb.com/)
        - [CAIDA](https://www.caida.org/)
        - [IODA](https://ioda.inetintel.cc.gatech.edu/)
        - [OONI](https://ooni.org/)
        - [TeleGeography Submarine Cable Map](https://www.submarinecablemap.com/)
        """
    )
    st.caption("Internet Atlas is an independent educational project and is not affiliated with the listed organisations.")


with st.sidebar:
    st.markdown("## 🌐 Internet Atlas")
    st.caption("Mapping the infrastructure behind the internet")
    page = st.radio("Explore", [
        "Overview", "Country Explorer", "ASN Explorer",
        "How Services Connect", "Outages & Geopolitics", "Sources & Methodology",
    ], label_visibility="collapsed")
    st.divider()
    st.caption("Version 0.1 · Research prototype")
    st.caption(f"{datetime.now(timezone.utc).date().isoformat()} UTC")

if page == "Overview":
    overview_page()
elif page == "Country Explorer":
    country_page()
elif page == "ASN Explorer":
    asn_page()
elif page == "How Services Connect":
    services_page()
elif page == "Outages & Geopolitics":
    outages_page()
else:
    sources_page()
