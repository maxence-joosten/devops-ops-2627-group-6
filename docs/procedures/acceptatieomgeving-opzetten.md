# Acceptatieomgeving opzetten

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Renz De Baets.

De acceptatieomgeving bouw je op in zeven stappen: eerst Tailscale, dan monitoring, database, buildserver en appserver, en tot slot beveiliging en CrowdSec op alle VM's, een eerste build in Jenkins zet daarna de app online.

## Vooraf

1.  **Vier VM's in Azure** (resource group DevOps, France Central), elk met Ubuntu, een gebruiker `ops` en de SSH-sleutel van het team:

| VM                      | Inventorynaam      | Groep in `inventory.ini`   |
|-------------------------|--------------------|----------------------------|
| DevOps-BuildServer      | `build-azure`      | `buildservers_accept`      |
| DevOps-AppsServer       | `app-azure`        | `appservers_accept`        |
| DevOps-DatabaseServer   | `db-azure`         | `dbservers_accept`         |
| DevOps-MonitoringServer | `monitoring-azure` | `monitoringservers_accept` |

De netwerkbeveiligingsgroep (NSG) laat in het begin SSH (22) toe vanaf je eigen IP, na stap 1 verloopt beheer via Tailscale. Poorten 80 en 443 open op app-, build- en monitoringserver (Caddy).

1.  **Een controlnode** met Ansible, bv. je eigen laptop (Linux of WSL).

```bash
git clone git@github.com:HOGENT-RISE/devops-ops-2627-group-6.git
cd devops-ops-2627-group-6/src/ansible
ansible-galaxy collection install -r requirements.yml
chmod 600 ~/.ssh/DevOps-*_key.pem
```

1.  **Geheimen in** `src/ansible`**.** Deze bestanden staan niet (of versleuteld) in git, vraag ze aan het team:

| Bestand | Nodig voor | In git |
|----|----|----|
| `vault_pass.txt` | alle versleutelde bestanden | Nee |
| `tailscale-vault.yml` | Tailscale auth key | Ja, versleuteld |
| `db-vault.yml` | wachtwoord databankgebruiker Rise | Ja, versleuteld |
| `mysql_exporter_vault.yml` | wachtwoord mysqld-exporter | Ja, versleuteld |
| `grafana_admin_vault.txt` | Grafana-beheerder | Ja, versleuteld |
| `discord-bot-vault.yml` | token van de build-bot | Ja, versleuteld |
| `crowdsec-vault.yml` | Discord-webhook voor CrowdSec | Ja, versleuteld |
| `blob-vault.yml` | connection string Azure Blob Storage | Ja, versleuteld |
| `cloudflare-vault.yml` | Cloudflare API-token voor certificaten | Ja, versleuteld |
| `onedrive_token.json` | backup naar OneDrive | Nee |
| `jenkins_admin_password.txt` | Jenkins-beheerder | Nee |
| `db_backup_key`, `jenkins_deploy_key`, `ops_repo_key`, `jenkins_to_app_key` (+ `.pub`) | SSH tussen de servers en naar GitHub | Ja |

1.  **In Azure en Cloudflare:** de storage account `kaagg01aimages` met container `images` (publiek lezen), en de DNS-records `kaag-g01a.app`, `build.kaag-g01a.app` en `monitoring.kaag-g01a.app` naar de publieke IP's van de VM's met SSL-modus Full (strict).

Alle commando's hieronder voer je uit in `src/ansible`, met `--vault-password-file vault_pass.txt`.

## Volgorde

Monitoring komt voor de databank, omdat `database.yml` de monitoringserver als backup-doel inricht. De appserver komt na de databank, omdat de app het DB-wachtwoord nodig heeft. Fail2Ban komt na Caddy, omdat de jail `caddy-auth-abuse` de Caddy-log leest.

## Stappenplan

Kort: `V` staat hieronder voor `--vault-password-file vault_pass.txt`. Zet het eenmalig in je shell:

```
V="--vault-password-file vault_pass.txt"
```

### Stap 1: Tailscale op alle VM's

De inventory gebruikt Tailscale-IP's, die er op een nieuwe VM nog niet zijn. Voer Tailscale daarom per VM uit via het **publieke IP**:

```bash
ansible-playbook -i "<publiek-IP>," -u ops --private-key ~/.ssh/<sleutel-van-die-VM>.pem tailscale.yml $V
```

Noteer daarna op elke VM het nieuwe adres met `tailscale ip -4` en zet het in `inventory.ini`: bij `ansible_host` van de VM en bij `env_*_ip` onder `[accept:vars]`. Commit die wijziging.

**Controle:** `ansible accept -i inventory.ini -m ping` geeft vier keer `pong`.

### Stap 2: monitoringserver

```bash
ansible-playbook -i inventory.ini monitoring.yml --limit monitoring-azure $V
ansible-playbook -i inventory.ini mailpit.yml --limit monitoring-azure $V
```

`monitoring.yml` installeert Prometheus, Loki, Grafana, Alloy, de dashboards en alerts. En roept `install-caddy-monitoring.yml` op (Caddy met Let's Encrypt-certificaat via Cloudflare), `mailpit.yml` start Mailpit in Docker.

**Controle:** `https://monitoring.kaag-g01a.app` toont het inlogscherm van Grafana.

### Stap 3: databankserver

```bash
ansible-playbook -i inventory.ini database.yml --limit db-azure,monitoring-azure $V
ansible-playbook -i inventory.ini databank-monitoring.yml --limit db-azure $V
ansible-playbook -i inventory.ini swap.yml --limit db-azure $V
```

`database.yml` heeft drie plays: MariaDB met database `kaagent` en gebruiker `Rise` op de DB-server, de gebruiker `dbbackup` en de backupmap op de monitoringserver en een eerste backup. Daarom moeten beide servers in de `--limit`. `databank-monitoring.yml` voegt de mysqld-exporter en Alloy toe.

**Controle:** op de monitoringserver staat een eerste bestand in `/var/backups/databank`.

### Stap 4: buildserver

```bash
ansible-playbook -i inventory.ini site.yml --limit build-azure $V
ansible-playbook -i inventory.ini discord-bot.yml --limit build-azure $V
```

`site.yml` installeert Jenkins (met plugins en pipeline-job via JCasC), .NET, Docker en de SSH-sleutels. Het roept `node-exporter.yml` en `install-caddy-build.yml` op, `discord-bot.yml` installeert de build-bot.

**Controle:** `https://build.kaag-g01a.app` toont Jenkins, de job `RISE-CI-CD` bestaat.

### Stap 5: appserver

```bash
ansible-playbook -i inventory.ini appserver.yml --limit app-azure $V
ansible-playbook -i inventory.ini swap.yml --limit app-azure $V
```

`appserver.yml` installeert .NET, zet de geheimen in `/etc/rise/rise.env` (databank, Blob Storage, mail) en maakt `rise.service` aan. Het voert de taken voor Azure Blob Storage uit en roept `install-caddy-app.yml` en `webserver-monitoring.yml` op. De app zelf staat er pas na de eerste build in Jenkins.

**Controle:** `https://kaag-g01a.app` geeft een geldig certificaat (de app antwoordt pas na stap 8).

### Stap 6: Node Exporter en hardening op alle VM's

```bash
ansible-playbook -i inventory.ini node-exporter.yml --limit accept $V
ansible-playbook -i inventory.ini security-os-hardening.yml --limit accept $V
```

`node-exporter.yml` zet de Node Exporter op de VM's die hem nog niet hebben (site.yml deed enkel de buildserver). `security-os-hardening.yml` zet AppArmor en auditd aan en roept `firewall.yml` (UFW), `fail2ban.yml` en `ssh-hardening.yml` op.

**Controle:** `sudo ufw status` en `sudo fail2ban-client status` op een VM.

### Stap 7: CrowdSec op alle VM's

```bash
ansible-playbook -i inventory.ini crowdsec.yml --limit accept $V
```

**Controle:** `sudo cscli bouncers list` toont de firewall-bouncer, in Grafana verschijnen de CrowdSec-dashboards.

### Stap 8: eerste deploy

Start een build in Jenkins (knop in Discord of een push naar `production` in de dev-repo). De pipeline bouwt de app en zet ze op de appserver.

## Controle na de opbouw

- [ ] `https://kaag-g01a.app` laadt de app, met een geldig certificaat.

- [ ] `https://build.kaag-g01a.app`: de eerste build is geslaagd en er kwam een melding in Discord.

- [ ] `https://monitoring.kaag-g01a.app`: alle dashboards tonen data van de vier VM's.

- [ ] `curl -sI https://kaag-g01a.app/swagger/index.html` geeft een 404.

- [ ] De nachtelijke backup staat de volgende ochtend op de monitoringserver en op OneDrive.

- [ ] Elk playbook nog eens uitvoeren geeft `changed=0` (idempotent).
