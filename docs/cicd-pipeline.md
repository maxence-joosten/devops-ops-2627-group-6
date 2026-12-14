# CI/CD-pipeline (Jenkins)

Dit diagram toont hoe een wijziging van de developers automatisch op de acceptatieomgeving komt. De pipeline staat in de `Jenkinsfile` van de ops-repo, Jenkins draait op de buildserver (`build-azure`).

```mermaid
flowchart TD
    %% 1. Start van een build
    Dev["Developer"]
    GitHub["GitHub<br/>rise-dev-group-1"]
    Bot["Discord build bot<br/>knop 'Build & deploy'<br/>(10 min cooldown)"]
    Caddy["Caddy op build-azure<br/>poort 8080: /generic-webhook-trigger"]
    Jenkins["Jenkins (127.0.0.1:8081)<br/>Generic Webhook Trigger<br/>enkel refs/heads/main of production"]

    Dev -->|"git push / merge"| GitHub
    Dev -->|"klikt op de knop"| Bot
    GitHub -->|"webhook (push-event)"| Caddy
    Caddy --> Jenkins
    Bot -->|"zelfde webhook, ref = production<br/>(127.0.0.1)"| Jenkins

    %% Branchcontrole
    Prepare["Prepare: Target Branch<br/>leest /var/lib/jenkins/dev_branch.txt<br/>(acceptatie: production, test: main)"]
    BranchOK{"Gepushte branch =<br/>branch van deze omgeving?"}
    NotBuilt["NOT_BUILT<br/>build genegeerd, geen melding"]
    Jenkins --> Prepare --> BranchOK
    BranchOK -->|"nee"| NotBuilt

    %% 2. Pipeline
    subgraph Pipeline ["Pipeline (één build tegelijk)"]
        CheckoutOps["Prepare: Checkout Ops<br/>ops-repo (main) + discord_notify.py naar /tmp"]
        CheckoutDev["Prepare: Checkout Dev<br/>rise-dev-group-1, branch production<br/>(deploy key)"]
        Lint["Build: Linting<br/>dotnet restore + dotnet format --verify-no-changes"]
        Compile["Build: Compile<br/>dotnet build -c Release"]
        Test["Test: Unit Tests<br/>dotnet test + code coverage<br/>(Export-tests tijdelijk overgeslagen)"]
        Publish["Deploy: Publish<br/>dotnet publish -c Release"]
        Deploy["Deploy: Appserver<br/>rsync naar /home/ops/rise-publish<br/>+ systemctl restart rise.service"]
        CheckoutOps --> CheckoutDev --> Lint --> Compile --> Test --> Publish --> Deploy
    end
    BranchOK -->|"ja"| CheckoutOps

    Docker["Docker op build-azure<br/>Testcontainers (MariaDB)"]
    Test -.->|"integratietests"| Docker
    App["app-azure<br/>RISE live op kaag-g01a.app"]
    Deploy -->|"SSH via Tailscale"| App

    %% 3. Resultaat
    Success["SUCCESS<br/>nieuwe versie staat live"]
    Unstable["UNSTABLE<br/>opmaakfouten, wel gedeployed"]
    Failure["FAILURE<br/>stages erna overgeslagen, geen deploy"]
    Deploy --> Success
    Lint -.->|"opmaakfouten:<br/>pipeline loopt verder"| Unstable
    Compile -->|"compileerfout"| Failure
    Test -->|"falende test"| Failure

    Notify["post-stap: discord_notify.py<br/>status, foutfragment uit de log,<br/>link naar de console"]
    Discord["Discord (DevChannel)<br/>melding voor de developers"]
    Success --> Notify
    Unstable --> Notify
    Failure --> Notify
    Notify -.->|"webhook"| Discord

    Loki["Loki op monitoring-azure"]
    Jenkins -.->|"buildlogs via OpenTelemetry"| Loki

    %% Styling
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef commStyle fill:#ede7f6,stroke:#5e35b1,stroke-width:1.5px;
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef appStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    classDef monitorStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;
    classDef okStyle fill:#c8e6c9,stroke:#2e7d32,stroke-width:1.5px;
    classDef warnStyle fill:#fff9c4,stroke:#f9a825,stroke-width:1.5px;
    classDef failStyle fill:#ffcdd2,stroke:#c62828,stroke-width:1.5px;
    classDef skipStyle fill:#eeeeee,stroke:#9e9e9e,stroke-width:1.5px;

    class Dev,GitHub roleStyle;
    class Bot,Discord,Notify commStyle;
    class Caddy,Jenkins,Prepare,BranchOK,CheckoutOps,CheckoutDev,Lint,Compile,Test,Publish,Deploy,Docker buildStyle;
    class App appStyle;
    class Loki monitorStyle;
    class Success okStyle;
    class Unstable warnStyle;
    class Failure failStyle;
    class NotBuilt skipStyle;
```

## Legenda pijlen

- **Doorlopende lijn:** de normale weg van een build, van push tot deploy.
- **Stippellijn:** ondersteunend: meldingen, logs naar Loki, de integratietests en het pad bij opmaakfouten (de build loopt dan verder als UNSTABLE).
