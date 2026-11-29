# Internet Atlas 🌐

**An interactive research platform exploring the infrastructure behind the internet.**

Internet Atlas brings together live network-resource data, routing relationships, service-connectivity explainers and research into internet outages. The first regional focus is **Uzbekistan and Central Asia**.

## Version 0.1

- **Country Explorer:** compare ASN, IPv4-prefix and IPv6-prefix counts for selected countries.
- **ASN Explorer:** inspect an AS holder and graph neighbours observed in RIPE routing data.
- **How Services Connect:** explore typical network stages used by Telegram, mobile games, Microsoft 365 and other online services.
- **Outages & Geopolitics:** learn about cable cuts, routing failures, cyber incidents, restrictions and conflict-related risks.
- **Sources & Methodology:** review data sources, definitions and evidence limitations.

## Run locally

Python 3.10 or newer is recommended.

```bash
git clone https://github.com/verranove/internet-atlas.git
cd internet-atlas
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install and start:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit, normally http://localhost:8501. No API key is needed for this release.

## Data sources

- [RIPEstat Data API](https://stat.ripe.net/docs/data-api/ripestat-data-api)
- [RIPE Atlas](https://atlas.ripe.net/)
- [PeeringDB](https://www.peeringdb.com/)
- [CAIDA](https://www.caida.org/)
- [IODA](https://ioda.inetintel.cc.gatech.edu/)
- [OONI](https://ooni.org/)

See [Research Scope](docs/research-scope.md) for methodology and planned research.

## Methodology

Country resource counts are registry data, not internet-usage statistics or speed measurements. BGP-observed AS relationships are not physical cable routes. Service-flow diagrams are simplified explanations, not confirmation of private server locations.

Internet Atlas does not yet provide live outage detection or a complete global cable map. These modules will be added when suitable data sources are integrated.

## Responsible use

Network commands in the app are intended for basic diagnostics on your own connection. Do not probe systems without permission. Do not use this project for operational or security decisions without independent verification.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Roadmap

- [x] Streamlit application shell
- [x] Live RIPEstat country-resource explorer
- [x] ASN overview and neighbour graph
- [x] Service-connectivity explainer
- [x] Outage and resilience research guide
- [ ] IODA outage observations
- [ ] OONI network-interference measurements
- [ ] RIPE Atlas latency and traceroute measurements
- [ ] PeeringDB interconnection data
- [ ] Submarine cable and landing-station map
- [ ] Country and service comparison dashboards

## License

MIT. See [LICENSE](LICENSE).
