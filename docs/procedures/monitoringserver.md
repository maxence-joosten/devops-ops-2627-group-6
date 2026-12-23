# Monitoringserver

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-01). Auteur(s): Maarten Meirlaen, Renz De Baets.

Deze handleiding beschrijft hoe je de monitoringomgeving vanaf nul opstart en gebruikt.

De installatie en configuratie gebeuren automatisch met Ansible.

## 1. Overzicht van de monitoring omgeving

De monitoringserver verzamelt en visualiseert informatie over de infrastructuur.

| Component | Functie |
|----|----|
| Prometheus | Verzamelt en bewaart meetwaarden van de servers |
| Node Exporter | geïnstalleerd op elke VM om systeemstatistieken te sturen naar Prometheus. |
| Grafana | Toont statistieken en logs overzichtelijk in dashboards |
| Loki | Verzamelt en doorzoekt logs |
| Alloy | Leest logbestanden en stuurt ze door naar Loki |

De volgende VM's worden door Prometheus gemonitord:

| VM               | IP-adres        |
|------------------|-----------------|
| buildserver      | `192.168.56.10` |
| appserver        | `192.168.56.20` |
| monitoringserver | `192.168.56.30` |
| databankserver   | `192.168.56.40` |

## 2. Testomgeving opzetten

**Stappenplan om de testomgeving op te zetten:** (zie de procedure in deze map)

1.  Open je terminal en navigeer naar de map van de testomgeving:

```bash
cd src/test-env
```

1.  Start alle vms op:

```bash
vagrant up
```

1.  Verifieer de status van de machines met:

```bash
vagrant status
```

*Vagrant maakt een Ubuntu Server-VM aan. Ansible voert automatisch de provisioning uit: het installeert Prometheus, Node Exporter, Grafana, Loki en Alloy.*

*Op elke VM is Node Exporter geïnstalleerd. Deze verzamelt systeemstatistieken, zoals CPU, geheugen, schijf en netwerkgebruik, en stuurt deze door naar Prometheus. Zo kan de monitoringserver de status en prestaties van elke VM opvolgen.*

## 3. Monitoring-dashboards

### 3.1 Prometheus

Open de Prometheus-interface (<http://192.168.56.30:9090/>) en ga naar **Status → Target Health**.

Controleer of alle targets de status `UP` hebben.

- `UP`: Prometheus kan de exporter bereiken.

- `DOWN`: Prometheus kan de exporter niet bereiken of ophalen.

### 3.2 Grafana

Grafana is de centrale interface voor de monitoring. De Prometheus en Loki datasources worden via Ansible geconfigureerd.

Open grafana (<http://192.168.56.30>) om de aangemaakte dashboards te zien.\

#### 3.2.1 Node exporter full dashboard

Klik links op **Dashboards** → **System Metrics**.

Het *System Metrics* dashboard geeft een overzicht van de systeemstatus van de 4 gemonitorde VM's.\
Bovenaan kan je kiezen bij “nodename” om de verschillende VM’s te bekijken.

- CPU-gebruik

- Geheugengebruik

- Schijfgebruik

- Schijfactiviteit en I/O

- Netwerkactiviteit

- …

#### 3.2.2 Jenkins build monitoring

Klik links op **Dashboards** → **Jenkins build monitoring.**

Het Jenkins build monitoring dashboard geeft een overzicht van de buildstatus en werking van de applicatie.

- Geslaagde & mislukte builds

- Jenkins console output

- Jenkins console output van gefaalde builds

- Build history

#### 3.2.3 MariaDB logs

Klik links op **Dashboard → MariaDB logs.**

Het MariaDB Logs dashboard geeft een overzicht van de database en eventuele fouten.

- Queries per seconde

- Totaal aantal queries

- Aantal slow queries

- Actieve databaseverbindingen

- Actieve databankthreads

- Slow queries log

- Error log

- Warning log

#### 3.2.4 Applicatie / Webserver dashboard

Klik links op **Dashboard → Applicatie / Webserver logs**.

Het applicatie / webserver dashboard geeft de recente webserverlogs, HTTP fouten & aantal http fouten en aantal requests weer.

- Aantal requests (7d)

- HTTP-fouten (7d)

- Recente webserverlogs

- HTTP-fouten logs
