# Architectuurplan

```mermaid
flowchart TD
    %% Rollen / Actoren
    subgraph Rollen ["Rollen & Gebruikers"]
        Dev["Developer (dev)"]
        Ops["Operator (ops)"]
        User["Gebruiker"]
    end

    %% Buildserver (Buiten Acceptatie Omgeving)
    subgraph BuildEnv ["Omgeving: Buildserver"]
        subgraph JenkinsHost ["Jenkins CI Platform"]
            JenkinsMaster["Jenkins Controller / Service"]
            
            subgraph DotNetPipeline [".NET Pipeline"]
                StepCheckout["Git Checkout"]
                StepRestore["dotnet restore & build"]
                StepTest["dotnet test"]
                StepPublish["dotnet publish / container build"]
            end
            
            Artifact[".NET App Artifact / Image"]
        end
    end

    %% Acceptatie Omgeving
    subgraph AcceptanceEnv ["Acceptatie Omgeving"]
        
        %% App Server VM
        subgraph AppServerVM ["AppServer VM"]
            App["Running .NET App"]
        end

        %% Databank Server VM
        subgraph DBServerVM ["DBServer VM"]
            MariaDB[("MariaDB")]
        end

        %% Monitoring VM
        subgraph MonitoringVM ["Monitoring VM"]
            Prometheus["Prometheus (Metrics Collector)"]
            Grafana["Grafana (Dashboarding)"]
            LocalExporter["Node Exporter (Metrics)"]
        end

    end

    %% Interacties - CI/CD & Deployment
    Dev -->|"Push code / PR"| StepCheckout
    Ops -->|"Beheert & configureert"| JenkinsMaster

    JenkinsMaster -->|"Triggert run"| DotNetPipeline
    StepCheckout --> StepRestore --> StepTest --> StepPublish --> Artifact
    
    %% Deploy van de buildserver naar de appserver in acceptatie
    Artifact -->|"Deploy artifact / container"| App

    %% Interacties - Applicatie & Database
    App <-->|"SQL verbinding (Port 3306)"| MariaDB

    %% Interacties - Gebruiker
    User -->|"HTTPS / API requests"| App

    %% Interacties - Monitoring
    Prometheus -->|"Scrape eigen metrics"| LocalExporter
    %%Prometheus -.->|"Scrape app metrics"| App
    %%Prometheus -.->|"Scrape DB metrics"| MariaDB
    Grafana -->|"Datasource queries"| Prometheus
    Ops -->|"Bekijkt dashboards"| Grafana

    %% Styling
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef appStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    classDef dbStyle fill:#e0f2f1,stroke:#00897b,stroke-width:1.5px;
    classDef monitorStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;
    
    class Dev,Ops,User roleStyle;
    class JenkinsMaster,StepCheckout,StepRestore,StepTest,StepPublish,Artifact buildStyle;
    class App appStyle;
    class MariaDB dbStyle;
    class Prometheus,Grafana,LocalExporter monitorStyle;
```
