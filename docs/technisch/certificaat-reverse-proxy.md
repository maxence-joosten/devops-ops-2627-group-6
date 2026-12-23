# Certificaat + reverse proxy deployen

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-04). Auteur(s): Renz De Baets.

Caddy draait als reverse proxy voor de app, de buildserver (Jenkins) en de monitoring (Grafana). In de acceptatie omgeving vraagt Caddy zelf een certificaat aan bij Let's Encrypt en vernieuwt het ook automatisch. Dat gebeurt via de **DNS-01-challenge bij Cloudflare**, zodat het zowel met als zonder Cloudflare-proxy werkt. In de testomgeving draait Caddy enkel over HTTP op poort 80, zonder certificaat.

| Website | Domein (acceptatie) | Backend achter Caddy | Playbook | Opgeroepen door |
|----|----|----|----|----|
| App | `kaag-g01a.app` | `127.0.0.1:5000` (rise.service) | `install-caddy-app.yml` | `appserver.yml` |
| Build | `build.kaag-g01a.app` | Jenkins op `127.0.0.1:8081` | `install-caddy-build.yml` | `site.yml` |
| Monitoring | `monitoring.kaag-g01a.app` | Grafana op `127.0.0.1:3000` | `install-caddy-monitoring.yml` | `monitoring.yml` |

### Hoe het certificaat aangevraagd wordt

1.  Caddy maakt via de Cloudflare-API een tijdelijk TXT-record aan: `_acme-challenge.<domein>`.

2.  Let's Encrypt controleert dat record via DNS en reikt het certificaat uit.

3.  Caddy verwijdert het record weer.

Let's Encrypt hoeft de server dus nooit rechtstreeks te bereiken. Daardoor werkt het aanvragen en vernieuwen ook als de Cloudflare-proxy (oranje wolk) aan staat. Met de oude TLS-ALPN-challenge lukte dat niet.

**Hoe de verbinding verloopt met de proxy aan:**

```
Bezoeker ──HTTPS (certificaat van Cloudflare)──► Cloudflare ──HTTPS (Let's Encrypt-certificaat van Caddy)──► Caddy ──HTTP──► app / Jenkins / Grafana (127.0.0.1)
```

Met de proxy aan ziet de bezoeker in de browser het certificaat van Cloudflare. Het certificaat van Caddy beveiligt de verbinding tussen Cloudflare en de server.

### Bestanden

```
src/ansible/
├── inventory.ini
├── install-caddy-app.yml
├── install-caddy-build.yml
├── install-caddy-monitoring.yml
├── cloudflare-vault.yml # versleuteld: vault_cloudflare_api_token
├── tasks/
│ └── caddy-cloudflare-dns.yml # gedeelde taken voor de DNS-challenge (enkel acceptatie)
├── group_vars/
│ ├── appservers.yml # backend: 127.0.0.1:5000
│ ├── appservers_accept.yml # caddy_https_enabled: true, app_domain
│ ├── appserver_test.yml # caddy_https_enabled: false, poort 80
│ ├── buildservers*.yml # Jenkins intern 8081, webhook 8080, build_domain
│ └── monitoringservers*.yml # Grafana 3000, monitoring_domain
└── templates/
 ├── Caddyfile.j2 # configuratie van de app
 └── caddy-security-headers.j2 # gedeeld fragment met security headers
```

Met `caddy_https_enabled` kies je per omgeving tussen HTTPS met een domeinnaam (acceptatie) en gewone HTTP (test). Enkel bij `true` worden de taken voor de DNS-challenge uitgevoerd.

**Wat** `tasks/caddy-cloudflare-dns.yml` **op de server doet:**

- Het voegt de Cloudflare-module toe aan Caddy (`caddy add-package github.com/caddy-dns/cloudflare`).

- Het zet het pakket `caddy` op hold.

- Het schrijft het API-token naar `/etc/caddy/cloudflare.env` (eigenaar root, rechten 0600).

- Het plaatst een systemd-override (`/etc/systemd/system/caddy.service.d/cloudflare.conf`) die dat bestand inleest.

### Eenmalige voorbereiding (acceptatie)

1.  **Maak een API-token aan in Cloudflare**

Ga naar My Profile → API Tokens → Create Token en geef het token enkel deze rechten:

- Zone → DNS → **Edit**

- Zone → Zone → **Read**

- Zone Resources: enkel `kaag-g01a.app`

1.  **Zet het token in Ansible Vault**

Op de controlnode, in `src/ansible`:

```bash
ansible-vault create cloudflare-vault.yml --vault-password-file vault_pass.txt
```

Inhoud:

```
vault_cloudflare_api_token: "<token>"
```

Het bestand is versleuteld en mag in git. Zet het token nooit onversleuteld in de repository.

1.  **Stel de SSL/TLS-modus in Cloudflare in op Full (strict)**

Ga naar SSL/TLS → Overview. Met "Flexible" verbindt Cloudflare via HTTP met de server, en dan krijg je een redirectlus of een onversleutelde verbinding naar de server.

### Testomgeving

In de testomgeving voer je niets met de hand uit. De Vagrantfile rolt Caddy uit bij `vagrant up` of `vagrant provision`. Er is geen certificaat, en `cloudflare-vault.yml` is daar niet nodig.

### Acceptatieomgeving: uitrollen

Gewoonlijk rol je Caddy niet apart uit, want de playbooks uit de tabel roepen het zelf op. Voer de commando's uit op de control-node:

```bash
cd /home/ops/git-ops/devops-ops-2627-group-6/src/ansible
```

**Verbinding testen**

```bash
chmod 600 ~/.ssh/DevOps-AppsServer_key.pem
ansible appservers_accept -i inventory.ini -m ping
```

Verwacht resultaat:

```js
app-azure | SUCCESS => { "changed": false, "ping": "pong" }
```

**Backend controleren**

De app moet draaien voordat Caddy verkeer kan doorsturen. `appserver.yml` maakt hiervoor `rise.service` aan, die enkel luistert op `127.0.0.1:5000`. Op de appserver:

```bash
sudo systemctl status rise.service
curl -I http://127.0.0.1:5000
```

**Playbook uitvoeren**

Het vault-wachtwoord is verplicht, omdat het Cloudflare-token uit de vault komt.

```bash
ansible-playbook -i inventory.ini install-caddy-app.yml --syntax-check
ansible-playbook -i inventory.ini install-caddy-app.yml --limit app-azure --list-hosts
ansible-playbook -i inventory.ini install-caddy-app.yml --limit app-azure --vault-password-file vault_pass.txt
```

Voor de buildserver en de monitoringserver werkt het op dezelfde manier, met `install-caddy-build.yml --limit build-azure` en `install-caddy-monitoring.yml --limit monitoring-azure`.

Indien je alle playbooks in één keer wil uitrollen:

```bash
ansible-playbook -i inventory.ini install-caddy-app.yml install-caddy-build.yml install-caddy-monitoring.yml --limit accept --vault-password-file vault_pass.txt
```

Gebruik altijd `--limit`. Zonder die optie neemt het playbook ook de testhost uit dezelfde groep mee.

**Eerste uitrol:** de server moet `caddyserver.com` kunnen bereiken. Daar wordt de Caddy-binary met de Cloudflare-module gedownload.

### Resultaat controleren

Het playbook controleert zelf drie dingen:

- of Caddy een geldig certificaat heeft: via `curl --resolve <domein>:443:127.0.0.1`, dus rechtstreeks bij Caddy en niet via Cloudflare,

- of de security headers aanwezig zijn,

- of `server: caddy` niet meer zichtbaar is.

Het wacht tot 5 minuten op het certificaat. Ontbreekt er iets, dan faalt het playbook.

**Handmatig op de server:**

```bash
sudo systemctl status caddy
sudo journalctl -u caddy -n 100 --no-pager | grep -i -E "certificate|acme|error"
caddy list-modules | grep cloudflare # verwacht: dns.providers.cloudflare
```

Een geslaagde aanvraag toont in de log onder meer `certificate obtained successfully`.

**In de browser**, voor `https://kaag-g01a.app`, `https://build.kaag-g01a.app` en `https://monitoring.kaag-g01a.app`:

- de site laadt zonder certificaatwaarschuwing,

- er staat geen poortnummer in de URL,

- de belangrijkste functies van de app werken.

### Bijzonderheden per server

- **App:**

  - HTTP wordt niet automatisch doorgestuurd naar HTTPS (`disable_redirects`). Met de proxy aan kan Cloudflare dat doen via "Always Use HTTPS".

  - `/swagger` geeft een 404, zodat de API-documentatie niet publiek bereikbaar is.

- **Build:** Jenkins luistert enkel op `127.0.0.1:8081`. Caddy luistert op twee poorten:

  - 443 voor de website;

  - 8080 voor de GitHub-webhook (`/generic-webhook-trigger/*`). Andere aanvragen op 8080 worden doorgestuurd naar `https://build.kaag-g01a.app`.

- **Monitoring:** Grafana luistert enkel op `127.0.0.1:3000`. Het playbook stelt `domain` en `root_url` in Grafana in op het monitoringdomein.

- **Cloudflare:** de configuratie vertrouwt de IP-ranges van Cloudflare (`trusted_proxies`). Ze geeft het echte IP-adres van de bezoeker door aan de backend via de header `Cf-Connecting-Ip`. Zo tonen de logs en Fail2Ban het IP van de bezoeker en niet dat van Cloudflare.

- **Één configuratie voor de drie servers:** elke Caddyfile heeft hetzelfde globale blok:

```
{
 acme_ca https://acme-v02.api.letsencrypt.org/directory
 acme_dns cloudflare {env.CF_API_TOKEN}
}
```

### Automatische vernieuwing

Certificaten van Let's Encrypt zijn maar enkele maanden geldig, en die termijn wordt de komende jaren nog korter. Caddy vernieuwt automatisch en ruim op tijd. Je hoeft er niets voor te doen, zolang aan deze voorwaarden voldaan is:

- Caddy blijft draaien.

- Het Cloudflare-token blijft geldig. Verloopt het of wordt het ingetrokken, maak dan een nieuw token, pas `cloudflare-vault.yml` aan met `ansible-vault edit` en rol opnieuw uit.

- De DNS-records blijven in Cloudflare beheerd en wijzen naar de juiste servers. Of de proxy aan of uit staat, maakt niet uit.

- De certificaatopslag in `/var/lib/caddy/.local/share/caddy` blijft bewaard. Een deployment van de app via Jenkins raakt die map niet aan. Wis ze dus ook niet met de hand, want dan moet Caddy alles opnieuw aanvragen en loop je tegen de limieten van Let's Encrypt aan.

### Caddy bijwerken

Het pakket `caddy` staat op hold. Een gewone `apt upgrade` zou de binary terugzetten naar de standaardversie zonder Cloudflare-module, en dan start Caddy niet meer. Zo werk je Caddy bij:

```bash
sudo apt-mark unhold caddy
sudo apt-get install --only-upgrade caddy
```

Rol daarna meteen het playbook opnieuw uit. Dat voegt de module weer toe, zet de hold terug en herstart Caddy.

### Security headers

Caddy stuurt bij elk antwoord extra HTTP-headers mee. Die vertellen de browser hoe hij zich moet gedragen en verkleinen zo de aanvalsoppervlakte.

- **Configuratie:** het template `templates/caddy-security-headers.j2` wordt op elke server geplaatst als `/etc/caddy/security-headers.caddy`. Elk site-blok laadt het in met `import`. Na een wijziging herlaadt Caddy automatisch.

- **Controle:** de playbooks halen na de uitrol de headers op met `curl --dump-header` en falen als er een ontbreekt.

| Header | Waarde | Beschermt tegen |
|----|----|----|
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` (enkel bij HTTPS) | Terugval naar HTTP en man-in-the-middle |
| `X-Content-Type-Options` | `nosniff` | Een browser die een bestand verkeerd als script uitvoert |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Volledige URL's die naar andere sites lekken |
| `Permissions-Policy` | camera, microfoon, locatie, betalingen en USB uit | Misbruik van browserfuncties door ingesloten scripts |
| `Cross-Origin-Opener-Policy` | `same-origin` | Aanvallen via andere vensters (bv. tabnabbing) |
| `X-Frame-Options` | `DENY` (enkel als de backend zelf niets meestuurt) | Clickjacking via `<iframe>` |
| `Content-Security-Policy` | `frame-ancestors 'none'` (enkel als de backend zelf niets meestuurt) | Clickjacking (moderne variant) |
| `-Server`, `-X-Powered-By` | verwijderd | Informatie over de gebruikte software |

**Waarom** `X-Frame-Options` **en de CSP op aparte regels staan:** met het `?`-voorvoegsel zet Caddy een header enkel als de backend hem nog niet meestuurt. Jenkins en Grafana sturen zelf al een waarde mee, en die blijft behouden. Staan beide headers in één blok, dan zet Caddy ze alleen als ze allebei ontbreken. Daarom staat elk apart op een eigen regel.
