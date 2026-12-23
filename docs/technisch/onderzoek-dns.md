# Onderzoek DNS

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-10-16). Auteur(s): Renz De Baets.

## DNS-tools

| Optie | Type | Voordelen | Nadelen |
|----|----|----|----|
| **Cloudflare** | Publieke DNS-provider | Gratis DNS, eenvoudige webinterface, API, optionele proxy en beveiliging | Externe afhankelijkheid |
| **Azure DNS** | Azure-native DNS | Goed geïntegreerd met Azure, beheerbaar via Azure Portal/CLI | Domeinregistratie en DNS-beheer zijn niet noodzakelijk gratis |
| **Google Cloud DNS** | Publieke DNS-provider | Betrouwbare DNS, goede integratie met Google Cloud Platform | Minder relevant wanneer Azure wordt gebruikt |
| **Eigen BIND9-server** | Self-hosted DNS | Volledige controle, leerrijk | Meer beheer, beschikbaarheid en beveiliging zijn eigen verantwoordelijkheid |

## Keuze DNS

**Gekozen tool: Cloudflare**

**Motivatie:**

- Cloudflare biedt gratis DNS-beheer.

- DNS-records kunnen eenvoudig via de webinterface worden beheerd.

- Cloudflare heeft een API, wat nuttig is voor toekomstige automatisering.

- Het platform kan later ook als extra beveiligings- of proxylaag dienen. Beveiliging zoals DDOS bescherming en proxy dat zorgt voor het verbergen van onze app server.

- Het is eenvoudiger dan een eigen BIND9-server beheren.

## **Domeinnaam regelen**

- Via Github student developer pack en name.com

## SSL/TLS Certificaat

- Let’s Encrypt (<https://letsencrypt.org/getting-started/>) met Caddy (automatisch aanvragen/vernieuwen van certificaat)
