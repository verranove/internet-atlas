# Research Scope

Internet Atlas is an independent educational project about the structure, operation and resilience of the global internet.

## Research tracks

1. **Physical infrastructure:** submarine and terrestrial fibre routes, landing stations, internet exchange facilities and data centres.
2. **Network topology:** autonomous systems (ASNs), BGP paths, peering and routing security.
3. **Country connectivity:** registered resources, observed routes, active measurements and local provider ecosystems.
4. **Service connectivity:** how devices reach messaging, games, cloud storage and productivity services.
5. **Outages and resilience:** cable cuts, power incidents, routing failures, DDoS, filtering, censorship and conflict-related risks.
6. **Measurement lab:** latency, packet loss, DNS resolution, traceroute and distributed probes.

## Uzbekistan and Central Asia

The first regional case study focuses on Uzbekistan and neighbouring countries. A registered ASN, IP prefix or BGP neighbour does not reveal the complete physical or commercial route taken by a user's traffic.

## Evidence labels

- **Measured:** directly observed by a measurement source or reproducible test.
- **Official:** published by an operator, regulator, vendor or public authority.
- **Research:** reported by a reputable research organisation or academic paper.
- **Hypothesis:** a possible explanation requiring further evidence.

## Outage analysis

An outage can originate in local Wi-Fi, the access network, power supply, provider routing, international transit, DNS, filtering, a remote service or a cloud provider. We should identify the affected layer before attributing a cause.

A conflict happening at the same time as a network interruption does not prove causation. A causal claim requires a dated incident report, operator statement, credible investigation or corroborating measurements.

## Service architecture

For Telegram, Call of Duty: Mobile, Mobile Legends: Bang Bang, Microsoft Word/Excel and other services, we will document provider-published details and clearly labelled observations. Conceptual flow diagrams must not be presented as verified lists of private server locations.

Game infrastructure, matchmaking regions, CDNs and cloud endpoints can change by region and over time.

## Current release

Version 0.1 uses RIPEstat's public Data API for country resource inventories and ASN neighbour observations:

- Country resource lists are based on RIR statistics.
- ASN neighbours are relationships observed in BGP paths collected by RIPE RIS.
- Neither dataset is a live end-user speed test or a physical cable map.

## Planned sources

RIPEstat, RIPE Atlas, PeeringDB, CAIDA, IODA, OONI, official service-provider documentation and public submarine-cable datasets subject to their licensing terms.
