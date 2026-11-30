# Administrátorské účty a zabezpečení

## První hlavní účet (Owner)

1. Nainstaluj závislosti: `pip install -r requirements.txt`.
2. V kořenové složce projektu spusť `python create_owner.py`.
3. Zadej svůj e-mail a silné heslo (nejméně 14 znaků).
4. V aplikaci Google Authenticator zvol přidání účtu ručně a opiš zobrazený tajný klíč.
5. Zadej aktuální šestimístný kód. Účet se vytvoří pouze po ověření kódu.
6. Přihlas se na `/login` e-mailem, heslem a kódem z Authenticatoru.

Skript lze použít jen tehdy, když v databázi ještě není účet Owner. Nevytváří žádné výchozí heslo. Starý `create_admin.py` už úmyslně nevytváří účet `admin/admin123`.

## Přidávání dalších správců

V administraci otevři **Správa přístupů**. Zadej e-mail, jednorázové počáteční heslo a vyber oprávnění. Při prvním přihlášení si správce musí nastavit vlastní TOTP v Google Authenticatoru.

Dostupná oprávnění:

- `products_read` – prohlížení produktů
- `products_write` – vytváření, úpravy a mazání produktů (automaticky zahrnuje čtení)
- `orders_read` – prohlížení objednávek
- `orders_write` – změna stavu objednávek (automaticky zahrnuje čtení)
- `content_write` – úpravy obsahu stránek
- `settings_write` – správa velikostí a doplňků

Pouze Owner může vytvářet a deaktivovat účty. Owner má všechna oprávnění.

## Databáze a nasazení

Nové sloupce se doplňují ne-destruktivní migrací při startu aplikace; původní admin účty se nemažou. Starší účty bez MFA jsou po úspěšném přihlášení přesměrovány na nastavení Authenticatoru.

Před veřejným nasazením nastav dlouhý náhodný `FLASK_SECRET_KEY`, nastav `COOKIE_SECURE=1`, používej HTTPS a pravidelně zálohuj všechny SQLite databáze. Tajný TOTP klíč a databázi nikdy neposílej veřejně ani necommituj do Git repozitáře. Výchozí `COOKIE_SECURE=0` je pouze pro lokální vývoj přes HTTP.

Poznámka: e-mailové pozvánky ani Google OAuth přihlášení nejsou v této etapě zapojené. Účty se vytvářejí přímo v administraci a přihlašují se e-mailem, heslem a kódem z autentizační aplikace.


## Role a správa členů týmu

- **Vlastník webu (`web_owner`)** je hlavní účet vytvořený skriptem `python create_owner.py`. Má plný přístup a jeho účet je chráněný proti úpravě/deaktivaci z běžné správy uživatelů.
- **Vlastník firmy (`business_owner`)** má provozní přístup ke katalogu, objednávkám, obsahu a nastavení e-shopu. Tuto roli může přidělit pouze vlastník webu.
- **Správce (`manager`)** získává pouze oprávnění vybraná při vytvoření nebo následně upravená v detailu účtu.
- Oprávnění **Spravovat uživatele a jejich oprávnění (`users_manage`)** umožňuje otevřít správu členů týmu. Toto oprávnění může přidělit nebo odebrat pouze vlastník webu; správce s tímto oprávněním nemůže vytvořit dalšího vlastníka firmy ani vlastníka webu.
- Detail člena týmu zobrazuje e-mail, typ účtu, stav MFA, stav účtu a umožňuje upravovat oprávnění. Vlastníka webu nelze tímto rozhraním změnit.


## Dashboard a historie aktivit (Step 8)

- `/admin` zobrazuje dashboard s počty produktů a objednávek, objednávkami čekajícími na vyřízení a souhrnnou hodnotou objednávek mimo storna.
- Dashboard zobrazuje pouze statistiky odpovídající oprávněním přihlášeného uživatele.
- `/admin/activity` je dostupná uživatelům s oprávněním `audit_read` (vlastník webu má plný přístup).
- Historie ukládá přihlášení, neúspěšné přihlášení, odhlášení, dokončení MFA a změny provedené přes POST akce administrace.
- Záznamy jsou v tabulce `admin_activities` v databázi `admin.db`; tabulka se vytvoří automaticky při startu aplikace.
- Záznamy neobsahují hesla ani TOTP tajné klíče. Historie zobrazuje nejvýše 250 nejnovějších záznamů a lze ji filtrovat podle uživatele a typu akce.
- Pro udělení přístupu k historii přidej účtu oprávnění `audit_read` ve Správě přístupů.
