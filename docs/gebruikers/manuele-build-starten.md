# Manuele build starten Jenkins

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-11-12). Auteur(s): Jarne Verbruggen.

## Manuele Build Starten in Jenkins

Deze handleiding beschrijft hoe developers met de `devs`-gebruiker kunnen inloggen op de Jenkins-omgeving om handmatig een build te starten en de console-logs te bekijken.

### Stap 1: Inloggen op Jenkins

1.  Open je webbrowser en ga naar de Jenkins-omgeving via de volgende URL:

    [Jenkins Build Server](https://build.kaag-g01a.app/)

2.  Klik rechtsboven op **Log in**.

3.  Vul de inloggegevens in:

4.  - Username: `devs`

    - Password: Het wachtwoord van de user devs

5.  Klik op **Sign in**.

### Stap 2: De Pipeline opzoeken

1.  Nadat je bent ingelogd, zie je het hoofdscherm van Jenkins met een overzicht van de beschikbare projecten.

2.  Zoek naar de pipeline genaamd `RISE-CI-CD` (of jullie specifieke projectnaam) en klik hierop.

### Stap 3: Handmatig een build starten (**Build Now**)

1.  Je bevindt je nu op de projectpagina van de pipeline.

2.  Kijk in het linkermenu van de pagina.

3.  Klik op de optie **Build Now** (Bouw nu).

4.  Jenkins zal nu direct een nieuwe build (een nieuwe run) starten voor het project.

*Let op: Als deze knop er niet staat, heeft de account onvoldoende rechten of ben je niet correct ingelogd.*

### Stap 4: De status en console-logs bekijken

1.  Onder het kopje **Build History** (Bouwgeschiedenis) links op de pagina zie je een bolletje verschijnen dat aangeeft dat de build bezig is (vaak met een knipperend blauw/gRIJS icoontje of een voortgangsbalk).

2.  Klik op het **nummer van de build** (bijvoorbeeld `#35`) in de geschiedenis om de details van die specifieke run te openen.

3.  Klik in het menu van die build op **Console Output** (Console-uitvoer).

4.  Je ziet nu live de logbestanden van de server binnenkomen, zodat je eventuele fouten of de voortgang van de deployment kunt controleren.
