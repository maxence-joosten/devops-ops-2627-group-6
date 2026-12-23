# Lokale CI/CD Pipeline & Jenkins setup

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maarten Meirlaen, Renz De Baets, Maxence Joosten, Jarne Verbruggen.

Deze pagina beschrijft hoe je de buildserver (Jenkins) opzet, zowel in de **lokale testomgeving** (Vagrant) als in de **acceptatieomgeving** (Azure). De installatie van de server zelf is volledig geautomatiseerd met Ansible; enkel de twee credentials voeg je eenmalig manueel toe via de webinterface.

Zie ook: *CI/CD pipeline: werking & omgevingen* voor de uitleg van wat de pipeline precies doet.

------------------------------------------------------------------------

## 1. Vereisten & software

Op je eigen laptop/desktop:

- Git

- Vagrant

- VirtualBox

- (enkel voor de cloud) een SSH-client en de `.pem`-sleutel van de Azure-buildserver (`~/.ssh/Devops-Buildserver_key.pem`)

- (enkel voor de cloud) Ansible — op Windows via WSL

> Voor de **testomgeving** hoef je Ansible niet zelf te installeren: Vagrant installeert Ansible in elke VM en voert de playbooks daar uit (`ansible_local`).

------------------------------------------------------------------------

## 2. Repository clonen & bestandsstructuur

```bash
git clone https://github.com/HOGENT-RISE/devops-ops-2627-group-6.git
cd devops-ops-2627-group-6
```

Relevante bestanden voor de buildserver:

```
devops-ops-2627-group-6/
├── Jenkinsfile # De pipeline (pipeline-as-code)
├── discord_notify.py # Stuurt het buildresultaat naar Discord
└── src/
 ├── ansible/
 │ ├── inventory.ini # Alle servers + per omgeving de IP's en de te volgen branch
 │ ├── site.yml # Playbook voor de buildserver (Jenkins, .NET 10, SSH-sleutels, plugin)
 │ ├── appserver.yml # Playbook voor de appserver (ontvangt de deploys)
 │ ├── jenkins_deploy_key # SSH-sleutel dev-repo (versleuteld met Ansible Vault)
 │ ├── ops_repo_key # SSH-sleutel ops-repo (versleuteld met Ansible Vault)
 │ ├── jenkins_to_app_key # SSH-sleutel Jenkins -> app (versleuteld met Ansible Vault)
 │ ├── jenkins_to_app_key.pub
 │ ├── vault_pass.txt # NIET in git -> zelf lokaal aanmaken!
 │ └── jenkins_admin_password.txt # NIET in git -> admin-wachtwoord voor de testomgeving
 └── test-env/
 └── Vagrantfile
```

------------------------------------------------------------------------

## 3. Geheimen lokaal aanmaken

De private SSH-sleutels staan versleuteld in de repository (Ansible Vault). Om ze te kunnen ontsleutelen heeft elk teamlid het Vault-wachtwoord nodig. Dit wachtwoord staat **niet** in git (`.gitignore`) en vraag je aan een teamlid.

Voer uit in de root van het project:

```bash
echo "HET_VAULT_WACHTWOORD" > src/ansible/vault_pass.txt
echo "KIES_EEN_WACHTWOORD" > src/ansible/jenkins_admin_password.txt
```

Het tweede bestand bepaalt het wachtwoord van admin in je lokale Jenkins. Het databankwachtwoord staat versleuteld in `db-vault.yml`. Voor de databankserver heb je ook `onedrive_token.json` nodig (vraag het aan een teamlid).

> Zonder `vault_pass.txt` faalt de provisioning van de VM's. Witruimte, aanhalingstekens en Windows-regeleinden (`\r\n`) worden automatisch weggefilterd door de Vagrantfile, dus een bestand aangemaakt op Windows werkt ook.

------------------------------------------------------------------------

## 4. Buildserver opzetten

### 4a. Testomgeving (Vagrant)

```bash
cd src/test-env
vagrant up buildserver
vagrant status
```

### 4b. Acceptatieomgeving (Azure)

De VM `build-azure` (<publiek-ip>) wordt aangemaakt in Azure. Daarna voer je vanop je eigen machine (of WSL) het playbook uit:

```bash
ansible-playbook -i src/ansible/inventory.ini src/ansible/site.yml \
 -l buildservers_accept \
 --vault-password-file src/ansible/vault_pass.txt
```

### Wat doet het playbook (`site.yml`)?

| Stap | Resultaat |
|----|----|
| Basispakketten | git, curl, wget, OpenJDK 21, rsync, … |
| Jenkins | Installatie via de officiële Jenkins APT-repository, service enabled + gestart |
| .NET 10 SDK | Via het officiële `dotnet-install.sh`-script naar `/usr/share/dotnet` |
| SSH-sleutels | De 3 Vault-sleutels worden **automatisch ontsleuteld** en in `/var/lib/jenkins/.ssh/` gezet (rechten `0600`, eigenaar `jenkins`) |
| `known_hosts` | GitHub wordt toegevoegd zodat Jenkins zonder prompt kan clonen |
| SSH-config | Aliassen `github.com-ops` (ops-repo), `github.com` (dev-repo) en `appserver` (deploy-doel, IP afhankelijk van de omgeving) |
| `dev_branch.txt` | `/var/lib/jenkins/dev_branch.txt` bevat de branch die deze omgeving moet builden (`main` of `production`, uit `inventory.ini`) |
| Plugins | Alle plugins uit de lijst `jenkins_plugins` in `site.yml` |
| Jenkins-configuratie (JCasC) | Admin-account, rechten, Jenkins-URL en de job RISE-CI-CD met webhook-trigger, via `/var/lib/jenkins/casc.yaml` |
| Docker | Nodig voor de integratietests |
| Caddy | Reverse proxy voor Jenkins |
| Node Exporter | Voor de monitoringserver (zie monitoringdocumentatie) |

------------------------------------------------------------------------

## 5. Jenkins configureren

### Jenkins openen

| Omgeving   | URL                         |
|------------|-----------------------------|
| Test       | http://192.168.56.10:8080   |
| Acceptatie | https://build.kaag-g01a.app |

### Inloggen

De installatiewizard is uitgeschakeld. Log in als admin:

- Test: het wachtwoord uit `src/ansible/jenkins_admin_password.txt`.

- Acceptatie: het wachtwoord staat versleuteld in `group_vars/buildservers_accept.yml`. Toon het met dit commando, vanuit `src/ansible`:

```bash
sed -n '/^vault_jenkins_admin_password/,$p' group_vars/buildservers_accept.yml | tail -n +2 | tr -d ' ' | ansible-vault decrypt --vault-password-file vault_pass.txt --output -
```

Wijzig het wachtwoord nooit in de webinterface: bij de volgende herstart zet JCasC het oude terug.

### Credentials toevoegen

Ga naar **Manage Jenkins → Credentials → System → Global credentials → Add Credentials**. De ID's moeten **exact** overeenkomen, want de Jenkinsfile verwijst ernaar.

| ID | Type | Inhoud |
|----|----|----|
| `deployment-key-dev-repo` | SSH Username with private key | Username `git`, private key = de dev-repo deploy key (zie hieronder) |
| `discord-webhook-url` | Secret text | De Discord-webhook-URL van het dev-kanaal |

**De dev-repo sleutel ophalen:** Ansible heeft de sleutel al ontsleuteld op de buildserver gezet, dus je kan hem daar uitlezen:

```bash
sudo cat /var/lib/jenkins/.ssh/id_ed25519
```

Kopieer de volledige output (inclusief `-----BEGIN…` en `…END-----`) en plak dit bij *Private Key → Enter directly*.

### Pipeline-job

De job RISE-CI-CD wordt automatisch aangemaakt door `site.yml`. Wijzigingen aan de job doe je in `site.yml`, niet in de webinterface.

### Eerste build

Voeg eerst de credentials toe en klik dan op **Build Now**. De webhook-trigger is al ingesteld door `site.yml` en blijft bestaan na een herstart van Jenkins.

Controleer via **Build History → \#1 → Console Output** dat:

1.  de ops-repo wordt ingelezen,

2.  de dev-code van de juiste branch wordt opgehaald (`Checking out developer branch: …`),

3.  de build, tests en deploy slagen,

4.  er een bericht in Discord verschijnt.

------------------------------------------------------------------------

## 6. GitHub-webhook

De webhook staat ingesteld op de **dev-repository** (`HOGENT-RISE/rise-dev-group-1`) → *Settings → Webhooks*:

| Veld | Waarde |
|----|----|
| Payload URL | `http://<publiek-ip>:8080/generic-webhook-trigger/invoke?token=<token>` |
| Content type | `application/json` (verplicht, anders kan de plugin de branch niet uitlezen) |
| Events | *Just the push event* |

> Poort 8080 is op acceptatie enkel bereikbaar vanaf de IP-ranges van GitHub (zie de pagina Security hardening).

### Webhook testen zonder te pushen

Voer dit uit op de buildserver zelf, want poort 8080 is van buitenaf enkel open voor GitHub.

Je kan de request van GitHub nabootsen met `curl`:

```bash
curl -s -X POST -H "Content-Type: application/json" \
 -d '{"ref":"refs/heads/production"}' \
 "http://127.0.0.1:8080/generic-webhook-trigger/invoke?token=<token>"
```

| `ref` in de request | Verwacht resultaat in de cloud |
|----|----|
| `refs/heads/production` | Build start en deployt (opnieuw) de huidige `production`-code |
| `refs/heads/main` | Build wordt aangemaakt maar eindigt grijs (NOT_BUILT), geen Discord-melding |
| `refs/heads/feature-x` | Geen build, het antwoord vermeldt dat de regex-filter niet matcht |

De testomgeving heeft geen webhook: GitHub kan een lokale VirtualBox-VM niet bereiken. Daar start je builds manueel met **Build Now**.
