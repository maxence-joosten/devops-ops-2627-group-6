# Tailscale

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-17). Auteur(s): Maarten Meirlaen.

## Tailscale

### 1. Inleiding

Tailscale wordt gebruikt om een beveiligd privénetwerk (VPN) tussen onze vier machines op te zetten. Het maakt gebruik van het Wireguard protocol om netwerkverkeer tussen apparaten te versleutelen.

De installatie en configuratie gebeuren automatisch via Ansible.

### 2. Architectuur

Tailscale wordt geïnstalleerd op alle vier de VM's:

| VM               | Functie                     |
|------------------|-----------------------------|
| Buildserver      | Jenkins                     |
| Appserver        | Applicatie en webserver     |
| Monitoringserver | Prometheus, Grafana en Loki |
| Databankserver   | MariaDB                     |

Iedere VM krijgt een eigen Tailscale IP-adres waarmee de machines elkaar via het VPN-netwerk kunnen bereiken.

### 3. Installatie via Ansible

Het Ansible-playbook (tailscale.yml) voert automatisch de volgende stappen uit:

1.  Tailscale installeren via het officiële installatiescript.

2.  Controleren of het Tailscale packet aanwezig is.

3.  De `tailscaled` service inschakelen en starten.

4.  Controleren of de VM al verbonden is.

5.  De VM aanmelden met een authentication key.

De authentication key wordt beveiligd opgeslagen in `tailscale-vault.yml` met behulp van Ansible Vault.

De hostname wordt automatisch ingesteld op basis van de Ansible-inventory.

### 4. Vagrant-integratie

In de Vagrantfile is een trigger toegevoegd die Tailscale automatisch afmeldt voordat een VM gedestroyed wordt.

```ruby
config.trigger.before :destroy do |trigger|
 trigger.name = "Tailscale logout"
 trigger.info = "Logging out from Tailscale before destroying VM..."

 trigger.run_remote = {
 inline: "sudo tailscale logout"
 }

 trigger.on_error = :continue
end
```

### 5. Controle

De werking van Tailscale kan gecontroleerd worden met volgende commando's:

**Verbindingen bekijken:**

```bash
sudo tailscale status
```

**Eigen Tailscale-IP-adres opvragen:**

```
tailscale ip -4
```

**Verbinding met een andere VM testen:**

```
ping <TAILSCALE-IP>
```

### 7. Conclusie

Met Tailscale beschikken onze vier virtuele machines over een beveiligd privénetwerk. Door de integratie met Ansible en Vagrant verloopt de installatie, configuratie en afmelding automatisch. Hierdoor kunnen onze machines op een eenvoudige en reproduceerbare manier beveiligd communiceren.
