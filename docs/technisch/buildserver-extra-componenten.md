# Buildserver: extra componenten (Docker & automatische Jenkins-herstart)

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maxence Joosten.

Naast Jenkins en .NET installeert `site.yml` nog twee dingen op de buildserver die niet meteen voor de hand liggen. Deze pagina legt uit wat ze doen en waarom ze nodig zijn.

## 1. Docker (voor de integratietests van de devs)

### Waarom?

Het testproject `Rise.Services.Tests` test de services tegen een **echte MariaDB-databank**, niet tegen een nep- of in-memory databank. Daarvoor gebruiken de devs de bibliotheek **Testcontainers**:

1.  Bij het begin van de tests start Testcontainers een Docker-container `mariadb:11.4`.

2.  De tests maken hun tabellen aan, voeren queries uit en controleren het resultaat.

3.  Na de testrun wordt de container automatisch verwijderd.

Testcontainers heeft daarvoor **Docker** nodig op de machine waar de tests draaien. Zonder Docker falen al die tests (`Docker is either not running or misconfigured`), en omdat de unit-tests blokkerend zijn, zou er dan nooit meer gedeployed worden.

> Code bij de devs: `tests/Rise.Services.Tests/Persistence/MariaDbFixture.cs`

### Wat installeert Ansible?

- Het pakket `docker.io`, gestart en ingeschakeld bij het opstarten;

- De gebruiker `jenkins` in de groep `docker`, zodat de pipeline containers mag starten zonder sudo (Jenkins wordt daarna herstart).

### Aandachtspunt (security)

Lid zijn van de groep `docker` is bijna gelijk aan root-rechten op de buildserver. Dat is aanvaardbaar omdat Jenkins enkel code uit onze eigen repositories bouwt, maar het is een bewuste keuze om te vermelden (zie ook de pentest-scope).

### Controleren

```bash
systemctl status docker
groups jenkins # moet "docker" bevatten
sudo -u jenkins docker ps # mag geen "permission denied" geven
```

## 2. Automatische Jenkins-herstart na een JDK-update

### Probleem

De buildserver installeert automatisch security-updates (`unattended-upgrades`). Als die de Java-versie (OpenJDK) vervangen terwijl Jenkins draait, faalt **elke** build daarna met `Failed to exec spawn helper`, tot Jenkins herstart. Dat gebeurde op 11 november 2026 en 20 november 2026.

### Oplossing

`site.yml` installeert een script + systemd-timer:

- **Script:** `/usr/local/sbin/jenkins-restart-after-jdk-upgrade.sh`

- **Timer:** draait elke 10 minuten

Het script herstart Jenkins enkel als:

1.  De draaiende Jenkins nog oude, verwijderde Java-bestanden gebruikt (`/proc/<pid>/maps` bevat `/usr/lib/jvm/... (deleted)`), **en**

2.  Er geen build bezig is (geen ander proces van de gebruiker `jenkins`).

Zo wordt een lopende build nooit onderbroken.

### Controleren

```bash
systemctl list-timers | grep jenkins
journalctl -t jenkins-jdk-restart
```
