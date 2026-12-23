# RISE – DevOps infrastructure (HOGENT, group 6)

Infrastructure as code for **RISE**, a .NET (Blazor WebAssembly + ASP.NET Core) application built by a separate dev team for KAA Gent. This repository is the **ops side** of the HOGENT DevOps project 2026–2027: everything needed to provision, deploy, monitor and secure the application on four servers, in a local test environment (Vagrant) and an acceptance environment in the cloud (Azure).

> The documentation in [`docs/`](docs/) is written in **Dutch** (it is our project documentation, moved over from Confluence).

## What's in it

- **Four servers, fully provisioned with Ansible**: buildserver, appserver, database server and monitoring server. The same playbooks run in both environments; only `inventory.ini` and `group_vars/` differ.
- **CI/CD with Jenkins**: a push to the dev team's branch triggers a GitHub webhook → lint (`dotnet format`), build, unit + integration tests (Testcontainers/Docker), publish, and deploy to the appserver with `rsync` + `systemctl restart`. Every result is posted to Discord with the failing log lines. Jenkins itself is configured with JCasC + Job DSL (roles, credentials, job, webhook trigger).
- **Discord build bot**: a "Build & deploy" button in Discord that starts a deploy without logging in to Jenkins.
- **Reverse proxy and TLS**: Caddy on every server, certificates via Let's Encrypt (Cloudflare DNS-01), Cloudflare proxy in front, security headers.
- **Database**: MariaDB with nightly backups, an offsite copy to the monitoring server and OneDrive, and a restore playbook.
- **Monitoring and logging**: Prometheus, Grafana, Loki and Grafana Alloy, node/MariaDB exporters, Jenkins build logs via OpenTelemetry, Grafana alerts to Discord.
- **Security hardening**: UFW firewall, Fail2Ban, CrowdSec (with ban dashboards and Discord alerts), SSH only over Tailscale and key-only, webhook port open only to GitHub's IP ranges, AppArmor, automatic security updates with a planned reboot window.
- **Stability**: swap on the small VMs, systemd auto-restart for the app and MariaDB, automatic Jenkins restart after a JDK update.

## Architecture

```mermaid
flowchart LR
    Dev["Developer"] -->|push| GH["GitHub (dev repo)"]
    GH -->|webhook| Build
    Users["Users"] -->|HTTPS via Cloudflare| App

    subgraph Tailnet ["Tailscale network"]
        Build["Buildserver<br/>Jenkins, Docker, Caddy"]
        App["Appserver<br/>RISE (.NET), Caddy"]
        DB[("Database server<br/>MariaDB")]
        Mon["Monitoring server<br/>Prometheus, Grafana, Loki"]
    end

    Build -->|rsync + restart| App
    App --> DB
    DB -->|backups| Mon
    Build & App & DB -.->|metrics + logs| Mon
    Build & Mon -.->|notifications| Discord["Discord"]
```

Detailed diagrams (Mermaid, render directly on GitHub):

- [Full architecture](docs/architectuur/deployment-diagram.md)
- [CI/CD pipeline](docs/architectuur/cicd-pipeline.md)
- [Monitoring and logging](docs/architectuur/monitoring.md)

## Environments

| | Test (local) | Acceptance (cloud) |
|---|---|---|
| Platform | Vagrant + VirtualBox, `192.168.56.0/24` | Azure VMs, connected via Tailscale |
| Dev branch that gets deployed | `main` | `production` |
| Build trigger | manual (Build Now) | GitHub webhook, Discord button or manual |
| Secrets | local files (gitignored) | Ansible Vault |

## Documentation

All docs are in [`docs/`](docs/), grouped by audience:

| Folder | For | Contents |
|---|---|---|
| [`docs/architectuur/`](docs/architectuur/) | everyone | Architecture, CI/CD and monitoring diagrams |
| [`docs/procedures/`](docs/procedures/) | ops | Step-by-step guides: test environment, acceptance environment, Jenkins setup, database server and restore, manual deployment, monitoring server, Blob Storage |
| [`docs/technisch/`](docs/technisch/) | ops | How things work and why: CI/CD pipeline, security hardening, firewall, certificates + reverse proxy, DNS, Tailscale, Grafana alerting, log rotation, stability, design choices |
| [`docs/gebruikers/`](docs/gebruikers/) | developers | Using Jenkins, starting a build, the Discord build bot, Grafana dashboards, Blob Storage in .NET |
| [`docs/advies-productieomgeving.md`](docs/advies-productieomgeving.md) | client | Production hosting advice with cost estimates (on-premise, Azure, Hetzner, DigitalOcean, AWS) |

Good starting points: [CI/CD pipeline: werking](docs/technisch/cicd-werking.md), [Security hardening](docs/technisch/security-hardening.md) and [Testomgeving](docs/procedures/testomgeving.md).

## Repository layout

```text
.
├── Jenkinsfile                 # CI/CD pipeline (pipeline-from-SCM)
├── discord_notify.py           # Discord message after every build
├── docs/                       # documentation (Dutch)
└── src/
    ├── ansible/                # playbooks, templates, group_vars, inventory.ini
    │   ├── site.yml            # buildserver: Jenkins (JCasC), Docker, Caddy
    │   ├── appserver.yml       # appserver: .NET runtime, systemd service, Caddy
    │   ├── database.yml        # MariaDB, backups
    │   ├── monitoring.yml      # Prometheus, Grafana, Loki
    │   ├── security-os-hardening.yml, firewall.yml, fail2ban.yml,
    │   │   ssh-hardening.yml, crowdsec.yml, reboot-policy.yml
    │   ├── discord-bot.yml, swap.yml, tailscale.yml, restore_db.yml, …
    │   └── files/, tasks/, templates/
    ├── test-env/Vagrantfile    # local test environment (4 VMs)
    └── penetration-testing/    # recon script used in the pentest assignment
```

## Running the test environment

Requirements: VirtualBox, Vagrant and about 10 GB of free RAM (the four VMs use 2+2+2+4 GB).

```bash
cd src/test-env
vagrant up
```

The Vagrantfile provisions the VMs in dependency order (monitoring → database → appserver → buildserver) with `ansible_local`, using the playbooks from this repository.

**Note:** this is a public copy of the project repository. All secrets have been removed: the Ansible Vault files (`*-vault.yml`), private keys, `vault_pass.txt`, and the webhook token (shown as `<redacted>`). To run it yourself, create your own vault files with `ansible-vault create` (the playbooks show which variables they expect) and a `src/ansible/vault_pass.txt`.

## Team

| Name | Focus | GitHub |
| :--- | :--- | :--- |
| Renz De Baets | architecture, DNS, reverse proxy + certificates, firewall/security | [@renzdb](https://github.com/renzdb) |
| Maxence Joosten | buildserver, Jenkins CI/CD, test environment, deployment, notifications, security hardening | [@maxence-joosten](https://github.com/maxence-joosten) |
| Maarten Meirlaen | monitoring (Prometheus, Grafana, Loki, Alloy), Tailscale | [@MaartenMeirlaen1](https://github.com/MaartenMeirlaen1) |
| Jarne Verbruggen | database (MariaDB, backups), appserver service, Jenkins users | [@Jarneverb](https://github.com/Jarneverb) |
