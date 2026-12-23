# Security Hardening

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maxence Joosten.

## Extra beveiliging van servers

Deze pagina beschrijft de extra beveiliging bovenop de firewall en Fail2Ban (zie **Firewall + security**). Alles staat in Ansible en draait op de vier servers.

| Onderdeel | Playbook | Automatisch mee uitgevoerd? |
|----|----|----|
| CrowdSec | `crowdsec.yml` | Test: ja (Vagrantfile). Acceptatie: apart uitvoeren |
| SSH-instellingen | `ssh-hardening.yml` | Ja, via `security-os-hardening.yml` |
| SSH enkel via Tailscale | `firewall.yml` | Ja, via `security-os-hardening.yml` |
| Webhook-poort 8080 | `firewall.yml` | Ja, via `security-os-hardening.yml` |
| Herstart na updates | `reboot-policy.yml` | Nee, altijd apart uitvoeren |
| Jenkins-rechten | `site.yml` | Ja |

Uitvoeren op acceptatie, vanuit `src/ansible`:

```bash
ansible-playbook -i inventory.ini security-os-hardening.yml --limit accept --vault-password-file vault_pass.txt
ansible-playbook -i inventory.ini crowdsec.yml --limit accept --vault-password-file vault_pass.txt
ansible-playbook -i inventory.ini reboot-policy.yml --limit accept --vault-password-file vault_pass.txt
```

### 1. CrowdSec

CrowdSec leest de logs van SSH en Caddy, herkent aanvallen (brute force, scans, bekende kwetsbaarheden) en blokkeert het IP-adres **4 uur** in de firewall.

```
logs (auth.log, Caddy access.log)
 → CrowdSec herkent een aanval
 → firewall-bouncer blokkeert het IP (4 uur)
 → Loki → dashboard "CrowdSec bans" in Grafana
 → Discord-melding (enkel acceptatie, gebundeld per 5 minuten)
```

#### Poorten

| Poort | Waarvoor                | Bereikbaar vanaf                 |
|-------|-------------------------|----------------------------------|
| 8090  | Lokale API van CrowdSec | Enkel de server zelf (127.0.0.1) |
| 6060  | Metrics voor Prometheus | Enkel de monitoringserver        |

De standaardpoort van de API is 8080. Die is op de buildserver al in gebruik door Caddy voor de GitHub-webhook, daarom gebruiken we overal 8090.

#### Wat wordt nooit geblokkeerd?

| Uitzondering | Reden |
|----|----|
| `100.64.0.0/10` (Tailscale) en `192.168.56.0/24` (Vagrant) | Ons eigen beheer |
| IP-ranges van Cloudflare | Al het webverkeer komt via Cloudflare binnen. Een ban op zo'n adres zou de site voor veel bezoekers platleggen |
| 403-antwoorden van Jenkins (enkel buildserver) | Jenkins geeft 403 bij een verlopen sessie. Dat is geen aanval |

Caddy logt het echte IP van de bezoeker uit de header `Cf-Connecting-Ip`. Zonder die instelling zag CrowdSec enkel adressen van Cloudflare.

#### Beperking

De firewall blokkeert enkel wie **rechtstreeks** naar het IP-adres van de server gaat. Webverkeer komt binnen vanaf Cloudflare. Een aanval via de website wordt dus wel herkend en gemeld, maar niet door deze firewall tegengehouden. Daarvoor zou de blokkering bij Cloudflare of in Caddy moeten gebeuren.

#### CrowdSec naast Fail2Ban

Beide draaien naast elkaar en lezen deels dezelfde logs. Een IP kan dus door allebei geblokkeerd zijn. Kijk bij een onterechte ban in beide.

|  | Fail2Ban | CrowdSec |
|----|----|----|
| Herkent | Mislukte SSH- en Jenkins-logins, scans naar gevoelige paden | Veel scenario's, onderhouden door de community |
| Bantijd op acceptatie | 1 uur | 4 uur |
| Zichtbaar in | `fail2ban-client status` | Grafana, Discord, `cscli` |

#### Dashboards in Grafana

- **CrowdSec bans**: aantal bans, verdeling per land/regio en per scenario, en een tabel met de IP-adressen (laatste 7 dagen).

- **Crowdsec Overview** en **Crowdsec Insight**: de officiële dashboards met technische metrics.

#### Handige commando's

```bash
sudo cscli decisions list # actieve bans
sudo cscli alerts list --since 24h # wat werd er gedetecteerd?
sudo cscli decisions delete --ip <ip> # een IP vrijgeven
sudo fail2ban-client unban <ip> # idem voor Fail2Ban
sudo cscli metrics # worden de logs gelezen?
sudo cscli notifications test discord # testmelding sturen (enkel acceptatie)
```

De URL van de Discord-webhook staat versleuteld in `crowdsec-vault.yml`.

### 2. SSH-instellingen

`ssh-hardening.yml` plaatst `/etc/ssh/sshd_config.d/10-hardening.conf` op elke server:

| Instelling | Waarde | Waarom |
|----|----|----|
| `PermitRootLogin` | no | Niemand logt rechtstreeks in als root |
| `PasswordAuthentication` | no | Enkel SSH-sleutels, dus wachtwoorden raden heeft geen zin |
| `X11Forwarding` | no | Gebruiken we niet |
| `MaxAuthTries` | 3 | Minder pogingen per verbinding |
| `LoginGraceTime` | 30 | Een open verbinding zonder login stopt na 30 seconden |

Het playbook test de configuratie eerst met `sshd -t`, zodat een fout ons niet buitensluit. Daarna controleert het met `sshd -T` of de instellingen echt actief zijn.

**"Too many authentication failures"?** Je SSH-client probeert eerst al je andere sleutels en zit na 3 pogingen aan de limiet. Geef mee dat enkel de opgegeven sleutel gebruikt mag worden:

```bash
ssh -o IdentitiesOnly=yes -i ~/.ssh/Devops-Buildserver_key.pem ops@<ip>
```

### 3. Webhook-poort 8080 enkel voor GitHub

Poort 8080 op de buildserver ontvangt de webhook van GitHub. Op acceptatie haalt `firewall.yml` de IP-ranges van GitHub-webhooks op via <https://api.github.com/meta> en laat enkel die toe. In de testomgeving blijft de poort open, want daar is ze enkel lokaal bereikbaar.

- Wijzigt GitHub zijn ranges, dan komen webhooks niet meer aan. Voer `firewall.yml` opnieuw uit om de nieuwe ranges toe te voegen.

- Testen met `curl` vanaf je laptop lukt niet meer. Doe dat op de buildserver zelf:

```bash
curl -s -X POST -H "Content-Type: application/json" \
 -d '{"ref":"refs/heads/feature-x"}' \
 "http://127.0.0.1:8080/generic-webhook-trigger/invoke?token=<token>"
```

Met `feature-x` start er geen build. Je test enkel of de webhook antwoordt.

### 4. Automatische herstart na updates

Beveiligingsupdates worden elke nacht of ochtend automatisch geïnstalleerd (`unattended-upgrades`). Een nieuwe kernel werkt pas na een herstart. `reboot-policy.yml` laat een server daarom zelf herstarten, **enkel als een update dat vraagt**, op zijn rustigste uur:

| Server      | Uur (UTC)                      | Belgische wintertijd |
|-------------|--------------------------------|----------------------|
| Monitoring  | 23:00                          | 00:00                |
| Appserver   | 00:00                          | 01:00                |
| Databank    | 03:00 (na de backup van 02:00) | 04:00                |
| Buildserver | 05:00                          | 06:00                |

De uren zijn gekozen op basis van 30 dagen metingen in Prometheus en Loki. Elke server heeft een ander uur, zodat ze nooit allemaal tegelijk weg zijn.

```bash
ls /run/reboot-required # bestaat dit bestand, dan is een herstart nodig
cat /run/systemd/shutdown/scheduled # staat er een herstart gepland?
sudo shutdown -c # geplande herstart annuleren (bv. voor een demo)
```

### 5. Rechten in Jenkins

`site.yml` legt de rechten vast met Jenkins Configuration as Code (JCasC), in `/var/lib/jenkins/casc.yaml`:

| Gebruiker | Rechten                                                      |
|-----------|--------------------------------------------------------------|
| `admin`   | Alles                                                        |
| `devs`    | Jenkins bekijken, en de job `RISE-CI-CD` bekijken en starten |

- Het admin-wachtwoord van acceptatie staat versleuteld in `group_vars/buildservers_accept.yml`.

- Rechten die je via de webinterface wijzigt, worden bij de volgende herstart van Jenkins overschreven. Pas ze dus aan in `site.yml`.

### 6. SSH enkel via Tailscale

Op acceptatie laat `firewall.yml` poort 22 enkel toe vanaf `100.64.0.0/10`, de adressen van Tailscale. Via het publieke IP-adres is SSH niet meer bereikbaar. Daardoor kunnen bots geen wachtwoorden of sleutels meer proberen. In de testomgeving blijft poort 22 open, omdat `vagrant ssh` geen Tailscale gebruikt.

- Zet Tailscale aan op je eigen machine en gebruik de 100.x-adressen uit `inventory.ini`.

- Installeer op een nieuwe server eerst Tailscale (`tailscale.yml`) en voer pas daarna de firewall uit. Anders sluit je jezelf buiten.

- Raak je er niet meer in? Open in de Azure-portal de VM, kies Run command en voer dit uit: `ufw allow 22/tcp`

### Controleren

| Wat | Commando | Verwacht |
|----|----|----|
| CrowdSec | `systemctl is-active crowdsec crowdsec-firewall-bouncer` | 2 keer `active` |
| Bouncer gekoppeld | `sudo cscli bouncers list` | de firewall-bouncer staat in de lijst |
| SSH | `sudo sshd -T | grep -E "permitrootlogin|passwordauth|maxauthtries"` | `no`, `no`, `3` |
| Webhook-poort | `sudo ufw status | grep 8080` (buildserver) | enkel ranges van GitHub |
| Herstartbeleid | `apt-config dump | grep Automatic-Reboot` | `true` en het juiste uur |
| SSH enkel via Tailscale | `sudo ufw status | grep 22` | enkel `100.64.0.0/10` |
