# RAM telemetria a núdzová SD zásoba – pilot sema-001

Stav 3. 12. 2026: nasadené a overené iba na testing/sema-001, verzia 1.4.7-testing.3 (8cc99e6). Main zostáva 1.4.5 (e4ca042).

## Správanie

Účty, app_settings, .env, SSH, Wi-Fi a Tailscale zostávajú perzistentné.
Existujúce data.db a jej source ID sa nepresúvajú a stará história sa nemaže.
Nové merania/udalosti sú v samostatnej SQLite na tmpfs `/run/sema_ram`.
Táto pamäť prežije reštart backendu; pri celom boote sa obnoví len potvrdená
núdzová zásoba z SD, nové dáta dostanú nový UUID pri zachovaní starých zdrojov.

Portál pre001 používa tokenový POST `/device-api/sync/exchange` namiesto GET
statusu, každých15s. V jednej odpovedi sú aktuálne statusy a najviac64RAM
záznamov/64KiB. ACK sa vracia až po durabilnom uložení všetkých streamov
v danej odpovedi. Opakovanie sa deduplikuje. Staršie jednotky používajú pôvodný
protokol; staršia aplikácia001 po404/405 ostane na GET. Lokálne API vyžaduje
pôvodný proxy token aj na LAN a nové endpoiny neposielajú žiadne riadiace
príkazy čerpadlu. Ručné Stiahnuť dáta doťahuje RAM aj pôvodnú diskovú históriu.

Bez potvrdeného pokroku120s sa nepotvrdené záznamy zapíšu na SD.
Ďalší bežný núdzový zápis najviac po300s; kritické udalosti počas výpadku
môžu zápis vyvolať skôr. Ide o inkrementálnu SQLite transakciu, nie kopírovanie
celej DB. Zásoba sa zmenšuje iba po potvrdení portálu, prázdna sa odstráni.
Poškodená zásoba sa nesmie automaticky zmazať. Zlyhanie zápisu nevracia už
commitnuté RAM záznamy do buffera zberača, teda nevytvára ich duplicity.

## Pamäť a logy

- Vlastný tmpfs má maximum24MiB, noexec/nodev/nosuid.
- Telemetrická DB maximum12MiB vrátane indexov/metadát; konzervatívny limit
  serializovaných payloadov je polovica, aby bola rezerva pre SQLite.
- Diagnostická DB maximum3MiB. Má rovnaký emergency spill protokol,
  číta ju iba tokenový backend; root záznamy potvrdzuje cez ohraničený RAM ACK súbor.
- Journal je volatile s limitom8MiB, bežné Uvicorn/nginx access logy vypnuté.
  Nginx varovania idú do syslog/journalu, nie do nového neobmedzeného RAM súboru.
- Na portál sa prenášajú klasifikované bezpečné varovania (úložisko, OOM,
  napájanie, služba, odložený reboot), NIE ľubovoľný raw text systémového logu.
  Celý bounded journal zostáva v RAM a zmizne pri boote; root helper exportuje
  počty/kódy bez env, URL credentialov alebo textov hesiel.
- RPi swap má na001 hybridný zram+file writeback! Pilot maskuje service/timer
  writebacku ihneď a na ďalší boot nastavuje čisté Mechanism=zram. Nevypína swap.
  Starý priradený backing_dev zostáva do rebootu; jeho pravidelný zápis je zastavený.
- /tmp a /run sú na001 overené ako tmpfs. Ostatné OS zápisy (nastavenia, balíky,
  aktualizačný rollback, časové súbory) nie sú týmto riešením odstránené.

Pri plnej RAM sa vyradia najstaršie menej dôležité záznamy, kritické majú
prednosť. Po vyčerpaní celej rezervy možno stratiť aj kritické udalosti;
počítadlá a explicitné gap udalosti sa odovzdajú portálu. Žiadne falošné nuly
ani vymyslené merania. Neobvykle veľký raw XML payload sa výslovne označí
ako vynechaný, zachovajú sa normalizované teploty/stavy. Bežné payloady sa nemenia.

## Nočný a iný reštart

Inštalátor rozpozná presne jeden známy02:00reboot (cron.d, /etc/crontab alebo
rootcrontab), zálohuje ho a zachová všetky ostatné úlohy. Pri neznámom rozvrhu
sa zastaví pred zmenami. O01:59 sa vyvolá flush, aby mal portál čas stiahnuť dáta.
O02:00 wrapper pod aktualizačným zámkom zastaví zberač, vynúti posledný checkpoint
telemetrie/diagnostiky a až potom požiada systemd o reboot. Pri chybe checkpointu
reboot odloží a pokúsi sa znovu spustiť dashboard. Žiadny nekonečný blok na portál.

ExecStopPost na backend/watchdog službe chráni aj servisný reštart, update a
bežný systemctl reboot. Núdzové vypnutie napájania/hard lock môže stratiť RAM
od posledného SD checkpointu; nijaký čisto softvérový hook to nezaručí vyriešiť.
Ak úložisko checkpoint nezvládne, nereprezentovať zásobu ako bezpečne uloženú.

## Nasadenie a návrat

Najprv kompatibilný portál, potom testingrelease na001 bez aktívneho RAM režimu,
po zálohe `/scripts/ram-optimization/rollout.py --check` a výslovná aktivácia
`rollout.py` na001. Root bridge materializuje iba kód z presného Git SHA.
Config obsahuje pilot001; žiadny main release ani002 sa neaktivujú.

Root konfigurácie sa zálohujú pod `/var/lib/sema-ram-optimization/backup`.
Služba `sema-ram-rollback.service` zastaví služby, checkpointne čakajúce dáta a
obnoví pôvodné logovanie/cron/drop-iny. Pending RAM/SD dáta nezmaže. Pred návratom
k aplikácii bez RAM protokolu vykonať tento krok; čakajúca nová história zostane
na SD pre neskoršie doťahanie novým protokolom. Kernelový swap režim sa úplne
vráti až po ďalšom boote. Po rollbacku nepoužiť installer naslepo opakovane –
pôvodný záložný manifest sa úmyselne neprepisuje.

## Overenie pred vydaním

Hermetické testy RAM kvóty, offline120s, checkpoint300s, kritických udalostí,
plnej/chybnej SD, stratenej ACK a jej zachovania cez reboot, duplikátov,
oddelenia účtov/nastavení, stop hooku, cron plánovania a rollbacku root konfigurácií.
Portál má cross-repo test reálneho ASGI API + RAM SQLite + portálovej SQLite.
300jednotiek je simulácia bounded transportu, nie dôkaz kapacity produkcie.
Na001 následne overiť skutočné ACK, legacydata, núdzový spool v izolovanom
RAM sandboxe, opakovaný štart/riadený reboot a reálnu pamäť/zápisy.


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
