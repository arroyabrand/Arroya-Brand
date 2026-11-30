ARROYA – KOMPLETNÍ WEB V TESTOVACÍM REŽIMU
=========================================

Toto je samostatná kompletní složka projektu (nejde o aktualizační balíček).

CO ZŮSTÁVÁ FUNKČNÍ
- veřejný e-shop, seznam produktů a detail produktu
- produktové fotografie a galerie
- přidávání a odebírání položek z košíku
- administrace, přihlášení administrátora a jeho zabezpečení
- správa produktů, fotografií, velikostí a dalších informací
- editace stránek O nás, Kontakty a FAQ v administraci
- testovací zobrazení obsahu košíku

CO JE V TESTOVACÍM REŽIMU VYPNUTÉ
- zákaznická registrace, přihlášení a zákaznické účty
- přihlášení přes Google
- zákaznické recenze
- odeslání objednávky a ukládání údajů z pokladny
- skutečné platby a napojení na dopravce / výdejní místa

Pokladna neobsahuje formulář pro jméno, e-mail, telefon ani doručovací adresu.
Staré POST adresy pro objednávky jsou odmítnuty a neukládají žádná data.

DŮLEŽITÉ K DATABÁZÍM
- instance/catalog.db obsahuje katalog produktů.
- instance/content.db obsahuje texty stránek O nás, Kontakty a FAQ.
- instance/admin.db obsahuje administrátorský účet a jeho bezpečnostní nastavení.
  ZIP proto uchovávej soukromě a nikomu ho neposílej.
- Původní instance/orders.db nebyla do balíčku vložena, protože mohla obsahovat
  osobní údaje z uložené objednávky. Při prvním spuštění se vytvoří nová prázdná DB.

INSTALACE VE WINDOWS
1. Rozbal ZIP do nové složky, například C:\Arroya-test.
2. Otevři PowerShell v této složce (tam, kde je app.py).
3. Nainstaluj závislosti:
       py -m pip install -r requirements.txt
4. Spusť web:
       py app.py
5. V prohlížeči otevři:
       http://127.0.0.1:5000

NEPŘEPISUJ TÍMTO BALÍČKEM SVOJI PŮVODNÍ SLOŽKU.
Nejdřív si novou verzi rozbal vedle ní a otestuj ji.

UPOZORNĚNÍ
Tato verze je určena pouze k testování. Text stránky ochrany osobních údajů je
výslovně označen jako pracovní návrh. Testovací režim sám o sobě nenahrazuje
právní kontrolu ani přípravu webu pro ostrý provoz.
