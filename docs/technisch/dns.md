# DNS

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-10-16). Auteur(s): Renz De Baets.

Cloudflare, de reden zie in onderzoekssamenvatting: [Onderzoek DNS](onderzoek-dns.md)

## Configureren DNS

1.  Surf naar <https://dash.cloudflare.com>

2.  Voeg domein toe

3.  Zorg ervoor dat DNS servers van Cloudflare gebruikt worden.

4.  Ga naar DNS records en voeg `kaag-g01a.app` en `www.kaag-g01a.app` toe zoals in de afbeelding zichtbaar is. Als er nog websites bijkomen zoals Grafana dashboard, voeg deze bij dit domein DNS records toe.

    ![DNS-records in Cloudflare](../img/dns-cloudflare-records.png)

5.  Stel nadat certificaat (via Let’s Encrypt) opgevraagd is Proxy status in op `Proxied`. Dit zorgt voor extra bescherming zoals DDOS bescherming, meer info in [Onderzoek DNS](onderzoek-dns.md) en op [Cloudflare.com](http://Cloudflare.com).

## Waarom proxy pas instellen nadat certificaat is opgevraagd?

De Cloudflare-proxy wordt pas ingeschakeld nadat Caddy het certificaat van Let’s Encrypt heeft opgevraagd. Als de proxy (oranje wolk) al actief is tijdens de eerste aanvraag, kan de HTTP-01-validatie van Let’s Encrypt mislukken omdat de aanvraag dan via Cloudflare verloopt in plaats van rechtstreeks bij de webserver terecht te komen. Daarom staat het DNS-record eerst op DNS only, zodat Let’s Encrypt Caddy rechtstreeks kan bereiken en het certificaat kan uitgeven.

Zodra Caddy over een geldig certificaat beschikt, kan de Cloudflare-proxy opnieuw worden ingeschakeld. Caddy vernieuwt certificaten automatisch ruim voor het verstrijken, maar bij een HTTP-01-vernieuwing kan het nodig zijn om de proxy tijdelijk weer op DNS only te zetten. Een alternatief is de DNS-01-challenge met een Cloudflare API-token; dan kan de proxy actief blijven tijdens uitgifte en vernieuwing.

De Cloudflare-proxy wordt aanbevolen omdat deze extra beveiliging en prestatievoordelen biedt, zoals DDoS-bescherming, caching en het verbergen van het echte IP-adres van de server.
