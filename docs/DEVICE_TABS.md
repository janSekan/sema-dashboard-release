# Nezávislé karty dashboardu – lokálny návrh 3. 12. 2026

Stav: implementované a otestované lokálne; nič nepushnuté ani nasadené.
Zdrojová vetva feature/device-tabs-20261203 v izolovaných worktrees
/tmp/sema-device-tabs-20261203/{portal,device}; konkrétne zmeny sú prenesené
aj do bežných lokálnych checkoutov bez prepísania staršej rozpracovanej práce.

## Správanie a autorizácia

Nové Pripojiť sa vráti /device/<device_id>/ bez zmeny service_device_id
v spoločnej prihlasovacej session. Dashboard má z injektovaných metadát vlastný
BrowserRouter basename, API prefix aj namespace lokálnych nastavení/plánu/tokenov.
Téma ostáva spoločná. Reload aj priame otvorenie vnorených stránok zachová ID.
Účet/session ostáva spoločný: odhlásenie platí pre všetky karty, odlišné účty
v jednom profile prehliadača sa týmto nezavádzajú.

Pri KAŽDOM volaní server číta aktuálny účet/rolu a overí aktívne zariadenie.
Admin/Superadmin/Supervízor môžu voliť všetky aktívne zariadenia; User/Superuser
iba svoje väzby user_devices. Cudzie ID vracia403 pred upstream volaním,
chýbajúce/neaktívne404, neprihlásené API401. Zápisy vyžadujú same-origin.
Proxy autoritatívne doplní rolu/token, zahodí podvrhnuté hlavičky, Authorization
a cookies prehliadača. Adresa sa nikdy nepreberá z parametra URL klienta.

Pôvodné rozhranie ostáva /device-pump/<id>/ s existujúcimi pravidlami rolí,
prepisom odkazov, Basic autentifikáciou čerpadla a ochranou zápisov. Odkaz sa
vkladá podľa dokumentu zariadenia, nie podľa posledného výberu v cookie.
Lokálny LAN/Tailscale prístup na dashboard ostáva na / s pôvodnými API cestami;
Vite generuje relatívne assets, portál vkladá base pre vnorený prefix.

## Kompatibilita a budúce nasadenie

Vyžaduje spoločnú úpravu portálu a frontend buildu zariadení. Nový build nesie
meta sema-pinned-routing=1. Starý build na novej pripnutej adrese dostane409
s vysvetlením potrebnej aktualizácie; nespustí sa s API bez prefixu.
Doterajší koreň / a legacy API zostávajú kvôli starším jednotkám funkčné,
ale nie sú rozhraním pre nezávislé karty. Nové spojenia ich už nepoužívajú.
Pred portálovým vydaním overiť/rozšíriť kompatibilný dashboard: po nasadení
nového Pripojiť sa staré buildy novú cestu blokujú. Neprepínať potichu na legacy.

Nginx musí /device/ smerovať do FastAPI, nie do portálového SPA; pri budúcom
nasadení overiť skutočnú konfiguráciu. Teraz sa nginx ani služby nemenili.
DB, schéma, čerpadlový protokol ani RAM pilot sa nemenia.

## Overenie

234 portálových testov (vrátane reálnych väzieb v izolovanej SQLite),
241 dashboardových Python testov, 5 frontendových Node testov a frontend buildy.
Chromium: dve karty v jednej session, samostatné API, navigácia/reload, lokálny
root, pôvodné čerpadlové odkazy a zákaz cudzieho zariadenia; bez JS chýb.
Použitý mock transport, žiadne riadiace volanie na reálne čerpadlo.

Lokálna mock ukážka: http://127.0.0.1:18767/device/sema-A/ a
http://127.0.0.1:18767/device/sema-B/. Ide o simulované údaje, nie zákazníkov.

## Kandidát pre testing001+002 – 3. 12. 2026

Autorizované nasadenie na obe testing jednotky aj portálový pilot iba pre ne.
Pripojiť sa pre ostatné zariadenia zachováva legacy výber v session; ich
explicitná nová cesta je zatiaľ blokovaná409. Nové testing plány vyžadujú
pripravenosť001 aj002 a porucha jednej zastaví obidve. Starý001-only plán
sa automaticky nerozširuje. RAM pilot ostáva iba001. Vite zachováva absolútny
/assets entry script pre existujúce watchdog/recovery sondy, portál ho pri
pripnutom dokumente prepíše na /device/<id>/assets/. JS vnútorné zdroje
zostávajú relatívne; ochrany netreba kvôli novému buildu meniť.
