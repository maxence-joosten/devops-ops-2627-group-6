# Aanmaken van een gebruiker met beperkte rechten in Jenkins

> Overgenomen uit de Confluence-documentatie van het project (laatst bijgewerkt 2026-11-12). Auteur(s): Jarne Verbruggen.

## Gebruiker aanmaken voor de devs met beperkte rechten

### Stap 1: Plugin installeren (Role-based Authorization Strategy)

1.  Log in op [Jenkins](https://build.kaag-g01a.app/) als beheerder (`admin`).

2.  Ga naar **Manage Jenkins** \> **Plugins** \> **Available plugins**.

3.  Zoek naar **Role-based Authorization Strategy**.

4.  Vink de plugin aan en klik onderaan op **Install**

### Stap 2: De autorisatiestrategie activeren

1.  Ga naar **Beheer Jenkins** \> **Security** (Configure Global Security).

2.  Scroll naar het gedeelte **Authorization**.

3.  Selecteer hier **Role-Based Strategy** in plaats van de standaard instelling.

4.  Klik onderaan op **Save**.

### Stap 3: De `devs`-gebruiker aanmaken

1.  Ga naar **Manage Jenkins** \> **Security** \> **Users**.

2.  Klik linksboven op **Create User**.

3.  Vul de gegevens in:

    - **Username:** `devs`

    - **Password & Confirm password:** Kies een sterk wachtwoord.

    - **Full name / E-mail address:** Optioneel.

4.  Klik op **Create User**.

### Stap 4: Globale leestoegang instellen

Elke gebruiker in Jenkins heeft minimaal globaal leesrecht nodig om te mogen inloggen.

1.  Ga naar **Manage Jenkins** \> **Security** \> **Manage and Assign Roles**.

2.  Klik op **Manage Roles**.

3.  Controleer onder **Global roles** of er een rol is (of maak er een aan, bijvoorbeeld `BaseUser`) waarbij het vinkje bij **Overall -\> Read** aanstaat.

4.  Ga naar het tabblad **Assign Roles** \> **Global roles**.

5.  Voeg de gebruiker `devs` toe en vink de rol aan die de *Overall -\> Read* permissie heeft. Klik op **Save**.

### Stap 5: Projectrollen instellen (Item Roles)

1.  Ga terug naar **Manage and Assign Roles** \> **Manage Roles**.

2.  Ga naar het kopje **Item roles** en klik op **Add** onderaan de tabel:

    - **Role to add:** `Developer`

    - **Pattern:** `RISE-.*` (Dit zorgt ervoor dat de rol automatisch geldt voor alle pipelines die beginnen met `RISE-`).

3.  Vink onder deze rol de volgende specifieke permissies aan bij het kopje **Job**:

    - **Job -\> Read** (om de pipeline te kunnen zien)

    - **Job -\> Build** (om handmatig op de knop "Build Now" te kunnen klikken)

4.  Klik onderaan op **Save**.

### Stap 6: De rol koppelen aan de `devs` gebruiker

1.  Ga naar **Assign Roles** en selecteer het tabblad **Item roles**.

2.  Klik onderaan op **Add User or Group**, typ `devs` in en druk op enter.

3.  Zoek de rij van de `devs`-gebruiker op in de tabel en vink het selectievakje aan onder de kolom van de zojuist aangemaakte `Developer`-rol.

4.  Klik onderaan op **Save**.
