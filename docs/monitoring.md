# Monitoring en logging

Dit diagram toont welke metrics en logs elke server naar de monitoringserver stuurt, en hoe Grafana ze toont en er alerts op stuurt.

```mermaid
flowchart TB
    %% Bronnen per VM
    subgraph Build ["build-azure"]
        NodeBuild["Node Exporter :9100"]
        CSBuild["CrowdSec :6060"]
        Jenkins["Jenkins<br/>OpenTelemetry-plugin"]
    end

    subgraph App ["app-azure"]
        NodeApp["Node Exporter :9100"]
        CSApp["CrowdSec :6060"]
        AlloyApp["Grafana Alloy<br/>Caddy access log (JSON)"]
    end

    subgraph DB ["db-azure"]
        NodeDB["Node Exporter :9100"]
        MysqlExp["mysqld-exporter :9104"]
        CSDB["CrowdSec :6060"]
        AlloyDB["Grafana Alloy<br/>slow log + error log"]
    end

    subgraph MonSrc ["monitoring-azure (eigen agents)"]
        NodeMon["Node Exporter :9100"]
        CSMon["CrowdSec :6060"]
        AlloyMon["Grafana Alloy<br/>syslog + auth.log"]
    end

    %% Opslag
    Prometheus["Prometheus 127.0.0.1:9090<br/>metrics, 30 dagen"]
    Loki["Loki :3100<br/>logs, 30 dagen"]

    %% Metrics: Prometheus haalt ze op (scrape)
    NodeBuild & NodeApp & NodeDB & NodeMon -->|"job=node"| Prometheus
    MysqlExp -->|"job=mariadb"| Prometheus
    CSBuild & CSApp & CSDB & CSMon -->|"job=crowdsec"| Prometheus

    %% Logs: de agents sturen ze door
    AlloyApp -->|"job=webserver"| Loki
    AlloyDB -->|"job=mariadb_slow, mariadb_error"| Loki
    AlloyMon -->|"job=syslog, auth"| Loki
    CSBuild & CSApp & CSDB & CSMon -->|"bans: job=crowdsec"| Loki
    Jenkins -.->|"OTLP: service_name=jenkins"| Loki

    %% Weergave en alerts
    Grafana["Grafana 127.0.0.1:3000<br/>Dashboards: Node Exporter Full, MariaDB, Webserver,<br/>Jenkins builds, CrowdSec<br/>Alerts: exporter down, RAM 80/90%, CPU 90/95%, disk 85/95%"]
    Prometheus -->|"PromQL"| Grafana
    Loki -->|"LogQL"| Grafana

    Discord["Discord"]
    Grafana -.->|"alerts (contact point)"| Discord
    CSBuild & CSApp & CSDB & CSMon -.->|"bans, gebundeld per 5 min"| Discord

    %% Toegang
    Users["Ops en developers"]
    Caddy["Caddy op monitoring-azure<br/>monitoring.kaag-g01a.app"]
    Users -.->|"HTTPS via Cloudflare"| Caddy
    Caddy -->|"reverse proxy"| Grafana

    %% Styling
    classDef buildStyle fill:#fff3e0,stroke:#f57c00,stroke-width:1.5px;
    classDef appStyle fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px;
    classDef dbStyle fill:#e0f2f1,stroke:#00897b,stroke-width:1.5px;
    classDef monitorStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;
    classDef commStyle fill:#ede7f6,stroke:#5e35b1,stroke-width:1.5px;
    classDef roleStyle fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;

    class NodeBuild,CSBuild,Jenkins buildStyle;
    class NodeApp,CSApp,AlloyApp appStyle;
    class NodeDB,CSDB,MysqlExp,AlloyDB dbStyle;
    class NodeMon,CSMon,AlloyMon,Prometheus,Loki,Grafana,Caddy monitorStyle;
    class Discord commStyle;
    class Users roleStyle;
```

## Legenda pijlen

- **Doorlopende lijn:** metrics en logs die de monitoring nodig heeft. De pijlen volgen de richting van de data. Let op: Prometheus haalt de metrics zelf op bij de exporters (scrape); de logs worden door de agents naar Loki gestuurd.
- **Stippellijn:** meldingen naar Discord, toegang voor mensen en de buildlogs van Jenkins.
