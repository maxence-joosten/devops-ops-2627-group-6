# Logrotation

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maarten Meirlaen.

## 1. Inleiding

Log rotation zorgt ervoor dat logbestanden automatisch beheerd worden. Zonder log rotation kunnen logbestanden onbeperkt groeien en uiteindelijk de beschikbare schijfruimte van een VM opgebruiken.

Binnen ons infrastructuur gebruiken we log rotation om:

- De grootte van logbestanden te beperken.

- Oude logbestanden automatisch te archiveren.

- Oude logs gecomprimeerd te bewaren.

- Onnodig schijfgebruik te voorkomen.

- Belangrijke logs beschikbaar te houden voor troubleshooting en monitoring.

## 2. Infrastructuur

Onze infrastructuur bestaat uit vier Azure-VM's:

| VM | Belangrijkste services | Relevante logs |
|----|----|----|
| Buildserver | Jenkins | Jenkins, syslog, auth.log |
| Appserver | Caddy, RISE-applicatie | Caddy, applicatielogs, syslog, auth.log |
| Databankserver | MariaDB, Prometheus MySQL Exporter | MariaDB, syslog, auth.log |
| Monitoringserver | Grafana, Prometheus, Loki, Alloy | Monitoringlogs, syslog, auth.log |

Log rotation wordt op iedere VM lokaal uitgevoerd met behulp van het Linux-pakket `logrotate`.

## 3. Algemene configuratie

De algemene configuratie bevindt zich op:

`/etc/logrotate.conf`

Applicatiespecifieke configuraties bevinden zich in:

`/etc/logrotate.d/`

Iedere configuratie in deze directory bepaalt hoe bepaalde logbestanden geroteerd worden.

### Belangrijkste instellingen

| Instelling      | Betekenis                                                 |
|-----------------|-----------------------------------------------------------|
| `daily`         | Dagelijkse log rotation                                   |
| `weekly`        | Wekelijkse log rotation                                   |
| `rotate 14`     | Bewaart 14 oude rotaties                                  |
| `compress`      | Comprimeert oude logbestanden                             |
| `delaycompress` | Comprimeert pas vanaf de volgende rotatie                 |
| `missingok`     | Geeft geen fout als een logbestand ontbreekt              |
| `notifempty`    | Roteert geen lege logbestanden                            |
| `dateext`       | Gebruikt datums in de namen van geroteerde bestanden      |
| `create`        | Maakt na rotatie een nieuw logbestand aan                 |
| `sharedscripts` | Voert postrotate-scripts eenmaal uit per configuratieblok |

## 4. Databankserver – MariaDB

Op de Databankserver hebben we een eigen logrotate-configuratie geïmplementeerd voor MariaDB.

**Configuratiebestand:**

`/etc/logrotate.d/mariadb-custom`

**Beheerde logbestanden:**

- `/var/lib/mysql/databankserver-slow.log`

- `/var/log/mysql/mariadb-error.log`

## 5. Log rotation controleren

### Configuratiebestanden bekijken

```bash
sudo ls -lah /etc/logrotate.d/
```

### Algemene configuratie bekijken

```bash
sudo cat /etc/logrotate.conf
```

### Specifieke configuratie bekijken

Bijvoorbeeld op de Databankserver:

```bash
sudo cat /etc/logrotate.d/mariadb-custom
```

### Log rotation testen

Een simulatie uitvoeren zonder effectief logbestanden te roteren:

```bash
sudo logrotate -d /etc/logrotate.conf
```

Een specifieke configuratie geforceerd uitvoeren:

```bash
sudo logrotate -f /etc/logrotate.d/mariadb-custom
```

**Opgelet:** Deze voert daadwerkelijk een rotatie uit.

### Automatische uitvoering controleren

```bash
systemctl status logrotate.timer
```

De geplande uitvoering bekijken:

```bash
systemctl list-timers | grep logrotate
```

### Geroteerde bestanden controleren

```bash
sudo ls -lah /var/log/
```

Voor MariaDB:

```bash
sudo ls -lah /var/log/mysql/
sudo ls -lah /var/lib/mysql/
```
