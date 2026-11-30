# Nastavení přihlášení přes Google pro Arroya

Přihlášení e-mailem a heslem funguje bez externí konfigurace. Google OAuth se aktivuje až po vytvoření OAuth klienta v Google Cloud Console a nastavení proměnných prostředí.

## 1. Google Cloud Console

1. Vytvoř nebo vyber projekt v Google Cloud Console.
2. Nastav obrazovku souhlasu OAuth (OAuth consent screen) a vyplň údaje aplikace.
3. V části Credentials vytvoř OAuth Client ID typu **Web application**.
4. Do seznamu Authorized redirect URIs přidej přesně:

   `http://127.0.0.1:5000/ucet/google/callback`

5. Zkopíruj Client ID a Client Secret. Nikdy je nevkládej do veřejného repozitáře ani do ZIPu projektu.

## 2. Nastavení ve Windows PowerShellu

Ve stejném okně PowerShellu, ve kterém budeš spouštět aplikaci, nastav:

```powershell
$env:GOOGLE_CLIENT_ID = "TVE_GOOGLE_CLIENT_ID"
$env:GOOGLE_CLIENT_SECRET = "TVE_GOOGLE_CLIENT_SECRET"
python app.py
```

Nejdřív nainstaluj aktualizované závislosti:

```powershell
pip install -r requirements.txt
```

Pokud aplikaci spouštíš přes jinou adresu než `http://127.0.0.1:5000`, musí přesně stejná adresa a cesta být nastavena i mezi Authorized redirect URIs v Google Cloud Console.

## 3. Produkční nasazení

Při nasazení na veřejnou doménu nahraď lokální callback URL adresou HTTPS domény e-shopu. Google OAuth Client Secret a `FLASK_SECRET_KEY` uchovávej pouze v proměnných prostředí serveru.
