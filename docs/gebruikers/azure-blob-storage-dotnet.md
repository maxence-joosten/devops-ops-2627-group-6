# Configuratie en gebruik van Azure Blob Storage in .NET-applicaties

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-12-09). Auteur(s): Renz De Baets.

## Configuratie

De app krijgt drie waarden via environment variables. Op de servers zet het Ops-team ze automatisch in `/etc/rise/rise.env`; in de code of in `appsettings.json` komen geen sleutels.

| Key in .NET (`IConfiguration`) | Acceptatie | Test (Vagrant) |
|----|----|----|
| `ConnectionStrings:BlobStorage` | Azure Storage Account `kaagg01aimages` | Azurite-emulator op de appserver |
| `BlobStorage:ContainerName` | `images` | `images` |
| `BlobStorage:PublicBaseUrl` | `https://kaagg01aimages.blob.core.windows.net/images` | `http://192.168.56.20/devstoreaccount1/images` |

Als environment variable staat de dubbele punt als dubbele underscore: `ConnectionStrings__BlobStorage`, `BlobStorage__ContainerName`, `BlobStorage__PublicBaseUrl`. <http://ASP.NET> Core zet dat zelf om.

De connection string van acceptatie krijg je niet: ze geeft volledige schrijf- en verwijderrechten. Heb je toegang tot de echte storage nodig om te testen, vraag dan tijdelijke toegang aan het Ops-team.

## Code

Gebruik het NuGet-package `Azure.Storage.Blobs` en registreer één `BlobServiceClient` als singleton; de client is thread-safe en hergebruikt zijn verbindingen.

```bash
dotnet add package Azure.Storage.Blobs
```

### Registratie in Program.cs

```js
using Azure.Storage.Blobs;

builder.Services.AddSingleton(_ =>
 new BlobServiceClient(builder.Configuration.GetConnectionString("BlobStorage")));

builder.Services.AddScoped<ImageStorage>();
```

### Service voor uploaden en verwijderen

```
using Azure.Storage.Blobs;
using Azure.Storage.Blobs.Models;

public class ImageStorage(BlobServiceClient blobService, IConfiguration config)
{
 private static readonly Dictionary<string, string> Allowed = new()
 {
 ["image/jpeg"] = ".jpg",
 ["image/png"] = ".png",
 ["image/webp"] = ".webp",
 };
 private const long MaxBytes = 5 * 1024 * 1024; // 5 MB

 private BlobContainerClient Container =>
 blobService.GetBlobContainerClient(config["BlobStorage:ContainerName"]);

 /// Uploadt een afbeelding en geeft de publieke URL terug.
 public async Task<string> UploadAsync(IFormFile file, CancellationToken ct = default)
 {
 if (!Allowed.TryGetValue(file.ContentType, out var extension))
 throw new InvalidOperationException("Enkel jpeg, png of webp toegestaan.");
 if (file.Length is 0 or > MaxBytes)
 throw new InvalidOperationException("Bestand is leeg of groter dan 5 MB.");

 var blobName = $"{Guid.NewGuid()}{extension}";
 await using var stream = file.OpenReadStream();

 await Container.GetBlobClient(blobName).UploadAsync(stream, new BlobUploadOptions
 {
 HttpHeaders = new BlobHttpHeaders
 {
 ContentType = file.ContentType,
 CacheControl = "public, max-age=31536000, immutable"
 }
 }, ct);

 return $"{config["BlobStorage:PublicBaseUrl"]}/{blobName}";
 }

 /// Verwijdert een afbeelding op basis van haar blob-naam (bv. bij vervangen of verwijderen).
 public Task DeleteAsync(string blobName, CancellationToken ct = default) =>
 Container.GetBlobClient(blobName).DeleteIfExistsAsync(cancellationToken: ct);
}
```

De extensie komt uit de lijst met toegestane types, niet uit de bestandsnaam van de gebruiker. Een GUID per upload zorgt dat bestanden elkaar nooit overschrijven, en maakt de lange cache-duur veilig.

## Afspraken

- **Zet altijd** `ContentType` bij het uploaden. Zonder geeft Azure `application/octet-stream` terug en tonen browsers de afbeelding mogelijk niet.

- **Valideer voor het uploaden** het type (jpeg, png, webp) en de grootte (max. 5 MB). Vertrouw de bestandsnaam of extensie van de gebruiker niet.

- **Unieke naam per upload** (GUID + extensie). Een afbeelding vervangen = nieuwe upload + de oude verwijderen.

- **Bewaar in de databank de blob-naam**, niet de afbeelding zelf. De volledige URL bouw je bij het tonen met `BlobStorage:PublicBaseUrl`, zodat dezelfde data in test en acceptatie werkt. De blob-naam is het laatste deel van de URL die UploadAsync teruggeeft.

- **Gebruik de URL rechtstreeks** in `<img src="...">`. Afbeeldingen lopen niet via de app.

- **Alles in de container is publiek leesbaar** voor wie de URL kent. Zet er geen privédocumenten of persoonsgegevens in.

- **Roep geen** `CreateIfNotExists` **aan.** De container `images` bestaat al op elke server en Ops beheert de toegangsinstellingen.

- **Uploaden en verwijderen gebeurt altijd via de app.** Een gewone gebruiker of de browser kan dat niet.

## Lokaal ontwikkelen met Azurite

Lokaal gebruik je Azurite, de officiële emulator van Microsoft. Je code blijft dezelfde; alleen de configuratie verschilt.

1.  Start Azurite in Docker:

    ```
    docker run -d --name azurite -p 10000:10000 \
     mcr.microsoft.com/azure-storage/azurite \
     azurite-blob --blobHost 0.0.0.0 --skipApiVersionCheck
    ```

2.  Zet in `appsettings.Development.json`:

    ```
    {
     "ConnectionStrings": { "BlobStorage": "UseDevelopmentStorage=true" },
     "BlobStorage": {
     "ContainerName": "images",
     "PublicBaseUrl": "http://127.0.0.1:10000/devstoreaccount1/images"
     }
    }
    ```

3.  Maak eenmalig de container `images` aan met publieke leestoegang op blobs, via [Azure Storage Explorer](https://azure.microsoft.com/products/storage/storage-explorer/) (*Emulator → Blob Containers → Create*, daarna *Set Public Access Level → Public read access for blobs only*), of met dit eenmalige stukje code:

    ```
    await blobService.GetBlobContainerClient("images")
     .CreateIfNotExistsAsync(PublicAccessType.Blob);
    ```

    Zet dit enkel in een dev-seed of een lokaal script, nooit in code die op de servers draait.

In de testomgeving (Vagrant) hoef je niets te doen: daar draait Azurite al en bestaat de container. Een verse testomgeving heeft wel pas een draaiende app na een deploy via Jenkins.
