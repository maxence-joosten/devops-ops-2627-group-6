# Restore MariaDB-database (kaagent)

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-10). Auteur(s): Jarne Verbruggen.

## Procedurehandleiding: restore MariaDB-database (kaagent)

### 1. Doel en scope

Deze handleiding beschrijft hoe je de MariaDB-database `kaagent` herstelt vanaf de laatste nachtelijke backup op de databankserver. Ze is bedoeld voor teamleden met toegang tot de Ansible-controller of met SSH-toegang tot de databankserver.

De handleiding geeft twee manieren: automatisch met Ansible (aanbevolen, procedure A) en manueel op de server (procedure B, voor als Ansible niet beschikbaar is).

### 2. Backupstrategie in het kort

Elke nacht om `02:00` maakt een cron-job een volledige logische dump van `kaagent`. De dumps worden op drie plaatsen bewaard en blijven lokaal 7 dagen bewaard.

| Kopie | Locatie | Methode | Bewaartermijn |
|----|----|----|----|
| Lokaal | `/var/backups/mariadb/` op de databankserver | `mariadb-dump` | 7 dagen (oudere bestanden worden automatisch verwijderd) |
| Monitoringserver | `dbbackup@100.86.12.11:/var/backups/databank/` | `rsync` over SSH | 14 dagen |
| OneDrive | `onedrive:db-backups/db-azure/` | `rclone` | 30 dagen |

| Onderdeel | Waarde |
|----|----|
| Methode | `mariadb-dump --single-transaction` (consistent, zonder tabellen te locken) |
| Inhoud | tabellen, data, stored routines, triggers en events |
| Frequentie | dagelijks om 02:00 (cron, gebruiker root) |
| Bewaartermijn | 7 dagen (oudere bestanden worden automatisch verwijderd) |
| Locatie | `/var/backups/mariadb/kaagent_<datum>_<uur>.sql.gz` (rechten 0700, enkel root) |
| Script | `/usr/local/sbin/mariadb-backup.sh` (beheerd door Ansible) |
| RPO (maximaal dataverlies) | tot 24 uur |
| RTO (hersteltijd) | enkele minuten voor een kleine database |

### 3. Voorwaarden

Controleer dit voor je begint:

- Je weet waarom je herstelt (per ongeluk verwijderde data, corruptie, nieuwe server) en hebt je team verwittigd.

- Je hebt SSH-toegang tot de databankserver (`ssh devops-db`) en `sudo`-rechten.

- Voor procedure A: je werkt vanaf de Ansible-controller, in de map met `restore\\_db.yml` en `inventory.ini`.

- Er bestaat minstens één geldige backup (lokaal in `/var/backups/mariadb/`, op de monitoringserver of op OneDrive).

- De webapplicatie schrijft niet naar de database tijdens de restore. Procedure A stopt en start `rise.service` zelf; bij procedure B zet je de applicatie eventueel zelf stop/start.

**Let op:** een restore overschrijft de huidige inhoud van `kaagent`. Wijzigingen die na de gekozen backup gebeurden, gaan verloren. Maak bij twijfel eerst een extra dump van de huidige toestand (zie stap 4 van procedure B).

### 4. Procedure A: restore met Ansible (aanbevolen)

Het playbook `restore\\_db.yml` zoekt de nieuwste backup op de databankserver en laadt die terug in MariaDB. Je kunt ook zelf een bepaald bestand kiezen.

Uitvoeren:

1.  Ga op de Ansible-controller naar de map met het playbook (`src/ansible`).

2.  Herstel de nieuwste backup:

```bash
ansible-playbook -i inventory.ini restore\_db.yml -e target\_env=accept
```

1.  Of herstel een specifieke backup:

```bash
ansible-playbook -i inventory.ini restore\_db.yml -e target\_env=accept \\
 -e backup\_file=/var/backups/mariadb/kaagent\_2026-12-03\_0200.sql.gz
```

Geef altijd `-e target\\_env=test` of `-e target\\_env=accept` mee. Mislukt de restore, start dan `rise.service` manueel op de appserver.

1.  Controleer dat het playbook eindigt met `failed=0` en ga daarna naar de verificatie (sectie 8).

De dump bevat per tabel een `DROP TABLE IF EXISTS` gevolgd door `CREATE TABLE`. Bestaande tabellen worden dus vervangen. Tabellen die enkel na de backup zijn aangemaakt, blijven bestaan.

### 5. Procedure B: manuele restore op de server

Gebruik deze procedure als de Ansible-controller niet beschikbaar is.

1.  Maak verbinding met de databankserver en werk als `root`:

```bash
ssh devops-db
sudo -i
```

1.  Bekijk de beschikbare backups, de nieuwste staat bovenaan:

```bash
ls -lht /var/backups/mariadb/
```

1.  Kies het bestand en controleer dat het niet beschadigd is. Er mag geen foutmelding komen:

```bash
BACKUP=/var/backups/mariadb/kaagent\_2026-12-03\_0200.sql.gz
gzip -t "$BACKUP"
```

1.  Maak een veiligheidskopie van de huidige toestand, zodat je kunt terugkeren als de restore niet de bedoeling bleek:

```bash
mariadb-dump --single-transaction --routines --triggers --events \\
 --databases kaagent | gzip > /root/kaagent\_voor\_restore\_$(date +%F\_%H%M).sql.gz
```

1.  Herstel de database. Er komt geen uitvoer als alles goed gaat:

```bash
gunzip < "$BACKUP" | mariadb
```

1.  Ga verder met de verificatie (sectie 8).

### 6. Procedure C: backup ophalen van OneDrive

Gebruik deze procedure als de backup lokaal niet meer bestaat (ouder dan 7 dagen) of als je op een nieuwe server herstelt. Op een nieuwe server moet `rclone` eerst geïnstalleerd en geconfigureerd zijn.

1.  Verbind met de databankserver en werk als `root` (daar staat de `rclone`-configuratie):

```bash
ssh devops-db
sudo -i
```

1.  Bekijk de beschikbare backups:

```bash
rclone lsl onedrive:db-backups/db-azure/
```

1.  Download het bestand en controleer dat het niet beschadigd is:

```bash
BACKUP\_FILE=kaagent\_2026-12-03\_0200.sql.gz
rclone copy "onedrive:db-backups/db-azure/$BACKUP\_FILE" /var/backups/mariadb/ --progress
gzip -t "/var/backups/mariadb/$BACKUP\_FILE"
```

1.  Voer de restore uit via procedure A (met `-e backup\\_file=...`) of procedure B (vanaf stap 4, met `BACKUP=...`).

> Een gedownload bestand behoudt zijn oorspronkelijke datum. Is het ouder dan 7 dagen, dan kan de lokale rotatie het bij de volgende backup verwijderen.

### 7. Procedure D: backup ophalen van de monitoringserver

Gebruik deze procedure als de lokale backup ontbreekt of beschadigd is. Dit werkt alleen vanaf het IP-adres van de databankserver dat op de monitoringserver is toegelaten. *Nog te testen.*

1.  Verbind met de databankserver en werk als `root`:

```bash
ssh devops-db
sudo -i
```

1.  Bekijk de beschikbare backups:

```bash
ssh -i /root/.ssh/id\_ed25519\_backup dbbackup@100.86.12.11 ls -lht /var/backups/databank/
```

1.  Haal het bestand op en controleer dat het niet beschadigd is:

```bash
BACKUP\_FILE=kaagent\_2026-12-03\_0200.sql.gz
rsync -av -e "ssh -i /root/.ssh/id\_ed25519\_backup" \\
 "dbbackup@100.86.12.11:/var/backups/databank/$BACKUP\_FILE" /var/backups/mariadb/
gzip -t "/var/backups/mariadb/$BACKUP\_FILE"
```

1.  Voer de restore uit via procedure A of B, zoals bij procedure C.

### 8. Verificatie na de restore

Ga na of de database terug is en de applicatie ermee werkt. Voer dit uit op de databankserver (als `root`):

1.  Controleer dat de service draait en dat de database en tabellen bestaan:

```bash
systemctl status mariadb
mariadb -e "SHOW DATABASES LIKE 'kaagent';"
mariadb -e "SHOW TABLES FROM kaagent;"
```

1.  Controleer de inhoud, bijvoorbeeld het aantal rijen van een belangrijke tabel (vervang `<tabel>`):

```bash
mariadb -e "SELECT COUNT(\*) FROM kaagent.<tabel>;"
```

1.  Controleer dat de gebruiker `Rise` nog bestaat en toegang heeft. De gebruikers staan in de systeemdatabase en blijven bij een restore van `kaagent` ongewijzigd:

```bash
mariadb -e "SHOW GRANTS FOR 'Rise'@'%';"
```

1.  Start de webapplicatie opnieuw op de appserver als je ze had gestopt (`sudo systemctl start rise.service`), en open ze in de browser om te bevestigen dat de data weer zichtbaar is.

### 9. Demo- en testscenario

Test de restore regelmatig en zeker vóór de eindevaluatie. Een backup waarvan je de restore nooit hebt getest, is geen betrouwbare backup. Dit scenario toont in vijf stappen aan dat het werkt:

1.  Noteer de uitgangssituatie op de databankserver, bijvoorbeeld het aantal rijen in een tabel:

```bash
mariadb -e "SELECT COUNT(\*) FROM kaagent.<tabel>;"
```

1.  Maak meteen een verse backup, zodat de demo niet van de nachtelijke run afhangt:

```bash
sudo /usr/local/sbin/mariadb-backup.sh
ls -lht /var/backups/mariadb/ | head -n 3
```

1.  Veroorzaak het "ongeluk", bijvoorbeeld door alle rijen van die tabel te verwijderen, en toon dat de data weg is:

```bash
mariadb -e "DELETE FROM kaagent.<tabel>; SELECT COUNT(\*) FROM kaagent.<tabel>;"
```

1.  Voer de restore uit vanaf de Ansible-controller:

```bash
ansible-playbook -i inventory.ini restore\_db.yml -e target\_env=accept
```

### 10. Troubleshooting

| Melding of symptoom | Mogelijke oorzaak | Oplossing |
|----|----|----|
| Geen backup in `/var/backups/mariadb/` | De cron-job heeft nog niet gedraaid of is mislukt | Start het script manueel (`sudo /usr/local/sbin/mariadb-backup.sh`). Bekijk de logs met `journalctl -t mariadb-backup` en controleer `crontab -l -u root`. |
| Gewenste backup ouder dan 7 dagen | Lokale rotatie heeft oudere bestanden verwijderd | Haal de backup op via procedure C (tot 30 dagen op OneDrive). |
| `OneDrive upload OK` ontbreekt in de logs | Netwerkprobleem, verlopen token of `rclone`-fout | Test met `rclone lsd onedrive:` en vernieuw zo nodig de `rclone`-configuratie. |
| `directory not found` of `object not found` | Fout pad of foute remote-naam | Controleer `rclone listremotes` en het pad in `/usr/local/sbin/mariadb-backup.sh`. |
| `Offsite kopie naar 100.86.12.11 MISLUKT` | SSH-sleutel ontbreekt of klopt niet | Controleer dat `/root/.ssh/id\\_ed25519\\_backup.pub` in `/home/dbbackup/.ssh/authorized\\_keys` op de monitoringserver staat. |
| `gzip: ... unexpected end of file` of `not in gzip format` | Het backupbestand is onvolledig of beschadigd | Kies een andere backup, of haal een kopie op via procedure C of D. |
| `ERROR 1045 Access denied for user 'root'` | Je voert het commando niet uit als `root` | Werk met `sudo -i` of voeg `sudo` toe. De root-login werkt via de unix-socket, niet met een wachtwoord. |
| `ERROR 2002 Can't connect to local MariaDB server through socket` | De MariaDB-service draait niet | Controleer met `systemctl status mariadb` en start met `sudo systemctl start mariadb`. |
| Ansible meldt `UNREACHABLE` | Tailscale, SSH-verbinding, inventory of `known\\_hosts` klopt niet | Controleer `tailscale status` en test met `ansible 'accept:\\&databankservers' -i inventory.ini -m ping`. Controleer de SSH-sleutel en het IP-adres. |
| De applicatie toont na de restore nog oude data of een fout | De applicatie heeft een gecachte verbinding of cache | Herstart de webapplicatie op de appserver (`sudo systemctl restart rise.service`). |
| Restore is gelukt, maar de gewenste data ontbreekt | De gekozen backup is ouder of net te recent (tot 24 uur dataverlies mogelijk) | Herstel een andere backup of zet de veiligheidskopie uit procedure B, stap 4 terug. |
