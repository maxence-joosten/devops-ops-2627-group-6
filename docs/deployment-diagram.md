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

    %% Buildserver (Buiten Acceptatie Omgeving)
    subgraph BuildEnv ["Omgeving: Buildserver"]
        subgraph JenkinsHost ["Jenkins CI Platform (poort 8080)"]
            subgraph DotNetPipeline [".NET Pipeline"]
                StepCheckout["Git Checkout"]
                StepRestore["dotnet restore & build"]
                StepTest["dotnet test"]
                StepPublish["dotnet publish / build"]
            end
            Artifact["RISE .NET App Artifact"]
        end
        NodeBuild["Node Exporter<br/>poort 9100"]
    end

    %% Acceptatie Omgeving
    subgraph AcceptanceEnv ["Acceptatie Omgeving"]
        
        %% App Server VM
        subgraph AppServerVM ["AppServer VM"]
            Caddy["Caddy reverse proxy<br/>HTTP poort 80"]
            RiseApp["RISE .NET-applicatie<br/>127.0.0.1:5000"]
            AlloyApp["Grafana Alloy<br/>Caddy access logs"]
            NodeApp["Node Exporter<br/>poort 9100"]
        end

        %% Databank Server VM
        subgraph DBServerVM ["DBServer VM"]
            MariaDB[("MariaDB<br/>poort 3306<br/>database: kaagent")]
            MariaDBExp["MariaDB Exporter<br/>poort 9104"]
            AlloyDB["Grafana Alloy<br/>MariaDB-logs"]
            NodeDB["Node Exporter<br/>poort 9100"]
        end

        %% Monitoring VM
        subgraph MonitoringVM ["Monitoring VM"]
            Prometheus["Prometheus<br/>poort 9090"]
            Loki["Loki<br/>poort 3100"]
            Grafana["Grafana<br/>poort 3000"]
            Blackbox["Blackbox Exporter<br/>poort 9115"]
            NodeMon["Node Exporter<br/>poort 9100"]
        end
    end

    %% Interacties - Dev & Broncode
    Dev -->|"git push / pull request"| Git
    Git -->|"manual trigger"| JenkinsHost %% webhook

    %% CI/CD Pipeline & Uitvoering
    JenkinsHost -->|"Triggert run"| DotNetPipeline
    StepCheckout --> StepRestore --> StepTest --> StepPublish --> Artifact

    %% Deployments
    Artifact -->|"SSH deployment"| RiseApp
    Artifact -->|"MySQL-client: database seeding"| MariaDB

    %% Discord Feedback Flow (Build & Deploy Status)
    JenkinsHost -->|"Webhook: buildstatus (success/failure)"| Discord
    Discord -.->|"Notificaties in DevChannel"| Dev

    %% Beheer & Gebruikers
    Ops -->|"Beheert & configureert"| JenkinsHost
    Ops -->|"Bekijkt dashboards"| Grafana
    User -->|"HTTPS / API requests"| Caddy

    %% Applicatie & Database Dataflow
    Caddy -->|"HTTP proxy naar 127.0.0.1:5000"| RiseApp
    RiseApp <-->|"MySQL op poort 3306"| MariaDB

    %% Logging Flow (Grafana Alloy -> Loki)
    AlloyApp -->|"Caddy access logs (poort 3100)"| Loki
    AlloyDB -->|"MariaDB-, slow-query- en errorlogs"| Loki

    %% Monitoring Flow (Prometheus Scrapes)
    Prometheus -->|"metrics"| NodeBuild
    Prometheus -->|"metrics"| NodeApp
    Prometheus -->|"metrics"| NodeDB
    Prometheus -->|"metrics"| NodeMon
    Prometheus -->|"MariaDB-metrics (poort 9104)"| MariaDBExp

    %% HTTP Health Check (Blackbox Exporter)
    Prometheus -->|"HTTP health probe (poort 9115)"| Blackbox
    Blackbox -.->|"HTTP-check"| Caddy

    %% Grafana Data Sources
    Grafana -->|"PromQL-query's"| Prometheus
    Grafana -->|"LogQL-query's"| Loki

    %% Styling
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef commStyle fill:#ede7f6,stroke:#5e35b1,stroke-width:1.5px;
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef appStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    classDef dbStyle fill:#e0f2f1,stroke:#00897b,stroke-width:1.5px;
    classDef monitorStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;
    
    class Dev,Ops,User,Git roleStyle;
    class Discord commStyle;
    class JenkinsHost,StepCheckout,StepRestore,StepTest,StepPublish,Artifact,NodeBuild buildStyle;
    class Caddy,RiseApp,AlloyApp,NodeApp appStyle;
    class MariaDB,MariaDBExp,AlloyDB,NodeDB dbStyle;
    class Prometheus,Loki,Grafana,Blackbox,NodeMon monitorStyle;
```
