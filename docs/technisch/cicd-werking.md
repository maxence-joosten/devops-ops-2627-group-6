# CI/CD pipeline: werking & omgevingen

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maxence Joosten.

Deze pagina legt uit hoe de volledige CI/CD-flow werkt: van een `git push` door een developer tot een draaiende applicatie op de appserver en een melding in Discord.

------------------------------------------------------------------------

## 1. Overzicht

```
Developer GitHub Buildserver (Jenkins) Appserver
 --------- ------ --------------------- ---------
 git push ─────────────▶ rise-dev-group-1
 (production) │
 │ webhook (HTTP POST, JSON)
 └──────────────────────────▶ Generic Webhook Trigger
 │ filter: juiste branch?
 ▼
 Checkout ops-repo + dev-repo
 Linting → Build → Unit tests
 Publish
 │ rsync over SSH
 └──────────────────────────────────▶ /home/ops/rise-publish
 systemctl restart rise
 │
 ▼
 discord_notify.py ──▶ Discord-kanaal dev-team
```

- De **Jenkinsfile** staat in de **ops-repository**, niet in de dev-repository. Het dev-team hoeft dus niets aan hun repo toe te voegen en het ops-team beheert de pipeline volledig.

- Dezelfde Jenkinsfile wordt in beide omgevingen gebruikt. Wat verschilt (welke branch, welke appserver) wordt bepaald door Ansible via `inventory.ini`.

## 2. Omgevingen & branches

|  | Testomgeving | Acceptatieomgeving |
|----|----|----|
| Waar | Lokaal (Vagrant / VirtualBox) | Microsoft Azure |
| Buildserver | 192.168.56.10 (http://192.168.56.10:8080) | <publiek-ip> (https://build.kaag-g01a.app) |
| Appserver | 192.168.56.20 (http://192.168.56.20) | <publiek-ip> (https://kaag-g01a.app) |
| Databankserver | 192.168.56.40 | <publiek-ip> |
| Gevolgde dev-branch | `main` (testbranch van het dev-team) | `production` (wat online moet staan) |
| Hoe gestart | Manueel (**Build Now**) | Automatisch bij push + manueel mogelijk |

### Hoe weet Jenkins welke branch hij moet builden?

1.  In `inventory.ini` staat per omgeving de variabele `env_dev_branch` (`main` voor `[test:vars]`, `production` voor `[accept:vars]`).

2.  site.yml schrijft die waarde naar `/var/lib/jenkins/dev_branch.txt` op de buildserver.

3.  De eerste stage van de pipeline (*Prepare: Target Branch*) leest dat bestand en zet `DEV_BRANCH`. Ontbreekt het bestand, dan wordt `main` gebruikt.

### Welke pushes starten een build?

De webhook van GitHub wordt bij **elke** push op de dev-repo verstuurd. Er wordt in twee stappen gefilterd:

1.  **In de trigger** (`regexpFilterExpression: ^refs/heads/(main|production)$`): pushes op feature-branches worden meteen genegeerd; er wordt zelfs geen build aangemaakt.

2.  **In de stage** ***Prepare: Target Branch***: komt de push van de andere omgeving zijn branch (bv. een push op `main` op de cloud-Jenkins), dan krijgt de build de status **NOT_BUILT**, wordt alles overgeslagen en wordt er géén Discord-melding gestuurd.

Een **manuele** build (Build Now) heeft geen `PUSHED_REF` en wordt dus altijd uitgevoerd op de branch uit `dev_branch.txt`.

## 3. Stages van de pipeline

| \# | Stage | Wat gebeurt er | Bij fout |
|----|----|----|----|
| 0 | Prepare: Target Branch | Leest `dev_branch.txt`, beslist of de build moet doorgaan | — |
| 1 | Prepare: Checkout Ops | Haalt de ops-repo op (via SSH-alias `github.com-ops`) en kopieert `discord_notify.py` naar `/tmp` | FAILURE |
| 2 | Prepare: Checkout Dev | Haalt de dev-repo op, branch `DEV_BRANCH` (credential `deployment-key-dev-repo`) | FAILURE |
| 3 | Build: Linting | `dotnet restore Rise.sln` + `dotnet format Rise.sln --verify-no-changes` (volledige solution, ook de testprojecten). | Stijlfouten → **UNSTABLE**, de pipeline gaat wel verder |
| 4 | Build: Compile | `dotnet build -c Release` | FAILURE, geen deploy |
| 5 | Test: Unit Tests | `dotnet test -c Release` + code coverage (XPlat Code Coverage). Export-tests overgeslagen (`--filter "FullyQualifiedName!~Rise.Services.Tests.Export"`) door een bug bij de devs. `Rise.Services.Tests` gebruikt Docker (Testcontainers), zie *Buildserver: extra componenten*. | **FAILURE, geen deploy** |
| 6 | Deploy: Publish | `dotnet publish` naar `src/Rise.Server/publish` | FAILURE, geen deploy |
| 7 | Deploy: Appserver | `rsync --delete` naar `ops@appserver:/home/ops/rise-publish/` + `sudo systemctl restart rise.service` | FAILURE |
| post | Notificatie | `discord_notify.py` stuurt het resultaat naar Discord | — |

De stages zijn gegroepeerd per fase (Prepare / Build / Test / Deploy). Dat is zichtbaar in Stage View (plugin pipeline-stage-view, geïnstalleerd door `site.yml`) en in Pipeline Overview.

![Jenkins Stage View](../img/jenkins-stage-view.png)

Extra opties:

- `disableConcurrentBuilds()`: er draait nooit meer dan één build tegelijk, zodat twee snelle pushes niet tegelijk naar de appserver deployen.

**Waarom is linting niet blokkerend en tests wel?** Een falende test betekent dat de applicatie mogelijk kapot is; dat mag nooit online komen. Een stijlfout (bv. inspringing) heeft geen invloed op de werking, dus de applicatie wordt wel gedeployed, maar de build wordt geel (UNSTABLE) en het dev-team krijgt een waarschuwing.

**Waarom wordt** `discord_notify.py` **naar** `/tmp` **gekopieerd?** Beide repositories worden in dezelfde Jenkins-workspace uitgecheckt. Bij de checkout van de dev-code wordt de ops-repo overschreven, dus het script zou anders niet meer bestaan op het moment dat de notificatie verstuurd wordt.

## 4. Deployment naar de appserver

- De applicatie wordt **op de buildserver** gebouwd. De appserver heeft enkel de .NET runtime nodig om de app te draaien.

- Jenkins maakt verbinding als gebruiker `ops` met de sleutel `id_ed25519_app`. De bijhorende publieke sleutel (`jenkins_to_app_key.pub`) wordt door `appserver.yml` in `authorized_keys` van `ops` gezet.

- `ops` mag via `/etc/sudoers.d/ops-rise` **enkel** `systemctl restart/status rise` uitvoeren zonder wachtwoord, niets anders.

- De applicatie draait als systemd-service `rise.service` op `127.0.0.1:5000`. Caddy (reverse proxy) staat ervoor en verzorgt HTTPS.

- De **connectiestring** naar de databank zit **niet** in de build, maar wordt door Ansible in `/etc/rise/rise.env` gezet, een bestand dat enkel root kan lezen. De systemd-service geeft de waarde als omgevingsvariabele door aan de app (`ConnectionStrings__DatabaseConnection`). In ASP.NET Core overschrijft een omgevingsvariabele de waarde uit `appsettings.json`. Daardoor:

  - staat het databankwachtwoord niet in de gebouwde bestanden,

  - wijst elke omgeving automatisch naar zijn eigen databankserver.

## 5. Notificaties (Discord)

Na elke build die effectief uitgevoerd werd, stuurt `discord_notify.py` een bericht naar het Discord-kanaal van het dev-team via een Discord-webhook (credential `discord-webhook-url`).

Zie ook de pagina *Discord build-bot* voor de werking en configuratie van de buildnotificaties.

| Status | Kleur | Inhoud |
|----|----|----|
| SUCCESS | Groen ✅ | Job, buildnummer, branch, link naar de console output |
| UNSTABLE | Geel ⚠️ | Idem + melding dat `dotnet format` stijlfouten vond (app is wél gedeployed) |
| FAILURE | Rood ❌ | Idem + de **laatste 12 relevante logregels** van de build, zodat devs de fout meteen zien zonder Jenkins te openen |
| NOT_BUILT | — | Geen melding (push op een branch die deze omgeving niet volgt) |

Het script leest de build-log rechtstreeks uit `/var/lib/jenkins/jobs/<job>/builds/<nr>/log` en filtert Jenkins-ruis (`[Pipeline]`-regels, verborgen console-annotaties, kleurcodes) eruit.

**Waarom een Python-script en niet Groovy in de Jenkinsfile?** De Groovy-sandbox van Jenkins blokkeert het lezen van bestanden en het opbouwen van JSON met speciale tekens (codeblokken, quotes in logregels). Dat leidde tot escape-fouten. Een apart Python-script (enkel standaardbibliotheek, geen extra pakketten) omzeilt dit.

## 6. Geheimen & sleutels

| Geheim | Waar opgeslagen | Gebruikt voor |
|----|----|----|
| Vault-wachtwoord | Lokaal `src/ansible/vault_pass.txt` (niet in git) | Ontsleutelen van alle versleutelde bestanden |
| Databankwachtwoord | Repo, `db-vault.yml` (versleuteld met Vault) → `/etc/rise/rise.env` op de appserver | Databankserver + connectiestring van de app |
| `jenkins_deploy_key` | Repo, versleuteld met Vault → `/var/lib/jenkins/.ssh/id_ed25519` + credential `deployment-key-dev-repo` | Leestoegang tot de dev-repo |
| `ops_repo_key` | Repo, versleuteld met Vault → `/var/lib/jenkins/.ssh/id_ed25519_ops` | Leestoegang tot de ops-repo (Jenkinsfile) |
| `jenkins_to_app_key` | Repo, versleuteld met Vault → `/var/lib/jenkins/.ssh/id_ed25519_app` | Deployen naar de appserver |
| Discord-webhook-URL | Jenkins credential `discord-webhook-url` | Notificaties |
| Webhook-token | Plaintext in de Jenkinsfile + in de webhook-URL bij GitHub | Bepaalt welke job een webhook start. Bewust niet geheim: geeft enkel de mogelijkheid een build te starten van code die al op GitHub staat |
| Jenkins admin-wachtwoord | Acceptatie: repo, `group_vars/buildservers_accept.yml` (versleuteld met Vault). Test: lokaal `src/ansible/jenkins_admin_password.txt` (niet in git) | Inloggen als admin |
| Discord bot-token | Repo, `discord-bot-vault.yml` (versleuteld met Vault) | Build-bot |
| CrowdSec-webhook | Repo, `crowdsec-vault.yml` (versleuteld met Vault) | Meldingen over bans in Discord |

Elke sleutel heeft één doel. Lekt er één, dan is de schade beperkt tot dat ene doel en kan je die sleutel apart vervangen.

**Sleutel vervangen:**

```bash
ssh-keygen -t ed25519 -f src/ansible/jenkins_to_app_key -N ""
ansible-vault encrypt src/ansible/jenkins_to_app_key --vault-password-file src/ansible/vault_pass.txt
```

Daarna `site.yml` (buildserver) en `appserver.yml` (appserver) opnieuw uitvoeren. Voor de GitHub-sleutels moet de publieke sleutel ook als deploy key in de betreffende repo worden toegevoegd.\
