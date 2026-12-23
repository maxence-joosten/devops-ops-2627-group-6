# Verantwoording keuzes

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Renz De Baets, Maxence Joosten.

## Keuze besturingssysteem

### **Ubuntu server**

#### Reden:

Gewoonweg beslist, doordat iemand van de groep al ervaring heeft met dit besturingssysteem.

### Swapfiles

#### Reden:

Beslist om RAM gebruik op de acceptatie omgeving een beetje op te vangen, zodat we niet een duurdere configuratie in Azure moesten nemen.

## Cloud platform

### Microsoft Azure

#### Reden:

- Makkelijk te gebruiken met studentencredits, zonder betalingskaart te moeten toevoegen

- Sommige binnen de groep hadden al ervaring met dit platform

### .NET systemd service (en bv niet in containers?)

#### Reden:

Gewoonweg beslitst, in toekomst kan dit nog wijzigen.

## Reverse proxy

### Caddy

#### Reden:

- Kan automatisch certificaat aanvragen en vernieuwen bij Let’s Encrypt (zie meer info: Reverse proxy )

- Schermt de applicatie af van rechtstreekse internettoegang

- security-headers instellen

## Monitoring

### Prometheus

#### Reden:

Gebruik van dit in een ander OLOD

### Node exporter

#### Reden:

Gebruik van dit in een ander OLOD

### Grafana

#### Reden:

Gebruik van dit in een ander OLOD

### Loki

#### Reden:

Gebruik van dit in een ander OLOD

### Alloy

#### Reden:

Gewoonweg beslist

## Databank

### MariaDB

- Dit werd gevraagd vanuit devs.

## CI/CD

### CI/CD-server

### **Jenkins**

#### Reden:

- Open source, self-hosted en gratis: draait op onze eigen Azure-VM zonder limieten op buildminuten

- Pipeline-as-code via een Jenkinsfile, zodat de pipeline in versiebeheer staat

- Werkt zowel lokaal (testomgeving) als in de cloud met exact dezelfde configuratie

### Locatie van de Jenkinsfile

### **In de ops-repository (niet in de dev-repository)**

#### Reden:

- Duidelijke scheiding: het ops-team beheert de pipeline, het dev-team beheert de code

- Het dev-team hoeft niets aan hun repository toe te voegen of te wijzigen

- Wijzigingen aan de pipeline worden geversioneerd samen met de rest van de infrastructuur (Ansible, Vagrant)

### Automatisch triggeren van builds

### **Generic Webhook Trigger plugin**

#### Reden:

- De standaard GitHub-plugin start enkel builds voor de repository die in de job zelf staat. Onze job staat ingesteld op de ops-repo, terwijl de pushes van de dev-repo moeten komen.

- Met de Generic Webhook Trigger kunnen we de branch uit de webhook-payload uitlezen en filteren, zodat alleen de juiste branch per omgeving een build start

- Een token in de webhook-URL bepaalt welke job gestart wordt; zonder het juiste token start er geen build

### **Jenkins-configuratie in code (JCasC)**

#### Reden:

- Rechten, job en webhook staan in versiebeheer en zijn na een herinstallatie meteen terug

- Test en acceptatie krijgen dezelfde configuratie

### Eén Jenkinsfile voor alle omgevingen

### **De te volgen branch staat per omgeving in** `dev_branch.txt`**, ingesteld door Ansible**

#### Reden:

- Test en acceptatie gebruiken exact dezelfde pipeline, zonder dubbele Jenkinsfiles of aparte ops-branches

- De testomgeving volgt `main` (testbranch van de devs), de cloud volgt `production` (wat online moet staan)

### Build- en deploymethode

### **Builden op de buildserver, kopiëren met rsync over SSH, herstarten via systemd**

#### Reden:

- De appserver hoeft niet zelf te compileren en heeft geen toegang tot de dev-repository nodig

- rsync kopieert enkel gewijzigde bestanden en verwijdert oude bestanden (`--delete`)

- Geen extra software of agent nodig op de appserver; SSH is er al

- De deploygebruiker `ops` mag enkel de service herstarten via sudo (least privilege)

### Tests blokkerend, linting niet

#### Reden:

- Een falende test kan betekenen dat de applicatie kapot is, dus er wordt nooit gedeployed

- Een stijlfout heeft geen invloed op de werking: de build wordt UNSTABLE (geel) en het dev-team krijgt een waarschuwing, maar de deploy gaat door

### Beheer van geheimen

### **Ansible Vault (SSH-sleutels) + Jenkins Credentials (tokens/URL's)**

#### Reden:

- De private sleutels kunnen versleuteld in de repository staan; met één Vault-wachtwoord kan elk teamlid de omgeving opzetten

- Ansible ontsleutelt de sleutels automatisch tijdens het kopiëren naar de buildserver

- De Discord-webhook-URL staat niet in de code, enkel in de credential store van Jenkins (wie die URL kent, kan berichten posten in ons kanaal)

- Uitzondering: het webhook-token voor GitHub staat bewust in de Jenkinsfile, omdat het enkel toelaat een build te starten van code die al op GitHub staat

- Aparte sleutel per doel (dev-repo, ops-repo, appserver): lekt er één, dan is de impact beperkt

### Connectiestring naar de databank

### **Als omgevingsvariabele in de systemd-service, ingesteld door Ansible**

#### Reden:

- Het databankwachtwoord zit niet in de gebouwde applicatie

- Elke omgeving wijst automatisch naar zijn eigen databankserver, zonder dat de build moet verschillen

### Notificatiekanaal

### **Discord (via webhook)**

#### Reden:

- Het team (ops en dev) communiceert al via Discord

- Een Discord-webhook vereist geen bot of extra account, enkel een URL

- Bij een gefaalde build worden de laatste logregels meegestuurd, zodat devs de fout zien zonder Jenkins te openen

### **Discord-bot voor manuele builds**

#### Reden:

- Een gewone Discord-webhook kan geen klik op een knop ontvangen, een bot wel

- Devs kunnen een build starten zonder in te loggen op Jenkins

### **Python-script voor de notificatie (**`discord_notify.py`**)**

#### Reden:

- De Groovy-sandbox van Jenkins blokkeert het lezen van de build-log en gaf escape-fouten bij het opbouwen van de JSON

- Python 3 is standaard aanwezig op Ubuntu, er zijn geen extra pakketten nodig

## Beveiliging

### **CrowdSec naast Fail2Ban**

#### Reden:

- Herkent meer soorten aanvallen, met scenario's die de community onderhoudt

- Gratis en open source

- Bans zijn zichtbaar in Grafana en Discord

### **Automatische herstart na updates**

#### Reden:

- Een kernelupdate werkt pas na een herstart

- Elke server herstart op zijn rustigste uur, gekozen op basis van onze eigen metingen
