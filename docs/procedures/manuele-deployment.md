# Manuele deployment van de .NET-app

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maxence Joosten.

## Optie A: via Jenkins (aanbevolen)

Een manuele deployment is gewoon een manuele start van de pipeline. Zo gebeurt alles (tests, publish, deploy, notificatie) op exact dezelfde manier als bij een automatische build.

1.  Open Jenkins (acceptatie: <https://build.kaag-g01a.app>) en log in.

2.  Open de job **RISE-CI-CD**.

3.  Klik op **Build Now**.

4.  Volg de voortgang via **Console Output**. Het resultaat verschijnt ook in Discord.

De pipeline buildt de branch die in `/var/lib/jenkins/dev_branch.txt` staat (`production` in de cloud).

------------------------------------------------------------------------

## Optie B: zonder Jenkins (noodprocedure)

Enkel gebruiken als de buildserver niet beschikbaar is.

### Vereisten

- .NET 10 SDK op je eigen machine

- Leestoegang tot de dev-repo `HOGENT-RISE/rise-dev-group-1`

- De SSH-sleutel van de Azure-appserver (`~/.ssh/DevOps-AppServer_key.pem`)

- Tailscale staat aan op je eigen machine (SSH naar de servers verloopt via Tailscale)

### 1. Code ophalen

```bash
git clone git@github.com:HOGENT-RISE/rise-dev-group-1.git
cd rise-dev-group-1
git checkout production
git pull origin production
```

### 2. Testen en publishen

```bash
dotnet test -c Release
cd src/Rise.Server
dotnet publish -c Release -o ./publish
```

> Faalt een test, **niet** deployen.

### 3. Bestanden naar de appserver kopiëren

```bash
rsync -avz --delete -e "ssh -i ~/.ssh/DevOps-AppServer_key.pem" \
 ./publish/ ops@100.107.18.93:/home/ops/rise-publish/
```

> `appsettings.json` hoeft niet meer bewaard te worden: de connectiestring naar de databank wordt via /etc/rise/rise.env meegegeven en overschrijft de waarde in `appsettings.json`.

### 4. Service herstarten en controleren

```bash
ssh -i ~/.ssh/DevOps-AppServer_key.pem ops@100.107.18.93
sudo systemctl restart rise.service
sudo systemctl status rise.service
sudo journalctl -u rise -n 50 # logs bij problemen
```

Controleer daarna in de browser: <https://kaag-g01a.app>
