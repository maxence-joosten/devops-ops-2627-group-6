# Deployment diagram

```mermaid
flowchart TD
    %% Rollen / Actoren
    subgraph Rollen ["Rollen & Gebruikers"]
        Dev["Developer (dev)"]
        Ops["Operator (ops)"]
        User["Gebruiker"]
    end

    %% Build & CI/CD Omgeving
    subgraph BuildEnv ["Omgeving: Buildserver"]
        subgraph JenkinsHost ["Jenkins CI Platform"]
            JenkinsMaster["Jenkins Controller / Service"]
            
            subgraph DotNetPipeline [".NET Pipeline"]
                StepCheckout["Git Checkout"]
                StepRestore["dotnet restore & build"]
                StepTest["dotnet test"]
                StepPublish["dotnet publish / container build"]
            end
            
            Artifact[".NET Template App Artifact / Image"]
        end
    end

    %% Deployment & Runtime Omgeving
    subgraph TargetEnv ["Hosting Omgeving (Staging / Productie)"]
        subgraph AppServer ["Applicatie Server / Container Host"]
            TemplateApp["Running .NET Template App"]
            AppDB[("Database / State")]
        end
    end

    %% Interacties en Dataflows
    Dev -->|"Push code / PR"| StepCheckout
    Ops -->|"Beheert & configureert"| JenkinsMaster
    Ops -.->|"Monitort & onderhoudt"| TargetEnv

    JenkinsMaster -->|"Triggert run"| DotNetPipeline
    StepCheckout --> StepRestore --> StepTest --> StepPublish --> Artifact
    
    Artifact -->|"Deploy artifact / container"| TemplateApp
    TemplateApp <--> AppDB
    
    User -->|"HTTPS / API requests"| TemplateApp

    %% Styling
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef runStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    
    class Dev,Ops,User roleStyle;
    class JenkinsMaster,StepCheckout,StepRestore,StepTest,StepPublish,Artifact buildStyle;
    class TemplateApp,AppDB runStyle;
```