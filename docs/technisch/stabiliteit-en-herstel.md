# Stabiliteit en herstel van app en databank

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maxence Joosten.

## 1. Wat er gebeurde

Op 25 november 2026 om 01:37 UTC had de databankserver te weinig geheugen. Linux stopte MariaDB om geheugen vrij te maken (*OOM-kill*). MariaDB startte niet vanzelf opnieuw, waardoor de site ongeveer **7 uur en 45 minuten** offline was.

| Oorzaak | Oplossing |
|----|----|
| Geen swap op een kleine VM | Swapfile van 2 GB (`swap.yml`) |
| Diensten startten niet opnieuw na een crash | `Restart=always` voor MariaDB en de app |

 en )

## 2. Swapfile

`swap.yml` maakt op de app- en databankserver `/swapfile` van 2 GB en zet die in `/etc/fstab`, zodat hij na een herstart actief blijft. `vm.swappiness` staat op 10: Linux gebruikt swap dan pas als het RAM-geheugen bijna vol is.

```bash
ansible-playbook -i inventory.ini swap.yml --limit app-azure,db-azure --vault-password-file vault_pass.txt

swapon --show # controle: /swapfile, 2G
free -m
```

## 3. Automatisch herstarten

| Dienst | Ingesteld in | Waar op de server |
|----|----|----|
| App (`rise`) | `appserver.yml` | `/etc/systemd/system/rise.service` |
| MariaDB | `database.yml` | `/etc/systemd/system/mariadb.service.d/restart.conf` |

Beide starten 5 seconden na een crash opnieuw. Dat helpt ook als de appserver sneller opstart dan de databank: de app probeert opnieuw tot de databank bereikbaar is.

```bash
systemctl show mariadb -p Restart -p NRestarts
journalctl -u rise -n 50
```

## 4. Databank herbouwen en klantdata importeren

Nodig als het databankschema niet meer overeenkomt met de code, bijvoorbeeld bij fouten over ontbrekende tabellen of kolommen. Zo is de acceptatiedatabank op 24 november 2026 hersteld.

Is enkel de data verloren of beschadigd? Gebruik dan **Restore MariaDB-database (kaagent)**.

**Let op:** dit wist de databank `kaagent`. Alles wat gebruikers in de app hebben ingevoerd, gaat verloren.

**Vooraf:** de klantdata staat op de databankserver in de databank `kaa_gent_import`. Het importscript staat in de dev-repo: `tools/sql/ImportClientData.sql` (branch `production`). Kopieer dat naar de databankserver.

1.  **Backup maken** (databankserver):

    ```bash
    sudo /usr/local/sbin/mariadb-backup.sh
    ```

2.  **App stoppen** (appserver):

    ```bash
    sudo systemctl stop rise
    ```

3.  **Databank leegmaken** (databankserver). De rechten van gebruiker `Rise` blijven behouden:

    ```bash
    sudo mariadb -e "DROP DATABASE kaagent; CREATE DATABASE kaagent CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;"
    ```

4.  **App starten** (appserver). De app maakt zelf alle tabellen aan via de EF Core-migraties. Wacht tot dat klaar is en stop de app weer:

    ```bash
    sudo systemctl start rise
    sudo journalctl -u rise -f
    sudo systemctl stop rise
    ```

5.  **Testdata verwijderen** (databankserver). Op een lege databank maakt de app een testspeler met meldingen en meldingsregels aan. Verwijder die, anders botst de import op hetzelfde speler-ID.

    ```bash
    sudo mariadb kaagent -e "DELETE FROM notifications; DELETE FROM notificationrules; DELETE FROM players;"
    ```

    Doe dit enkel hier, vóór de import: het wist alle spelers en meldingen.

6.  **Klantdata importeren** (databankserver):

    ```bash
    sudo mariadb kaagent < ImportClientData.sql
    ```

    Controleer de aantallen die het script toont. Bij de huidige klantdata zijn dat 24.918 spelers en 669.638 fysieke metingen.

7.  **App starten** (appserver) en https://kaag-g01a.app controleren:

    ```bash
    sudo systemctl start rise
    ```

De migraties lopen enkel omdat de app met `--environment Development` draait. Zet je de app op `Production`, dan moeten de migraties op een andere manier uitgevoerd worden.
