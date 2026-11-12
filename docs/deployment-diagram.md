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

    %% Buildserver
    subgraph BuildEnv ["Buildserver VM (20.19.88.80)"]
        CaddyBuild["Caddy Reverse Proxy<br/>HTTP/HTTPS & Webhook poort"]
        subgraph JenkinsHost ["Jenkins CI Platform (intern)"]
            subgraph DotNetPipeline [".NET Pipeline (.NET 10 SDK)"]
                StepCheckout["Git Checkout"]
                StepRestore["dotnet restore & build"]
                StepTest["dotnet test"]
                StepPublish["dotnet publish"]
            end
            Artifact["Rise.Server.dll Artifact"]
        end
        AlloyBuild["Grafana Alloy<br/>Jenkins logs"]
        NodeBuild["Node Exporter<br/>poort 9100"]
    end

    %% Acceptatie Omgeving
    subgraph AcceptanceEnv ["Acceptatie Omgeving (Azure Cloud)"]
        
        %% App Server VM
        subgraph AppServerVM ["AppServer VM (4.211.168.241)"]
            CaddyApp["Caddy Reverse Proxy<br/>poort 80 / 443"]
            RiseApp["RISE ASP.NET Core App<br/>rise.service (ops)<br/>127.0.0.1:5000"]
            AlloyApp["Grafana Alloy<br/>/var/log/caddy/access.log"]
            NodeApp["Node Exporter<br/>poort 9100"]
        end

        %% Databank Server VM
        subgraph DBServerVM ["DBServer VM (4.233.66.241)"]
            MariaDB[("MariaDB (0.0.0.0:3306)<br/>DB: kaagent")]
            BackupCron["Cron Backup Script<br/>02:00 -> /var/backups/mariadb"]
            MariaDBExp["prometheus-mysqld-exporter<br/>poort 9104"]
            AlloyDB["Grafana Alloy<br/>slow.log & mariadb-error.log"]
            NodeDB["Node Exporter<br/>poort 9100"]
        end

        %% Monitoring VM
        subgraph MonitoringVM ["Monitoring VM (52.143.154.208)"]
            CaddyMon["Caddy Reverse Proxy<br/>poort 80 / 443"]
            Grafana["Grafana<br/>poort 3000"]
            Prometheus["Prometheus<br/>poort 9090"]
            Loki["Loki<br/>poort 3100"]
            Blackbox["Blackbox Exporter<br/>127.0.0.1:9115"]
            AlloyMon["Grafana Alloy<br/>syslog & auth.log"]
            NodeMon["Node Exporter<br/>poort 9100"]
        end
    end

    %% Interacties - Dev, Ops & Gebruiker
    Dev -->|"git push"| Git
    Git -->|"Webhook"| CaddyBuild
    CaddyBuild -->|"Reverse proxy"| JenkinsHost
    Ops -->|"Beheert via HTTPS / 8080"| CaddyBuild
    Ops -->|"Bekijkt dashboards"| CaddyMon
    CaddyMon -->|"Reverse proxy"| Grafana
    User -->|"HTTP/HTTPS (80/443)"| CaddyApp

    %% CI/CD Pipeline & Deployment
    JenkinsHost -->|"Triggert run"| DotNetPipeline
    StepCheckout --> StepRestore --> StepTest --> StepPublish --> Artifact
    Artifact -->|"rsync + SSH (ops) -> /home/ops/rise-publish<br/>sudo systemctl restart rise"| RiseApp
    Artifact -.->|"Database seeding (poort 3306)"| MariaDB

    %% Discord Feedback Flow
    JenkinsHost -->|"Webhook: build/deploy status"| Discord
    Discord -.->|"Notificatie"| Dev

    %% Applicatie & Database Dataflow
    CaddyApp -->|"Proxy -> 127.0.0.1:5000"| RiseApp
    RiseApp <-->|"TCP 3306"| MariaDB
    BackupCron -->|"mariadb-dump"| MariaDB

    %% Logging Flow (Grafana Alloy -> Loki poort 3100)
    AlloyApp -->|"Push job=webserver"| Loki
    AlloyDB -->|"Push job=mariadb_slow / error"| Loki
    AlloyMon -->|"Push job=syslog / auth (localhost)"| Loki
    AlloyBuild -.->|"Push service_name=jenkins"| Loki

    %% Monitoring Flow (Prometheus Scrapes)
    Prometheus -->|"Scrape 9100"| NodeBuild
    Prometheus -->|"Scrape 9100"| NodeApp
    Prometheus -->|"Scrape 9100"| NodeDB
    Prometheus -->|"Scrape localhost:9100"| NodeMon
    Prometheus -->|"Scrape 9104"| MariaDBExp
    MariaDBExp -->|"127.0.0.1:3306 (exporter)"| MariaDB

    %% HTTP Health Check (Blackbox Exporter)
    Prometheus -->|"Probe /probe (http_2xx)"| Blackbox
    Blackbox -.->|"HTTP GET"| CaddyApp

    %% Grafana Data Sources
    Grafana -->|"PromQL (localhost:9090)"| Prometheus
    Grafana -->|"LogQL (localhost:3100)"| Loki

    %% Styling
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef commStyle fill:#ede7f6,stroke:#5e35b1,stroke-width:1.5px;
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef appStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    classDef dbStyle fill:#e0f2f1,stroke:#00897b,stroke-width:1.5px;
    classDef monitorStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;
    
    class Dev,Ops,User,Git roleStyle;
    class Discord commStyle;
    class CaddyBuild,JenkinsHost,StepCheckout,StepRestore,StepTest,StepPublish,Artifact,AlloyBuild,NodeBuild buildStyle;
    class CaddyApp,RiseApp,AlloyApp,NodeApp appStyle;
    class MariaDB,BackupCron,MariaDBExp,AlloyDB,NodeDB dbStyle;
    class CaddyMon,Prometheus,Loki,Grafana,Blackbox,AlloyMon,NodeMon monitorStyle;
```
