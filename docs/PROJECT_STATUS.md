# Stav a odovzdanie práce – SEMA Dashboard

## Evidencia verzií – 10. 11. 2026, iba lokálne

Zjednotené verzie/build SHA/kanál v Info a portálovom Servise. Zariadenie rozširuje
existujúci heartbeat; portál ukladá posledné overené hlásenie (schéma 9) a číta
dostupné vydanie centrálne s 10-min cache. Porovnanie podľa SHA, nie názvu verzie;
offline/legacy a neúspešné overenie sa zobrazujú výslovne bez vymyslených údajov.
Manifest release.json a kontrolné kopírovanie pri buildoch; identita procesu sa
počas resetu updatera nepomieša. Bez automatického zvýšenia verzie alebo updatu.

Prešlo 168 portálových a 73 dashboardových testov, oba buildy, cielený ESLint
a 12 mock browser scenárov. Samostatne overený verejný katalóg GitHubu.
Podrobnosti a rollout: [VERSIONING.md](VERSIONING.md). Zatiaľ bez pushu/nasadenia
na sema-001 či produkciu; staršie HA/hardvérové zmeny sú zachované.

## Tooltipy nasadené na sema-001 – 10. 11. 2026

Dashboard 1.3.2-testing.2, release `2c70d2ef77401bb568df6fce2860d284c0b80f13`,
zdrojový kandidát `fdcea03`, lokálny implementation commit `c4c59e9`. Používateľ
schválil iba sema-001. Aktualizácia existujúcou službou success/exit 0, živý SHA
zhodný, sema/nginx/update timer active a NRestarts=0. Backend, skripty, konfigurácie
a závislosti sú bajtovo nezmenené oproti testing 333d4a2; main zostáva 7f8ef75.

Pred update súkromná SQLite/env/HA/servisná záloha
`/home/jan/sema-backups/before-tooltips-testing-20261110-180050`, 41 678 meraní.
Po update integrity_check ok, účty/app_settings/env/auth.py.bak aj HA súbor
a servisné joby zachované, počet meraní neklesol. Frontend aj nové assety HTTP 200
a bajtovo zhodné s nasadenými súbormi. GET kontroly piatich rolí úspešné.
Bez riadiacich POST čerpadlu. Prešli 3 parser testy, build a 14 mock browser
scenárov; ďalší živý dotykový test vykoná používateľ. Texty sa upravujú v
SETTINGS_TOOLTIPS.sk.md, potom treba nový frontend build/release. Zdrojový push
ani nasadenie na produkčný portál/iné zariadenia sa nevykonali.

## Tooltipy Nastavení – 10. 11. 2026, pripravené na testing

Zapojených 28 používateľom upravených textov z SETTINGS_TOOLTIPS.sk.md cez Vite
raw import pri zostavení. Stabilné settings.* identifikátory, obyčajný text,
redakčné poznámky sa nezobrazujú. Zmenený Markdown vyžaduje nový build/release.
Hover/fokus otvára bublinu, kliknutie pripne, druhé kliknutie/mimo/Escape zatvorí.
Pri akciách je samostatná pomoc, ktorá nič neukladá ani neovláda. Existujúce roly
rešpektované. Zúžené mobilné rozostupy/formulár v Nastaveniach pre 320 px.

Prešli 3 Node testy parsera, build a 14 mock browser scenárov (všetky roly, hover,
klik, klávesnica, bezpečné akčné help tlačidlá, téma, dotyk 390/320 px). Všetkých
28 textov používateľa zachovaných presne. Cielený ESLint prešiel; IpAddressInput
má jeden pôvodný set-state-in-effect nález, porovnaný bez nových nálezov.
Backend/DB/pumpové príkazy sa nemenia. Nasadenie iba sema-001 schválené používateľom.

## Texty tooltipov Nastavení – 10. 11. 2026

Pripravený návrh 28 slovenských tooltipov v [SETTINGS_TOOLTIPS.sk.md](SETTINGS_TOOLTIPS.sk.md)
so stálymi identifikátormi settings.*. Obsahuje polia, body krivky aj ukladacie
akcie. Neoverené detaily regulátora sú označené v poznámkach, nie domyslené.
Súbor zatiaľ nie je načítavaný aplikáciou; bez kódovej zmeny, pushu a nasadenia.
Ďalší krok: používateľská revízia textov, až potom samostatné zapojenie.

## Nové roly nasadené na sema-001 – 10. 11. 2026

Používateľ schválil lokálny portál a všetky dokončené dashboardové úpravy na
sema-001 testing. Dashboard 1.3.2-testing.1, release
`333d4a2da99e5446e9eacdaee86fe86a7f5871fe`, kandidát zdrojov `7cdf10e`.
Obsahuje Superuser/Supervízor, odstránené Účty, koeficient aj TÚV 0–60 °C.
HA integrácia zachovaná z už vydaného kódu, hardvérové súbory sa nebalili.
Testing história zahŕňa aktuálny produkčný TÚV hotfix; main zostal
`7f8ef759ad6125b19a2aa302ec32eac546d6e73b`. Zdrojový push neprebehol.

Pred aktualizáciou overené hostname/DEVICE_ID/kanál testing a vytvorená SQLite
záloha `/home/jan/sema-backups/before-roles-testing-20261110-153722` (41 647 meraní)
vrátane env a auth.py.bak. Existujúci updater skončil success/exit 0, živý SHA
zhodný, sema/nginx/timer active a NRestarts=0. GET kontroly všetkých piatich rolí
potvrdili oprávnenia, pôvodná správa účtov 410; frontend aj assety HTTP 200,
DB integrity_check ok, účty/app_settings/env/auth.py.bak zachované. Bez pumpových
riadiacich POST. 67 testov presného kandidáta lokálne a 22 izolovaných testov
na existujúcom Python 3.13 jednotky (mock pumpy/dočasná DB) prešlo.

Portál beží lokálne na http://localhost:5173, plný backend http://localhost:8000,
s trvalou súkromnou preview DB a vypnutým automatickým sync. Heartbeat a ručný
front fungujú; prihlásené API aj proxy k sema-001 overené. Nové roly testovať
cez lokálny portál na aktualizovanej sema-001. Produkčný portál ani ostatné
jednotky neboli menené. Živé používateľské skúšky zostávajú na používateľovi.

## Supervízor – 10. 11. 2026, iba lokálne

Nová rola supervisor (Supervízor) má čítanie portálu ako admin, bez zápisu.
Oprávnenie na čítanie a zápis je oddelené na backende, editácie aj akcie sú
skryté v UI a priame edit URL blokované. Nemôže zmeniť vlastnú/cudziu rolu či
heslo, priradenia, zákazníkov, zariadenia, inštalácie, revízie, nastavenia,
tokeny, spustiť ručný sync ani servis. Výnimka je výber dashboardu do session.
Servisný prehľad iba číta uloženú históriu a nesonduje jednotku.

Dashboard rozpoznáva supervisor s admin oprávnením pre prevádzku, parametre,
sieť a HA. Pôvodná pumpová proxy je povolená; servisné maintenance API ostáva
admin/superadmin. Portál prenáša skutočnú aktuálnu DB rolu bez povýšenia na admin.
Oživenie zostáva superadminovi. Schéma DB ani existujúce účty sa nemenia.
Aktualizované obe kópie [manuálu](USER_MANUAL.md) a [kontraktu rolí](ROLES.md).

Prešlo 160 portálových a 67 dashboardových testov, oba frontend buildy,
35 mock browser scenárov vrátane mobilu. Cielený ESLint portálu a dashboardového
helpera prešiel; AuthContext dashboardu má 6 pôvodných lint nálezov, bez nových.
Testy enumerujú všetky portálové zápisy,
kontrolujú zákaz povýšenia vlastnej roly a zachovanie testovacej DB pri čítaní.
Bez príkazov živému čerpadlu, bez pushu, release či nasadenia na testing/produkciu.
Staršie HA/hardvérové rozpracované súbory zostávajú mimo commitov tejto úlohy.
Pred pridelením roly vydať po samostatnom schválení portál aj dashboard.

## Produkčný hotfix TÚV 1.3.1 – 10. 11. 2026

Na výslovný pokyn používateľa publikovaný priamo release/main:
`7f8ef759ad6125b19a2aa302ec32eac546d6e73b`. Obe teplotné polia TÚV od 0 °C,
horná hranica 60 °C, krok 0,5 °C. Izolovaný zdroj `15b790d` z produkčného
východiska; backend, skripty, konfigurácie a závislosti ostali bezo zmeny.
Baseline build bol bajtovo zhodný s produkciou; nový build a kontrola rozsahu prešli.
Testing zostáva bb340d1; superuser a ďalšia rozpracovaná práca sa nevydali.
Jednotky dostanú release vlastným updaterom; okamžitý update nebol spustený.
Zdrojový development nebol pushnutý.

## Superuser a manuál – 10. 11. 2026, iba lokálne

Superuser má prístup ku krivke, sekcii Iné, koeficientu a uloženiu referencie.
Administrácia portálu, sieť, správa HA, servisné akcie a pôvodné rozhranie
čerpadla zostávajú iba adminovi/superadminovi. Portál prenáša aktuálnu DB rolu
iba k priradenému zariadeniu; starý servisný výber nedáva oprávnenie navyše.
Role sa validujú v API aj pri zápise používateľa. Schéma DB sa nemení.

Účty sú odstránené z Nastavení dashboardu; pôvodná správa účtov vracia HTTP 410.
Existujúce lokálne prihlasovanie zostáva zachované, heslá sa z portálu
nesynchronizujú a nevzniká žiadny predvolený superuser účet. Bežný používateľ
ukladá iba základné parametre bez zmeny skrytých technických nastavení.
Prvotné nastavenie Wi-Fi zostáva funkčné.

[Podrobný manuál](USER_MANUAL.md) a [kontrakt rolí](ROLES.md) sú v oboch projektoch.
Overenie: 155 testov portálu, 66 dashboardu, oba frontend buildy, cielený ESLint
upravovaných súborov a 10 scenárov v prehliadači s mock API. Bez príkazov
živému čerpadlu. Lokálne commity; bez pushu, release a nasadenia, aj na sema-001.
Staršie rozpracované HA a hardvérové súbory zostávajú mimo týchto commitov.
Živé testovanie a nasadenie vyžadujú nový konkrétny pokyn používateľa.

## Koeficient posunu krivky – 8. 11. 2026

Pripravený testing 1.3.0-testing.6: admin/superadmin nastavuje koeficient 1,0 po 0,1;
backend ním násobí zmeny teploty všetkých používateľov. Uchováva sa zlomkový posun
kvôli kroku čerpadla 0,5 °C. Uloženie koeficientu nemení krivku ani referenčnú teplotu.
Detaily a testy: [HEATING_COEFFICIENT.md](HEATING_COEFFICIENT.md).

Kandidát bol pripravený vo vetve feature/heating-coefficient na izolovanom východisku
zhodnom s už publikovaným a4c9031 (backend aj frontendový build bajt po bajte).
Samotný koeficient je lokálne commitnutý aj v development; pôvodné rozpracované HA
a hardvérové zmeny zostali mimo commitu. Zdrojový development sa na pokyn používateľa
zatiaľ nepushuje. Testing bb340d1169c07f1f8dc93b6a6b457f7e8cdab700 bol nasadený
iba na sema-001; distribučný main a4c9031 ostal nezmenený. Prešlo 56 lokálnych testov,
UI kontrola troch rolí a 11 izolovaných testov v Python prostredí sema-001.
Verifikácia bola iba na čítanie: default 1, admin/superadmin 200, user 403,
anonym 401, frontend 200; DB/účty/nastavenia/konfigurácia zachované. Záloha a detaily
sú v [HEATING_COEFFICIENT.md](HEATING_COEFFICIENT.md). Živý používateľský test teploty zostáva.

Aktualizované 31. 10. 2026 pri zavedení spoločnej zdrojovej vetvy development. Aktuálny commit over cez git log; stav zariadenia over zvlášť cez SSH.

## Implementované

- V menu návrat Portal iba pre admin/superadmin, vzdialené otvorenie pôvodného rozhrania čerpadla cez portálovú proxy.
- Piata teplotná karta „Aktuálna žiadaná teplota kúrenie“, API equitermTemp a história eqt. Detaily rozloženia: DASHBOARD_TEMPERATURES.md.
- Pozorovanie XML každých 15 s, merania a dávkové zápisy po 5 minútach, stavy/udalosti/poruchy, dostupnosť zdrojov, raw JSON; kritické zmeny vyvolajú skorší commit. RAM buffer šetrí počet transakcií, nie je zárukou fyzického počtu zápisov microSD.
- Sync protokol 2: identita DB, metadata, flush, merania a udalosti, tokenové overenie. Nová DB má novú identitu, reštart ju nemení. Staršie udalosti sa spätne nevytvoria.
- Updater kontroluje vlastníctvo vrátane Git metadát; návod pri montáži je UPDATE_OWNERSHIP.md. Balík vylučuje aj SQLite WAL/SHM/journal. Bootstrap oprava patrí do samostatného projektu, nie je súčasťou tohto pushu.

## Skutočné nasadenie

- Vlastný sema-001: testing release 154197900c3d1b75b56a94e939bd9f4ba6601e58, verzia 1.2.0-testing.1. Záloha, testy a kanál v SEMA_001_TESTING.md.
- Zákazníci: release/main bol na pokyn používateľa povýšený na 154197900c3d1b75b56a94e939bd9f4ba6601e58, rovnaký SHA ako testing. Jednotky ho dostanú pri svojom bežnom update; úspešný update každej jednotky sa týmto nepotvrdzuje. Zdrojový main je tiež zosúladený s development.
- Lokálny portál úspešne ručne stiahol prvých 5 000 meraní a jednu udalosť; historické dávky pokračujú. Tento pôvodný test produkčný portál nemenil; následne bol portál úspešne nasadený na runtime 409749f so schémou 7, pozri portálové docs/PRODUCTION_DEPLOYMENT.md.
- Kontroly zaznamenané v TELEMETRY.md a SEMA_001_TESTING.md: frontend build, release a telemetrické testy, reálny testing update, zachovanie konfigurácie a integrity DB. Pre nový zásah over výsledok znova podľa rozsahu; cloud bez pumpy overuje mock/testy.

## Ďalší smer

Interaktívne historické grafy vytvárať primárne v portáli. Prenos je predvolene hodinový s ručným stiahnutím, limity a protokol v TELEMETRY.md. Retencia/agregácia zatiaľ nie je dohodnutá; nemaž dáta svojvoľne. Nové vydanie najskôr testing a overenie sema-001; produkcia iba samostatným povýšením presného release SHA.

Spustenie/testy: README.md. Synchronizácia: DEVELOPMENT_WORKFLOW.md. Release: RELEASE_WORKFLOW.md. Zmeny sú v zdrojovej development; nezamieňať s distribučným testing.

## Servisné API – vývoj 3. 11. 2026

Nové portal-only endpointy maintenance: reštart dashboardu/RPi a update existujúceho kanála. Trvalé idempotentné UUID mimo checkoutu, kontrola admina aj proxy tokenu, žiadny LAN/HA bypass, ochrana aktívneho updatu a proti opakovaniu po strate odpovede. Kompletných 44 testov dashboardu prešlo. Nasadenie neprebehlo; najskôr samostatne autorizovať testing sema-001. Portál má implementovanú záložku Servis a prídavnú schému 8; docs/DEVICE_MAINTENANCE.md.

## Servisné API na sema-001 – 3. 11. 2026

Testing a82beea/1.3.0-testing.4 nasadený cez existujúci updater, capabilities a roly aj lokálny portál overené. DB/env/HA zachované; zákaznícky main 1541979 nezmenený. Živé servisné akcie zatiaľ nevykonané; podrobnosti v DEVICE_MAINTENANCE.md.

## Falošné zlyhanie self-reštartu – 3. 11. 2026

Potvrdený SIGTERM/-15 pomocného systemctl procesu pri úspešnom reštarte sema.service. Záporný návrat už lokálne neznačí failed; čaká sa na nový proces/boot. Deväť izolovaných servisných testov prešlo. Bez vydania opravy na sema-001; čaká sa na používateľské testy a spoločný release. Podrobnosti docs/DEVICE_MAINTENANCE.md.

## SIGTERM oprava na sema-001 – 3. 11. 2026

Na nový výslovný pokyn nasadený testing a4c9031/1.3.0-testing.5, 9 kandidátskych testov prešlo. API/služby/DB a servisná história/env/HA overené. Záloha before-self-restart-fix-20261103-214456; nový používateľský test zostáva otvorený. Produkcia a iné jednotky nezmenené. Podrobnosti DEVICE_MAINTENANCE.md.

## Produkčný release jednotiek – 4. 11. 2026

Presný otestovaný a4c9031 povýšený do distribučného main cez promote_release.sh; testing rovnaký, sema-001 na ňom stále beží. Starší venv sema-005 overený izolovaným startupom kandidáta bez voliteľných HA discovery závislostí; jej živá služba ani HEAD sa nemenili. Zariadenia dostanú release pri bežnom update. Produkčný portál čaká na sudo deploy 2bf17b4/schému 8. Podrobnosti DEVICE_MAINTENANCE.md.

## Kandidát produkcie1.4.3

Priame main vydanie na používateľský pokyn; DERP + chránený updater,
174 lokálnych testov; živé testing preskočené. WATCHDOG_RELEASE_143.md.

## 2. 12. 2026 – kandidát vydania identity, bivalentu a konfigurácie TÚV

Izolované vydanie obsahuje iba identitu zariadenia z portálu pre Admin/Superadmin,
Bivalent L/H pre Admin/Superadmin/Supervízor a konfiguráciu TÚV (výchozí zapnuté)
vrátane nastavení, kariet a grafov. Bez zmien schémy, závislostí či siete.
Automatické aktualizácie a retencia zostávajú mimo tohto vydania.

## 2. 12. 2026 – kandidát testovania riadených aktualizácií001

Samostatný testing plán je viazaný iba na sema-001/testing, oddelený od
main rollout. Prepare/start/pause iba Superadmin, vyžaduje čerstvý report
a zdravú ochranu001. Failure pozastaví iba príslušný plán. Nočný updater
po registrácii nového timeru rešpektuje schválenie aj v testing; explicitný
servis používa samostatnú manual unit. Ostatné jednotky sa nemenia.
Portálový kandidát zavádza iba additive schema11/device_update_reports;
retencia a backup integrácia sa nepridávajú. Vývojová schema12 bola
usporiadaná report11/retencia12 (obe prídavné a opakovateľné).
Lokálne210 portál testov,196 dashboard testov, oba buildy prešli. Na skutočnej
001 v izolovanom teststage prešlo7 testovauto,32 update engine,2 permission
a1 RAM activity test; bez zmeny bežiacej aplikácie/riadenia čerpadla/siete.
Nasadenie nového portálAPI a klienta sa musí overiť osobitne, potom otestovať
skutočný schválený SHA, activity odklad a report. Klient bez schválenia
nesmie nič meniť. Reboot a main flotila sa touto etapou nevykonávajú.

### Benígny kandidát automatického testu

1.4.6-testing.2 mení iba číslo verzie a tento záznam oproti testing.1.
Slúži na overenie schváleného SHA/okna/aktivity bez zmeny funkcií pumpy.

### Oprava odhalená fyzickým testom001

/dev/shm súbory používateľa jan boli odstránené po poslednom SSH odhlásení
(logind RemoveIPC defaultyes). Potvrdené neškodným probe súborom po10s.
Aktivita aj cache/lock preto používajú /run/sema-automatic-updates, tmpfs,
root-owned tmpfiles konfigurácia vytvára0700jan adresár aj po boote.
Guard pripravenosť vyžaduje správny runtimeadresár. Bez vypínania logind ochrany
a bez SD zápisov. Všetkých197 lokálnych testov OK; nasleduje živé overenie.

1.4.6-testing.4 je benígny nasledovník RAM opravy testing.3: iba verzia a dokumentácia, kód nezmenený.

## 2. 12. 2026 – kandidát opráv šumu diagnostiky a Wi-Fi fallbacku

HealthEvents používa monotonic debounce90s pre sieť/peer/DNS/Tailscale,
obnovu60s, kritický backend/frontend/needs_operator zaznamená okamžite.
Komponenty potvrdzuje nezávisle, perzistentný posledný aktívny stav prežije
restart služby; zmeny sa zapisujú atomicky, neznáme/paused nie sú obnova.
Snapshot ostáva surový a watchdog Policy/obnovovacie prahy sa nemenia.
WiFi watcher numeric NMstav + LC_ALLC, bounded120s grace pre aktiváciu,
3neúspešnécykly predAP, retry zAP180s; zdravé kontroly nemenia NMprofil,
nevypisujú názvy sietí. Skutočný slabýsignál008/010 vyžaduje riešenie pokrytia.
Portál cached30s timedatectlNTPSynchronized; pred overeným časom nevytvára
stale-watchdog udalosti a UI označí vek neoverený. Schéma11 ostáva.
Testy kandidátov:213portal,184main-device,205testing-device, frontendbuild/lintOK.
Nočnémainvydanie je samostatný1.4.5 z80b6e55 BEZautoupdateinfra, deviceidentity
aDHWexperimentov; testing1.4.6-testing.5 zc26ddd1 zachováva všetky pilotovéfunkcie.
Izolované worktrees /tmp/sema-diagnostics-fix-lg0qeaja/{portal,main-device,testing-device};
metadata /tmp/sema-diagnostics-fix-paths.json. Zatiaľ žiadne vydanie/nasadenie.
Používateľ má otázku na súhlas s opravnýmmainpooverení (aleboibapríprava).
003/015odmietajúSSHkľúč, čaká sa ssh-copy-id na100.113.234.89 a100.126.213.9.
010kľúč fungoval, aleterazpriebežnetimeoutuje/slabáWiFi; nemeniťsiete naslepo.
Staréudalosti neboli potvrdené/mazané.

## 3. 12. 2026 – RAM pilot pripravovaný iba pre001

Izolovaná vetva feature/ram-pilot-20261202 v /tmp/sema-ram-pilot-20261202/device.
Novýram_store/ram_api, dual legacy export,120s emergency/300s batching,
rootdiagnostika+volatilejournal, zramwritebackoff, nočný preflight/checkpoint,
backup/rollback infra. Verzia1.4.7-testing.1; zákaznícky main sa nemení.
Koncepcia/limity a testy: docs/RAM_OPTIMIZATION.md. Zatiaľ nenasadené.

Prvý pokus o aktiváciu654fc50/testing.1 zastavil nginx parser kvôli neplatnému
syslogtagu sema-nginx. Rollback obnovil pôvodnú konfiguráciu, backend aj watchdog
zdravé, RAMflagneaktivovaný. Tag sema_nginx overenýreálnymnginx-t na001.
Oprava testing.2 zahŕňa opakovanie iba po overenom plnom rollbacku a výslovný
SQLite temp_store=MEMORY. Serverportála5d0d2f už beží (226testsserverOK),
DB11zachovaná; záloha backup-Opfxdwmi. 34RAMtestov prešlo priamo naARM001,
testovacíhttpxiba/tmp bez zásahu do venv. Pripraviť opakované testingnasadenie.

Aktivácia testing.2 už dokončila systémové zmeny, ale následná kontrola zistila
root-only /etc/sema vytvorené priUMask0077: backend preto korektne zostával na
legacy ukladaní. Testing.3 dopĺňa execute/traverse na adresári neprivátneho
príznaku a explicitný runuser-jan probe. Ostatné súbory ostávajú s pôvodnými
právami. Test inštalátora teraz beží aj priUMask0077. Jednorazová úzka oprava
je cez nový root bridge --repair-access; žiadne čerpadlové POST ani zmena účtov.


## 3. 12. 2026 – RAM pilot aktivovaný a overený

Sema-001 beží na 1.4.7-testing.3 (distribúcia 8cc99e6, zdroj 5b5e21b).
Portálová podpora a5d0d2f je nasadená, schéma DB zostáva 11. Main e4ca042
ani ostatné zariadenia sa nemenili. Konfigurácie, účty a pôvodná DB zachované.

Overené skutočné ACK, deduplikácia, núdzový SD spool v izolovanom teste a celý
riadený reboot. Čakajúce meranie zdroja 495a34a7-22cb-4a96-94b4-1c46c89b977a,
id 35 bolo po obnove v portáli presne raz. Nový boot
7ecf3b36-6a33-40ae-9b50-66aad42d2ee5, nový RAM zdroj
98505dd5-b9be-49d7-9c93-bf61a8c21616. Medzera meraní pri reštarte 106 sekúnd.
Fronty po ACK prázdne, bez strát a spill chyby; zram backing_dev=none.
Služby dashboard/watchdog/tmpfs aktívne. Záloha konfigurácie:
/var/lib/sema-ram-optimization/backup; súkromný dôkaz reštartu na jednotke:
/home/jan/sema-backups/ram-reboot-proof-20261203.json.

Krátke I/O merania nie sú dlhodobý benchmark životnosti SD. Vyhodnotiť
24–48 hodín a prvý skutočný nočný cyklus pred širším vydaním. RAM journal je
obmedzený; portál archivuje vybrané klasifikované varovania, nie celý surový log.
Tvrdý výpadok napájania môže stratiť ešte neodoslané/necheckpointnuté dáta.


## 3. 12. 2026 – nezávislé karty zariadení (iba lokálne)

Nové pripojenia /device/<id>/ bez prepínania session; dashboard basename/API/
cache scope podľa dokumentu. Backend overuje aktuálny účet a väzbu pri každej
požiadavke. Pôvodné rozhranie /device-pump/<id>/ zachované. Starý frontend na
novom prefixe bezpečne blokovaný409, lokálna koreňová cesta ostáva.
234 portal +241 device +5 Node testov; mock Chromium dve karty/reload/práva/
pumpa/local root OK. Žiadny push ani nasadenie. Podrobnosti docs/DEVICE_TABS.md.


## 3. 12. 2026 – autorizované rozšírenie testing001+002

Kandidát dashboard1.4.7-testing.4 a portál2026.12.03.2. Nové adresy pilot iba
001+002; ostatné jednotky zachovávajú legacy. Obe testing jednotky zálohované
a002 nastavený užívateľský kanáltesting (systémový channel súbor neexistuje).
RAM systémový režim výhradne001. Pripravené nové testing plány preobe,
bez automatického rozšírenia starých plánov.239portal+241device+5Node OK.
Nasadenie ešte treba dokončiť a zdokumentovať skutočné SHA.


## 3. 12. 2026 – testing001+002 dokončené, portál čaká na sudo krok

Obe jednotky živé na6bea67dfc1b27d5cee3e27008fe0b2d8972ba324 /1.4.7-testing.4.
Zdroj dashboard7cb27c7, portálový kandidát a48d2b6 pripravený na serveri:
/home/jan/sema-portal-deploy/a48d2b6/deploy.sh. Užívateľ dostal príkaz so sudo;
po DEPLOYMENT_OK treba overiť verejné pripnuté dokumenty/API/pumpu a ostatné
legacy zariadenia. Main e4ca042 bez zmeny. Zdrojové development/main nepushnuté.
002 má /home/jan/.config/sema/update-channel=testing, systémový súbor nie je.
Zálohy001 before-device-tabs-20261203-071501 a002 ...-071509 pod
/home/jan/sema-backups. Env, účty, nastavenia a integrity DB overené po update.
RAMtrue iba001,002 RAMfalse. Služby/backend/watchdog/update/recovery timery OK.
239 portal testov lokálne (aj cross-repo), server239 s1skip voliteľného
cross-repo testu;241device+5Node a buildy OK. Chromium po finálnom builde:
2karty/reload/API/storage/pumpa/role/localroot OK, bezJSchýb.
