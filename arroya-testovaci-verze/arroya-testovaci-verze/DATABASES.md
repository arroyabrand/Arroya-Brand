# Databáze Arroya

Aplikace používá samostatné SQLite databáze podle oblastí. Všechny soubory jsou uloženy ve složce `instance/`.

| Soubor | Obsah | Modely |
|---|---|---|
| `instance/catalog.db` | Produkty, velikosti a produktové doplňky | `Product`, `ProductSize`, `GlobalSize`, `ExtraButton`, `ProductExtraField` |
| `instance/orders.db` | Objednávky a jejich položky | `Order`, `OrderItem` |
| `instance/admin.db` | Administrátorské účty | `AdminUser` |
| `instance/content.db` | Textový obsah informačních stránek | `PageContent` |

Tabulky, které spolu logicky a relačně souvisí, zůstávají ve stejné databázi. Například velikosti a doplňky produktu patří do katalogu. Objednávky obsahují textovou kopii názvu produktu, velikosti a ceny; nejsou proto závislé na tom, zda je produkt později v katalogu upraven nebo smazán.

## Stav migrace

- `main.db` je původní databáze a zůstává zachována jako záloha.
- `catalog.db` obsahuje katalogové tabulky z původní `main.db`.
- `content.db` obsahuje tabulku `page_content`.
- `admin.db` a `orders.db` byly zachovány jako samostatné databáze.
- V okamžiku kontroly byla tabulka `page_content` prázdná. Stránky O nás, FAQ a Kontakt se proto zatím musí doplnit později.

## První migrace ze starší verze

1. Zálohuj celý projekt včetně složky `instance`.
2. Spusť `python migrate_databases.py`.
3. Migrace vytvoří `catalog.db` a `content.db` z původní `main.db`.
4. Původní `main.db` zůstane nedotčený.
5. Skript se zastaví, pokud cílové soubory již existují; nic automaticky nepřepisuje.

## Kontrola databází

Spusť `python verify_databases.py`. Skript je pouze pro čtení a kontroluje existenci souborů, očekávané tabulky, integritu SQLite a cizí klíče.

## Zálohování

Před každou změnou databázové struktury vytvoř kopii celé složky `instance/`. Nepoužívej ruční mazání databázových souborů za běhu aplikace.

`db.create_all()` vytváří chybějící tabulky, ale nenahrazuje databázové migrace. Při budoucí změně struktury tabulek je nutné připravit a otestovat samostatnou migraci.
