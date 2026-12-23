# Database Server via ansible

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-10). Auteur(s): Jarne Verbruggen, Renz De Baets.

## Database Server

------------------------------------------------------------------------

#### Vereisten

Zorg dat je beschikt over:

- SSH-toegang tot de VM `ops@100.81.70.55` via de private key:` ~/.ssh/DevOps-DatabaseServer_key.pem`

- Git

- Tailscale

- `onedrive_token.json` → OneDrive-backup

- `db_backup_key`, de versleutelde SSH-sleutel voor de offsite backup

#### Repository en betsanden voorbereiden

Clone de ops-repository en navigeer naar de map met de databaserollen:

```bash
git clone git@github.com:HOGENT-RISE/devops-ops-2627-group-6
cd devops-ops-2627-group-6/src/ansible
```

De databasestructuur bevat de volgende IaC-bestanden:

```
ansible/
├── inventory.ini # Bevat host-definitie van 100.81.70.55 en SSH-configuratie
├── database.yml # Playbook voor de database
└── db-vault.yml # Bevat het geëncrypteerde wachtwoord voor de databasegebruiker Rise
```

#### Database Server inrichten (From Scratch)

Voer het Ansible-playbook uit om de server volledig automatisch te configureren op acceptatie omgeving:

```bash
ansible-playbook -i inventory.ini database.yml --limit accept --ask-vault-pass db-vault.yml
```

##### Wat Ansible automatisch uitvoert:

- Werkt de apt-cache bij.

- Installeert `mariadb-server` en `python3-pymysql`.

- Zorgt ervoor dat de MariaDB-service is ingeschakeld en gestart.

- Maakt de database `kaagent` aan.

- Maakt de databasegebruiker `Rise` aan met de benodigde rechten op de database `kaagent`.

- Installeert `cron`, `gzip`, `rsync`, `openssh-client` en `rclone`.

- Maakt de map `/var/backups/mariadb` aan (enkel toegankelijk voor `root`).

- Zet de OneDrive-configuratie in `/root/.config/rclone/rclone.conf`.

- Plaatst de SSH-sleutel voor de offsite kopie in `/root/.ssh/id_ed25519_backup`.

- Installeert het backup-script `/usr/local/sbin/mariadb-backup.sh`.

- Plant dat script elke nacht om 02:00 (cron, gebruiker `root`).

- Maakt op de monitoringserver (100.86.12.11) de gebruiker `dbbackup` en de map `/var/backups/databank` aan.

- Voert na de setup een eerste backup uit.

#### connectie verifiëren

Log in op de **App Server** (`100.107.18.93`) en test of de netwerkkoppeling naar poort 3306 openstaat:

```
nc -zv 100.81.70.55 3306
```

Een succesvolle verbinding toont:

```
Connection to 100.107.18.93 3306 port [tcp/mysql] succeeded!
```

### Backup

#### Werking

Elke nacht om 02:00 maakt één script (`/usr/local/sbin/mariadb-backup.sh`) drie kopieën, na elkaar:

| Kopie | Locatie | Methode | Bewaartermijn |
|----|----|----|----|
| Lokaal | `/var/backups/mariadb/kaagent_<datum>_<uur>.sql.gz` | `mariadb-dump --single-transaction` | 7 dagen |
| Monitoringserver | `dbbackup@100.86.12.11:/var/backups/databank/` | `rsync` over SSH | 14 dagen |
| OneDrive | `onedrive:db-backups/db-azure/` | `rclone` | 30 dagen |

De dump bevat tabellen, data, stored routines, triggers en events. De dump wordt eerst met `gzip -t` gecontroleerd. Daarna vertrekken de kopieën naar de monitoringserver en OneDrive.

Het maximale dataverlies is 24 uur.

#### Backup controleren

Op de databankserver (`ssh -i ~/.ssh/DevOps-DatabaseServer_key.pem ops@100.81.70.55`):

```bash
sudo /usr/local/sbin/mariadb-backup.sh
sudo journalctl -t mariadb-backup -n 10
sudo ls -lht /var/backups/mariadb/
sudo rclone lsl onedrive:db-backups/db-azure/
```

Een geslaagde run toont in de logs: `Lokale backup OK`, `Offsite kopie OK` en `OneDrive upload OK`.

Of vanaf de Ansible-controller, in `src/ansible`:

```bash
ansible db-azure -i inventory.ini --become -m command -a "rclone lsl onedrive:db-backups/db-azure/"
ansible db-azure -i inventory.ini --become -m command -a "ls -lht /var/backups/mariadb/"
ansible monitoring-azure -i inventory.ini --become -m command -a "ls -lht /var/backups/databank/"
```

#### Veelgebruikte commando’s

| **Commando** | **Functie** |
|----|----|
| `ansible-playbook -i inventory.ini database.yml` | De database-server volledig provisionen vanaf nul |
| `nc -zv 100.81.70.55 3306` | Testen of MySQL bereikbaar is vanaf de App Server |
| `sudo /usr/local/sbin/mariadb-backup.sh` | Handmatig een backup maken (lokaal, monitoringserver en OneDrive) |
| `sudo journalctl -t mariadb-backup -n 20` | Logs van de backup bekijken |
| `sudo rclone lsl onedrive:db-backups/db-azure/` | Backups op OneDrive tonen |
