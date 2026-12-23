# Advies productieomgeving

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-15). Auteur(s): Renz De Baets.

We raden de klant **Microsoft Azure** aan: een productieomgeving van drie VM's kost ongeveer **€105 tot €125 per maand**, zonder opstartkosten. Wil de klant de kosten zo laag mogelijk houden, dan is **Hetzner** een goed Europees alternatief voor ongeveer €60 tot €75 per maand. On-premise is mogelijk als de klant al een virtualisatieplatform en eigen IT-beheer heeft.

## Doel en uitgangspunten

De klant wil de productieomgeving in eerste instantie op eigen servers draaien. Dit advies vergelijkt die keuze met vier cloudplatformen, zodat de klant op basis van kosten, risico en beheer kan beslissen. De productieomgeving wordt eigendom van de klant, de klant betaalt en beheert ze na de oplevering.

**Wat in productie moet draaien**, gelijk aan de acceptatieomgeving:

| Onderdeel | Inhoud |
|----|----|
| Applicatieserver | RISE .NET-applicatie achter Caddy (HTTPS, Let's Encrypt-certificaat) |
| Databankserver | MariaDB, nachtelijke backup |
| Monitoringserver | Prometheus, Grafana, Loki, ontvangt de DB-backups (14 dagen) |
| Opslag voor afbeeldingen | Azure Blob Storage (de app gebruikt de Azure-SDK) |
| E-mail | Een echte maildienst; Mailpit is enkel voor test en acceptatie |
| Externe diensten | Cloudflare (DNS en proxy), Tailscale (beheer), OneDrive (backup buiten de cloud, 30 dagen) |

**Uitgangspunten voor de vergelijking**

- Elke optie gebruikt dezelfde grootte: **2 vCPU en 4 GB RAM per server**, zodat de prijzen vergelijkbaar zijn.

- Besturingssysteem: **Ubuntu 24.04 LTS**. Ubuntu 22.04 krijgt maar standaardupdates tot mei 2027, 24.04 tot mei 2029.

- Prijzen: betalen per gebruik, zonder btw, december 2026. Amerikaanse prijzen zijn omgerekend aan ongeveer €0,86 per USD; controleer de koers bij de beslissing.

- Regio: zo dicht mogelijk bij België (Azure France Central, AWS Parijs, Hetzner Duitsland, DigitalOcean Frankfurt of Amsterdam).

## Overzicht van de opties

Azure en AWS kosten ongeveer hetzelfde, Hetzner is het goedkoopst. On-premise is goedkoop per maand maar vraagt een investering en meer beheer.

| Optie | Opstelling | Opstartkosten | Hosting per maand | Beheer per maand | Advies |
|----|----|----|----|----|----|
| Microsoft Azure | 3 VM's (B2s), Blob Storage, Communication Services voor mail | €0 | €105–€125 | ± 4 uur | Aanbevolen |
| Hetzner Cloud | 3 cloudservers (CPX22), Azure Blob Storage blijft | €0 | €60–€75 | ± 4 uur | Budgetalternatief |
| DigitalOcean | 3 droplets (MariaDB) of 2 droplets + beheerde MySQL | €0 | €65–€105 | ± 3 uur | Mogelijk, met aandachtspunten |
| AWS | 3 EC2 (t3.medium), S3, SES | €0 | €100–€115 | ± 4 uur | Geen meerwaarde t.o.v. Azure |
| On-premise | 3 VM's op eigen hypervisor | €0 (bestaande host) tot €2.000–€4.000 (nieuwe server) | €15–€30 (stroom, verbinding) | ± 6–8 uur | Enkel met eigen IT-beheer |

In alle opties komen bij: de domeinnaam (± €15–€20 per jaar, als de klant die nog niet heeft) en de btw. Cloudflare (gratis plan) en de backup naar OneDrive kosten niets extra. Voor Tailscale moet de klant nagaan welk plan past bij zakelijk gebruik, dat is hier niet meegerekend.

## Optie 1: on-premise

On-premise is haalbaar als de klant al een virtualisatieplatform (bv. Proxmox, Hyper-V of VMware) en iemand voor het beheer heeft, zonder die twee is het de duurste en meest risicovolle optie.

**Opstelling:** drie Ubuntu 24.04 VM's op de eigen hypervisor. De bestaande Ansible-playbooks werken zonder aanpassing, want ze gaan uit van gewone Ubuntu-servers. Afbeeldingen blijven in Azure Blob Storage en Cloudflare blijft ervoor staan.

| Kostenpost | Schatting |
|----|----|
| Nieuwe server (indien nodig) | €2.000–€4.000 eenmalig, afgeschreven over 4–5 jaar (± €35–€80 per maand) |
| Stroom en koeling | €10–€20 per maand |
| Internetverbinding met vast IP of Cloudflare Tunnel | €0–€10 extra per maand |
| Azure Blob Storage + maildienst | €1–€3 per maand |

De bedragen voor hardware en stroom zijn schattingen, de klant vult ze best aan met eigen offertes.

**Voordelen**

- Data blijft in eigen huis, geen maandelijkse factuur van een cloudprovider.

- Goedkoop als er al een host met vrije capaciteit is.

**Nadelen**

- De klant is zelf verantwoordelijk voor hardware, stroomuitval, internetstoring en vervanging.

- Meer beheer: updates van de hypervisor, monitoring van de hardware, back-ups buiten het gebouw.

- Opschalen vraagt nieuwe hardware in plaats van een klik.

## Optie 2: Microsoft Azure (aanbevolen)

Azure is dezelfde omgeving als de acceptatieomgeving: wat de klant vandaag test, draait in productie op exact dezelfde manier, voor ongeveer €105–€125 per maand.

| Onderdeel | Azure-dienst | Specificatie | Per maand |
|----|----|----|----|
| Applicatieserver | Virtual Machine B2s | 2 vCPU, 4 GB, Ubuntu 24.04 | ± €30 |
| Databankserver | Virtual Machine B2s | 2 vCPU, 4 GB, MariaDB | ± €30 |
| Monitoringserver | Virtual Machine B2s | 2 vCPU, 4 GB | ± €30 |
| Schijven | Managed disks (Standard SSD) | ± 130 GB samen | €10–€20 (schatting) |
| Publiek IP | Standard Public IP | 1 adres (applicatieserver) | ± €3 (schatting) |
| Afbeeldingen | Blob Storage | enkele GB | \< €1 |
| E-mail | Communication Services Email | bv. 1.000 mails | \< €1 |
| Netwerkverkeer en overige |  |  | €0–€5 |
| **Totaal** |  |  | **± €105–€125** |

Een B2s kost in France Central ± \$34,46 per maand. E-mail via Communication Services kost \$0,00025 per mail ([Microsoft Learn](https://learn.microsoft.com/azure/communication-services/concepts/email-pricing)). Enkel de applicatieserver heeft een publiek IP nodig, monitoring zijn via Cloudflare en Tailscale bereikbaar.

**Voordelen voor de klant**

- Exact dezelfde opstelling als acceptatie: geen migratierisico en de playbooks zijn al getest.

- De app gebruikt Azure Blob Storage via de Azure-SDK, op Azure hoeft de code niet te veranderen.

- Mail, opslag, VM's en facturatie in één portaal met budgetwaarschuwingen.

- Met een reservering voor 1 of 3 jaar daalt de prijs van de VM's fors, zodra het gebruik stabiel is.

**Nadelen**

- Duurder dan een eenvoudige VPS-aanbieder zoals Hetzner.

- De klant moet een Azure-abonnement, betaalmethode en toegangsrechten beheren.

- Een B-serie VM is "burstable": bij langdurig hoge belasting moet hij opgeschaald worden (de monitoring toont dat).

## Optie 3: Hetzner Cloud (budgetalternatief)

Hetzner is de goedkoopste optie, ongeveer €60–€75 per maand, met de servers in de EU en dezelfde VM-opstelling als nu.

| Onderdeel | Hetzner-dienst | Specificatie | Per maand |
|----|----|----|----|
| Applicatie-, databank- en monitoringserver | 3× Cloud Server CPX22 | 2 vCPU, 4 GB, Ubuntu 24.04 | 3 × €19,49 = €58,47 |
| Publiek IPv4 | Primary IP | per server | €1–€2 (schatting) |
| Optionele serverbackups van Hetzner | Backups | 20% van de serverprijs | ± €12 (optioneel) |
| Afbeeldingen | Azure Blob Storage (blijft) | enkele GB | \< €1 |
| E-mail | Azure Communication Services of andere SMTP-dienst | bv. 1.000 mails | \< €1 |
| **Totaal** |  |  | **± €60–€75** |

De CPX22 kost sinds de prijsverhoging van 15 juni 2026 €19,49 per maand, zonder btw en zonder IPv4 ([overzicht](https://www.vincentschmalbach.com/hetzner-cheap-cloud-unavailable-price-increases/)). Hetzner verhoogde zijn prijzen in 2026 twee keer; de goedkopere CX-lijn was in het najaar vaak niet te bestellen ([Bitdoze](https://www.bitdoze.com/hetzner-cloud-cost-optimized-plans/)).

**Voordelen**

- Ongeveer 40% goedkoper dan Azure, met dezelfde opstelling en dezelfde playbooks.

- Datacenters in Duitsland en Finland: gegevens blijven in de EU.

- Eenvoudige, vaste maandprijs.

**Nadelen**

- Geen Blob Storage: de afbeeldingen blijven bij Azure, of de developers passen de code aan naar S3-compatibele opslag.

- Geen eigen maildienst: een externe dienst is nodig.

- Prijzen stegen in 2026 sterk, de klant moet rekening houden met verdere verhogingen.

- Kleiner aanbod aan beheerde diensten en support enkel via tickets.

## Optie 4: DigitalOcean

DigitalOcean kost €65–€75 per maand met drie droplets, of €95–€105 met een beheerde database van dezelfde grootte, een beheerde **MariaDB** biedt DigitalOcean niet aan.

De beheerde databases van DigitalOcean ondersteunen MySQL, PostgreSQL, MongoDB en Redis. Een beheerde database betekent dus overstappen van MariaDB naar MySQL 8: dat werkt waarschijnlijk met de app, maar het is een andere database dan in test en acceptatie, en moet eerst getest worden. Alternatief kan er ook een VM met MariaDB gedraaid worden, zoals bij ons het geval is bij Azure in acceptatieomgeving.

| Onderdeel | Variant A: 3 droplets (MariaDB zelf beheerd) | Variant B: 2 droplets + beheerde MySQL |
|----|----|----|
| Applicatie- en monitoringserver | 2 × \$24 | 2 × \$24 |
| Databank | 1 droplet: \$24 | Beheerde MySQL 2 vCPU / 4 GiB: \$60,90 |
| Afbeeldingen | Spaces of Azure Blob: ± \$5 (schatting) | Spaces of Azure Blob: ± \$5 (schatting) |
| E-mail | externe dienst: \< \$1 | externe dienst: \< \$1 |
| **Totaal** | **± \$77 (€65–€75)** | **± \$114 (€95–€105)** |

Een Basic Droplet met 2 vCPU en 4 GiB kost \$24 per maand, inclusief 4.000 GiB uitgaand verkeer ([Fluence](https://www.fluence.network/blog/digitalocean-droplets-vs-fluence/)). Een beheerde MySQL met 2 vCPU en 4 GiB kost \$60,90 per maand ([DigitalOcean](https://www.digitalocean.com/pricing/managed-databases)). Dagelijkse droplet-backups kosten 30% van de dropletprijs, die zijn niet nodig omdat de eigen backups blijven lopen.

**Voordelen**

- Eenvoudige, voorspelbare prijzen en veel inbegrepen verkeer.

- Variant B: updates, backups en failover van de database worden beheerd.

**Nadelen**

- Geen beheerde MariaDB, variant B wijkt af van test en acceptatie.

- Spaces is S3-compatibel: de app moet aangepast worden, of de afbeeldingen blijven bij Azure.

- Geen eigen maildienst.

## Optie 5: Amazon Web Services

AWS kost met dezelfde servergrootte ongeveer evenveel als Azure, €100–€115 per maand, maar vraagt een migratie van opslag en mail zonder voordeel voor de klant.

| Onderdeel | AWS-dienst | Specificatie | Per maand |
|----|----|----|----|
| Applicatie-, databank- en monitoringserver | 3× EC2 t3.medium (Parijs) | 2 vCPU, 4 GiB, Ubuntu 24.04 | 3 × ± \$34,50 = ± \$103 |
| Schijven | EBS gp3 | ± 130 GB samen | ± \$12 (schatting) |
| Publiek IPv4 | Elastic IP | 1 adres | ± \$4 (schatting) |
| Afbeeldingen | S3 | enkele GB | \< \$1 |
| E-mail | SES | bv. 1.000 mails | \< \$1 |
| **Totaal** |  |  | **± \$120 (€100–€115)** |

Een t3.medium kost in Parijs (eu-west-3) \$0,0472 per uur, of ± \$34,46 per maand ([Holori](https://calculator.holori.com/aws/ec2/t3.medium/eu-west-3)). AWS biedt ook RDS for MariaDB aan, een beheerde MariaDB, dat verhoogt de prijs maar verlaagt het beheer van de databank.

**Voordelen**

- Zeer breed aanbod, met beheerde MariaDB (RDS).

- Sterke schaalbaarheid en veel regio's.

**Nadelen**

- Afbeeldingen naar S3: de app moet aangepast worden, of de opslag blijft bij Azure.

- Prijsstructuur en console zijn complexer voor een kleine klant.

- Geen kostenvoordeel ten opzichte van Azure.

## Operationele kosten

Het beheer kost de klant meer dan de hosting zelf: reken op 3 tot 8 uur per maand, of €150–€400 bij een uurtarief van €50 (aanname, de klant vult zijn eigen tarief in).

Terugkerende taken, voor elke optie: updates van Ubuntu en de app installeren, de dashboards en alerts in Grafana opvolgen, elke maand een restore van een backup testen, en certificaten, Cloudflare en Tailscale nakijken. De Ansible-playbooks houden dit werk beperkt, omdat elke server opnieuw opgebouwd kan worden met één commando.

| Optie | Beheer per maand | Kost bij €50/uur | Waarom |
|----|----|----|----|
| Azure | ± 4 uur | ± €200 | Zelf beheerde VM's; zelfde opstelling als acceptatie |
| Hetzner | ± 4 uur | ± €200 | Zelf beheerde VM's |
| DigitalOcean, variant B | ± 3 uur | ± €150 | Databank wordt beheerd door DigitalOcean |
| AWS | ± 4 uur | ± €200 | Zelf beheerde VM's; 3 uur met RDS |
| On-premise | 6–8 uur | €300–€400 | Ook hypervisor, hardware, stroom en netwerk |

De uren zijn een schatting voor een stabiele toestand, de eerste maanden na de oplevering vragen meer tijd.

## Vergelijking

Azure scoort het best op migratierisico en eenvoud voor de klant, Hetzner op prijs.

| Criterium | On-premise | Azure | Hetzner | DigitalOcean | AWS |
|----|----|----|----|----|----|
| Hosting per maand | €15–€30 + hardware | €105–€125 | €60–€75 | €65–€105 | €100–€115 |
| Beheer per maand | 6–8 uur | ± 4 uur | ± 4 uur | 3–4 uur | ± 4 uur |
| Gelijk aan acceptatie | Bijna (VM's) | Volledig | Bijna (VM's) | Variant A bijna | Bijna (VM's) |
| Code van de app aanpassen | Nee | Nee | Nee (Blob blijft bij Azure) | Ja, of Blob blijft bij Azure | Ja, of Blob blijft bij Azure |
| Beheerde MariaDB | Nee | Mogelijk (niet nodig) | Nee | Nee (enkel MySQL) | Ja (RDS) |
| Maildienst inbegrepen | Nee | Ja | Nee | Nee | Ja (SES) |
| Gegevens in de EU | Ja | Ja | Ja | Ja | Ja |
| Risico op onverwachte kosten | Laag | Gemiddeld | Laag | Laag | Gemiddeld tot hoog |
| Opschalen | Traag (hardware) | Snel | Snel | Snel | Snel |

## Aanbeveling

We adviseren **Microsoft Azure**, met drie B2s-VM's op Ubuntu 24.04 in France Central, voor ± €105–€125 per maand en ± 4 uur beheer.

1.  **Geen migratierisico.** Productie is een kopie van de acceptatieomgeving, die de klant al getest heeft. Dezelfde playbooks, dezelfde Blob Storage, dezelfde monitoring.

2.  **Geen aanpassing aan de app.** De afbeeldingen staan al in Azure Blob Storage en mail kan via Azure Communication Services.

3.  **Eén portaal en één factuur** voor servers, opslag en mail, met budgetwaarschuwingen.

4.  **Goedkoper op termijn.** Een reservering voor 1 of 3 jaar verlaagt de prijs van de VM's zodra het gebruik stabiel is.

**Als het budget krap is:** kies Hetzner. Dezelfde opstelling kost dan ± €60–€75 per maand, de afbeeldingen blijven in Azure Blob Storage en mail loopt via een externe dienst.

**Als de klant on-premise verkiest:** dat kan met dezelfde playbooks, op voorwaarde dat er een virtualisatieplatform met vrije capaciteit is en iemand die het beheer opneemt. Afbeeldingen, Cloudflare en de backup naar OneDrive blijven dan in de cloud.

## Kostenbeheersing

- Een maandbudget met waarschuwing instellen in het cloudplatform.

- Enkel de applicatieserver krijgt een publiek IP, beheer gebeurt via Tailscale.

- Ongebruikte schijven, snapshots en IP-adressen elke maand opruimen.

- Backups bewaren zoals nu: 7 dagen lokaal, 14 dagen op de monitoringserver, 30 dagen op OneDrive.

- Pas opschalen wanneer de Grafana-dashboards aantonen dat de capaciteit tekortschiet.

- Na 3 maanden stabiel gebruik een reservering voor 1 jaar overwegen.

## Opzet van de productieomgeving

Indien er gekozen wordt voor Azure zijn dit de stappen om de omgeving uit te werken.

1.  Azure-abonnement met budgetwaarschuwing en een resource group.

2.  Drie Ubuntu 24.04-VM's, een netwerkbeveiligingsgroep (NSG) met enkel 80 en 443 open op de appserver, en Tailscale.

3.  Een groep `production` in `inventory.ini`, met **eigen geheimen in een eigen vault**, dus niet die van acceptatie hergebruiken.

4.  De playbooks in de juiste volgorde uitvoeren: Tailscale, hardening, database, monitoring en dan de appserver. Zie meer in detail in (zie de procedure in deze map) .

5.  Blob Storage, de maildienst, DNS in Cloudflare en de certificaten.

6.  De Jenkins-pipeline uitbreiden met een deploy naar productie.

7.  Een eindcontrole: de app, de monitoring, een testrestore van een backup en de alerts.

## Bronnen

Prijzen opgezocht in december 2026, betalen per gebruik, zonder btw. Bedragen met "schatting" zijn niet uit een prijslijst overgenomen en moeten bij de beslissing nagekeken worden in de prijscalculator van de provider.

- [Spare Cores – Azure Standard_B2s, prijs per regio](https://sparecores.com/server/azure/Standard_B2s)

- [Microsoft Learn – Prijzen e-mail in Azure Communication Services](https://learn.microsoft.com/azure/communication-services/concepts/email-pricing)

- [Microsoft Learn – Einde ondersteuning Ubuntu LTS](https://learn.microsoft.com/en-us/azure/virtual-machines/workloads/canonical/ubuntu-els-guidance)

- [Hetzner Docs – Prijzen](https://docs.hetzner.com/general/infrastructure-and-availability/)

- [Vincent Schmalbach – Hetzner-prijzen na 15 juni 2026](https://www.vincentschmalbach.com/hetzner-cheap-cloud-unavailable-price-increases/)

- [Bitdoze – Hetzner Cloud pricing 2026](https://www.bitdoze.com/hetzner-cloud-cost-optimized-plans/)

- [Fluence – DigitalOcean Droplet pricing 2026](https://www.fluence.network/blog/digitalocean-droplets-vs-fluence/)

- [DigitalOcean – Prijzen beheerde databases](https://www.digitalocean.com/pricing/managed-databases)

Dit advies is opgesteld met hulp van AI (Perplexity en Claude) en nagekeken door het team.
