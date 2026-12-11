# Architectuurplan

```mermaid
flowchart TD
    %% Rollen, Externe Platformen & Communicatie
    subgraph Rollen ["Rollen, Broncode & Communicatie"]
        Dev["Developer (dev)"]
        Ops["Operator (ops)"]
        User["Gebruiker"]
        Git["GitHub Repository"]
        Discord["Discord (DevChannel)"]
    end

    %% Externe diensten
    subgraph Extern ["Externe Diensten"]
        Cloudflare["Cloudflare Proxy / DNS<br/>kaag-g01a.app<br/>build.kaag-g01a.app<br/>monitoring.kaag-g01a.app<br/>SSL-modus Full (strict)"]
        OneDrive[("OneDrive<br/>db-backups/ (30d)")]
    end

    %% Azure PaaS (buiten de Tailscale mesh, publiek bereikbaar via HTTPS)
    subgraph AzureStorage ["Azure Storage Account (acceptatie, France Central)"]
        BlobImages[("Azure Blob Storage<br/>kaagg01aimages<br/>container: images (publiek lezen)")]
    end

    %% Tailscale / Cloud Omgeving
    subgraph TailscaleNet ["Tailscale Mesh VPN (Azure Cloud)"]

        %% Buildserver (Buiten Acceptatie Omgeving)
        subgraph BuildEnv ["Buildserver VM (build-azure: 100.124.64.2)"]
            DiscordBot["Discord Build Bot<br/>systemd service (discord.py)"]
            CaddyBuild["Caddy Reverse Proxy<br/>Let's Encrypt-certificaat<br/>443 (build.kaag-g01a.app)<br/>8080 (GitHub-webhook)<br/>Security headers & JSON access log"]
            subgraph JenkinsHost ["Jenkins CI Platform"]
                JenkinsCtl["Jenkins controller<br/>127.0.0.1:8081 (JCasC)"]
                subgraph DotNetPipeline [".NET Pipeline (.NET 10 SDK)"]
                    StepCheckout["Checkout Ops & Dev repo"]
                    StepLint["dotnet format (linting)"]
                    StepBuild["dotnet restore & build"]
                    StepTest["dotnet test"]
                    StepPublish["dotnet publish"]
                    StepDeploy["Deploy: rsync + restart rise.service"]
                end
                Artifact["Rise.Server.dll Artifact"]
            end
            DockerBuild["Docker<br/>Testcontainers (MariaDB)"]
            NodeBuild["Node Exporter<br/>poort 9100"]
            HardeningBuild["OS Hardening<br/>AppArmor & auditd & UFW<br/>Fail2Ban (sshd, caddy-auth-abuse, jenkins-auth)"]
            CrowdSecBuild["CrowdSec + firewall bouncer<br/>LAPI 127.0.0.1:8090, metrics 6060"]
        end

        %% Acceptatie Omgeving
        subgraph AcceptanceEnv ["Acceptatie Omgeving"]

            %% App Server VM
            subgraph AppServerVM ["AppServer VM (app-azure: 100.107.18.93)"]
                CaddyApp["Caddy Reverse Proxy<br/>Let's Encrypt-certificaat<br/>443 (kaag-g01a.app), /swagger geblokkeerd<br/>Security headers & JSON access log"]
                RiseApp["RISE ASP.NET Core App<br/>rise.service (ops)<br/>127.0.0.1:5000"]
                AlloyApp["Grafana Alloy<br/>/var/log/caddy/access.log"]
                NodeApp["Node Exporter<br/>poort 9100"]
                HardeningApp["OS Hardening<br/>AppArmor & auditd & UFW<br/>Fail2Ban (sshd, caddy-auth-abuse)"]
                CrowdSecApp["CrowdSec + firewall bouncer<br/>LAPI 127.0.0.1:8090, metrics 6060"]
            end

            %% Databank Server VM
            subgraph DBServerVM ["DBServer VM (db-azure: 100.81.70.55)"]
                MariaDB[("MariaDB (0.0.0.0:3306)<br/>DB: kaagent")]
                BackupCron["Cron Backup Script<br/>02:00 -> /var/backups/mariadb"]
                MariaDBExp["prometheus-mysqld-exporter<br/>poort 9104"]
                AlloyDB["Grafana Alloy<br/>slow.log & error.log ([ERROR] filtered)"]
                NodeDB["Node Exporter<br/>poort 9100"]
                HardeningDB["OS Hardening<br/>AppArmor & auditd & UFW<br/>Fail2Ban (sshd)"]
                CrowdSecDB["CrowdSec + firewall bouncer<br/>LAPI 127.0.0.1:8090, metrics 6060"]
            end

            %% Monitoring VM
            subgraph MonitoringVM ["Monitoring VM (monitoring-azure: 100.86.12.11)"]
                CaddyMon["Caddy Reverse Proxy<br/>Let's Encrypt-certificaat<br/>443 (monitoring.kaag-g01a.app)<br/>Security headers & JSON access log"]
                Grafana["Grafana<br/>127.0.0.1:3000<br/>Dashboards: Node, MariaDB, webserver,<br/>Jenkins, CrowdSec"]
                Prometheus["Prometheus<br/>127.0.0.1:9090 (30d)"]
                Loki["Loki<br/>poort 3100 (incl. /otlp, 30d)"]
                AlloyMon["Grafana Alloy<br/>syslog & auth.log"]
                NodeMon["Node Exporter<br/>poort 9100"]
                BackupStore[("Offsite DB Backups<br/>/var/backups/databank (14d)")]
                HardeningMon["OS Hardening<br/>AppArmor & auditd & UFW<br/>Fail2Ban (sshd, caddy-auth-abuse)"]
                CrowdSecMon["CrowdSec + firewall bouncer<br/>LAPI 127.0.0.1:8090, metrics 6060"]
                Mailpit["Mailpit (Docker)<br/>SMTP 1025 / web-UI 8025<br/>(enkel op Tailscale-IP)"]
            end
        end
    end

    %% Interacties - Dev, Ops & Gebruiker (publieke webtoegang via Cloudflare)
    Dev -->|"git push"| Git
    Dev -.->|"Bekijkt dashboards & Jenkins (enkel lezen, HTTPS)"| Cloudflare
    Ops -->|"Beheert Jenkins & dashboards (HTTPS)"| Cloudflare
    Ops -->|"Ansible-playbooks via SSH (Tailscale)"| TailscaleNet
    User -->|"HTTPS"| Cloudflare
    Cloudflare -->|"HTTPS 443"| CaddyApp
    Cloudflare -->|"HTTPS 443"| CaddyBuild
    Cloudflare -->|"HTTPS 443"| CaddyMon

    Dev -->|"Klikt build-knop"| Discord
    Discord <-->|"Bot API (discord.py)"| DiscordBot
    DiscordBot -->|"Trigger webhook (127.0.0.1)"| JenkinsCtl
    Git -->|"Webhook :8080/generic-webhook-trigger"| CaddyBuild
    CaddyBuild -->|"Reverse proxy -> 127.0.0.1:8081"| JenkinsCtl
    CaddyMon -->|"Reverse proxy -> 127.0.0.1:3000"| Grafana


    %% CI/CD Pipeline & Deployment
    JenkinsCtl -->|"Triggert run"| StepCheckout
    StepCheckout --> StepLint --> StepBuild --> StepTest --> StepPublish --> Artifact --> StepDeploy
    StepTest -.->|"Integratietests"| DockerBuild
    StepDeploy -->|"rsync + ssh (ops)"| RiseApp

    %% Discord Feedback Flow
    JenkinsCtl -->|"Webhook: build/deploy status"| Discord
    Grafana -->|"Alerting (contact point)"| Discord
    Discord -.->|"Notificatie"| Dev

    %% Applicatie, Database & Backup Dataflow
    CaddyApp -->|"Proxy -> 127.0.0.1:5000"| RiseApp
    RiseApp <-->|"TCP 3306"| MariaDB
    RiseApp -->|"HTTPS 443: upload afbeeldingen<br/>(connection string uit /etc/rise/rise.env)"| BlobImages
    User -->|"HTTPS: afbeeldingen laden (anoniem lezen)"| BlobImages
    RiseApp -->|"SMTP 1025 (Tailscale)"| Mailpit
    Ops -.->|"Mail bekijken: web-UI 8025 (Tailscale)"| Mailpit
    Ops -.->|"Azure Portal: storage account + container<br/>(connection string in Ansible Vault)"| BlobImages
    BackupCron -->|"mariadb-dump"| MariaDB
    BackupCron -->|"rsync over SSH (dbbackup)"| BackupStore
    BackupCron -->|"rclone copy"| OneDrive

    %% Logging Flow (-> Loki poort 3100)
    AlloyApp -->|"Push job=webserver"| Loki
    AlloyDB -->|"Push job=mariadb_slow / mariadb_error"| Loki
    AlloyMon -->|"Push job=syslog / auth (localhost)"| Loki
    JenkinsCtl -.->|"OpenTelemetry OTLP<br/>service_name=jenkins"| Loki
    CrowdSecBuild & CrowdSecApp & CrowdSecDB & CrowdSecMon -->|"Bans: job=crowdsec"| Loki
    CrowdSecBuild & CrowdSecApp & CrowdSecDB & CrowdSecMon -.->|"Bans (gebundeld per 5 min)"| Discord

    %% Monitoring Flow (Prometheus Scrapes)
    Prometheus -->|"Scrape 9100"| NodeBuild
    Prometheus -->|"Scrape 9100"| NodeApp
    Prometheus -->|"Scrape 9100"| NodeDB
    Prometheus -->|"Scrape localhost:9100"| NodeMon
    Prometheus -->|"Scrape 9104"| MariaDBExp
    Prometheus -->|"Scrape 6060"| CrowdSecBuild & CrowdSecApp & CrowdSecDB & CrowdSecMon
    MariaDBExp -->|"127.0.0.1:3306 (exporter)"| MariaDB

    %% Grafana Data Sources
    Grafana -->|"PromQL (localhost:9090)"| Prometheus
    Grafana -->|"LogQL (localhost:3100)"| Loki

    %% Styling
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef commStyle fill:#ede7f6,stroke:#5e35b1,stroke-width:1.5px;
    classDef externStyle fill:#fffde7,stroke:#f9a825,stroke-width:1.5px;
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef appStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    classDef dbStyle fill:#e0f2f1,stroke:#00897b,stroke-width:1.5px;
    classDef storageStyle fill:#e3f2fd,stroke:#1565c0,stroke-width:1.5px;
    classDef monitorStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;

    class Dev,Ops,User,Git roleStyle;
    class Discord commStyle;
    class Cloudflare,OneDrive externStyle;
    class BlobImages storageStyle;
    class TailscaleBuild,DiscordBot,CaddyBuild,JenkinsCtl,StepCheckout,StepLint,StepBuild,StepTest,StepPublish,StepDeploy,Artifact,DockerBuild,NodeBuild,HardeningBuild,CrowdSecBuild buildStyle;
    class TailscaleApp,CaddyApp,RiseApp,AlloyApp,NodeApp,HardeningApp,CrowdSecApp appStyle;
    class TailscaleDB,MariaDB,BackupCron,MariaDBExp,AlloyDB,NodeDB,HardeningDB,CrowdSecDB dbStyle;
    class TailscaleMon,CaddyMon,Prometheus,Loki,Grafana,AlloyMon,NodeMon,BackupStore,HardeningMon,CrowdSecMon,Mailpit monitorStyle;
```
