# Monitoring: Grafana Alerting

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maarten Meirlaen.

## 1. Overzicht

De monitoringserver gebruikt Grafana Alerting om problemen op de verschillende servers te detecteren en te melden.

Wanneer een bepaalde waarde gedurende een periode wordt overschreden, maakt Grafana een alert. Deze melding wordt automatisch doorgestuurd naar het Discord kanaal met behulp van een Discord webhook.

De alerts worden automatisch aangemaakt en beheerd via Ansible.

## 2. Overzicht van de alerts

| Alert                 | Voorwaarde                       | Wachttijd  | Ernst    |
|-----------------------|----------------------------------|------------|----------|
| Node Exporter Down    | Node Exporter niet bereikbaar    | 5 minuten  | Critical |
| MariaDB Exporter Down | MariaDB Exporter niet bereikbaar | 5 minuten  | Critical |
| RAM Warning           | RAM-gebruik hoger dan 80%        | 10 minuten | Warning  |
| RAM Critical          | RAM-gebruik hoger dan 90%        | 5 minuten  | Critical |
| CPU Warning           | CPU-gebruik hoger dan 90%        | 10 minuten | Warning  |
| Disk Warning          | Schijfgebruik hoger dan 85%      | 5 minuten  | Warning  |
| Disk Critical         | Schijfgebruik hoger dan 95%      | 2 minuten  | Critical |

De wachttijd bepaalt hoelang een probleem moet aanhouden voordat Grafana de alert verstuurd wordt. Tijdelijke pieken maken hierdoor niet onmiddellijk een melding.

## 3. Alerts

| Alert | Voorwaarde | Wachttijd | Ernst |
|----|----|----|----|
| Node Exporter Down | Node Exporter niet bereikbaar | 5 minuten | 🔴 Critical |
| MariaDB Exporter Down | MariaDB Exporter niet bereikbaar | 5 minuten | 🔴 Critical |
| Monitoring Service Down | Prometheus, Loki of Grafana niet bereikbaar | 5 minuten | 🔴 Critical |
| RAM Warning | RAM-gebruik hoger dan 80% | 10 minuten | 🟡 Warning |
| RAM Critical | RAM-gebruik hoger dan 90% | 5 minuten | 🔴 Critical |
| CPU Warning | CPU-gebruik hoger dan 90% | 10 minuten | 🟡 Warning |
| CPU Critical | CPU-gebruik hoger dan 95% | 15 minuten | 🔴 Critical |
| Disk Warning | Schijfgebruik hoger dan 85% | 5 minuten | 🟡 Warning |
| Disk Critical | Schijfgebruik hoger dan 95% | 2 minuten | 🔴 Critical |

**Toelichting:** De wachttijd geeft aan hoelang de voorwaarde true moet zijn voordat Grafana de alert activeert. Zodra het probleem opgelost is, Stuurt Grafana een melding dat de alert hersteld is.

## 5. Discord-notificaties

Grafana stuurt alerts automatisch naar een Discord kanaal met behulp van een webhook.

De webhook wordt opgeslagen in `grafana_admin_vault.txt` als:

`grafana_discord_webhook`

Dit bestand wordt via Ansible Vault beveiligd.

### 5.1 Inhoud van een melding

Een Discord-melding bevat de volgende informatie:

- **Status:** Alert actief of alert opgelost.

- **Ernst:** Warning / Critical.

- **Alert:** Naam van de alert.

- **Server:** Naam van de server.

- **IP-adres:** IP adres van de server of exporter.

- **Beschrijving:** Korte uitleg van het probleem.

- **Grafana-link:** Link om de alert in Grafana te bekijken.

![Grafana-alert in Discord](../img/grafana-alert-discord.png)

### 5.2 Groepering en herhaalde meldingen

Om te voorkomen dat Discord overspoeld wordt met meldingen, worden alerts gegroepeerd op basis van alertnaam en server.

De volgende instellingen worden gebruikt:

| Instelling | Waarde | Betekenis |
|----|----|----|
| Group wait | 30 seconden | Wacht op bijkomende alerts voordat de eerste melding wordt verstuurd. |
| Group interval | 5 minuten | Minimuminterval tussen meldingen voor een bestaande groep. |
| Repeat interval | 4 uur | Herhaalt een melding wanneer het probleem blijft bestaan. |
| Critical repeat interval | 1 uur | Herhaalt kritieke meldingen elk uur zolang het probleem blijft bestaan. |

Kritieke meldingen krijgen hierdoor een hogere prioriteit en worden vaker herhaald.

## 6. Configuratie via Ansible

De Grafana-alerts worden automatisch geconfigureerd via het Ansible-playbook `monitoring.yml`.

De configuratie bestaat uit twee belangrijke onderdelen:

**Contact points en notification policies**

Bestand:

`/etc/grafana/provisioning/alerting/contact-points.yml`

Dit bestand configureert:

- De Discord-webhook.

- De inhoud van de Discord-meldingen.

- De groepering van alerts.

- De herhaalfrequentie van meldingen.

**Alert rules**

Bestand:

`/etc/grafana/provisioning/alerting/rules.yml`

Dit bestand bevat:

- De zeven alertregels.

- De Prometheus-expressies.

- De drempelwaarden.

- De wachttijden.

- De ernstniveaus.

De alertregels worden via een Ansible-variabele (`alert_rules`) gegenereerd. Hierdoor kunnen nieuwe alerts eenvoudig toegevoegd of bestaande alerts aangepast worden.

## 7. Alerts testen

De werking van de alerts kan gecontroleerd worden door tijdelijk een probleem te simuleren.

### RAM Warning testen

Voer op 1 van de servers het volgende commando uit:

`stress-ng --vm 1 --vm-bytes 85% --vm-keep --timeout 15m`

Hiermee wordt ongeveer 85% van het beschikbare geheugen gebruikt.

Na tien minuten boven de ingestelde drempelwaarde moet de RAM Warning alert geactiveerd worden.

### RAM Critical testen

Gebruik een hogere geheugendruk om de grens van 90% te overschrijden.

Controleer vervolgens of de kritieke melding na vijf minuten verschijnt.

### CPU Warning testen

Gebruik bijvoorbeeld:

`stress-ng --cpu 2 --cpu-load 95 --timeout 25m`

Hiermee wordt gedurende 25 minuten een hoge CPU-belasting gegenereerd.

Wanneer het CPU-gebruik gedurende twintig minuten boven 90% blijft, moet de CPU Warning-alert geactiveerd worden.

### Node Exporter Down testen

Stop tijdelijk Node Exporter op een server:

`sudo systemctl stop prometheus-node-exporter`

Na vijf minuten moet de Node Exporter Down alert geactiveerd worden.

Start de service na de test opnieuw:

`sudo systemctl start prometheus-node-exporter`

### Alerts controleren

De alerts kunnen op twee plaatsen gecontroleerd worden:

1.  **Grafana:** Open Alerting → Alert rules om de status van de verschillende alertregels te bekijken.

2.  **Discord:** Controleer of de melding correct in het ingestelde kanaal verschijnt.

Na het oplossen van een probleem moet Grafana de alert uiteindelijk opnieuw als opgelost rapporteren.
