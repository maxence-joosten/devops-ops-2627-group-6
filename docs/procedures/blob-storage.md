# Stapsgewijze procedures voor het opzetten en beheren van Blob Storage voor afbeeldingen

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-09). Auteur(s): Renz De Baets.

Stap-voor-stap procedures voor het opzetten, uitrollen en beheren van Blob Storage voor afbeeldingen. Hoe het systeem in elkaar zit, staat in [Azure Blob storage](../technisch/azure-blob-storage.md).

## Overzicht

| Procedure | Wanneer | Nodig |
|---|---|---|
| P1 Eenmalige setup acceptatie | Eerste keer, of na verwijderen van de storage account | Azure Portal-toegang (Contributor op DevOps-KAAGent), vault-wachtwoord |
| P2 Uitrollen naar acceptatie | Na elke wijziging aan appserver-playbooks of `blob-vault.yml` | Control node, vault-wachtwoord |
| P3 Testomgeving opbouwen | Na `vagrant destroy`, of na wijzigingen voor test | Vagrant op je eigen pc |
| P4 Sleutel roteren | Bij een (vermoed) lek, of als iemand met toegang het team verlaat | Azure Portal-toegang, vault-wachtwoord |

Alle commando's met `ansible-playbook` voer je uit in de Ansible-map van de repo (`src/ansible`).

## Eenmalige setup acceptatie

Resultaat: storage account `kaagg01aimages` met container `images` bestaat, en de connection string staat versleuteld in `blob-vault.yml`.

### Storage account aanmaken

1. Open de [Azure Portal](https://portal.azure.com) → resource group **DevOps-KAAGent** → *Create* → *Storage account*.
2. Tab *Basics*:
   - Storage account name: `kaagg01aimages`
   - Region: **France Central**
   - Performance: **Standard**, Redundancy: **LRS**
3. Tab *Advanced*:
   - "Require secure transfer": **aan**
   - "Allow enabling anonymous access on individual containers": **aan**
   - Minimum TLS version: **1.2**
4. *Review + create* → *Create*.

Is de naam bezet? Kies een andere naam en pas `blob_storage_account` aan in `group_vars/appservers_accept.yml`. Anders stopt het playbook bij de controle.

### Container aanmaken

1. Open de storage account → *Data storage* → *Containers* → *+ Container*.
2. Name: `images`, Anonymous access level: **Blob (anonymous read access for blobs only)**.
3. *Create*.

Kies nooit *Container*: dan kan iedereen de volledige lijst van bestanden opvragen.

### Connection string in Ansible Vault zetten

1. Storage account → *Security + networking* → *Access keys* → *Show* bij **key1** → kopieer de **Connection string**.
2. Op de control node, in de Ansible-map, met hetzelfde vault-wachtwoord als `db-vault.yml`:

   ```bash
   ansible-vault create blob-vault.yml
   ```

3. Inhoud van het bestand:

   ```yaml
   vault_blob_connection_string: "DefaultEndpointsProtocol=https;AccountName=kaagg01aimages;AccountKey=...;EndpointSuffix=core.windows.net"
   ```

4. Commit `blob-vault.yml`. Het is versleuteld en mag in git.

Ga verder met P2.

## Uitrollen naar acceptatie

Resultaat: `/etc/rise/rise.env` op de appserver bevat de drie Blob-regels en de app is herstart.

1. Op de control node, in de Ansible-map:

   ```bash
   ansible-playbook -i inventory.ini appserver.yml --limit appservers_accept --vault-password-file vault_pass.txt
   ```

2. Controleer dat de taak *Controleer dat de connection string bij de juiste storage account hoort* **ok** geeft.
3. Controleer op de appserver:

   ```bash
   sudo grep -c Blob /etc/rise/rise.env    # verwacht: 3
   sudo systemctl status rise --no-pager   # verwacht: active (running)
   ```

4. Na de eerste upload door de app, controleer dat de afbeelding publiek leesbaar is:

   ```bash
   curl -I https://kaagg01aimages.blob.core.windows.net/images/<bestand>   # verwacht: 200
   ```

## Testomgeving opbouwen of herprovisionen

Resultaat: Azurite draait op de test-appserver en Caddy serveert afbeeldingen op `http://192.168.56.20/devstoreaccount1/images/`.

1. Op je eigen pc, in `src/test-env`:

   ```bash
   vagrant up                    # nieuwe omgeving
   vagrant provision appserver   # bestaande omgeving bijwerken
   ```

2. Controleer op de appserver (`vagrant ssh appserver`):

   ```bash
   sudo docker ps --filter name=azurite   # verwacht: 1 container, status Up
   sudo grep -c Blob /etc/rise/rise.env   # verwacht: 3
   ```

3. Na een deploy via Jenkins en een eerste upload door de app:

   ```bash
   curl -I http://127.0.0.1/devstoreaccount1/images/<bestand>   # verwacht: 200
   ```

Op een verse omgeving draait de app pas na een deploy via Jenkins. Tot dan geeft Caddy 502 op `/`; dat is normaal.

## Sleutel roteren

Resultaat: de app gebruikt een nieuwe sleutel en de oude is ongeldig, zonder downtime. De storage account heeft twee sleutels; je schakelt eerst over naar de andere en vernieuwt daarna de oude.

1. Azure Portal → storage account `kaagg01aimages` → *Security + networking* → *Access keys*.
2. Kopieer de connection string van de sleutel die de app **niet** gebruikt (eerste keer: **key2**).
3. Op de control node: `ansible-vault edit blob-vault.yml` en vervang de waarde.
4. Rol uit volgens P2. De app herstart en gebruikt nu de nieuwe sleutel.
5. Controleer dat uploaden nog werkt (bv. een testafbeelding via de app).
6. Klik bij de **oude** sleutel (eerste keer: key1) op *Rotate key*. Vanaf nu is die ongeldig.
7. Commit de gewijzigde `blob-vault.yml` en noteer welke sleutel nu actief is.
