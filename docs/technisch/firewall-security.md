# Firewall + security

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-11-28). Auteur(s): Renz De Baets.

Voor de beveiliging van de infrastructuur wordt een host-based firewall geconfigureerd met UFW via het playbook `firewall.yml`. Dit playbook blokkeert standaard al het inkomende verkeer en staat uitgaand verkeer toe. SSH blijft beschikbaar voor beheer, terwijl HTTP- en HTTPS-verkeer enkel wordt toegelaten op servers waar Caddy een publieke webdienst aanbiedt.

De MariaDB-server accepteert enkel verbindingen vanaf de applicatie- en buildserver. Monitoring-endpoints, zoals Node Exporter en MariaDB Exporter, zijn enkel bereikbaar vanaf de monitoringserver. De monitoringserver accepteert op zijn beurt enkel Loki-logdata vanaf de applicatie-, databank- en buildserver. De firewallregels gebruiken omgevingsvariabelen uit de inventory, waardoor dezelfde configuratie in de test- en acceptatieomgeving werkt met de juiste IP-adressen.

Het playbook `security-os-hardening.yml` configureert de OS-beveiliging en Mandatory Access Control. Op Ubuntu-servers wordt AppArmor ingeschakeld en gecontroleerd, terwijl op RHEL-gebaseerde systemen SELinux in enforcing-modus wordt geconfigureerd. Daarnaast installeert en activeert het playbook `auditd` voor beveiligingslogging. Tot slot roept `security-os-hardening.yml` automatisch `firewall.yml` aan, zodat de firewall- en OS-beveiliging in één uitvoering worden geconfigureerd.

Daarnaast wordt Fail2Ban geconfigureerd via het playbook `fail2ban.yml` als aanvullende bescherming tegen herhaalde misbruikpogingen. Het playbook installeert Fail2Ban, activeert een SSH-jail en voegt op servers met Caddy een jail toe die verdachte HTTP-/HTTPS-verzoeken in de Caddy-accesslog detecteert, zoals pogingen naar gevoelige bestanden of bekende aanvalspaden. Op de buildserver wordt bovendien een Jenkins-jail geactiveerd die mislukte inlogpogingen monitort. Na vijf mislukte SSH- of Jenkins-pogingen binnen tien minuten, of tien verdachte Caddy-verzoeken binnen vijf minuten, wordt het IP-adres tijdelijk geblokkeerd via UFW. In de acceptatie-omgeving geldt een bantijd van één uur. Lokale en interne testadressen worden uitgesloten om te vermijden dat beheer- of testverkeer per ongeluk wordt geblokkeerd.

Jenkins en Grafana worden niet rechtstreeks via hun interne poorten blootgesteld. In plaats daarvan fungeert Caddy als reverse proxy en TLS-terminator. Gebruikers benaderen deze diensten via HTTPS, terwijl Jenkins en Grafana intern op localhost blijven luisteren. Dit verkleint het publieke aanvalsvlak en zorgt voor versleuteld verkeer via geldige certificaten.

De beveiligingsconfiguratie is getest met UFW-statuscontroles, functionele netwerktests en AppArmor-statuscontroles. Hiermee is aangetoond dat enkel noodzakelijke verbindingen worden toegelaten en dat de beveiligingslagen correct actief zijn.

De playbooks `firewall.yml`, `fail2ban.yml` en `security-os-hardening.yml` dienen handmatig uitgevoerd te worden, in acceptatie-omgeving via het `security-os-hardening.yml` playbook waarbij `firewall.yml`en `fail2ban.yml` aangeroepen wordt. In testomgeving worden deze automatisch uitgevoerd bij de opstart van de virtuele machine.
