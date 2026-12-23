# Buildserver (Jenkins)

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-11-26). Auteur(s): Renz De Baets, Maxence Joosten.

De buildserver draait Jenkins en bouwt, test en deployt de applicatie automatisch. De buildserver is een interne tool en maakt zelf geen deel uit van de applicatie.

## Hoe komt mijn code online?

**Push naar de** `production`**-branch van** `rise-dev-group-1`**. Meer hoef je niet te doen.**

1.  GitHub verwittigt Jenkins via een webhook.

2.  Jenkins haalt de code op, controleert de codestijl, buildt de applicatie en voert de unit tests uit.

3.  Slagen de tests, dan wordt de nieuwe versie gedeployed naar <https://kaag-g01a.app>.

4.  Je krijgt het resultaat te zien in Discord.

Pushes op andere branches (feature-branches, `main`) starten **geen** deploy naar de cloud.

## Discord-meldingen

| Melding | Betekenis | Wat moet je doen? |
|----|----|----|
| ✅ Build & Deploy Geslaagd | Nieuwe versie staat online | Niets |
| ⚠️ Geslaagd (met waarschuwingen) | Nieuwe versie staat online, maar `dotnet format` vond stijlfouten | Lokaal `dotnet format` uitvoeren en opnieuw pushen |
| ❌ Build of Deploy Gefaald | De build of een test faalde: **de vorige versie blijft online** | Lees de logregels in het bericht of klik op de link naar de console output |

## Jenkins openen

| Omgeving            | URL                           |
|---------------------|-------------------------------|
| Cloud (acceptatie)  | <https://build.kaag-g01a.app> |
| Lokale testomgeving | <http://192.168.56.10:8080>   |

Log in met het Jenkins-account dat je van het ops-team kreeg.

## Een build manueel starten

1.  Open de job **RISE-CI-CD**.

2.  Klik op **Build Now**.

3.  Open de build via het buildnummer links onderaan.

4.  Klik op **Console Output** om de voortgang en eventuele fouten te bekijken.

Kleuren in Jenkins: **blauw/groen** = geslaagd, **geel** = geslaagd met stijlwaarschuwingen, **rood** = gefaald, **grijs** = overgeslagen (push op een branch die deze omgeving niet volgt).

Je kunt ook een build starten met de knop `🚀 Build & deploy` in `#build-groep-a` (zie Discord build-bot).

## Lokale testomgeving (optioneel)

Wil je zelf de volledige pipeline lokaal draaien, volg dan de pagina *Testomgeving*. Daar wordt de `main`-branch gebouwd en moet je de build manueel starten.
