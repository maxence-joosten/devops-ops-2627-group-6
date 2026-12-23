# Testomgeving: Setup en Handleiding

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maxence Joosten, Renz De Baets.

## 1. Overzicht en architectuur

De testomgeving simuleert lokaal, op de machine van elk teamlid, de volledige cloudomgeving met virtuele machines. Wijzigingen aan de Ansible-playbooks worden hier eerst getest voordat ze naar Azure gaan.

| Virtualisatie     | VirtualBox (Vagrant)                                 |
|-------------------|------------------------------------------------------|
| Besturingssysteem | Ubuntu Server 22.04 (`ubuntu/jammy64`)               |
| Provisioning      | Ansible (`ansible_local`: Ansible draait ín elke VM) |
| Netwerk           | Private network, subnet 192.168.56.0/24              |
| Beheer op afstand | Tailscale (zie aparte documentatie)                  |

### Overzicht van de VM's

| Hostname | IP-adres | RAM / CPU | Rol | Playbooks |
|----|----|----|----|----|
| buildserver | 192.168.56.10 | 4 GB / 2 | Jenkins: build, test en deploy van de applicatie (volgt de dev-branch `main`) | `site.yml`, `install-caddy-build.yml`, `tailscale.yml` |
| appserver | 192.168.56.20 | 2 GB / 2 | Draait de .NET 10 applicatie als systemd-service achter Caddy (HTTP, poort 80) | `appserver.yml`, `swap.yml`, `install-caddy-app.yml`, `tailscale.yml` |
| monitoringserver | 192.168.56.30 | 2 GB / 2 | Prometheus, Grafana, Loki | `monitoring.yml`, `database.yml` (enkel het deel dat de backups ontvangt), `install-caddy-monitoring.yml`, `tailscale.yml` |
| databankserver | 192.168.56.40 | 2 GB / 2 | MariaDB | `database.yml`, `swap.yml`, `databank-monitoring.yml`, `tailscale.yml` |

Op **alle** VM's worden ook Node Exporter (`node-exporter.yml`) voor de monitoring, de beveiliging (`security-os-hardening.yml`) en CrowdSec (`crowdsec.yml`) geïnstalleerd.

> De volledige omgeving gebruikt **10 GB RAM**. Heeft je machine te weinig geheugen, start dan enkel de VM's die je nodig hebt (zie hieronder).

De hele repository wordt in elke VM gemount op `/vagrant`, zodat de playbooks rechtstreeks vanuit de repo worden uitgevoerd.

## 2. Vereisten

- VirtualBox en Vagrant

- Deze bestanden lokaal in `src/ansible` (zie *Lokale CI/CD Pipeline & Jenkins setup*, stap 3). Zonder deze bestanden faalt de provisioning:

  - `vault_pass.txt`: voor alle VM's

  - `jenkins_admin_password.txt`: voor de buildserver

  - `onedrive_token.json`: voor de databankserver

## 3. Handleiding: opstarten

```bash
cd src/test-env
vagrant up # alle VM's
vagrant status
```

Enkel specifieke VM's starten (bv. om de pipeline te testen):

```bash
vagrant up databankserver appserver buildserver
```

> Start de databankserver bij voorkeur vóór de appserver, zodat de applicatie meteen verbinding kan maken met de databank.

### Handige commando's

| Commando | Doel |
|----|----|
| `vagrant ssh <naam>` | Inloggen op een VM |
| `vagrant provision <naam>` | Playbooks opnieuw uitvoeren na een wijziging |
| `vagrant reload <naam> --provision` | VM herstarten én opnieuw provisionen |
| `vagrant halt` | Alle VM's afsluiten |
| `vagrant destroy -f` | Alle VM's verwijderen (meldt ze eerst automatisch af bij Tailscale) |

## 4. Bereikbaarheid

| Dienst               | URL                         |
|----------------------|-----------------------------|
| Applicatie           | <http://192.168.56.20>      |
| Jenkins              | <http://192.168.56.10:8080> |
| Grafana (dashboards) | <http://192.168.56.30>      |
| Prometheus           | <http://192.168.56.30:9090> |

Ter vergelijking, de acceptatieomgeving: applicatie https://kaag-g01a.app, Jenkins https://build.kaag-g01a.app, Grafana https://monitoring.kaag-g01a.app.

## 5. De applicatie deployen in de testomgeving

Na een verse `vagrant up` staat de applicatie nog niet op de appserver: `rise.service` is enabled, maar wordt pas gestart zodra er een build aanwezig is. Configureer Jenkins (zie *Lokale CI/CD Pipeline & Jenkins setup*, stap 5) en klik op **Build Now**. De pipeline buildt de `main`-branch van het dev-team en deployt die naar 192.168.56.20.

Automatische builds via GitHub-webhooks zijn in de testomgeving niet mogelijk, omdat GitHub de lokale VM niet kan bereiken.
