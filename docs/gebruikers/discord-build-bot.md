# Discord build-bot

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-11-26). Auteur(s): Maxence Joosten.

Met de Discord build-bot kan iedereen in het kanaal **\#build-groep-a** met één klik een build & deploy van de `production`-branch starten, zonder in te loggen op Jenkins.

![Bericht van de build-bot met de knop](../img/discord-bot-bericht.png)

## Hoe gebruik je het?

1.  Ga in Discord naar het kanaal **\#build-groep-a**.

2.  Klik op **🚀 Build & deploy** onder het bericht "🛠️ RISE Buildserver".

3.  Je krijgt een antwoord dat alleen jij ziet: *"🚀 Build van* `production` *gestart."*

4.  Na ongeveer 6,5 minuten verschijnt het resultaat (groen / geel / rood) in het gewone meldingenkanaal, net zoals bij een automatische build.

![Antwoord van de bot na een klik](../img/discord-bot-antwoord.png)

**Mogelijke antwoorden**

| Antwoord | Betekenis |
|----|----|
| 🚀 Build van `production` gestart. | De build is gestart. |
| ⏳ Er is net een build gestart, probeer opnieuw over X min. | Iemand heeft in de laatste 10 minuten al geklikt (cooldown tegen spammen). |
| ❌ Jenkins is niet bereikbaar. | Jenkins staat uit of herstart. Probeer later opnieuw of verwittig het ops-team. |

## Hoe werkt het?

```
Klik in Discord
 → bot (Python, draait op de buildserver)
 → POST {"ref": "refs/heads/production"} naar de Generic Webhook Trigger op 127.0.0.1:8081
 → Jenkins start de pipeline RISE-CI-CD (alsof GitHub een push meldt)
 → discord_notify.py stuurt het resultaat naar het meldingenkanaal
```

- De bot gebruikt **dezelfde webhook** als GitHub. Er is dus geen extra Jenkins-account of API-token nodig.

- De bot praat met Jenkins via `127.0.0.1` (localhost), dus het verkeer verlaat de buildserver niet.

- Bij het opstarten kijkt de bot naar de laatste 20 berichten. Staat zijn knop-bericht er al, dan post hij geen nieuw bericht.

- De knop blijft werken na een herstart van de bot.

- Een **cooldown van 10 minuten** (een build duurt ~6,5 min) voorkomt dat er meerdere builds na elkaar gestart worden. Die cooldown staat in het geheugen en wordt gereset als de bot herstart.

## Waarom een bot en geen gewone webhook?

Een Discord-webhook kan alleen berichten **versturen**. Een knop vraagt dat iemand de klik **ontvangt**, en dat kan alleen een Discord-applicatie (bot). De meldingen na een build blijven via de gewone webhook (`discord_notify.py`) gaan.

## Installatie (ops)

Alleen op de acceptatieomgeving (Azure), want enkel daar is GitHub/Discord de trigger.

| Onderdeel | Waar |
|----|----|
| Botcode | `src/ansible/files/discord_build_bot.py` (discord.py 2.4.0) |
| Playbook | `src/ansible/discord-bot.yml` (hosts `buildservers_accept`) |
| Geheimen | `src/ansible/discord-bot-vault.yml` (Ansible Vault: bot-token + kanaal-ID) |
| Op de server | `/opt/discord-build-bot/` (virtualenv) + systemd-service `discord-build-bot.service` |

```bash
ansible-playbook -i src/ansible/inventory.ini src/ansible/discord-bot.yml \
 -l buildservers_accept --vault-password-file src/ansible/vault_pass.txt
```

**Beveiliging**

- Het bot-token staat versleuteld in de Vault en op de server enkel in het service-bestand met rechten `0600` (alleen root kan het lezen).

- De service draait met `DynamicUser=yes`: een tijdelijke gebruiker zonder rechten, niet als root.

- De Discord-app "Build Bot" staat op **Public Bot: uit**, dus niemand anders kan hem aan een andere server toevoegen.

- De bot kan alleen een build starten, niets anders (geen code, geen configuratie).

## Problemen oplossen

```bash
systemctl status discord-build-bot
journalctl -u discord-build-bot -n 50
sudo systemctl restart discord-build-bot
```

| Probleem | Oorzaak / oplossing |
|----|----|
| Knop geeft "Interactie mislukt" | De bot draait niet → `systemctl status discord-build-bot`. |
| Er staat geen knop-bericht in het kanaal | Herstart de bot; hij post het bericht opnieuw als het niet in de laatste 20 berichten staat. |
| "Jenkins is niet bereikbaar" | Jenkins herstart (bv. na een JDK-update) → enkele minuten wachten. |
