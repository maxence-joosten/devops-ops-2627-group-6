# Monitoring

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Renz De Baets, Maarten Meirlaen.

## Grafana

Grafana is de centrale interface voor de monitoring. De Prometheus en Loki datasources worden via Ansible geconfigureerd.

Open grafana

- testomgeving: <http://192.168.56.30:3000>

- Cloud: <https://monitoring.kaag-g01a.app/>

om de aangemaakte dashboards te zien.

### Node exporter full dashboard

Klik links op **Dashboards** → **System Metrics**.

Het *System Metrics* dashboard geeft een overzicht van de systeemstatus van de 4 gemonitorde VM's.\
Bovenaan kan je kiezen bij “nodename” om de verschillende VM’s te bekijken.

- CPU-gebruik

- Geheugengebruik

- Schijfgebruik

- Schijfactiviteit en I/O

- Netwerkactiviteit

- …

### Jenkins build monitoring

Klik links op **Dashboards** → **Jenkins build monitoring.**

Het Jenkins build monitoring dashboard geeft een overzicht van de buildstatus en werking van de applicatie.

- Geslaagde & mislukte builds

- Jenkins console output

- Jenkins console output van gefaalde builds

- Build history

### MariaDB logs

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

### Applicatie / Webserver dashboard

Klik links op **Dashboard → Applicatie / Webserver logs**.

Het applicatie / webserver dashboard geeft de recente webserverlogs, HTTP fouten & aantal http fouten en aantal requests weer.

- Aantal requests (7d)

- HTTP-fouten (7d)

- Recente webserverlogs

- HTTP-fouten logs
