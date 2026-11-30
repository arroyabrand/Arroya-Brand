# Struktura projektu Arroya

Projekt se postupně rozděluje podle odpovědnosti. Při této etapě platí:

- `database/` obsahuje SQLAlchemy modely a databázovou konfiguraci modelů.
- `services/` obsahuje opakovaně použitelnou logiku, která nemá být přímo v HTTP routách.
- `routes/` je připravené místo pro následné rozdělení Flask rout do modulů.
- `templates/` obsahuje Jinja šablony.
- `static/` obsahuje CSS, JavaScript a nahrané obrázky.
- `instance/` obsahuje lokální SQLite databáze.

`models.py` je dočasně ponechán jako kompatibilní přesměrování na `database.models`, aby starší skripty a případné externí importy nepřestaly fungovat.

## Další kroky

1. Rozdělit routy do modulů `routes/public.py`, `routes/cart.py`, `routes/checkout.py` a `routes/admin.py`.
2. Zachovat stávající endpointy používané v šablonách.
3. Otestovat registraci rout a databázové bindy.
4. Teprve poté upravovat administraci.

## Etapa 3 – rozdělení rout

HTTP routy jsou nyní rozdělené do modulů `routes/`:
- `public.py` – veřejné stránky a detail produktu
- `cart.py` – košík
- `auth.py` – přihlášení a odhlášení
- `admin.py` – administrace
- `checkout.py` – pokladna a odeslání objednávky

`app.py` vytváří aplikaci pomocí `create_app()` a registruje routy. Původní názvy endpointů
jsou zachované, aby zůstaly funkční odkazy `url_for()` v šablonách.

## Etapa 3 – dokončení objednávkové routy

Při rozdělení rout byla opravena chyba v původním `checkout_submit`:
- položky objednávky se nyní ukládají uvnitř obsluhy odeslání objednávky (dříve byly kvůli vloženým routám mimo dosažitelný tok funkce)
- volání neexistující funkce `save_checkout_data` bylo odstraněno
- nová objednávka dostává stav `ČEKÁ NA PLATBU`, protože platební brána zatím není aktivní
- ukládání objednávky a položek probíhá v jedné transakci; při chybě se transakce vrátí zpět
- názvy endpointů zůstaly zachované pro stávající šablony

Poznámka: syntaxe a statické kontroly proběhly. Integrační spuštění Flask aplikace je nutné dokončit v prostředí s balíčky z `requirements.txt`; tyto balíčky zde nejsou nainstalované.

## Etapa 4 – oddělení aplikační logiky do služeb

Nové moduly ve `services/`:
- `products.py` – načítání, vytváření, úpravy a mazání produktů včetně velikostí a doplňků; změny katalogu se ukládají transakčně.
- `orders.py` – vytvoření objednávky a jejích položek v jedné databázové transakci; kontroluje způsob dopravy a základní hodnoty položek.
- `images.py` – bezpečné ukládání a mazání obrázků; generuje jedinečné názvy souborů a brání průchodu mimo adresář uploadů.
- `uploads.py` – zachovává původní názvy funkcí jako kompatibilní obal nad `images.py`.
- `cart.py` – zůstává společnou službou pro práci s košíkem a výpočet mezisoučtu.

Routy nyní předávají produktové a objednávkové operace příslušným službám. Zachované zůstaly URL a názvy endpointů.

### Kontrola etapy 4
- Python syntaxe: úspěšná kontrola 22 souborů.
- SQLite `PRAGMA integrity_check`: `ok` pro všech pět databázových souborů.
- Propojení rout se službami: statická kontrola úspěšná.
- Plný test běžící Flask aplikace zatím nebyl proveden, protože v pracovním prostředí nejsou nainstalované balíčky z `requirements.txt`.
- Sloupce cen v objednávkách jsou v současném modelu celočíselné; služba proto při ukládání ceny položky a celkové částky zaokrouhluje na celé Kč. Před zapnutím plateb doporučuji potvrdit požadované pravidlo zaokrouhlování.
