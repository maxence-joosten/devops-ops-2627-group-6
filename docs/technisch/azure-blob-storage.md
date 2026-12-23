# Azure Blob storage

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-09). Auteur(s): Renz De Baets.

Hoe Blob Storage voor afbeeldingen is opgebouwd en geconfigureerd. Stap-voor-stap procedures (setup, uitrollen, sleutel roteren) staan in [Blob Storage: procedures](../procedures/blob-storage.md).

## Overzicht

De RISE-app bewaart afbeeldingen in Blob Storage in plaats van op de appserver. Ansible zet per omgeving dezelfde drie environment variables in `/etc/rise/rise.env`, zodat de .NET-code overal identiek blijft.

In acceptatie leest de browser rechtstreeks bij Azure, in test loopt het lezen via Caddy naar Azurite, dat enkel op localhost luistert.

| | Acceptatie | Testomgeving |
|---|---|---|
| Opslag | Azure Storage Account `kaagg01aimages` (France Central) | Azurite-emulator in Docker op de appserver |
| Aangemaakt door | Manueel in de Azure Portal | Ansible (`tasks/azurite-blob-storage.yml`) |
| Connection string | Ansible Vault (`blob-vault.yml`) | Vaste, publieke ontwikkelsleutel van Azurite in `group_vars` |
| Publieke URL | `https://kaagg01aimages.blob.core.windows.net/images` | `http://192.168.56.20/devstoreaccount1/images` (via Caddy) |
| Keuze in group_vars | `blob_provider: azure` | `blob_provider: azurite` |

Lezen van afbeeldingen is anoniem: de browser laadt ze rechtstreeks. Uploaden kan enkel met de connection string, die alleen de app kent.

Bijkomend voordeel: de deploy van Jenkins (`rsync --delete` naar `/home/ops/rise-publish`) kan geüploade afbeeldingen niet meer wissen.

## Bestanden en variabelen

Alle blob-logica zit in `appserver.yml`, dat per omgeving het juiste takenbestand inlaadt. Paden zijn relatief tot `src/ansible/`.

| Bestand | Rol |
|---|---|
| `appserver.yml` | Laadt `tasks/azure-blob-storage.yml` of `tasks/azurite-blob-storage.yml` en schrijft `/etc/rise/rise.env` |
| `tasks/azure-blob-storage.yml` | Acceptatie: leest de connection string uit `blob-vault.yml` en controleert dat ze bij de juiste storage account hoort |
| `tasks/azurite-blob-storage.yml` | Test: installeert Docker, start de Azurite-container en maakt de container `images` aan |
| `blob-vault.yml` | Versleuteld (Ansible Vault): `vault_blob_connection_string` voor acceptatie (niet in deze publieke kopie) |
| `templates/Caddyfile.j2` | Test: route `/devstoreaccount1/images/*` (enkel GET/HEAD) naar Azurite; beide omgevingen: security headers op foutpagina's via `handle_errors` |
| `group_vars/appservers_accept.yml` | Variabelen voor acceptatie |
| `group_vars/appserver_test.yml` | Variabelen voor test |
| `requirements.yml` | Alle Ansible-collections, centraal geïnstalleerd |

### Variabelen

| Variabele | Acceptatie | Test | Betekenis |
|---|---|---|---|
| `blob_provider` | `azure` | `azurite` | Welke opslag Ansible configureert |
| `blob_provision` | `false` | n.v.t. | `true` = Ansible maakt de storage account zelf aan via `az login` |
| `blob_resource_group` | `DevOps-KAAGent` | n.v.t. | Resource group in Azure |
| `blob_location` | `francecentral` | n.v.t. | Azure-regio |
| `blob_storage_account` | `kaagg01aimages` | `devstoreaccount1` | Naam van het storage account |
| `blob_container` | `images` | `images` | Naam van de container |
| `azurite_image` | n.v.t. | `mcr.microsoft.com/azure-storage/azurite:latest` | Docker-image van Azurite |
| `azurite_blob_port` | n.v.t. | `10000` | Poort op `127.0.0.1` |

### Wat in rise.env komt

```text
ConnectionStrings__BlobStorage=<connection string>
BlobStorage__ContainerName=images
BlobStorage__PublicBaseUrl=<publieke basis-URL>
```

Het bestand is van root met rechten `0600`. Een wijziging herstart `rise.service` automatisch, als de app al gedeployed is.

## Acceptatie: Azure Storage Account

Storage account `kaagg01aimages` (StorageV2, Standard LRS, France Central, TLS 1.2, secure transfer verplicht) bevat de container `images` op toegangsniveau **Blob**. Beide zijn manueel aangemaakt in de Azure Portal, omdat Conditional Access van de tenant de Azure CLI blokkeert (foutcode 53003). De stappen staan in [Blob Storage: procedures](../procedures/blob-storage.md#eenmalige-setup-acceptatie).

Ansible maakt in acceptatie niets aan in Azure. `tasks/azure-blob-storage.yml` laadt `blob-vault.yml` in, controleert dat `AccountName=` in de connection string gelijk is aan `blob_storage_account`, en zet `blob_connection_string` en `blob_public_base_url` klaar voor `rise.env`. Taken die de sleutel bevatten draaien met `no_log`.

### Optioneel: automatisch aanmaken

Met `blob_provision: true` maakt Ansible storage account en container zelf aan via de Azure API. Dat vraagt een werkende `az login` (of een service principal) en de Azure SDK in een venv op de control node (`azure_python_interpreter`). Zolang Conditional Access de Azure CLI blokkeert, blijft dit op `false`.

## Testomgeving: Azurite

In de testomgeving draait Azurite, de officiële Blob Storage-emulator van Microsoft, als Docker-container op de appserver. Alles gebeurt automatisch bij `vagrant up` of `vagrant provision appserver`.

Wat `tasks/azurite-blob-storage.yml` doet:

1. Installeert `docker.io`, `python3-requests` en `python3-venv`.
2. Start de container `azurite` met `restart_policy: unless-stopped`, enkel gepubliceerd op `127.0.0.1:10000`. Data blijft bewaard in `/var/lib/azurite`.
3. Wacht tot poort 10000 luistert.
4. Maakt met een kleine Python-venv (`/opt/azurite-tools`, package `azure-storage-blob`) de container `images` aan met publieke leestoegang. Bestaat ze al, dan verandert er niets.
5. Zet de connection string en `http://192.168.56.20/devstoreaccount1/images` klaar voor `rise.env`.

De browser haalt afbeeldingen op via Caddy op poort 80. De route laat enkel `GET` en `HEAD` op `/devstoreaccount1/images/*` door naar Azurite; er komt geen extra poort open in de firewall.

### Handige commando's (op de appserver)

```bash
sudo docker ps --filter name=azurite   # draait de container?
sudo docker logs --tail 50 azurite     # logs van Azurite
curl -I http://127.0.0.1/devstoreaccount1/images/<bestand>   # via Caddy, verwacht 200
```

De accountsleutel van Azurite is een vaste, publiek gedocumenteerde ontwikkelsleutel. Ze staat daarom gewoon in `group_vars/appserver_test.yml` en is geen geheim.

### Vagrant en Ansible-versie

De Vagrant-VM's installeren `ansible-core` 2.17 in een venv (`/opt/ansible`) in plaats van de apt-versie 2.10, die te oud is voor de collections. Daarna installeert de Vagrantfile `requirements.yml` in `/usr/share/ansible/collections`. Versie 2.17 is de laatste die op Python 3.10 van Ubuntu 22.04 draait; de collectieversies in `requirements.yml` zijn daarop afgestemd.

## Beheer en beveiliging

De connection string geeft volledige schrijf- en verwijderrechten op de storage account. Ze staat daarom enkel in `blob-vault.yml` en in `/etc/rise/rise.env` (root, `0600`), nooit in code, chat of tickets.

### Sleutels

De storage account heeft twee sleutels (key1, key2). Door eerst naar de andere sleutel over te schakelen en daarna de oude te vernieuwen, kan een rotatie zonder downtime. De stappen staan in [Blob Storage: procedures](../procedures/blob-storage.md#sleutel-roteren).

### Afspraken

- Toegang voor developers geef je tijdelijk via de Azure Portal (rol *Storage Blob Data Reader* of *Contributor* op de container), niet door de connection string te delen.
- De container `images` blijft op toegangsniveau **Blob**: losse bestanden zijn publiek leesbaar, de lijst van bestanden niet. Zet hem nooit op *Container*.
- Er staan geen geheime of persoonlijke documenten in deze container. Alles wat erin komt, is voor iedereen met de URL leesbaar.
- Wie Ansible draait voor acceptatie, heeft het vault-wachtwoord nodig, meer niet. Azure CLI of Azure SDK zijn niet nodig zolang `blob_provision: false`.
