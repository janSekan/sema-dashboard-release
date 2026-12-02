# Diagnostické udalosti 1.4.2 – 21. 11. 2026

Nadväzuje na overený testing 1.4.1, pridáva iba lokálny event spool, RAM snapshot,
read-only backend export do existujúceho heartbeat pre token+superadmin,
helper v root inštalátore a príslušné testy. Existujúci režim zachovaný, nové
inštalácie začínajú observe. Žiadne rozpracované DHCP/3B zmeny ani zmena
nastavení čerpadla. Najprv testing/sema-001 a živé overenie s portálom schémy 10.


## Produkčné vydanie watchdogu a diagnostiky 1.4.2 – 21. 11. 2026

Izolovaný zdroj release/watchdog-1.4.2 fc07571, release
`a43e02f270582e7358851e0bc5486be4a0962336`. 142 plných testov device kandidáta,
Bash syntax/systemd verify, frontend build úspešné. Zdroj vychádza z 1.4.1,
bez nesúvisiacich rozpracovaných DHCP/3B alebo hardvérových zmien.

Pred update 001 konzistentná DB aj .env záloha:
`/home/jan/sema-backups/before-watchdog-142-20261121T201406Z`. DB integrity ok,
po update env hash zhodný a DB quick_check ok. Aktualizácia cez nový updater
vykonala root job, výsledok DEVICE_WATCHDOG_OK mode=recover; vlastná root
záloha /var/backups/sema-device-watchdog-FatMJtgp. Nový health spool root:jan
0640/priečinok 0750 a RAM status čitateľné backendom. Opakovaný update hlásil
skip_current, watchdog PID 11629 zachovaný/NRestarts=0. Po skončení update
paused=false, sondy zdravé, backend/HTML 200, RPi uptime zachovaný.

Živý produkčný portál b04163b/schéma 10 prijal UUID/cursor a čerstvý snapshot
001 cez existujúci heartbeat. Priamy device report obsahuje watchdog iba pre
superadmin proxy rolu, nie admin/supervisor. Záznamy sa nefabrikovali ani
nepotvrdzovali. Skutočné prerušenie siete/čerpadla sa nevyvolávalo.

Na používateľský pokyn „všetko nasadiť“ bol po overení presný testing SHA
bez rebuild povýšený do main; oba sú na a43e02f. Nové inštalácie observe,
existujúci režim zachovaný. Staršie updatery môžu vyžadovať dva behy; nové
bootstrap/DHCP/3B zmeny neboli publikované. Zákaznícke jednotky bez manuálneho
zásahu, aktualizujú sa bežne. Fyzická prvá inštalácia ďalšej jednotky a nočný
boot ešte neoverené. Zdrojové vetvy sa do cloudu nepushovali.
