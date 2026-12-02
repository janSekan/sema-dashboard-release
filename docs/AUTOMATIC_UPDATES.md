# Aktuálne upresnenie – 2. 12. 2026

Kandidát oddelenej skúšky001 je pripravený; ešte nie je aktivovaný.
Portál má samostatný plán `/automatic-updates/testing/approve` a
`/automatic-updates/testing/stage`, iba Superadmin; recipient iba001/testing.
Main plán zostáva predvolene vypnutý a nemení sa. Toto infra vydanie potrebuje
iba schema10→11 (device_update_reports), bez retencie; lokálna budúca retencia
je schema12. Nočný aj automatický updater po registrácii klienta rešpektuje plán
v oboch kanáloch. Manuálny servis používa --manual. Historický návrh nižšie
popisuje aj neskoršie rozšírenie na main a retenciu, nie obsah tejto skúšky.

# Riadené automatické aktualizácie

Stav 23.11.2026: **lokálne pripravené, nevydané a nenasadené**. Existujúce
produkčné zariadenia pokračujú doterajším spôsobom. Portálový plán je
predvolene nepripravený/pozastavený. Nezapol sa nový timer na žiadnom RPi.

## Používanie po budúcom nasadení

Nová stránka Aktualizácie je iba pre Superadmina. Changelog má samostatnú
stránku História zmien; tiež iba pre Superadmina, podľa výslovnej voľby používateľa.
Admin/Supervízor/zákazník tieto stránky ani API nemôžu používať.

1. Vydanie najprv publikovať do testing a skutočne overiť na sema-001.
2. Portál pri príprave plánu overí konkrétny SHA z testing, čerstvú zhodnú
   verziu a hlásenie funkčnej recovery ochrany z001. Staré/neúplné údaje
   schválenie zablokujú. Superadmin schválením potvrdzuje aj funkčné testy,
   ktoré samotné HTTP kontroly nedokážu nahradiť.
3. Pripravený plán ešte neinštaluje. Zoznam vhodných nainštalovaných main
   jednotiek s novým klientom/ochranou sa zmrazí a stabilne zoradí.
4. Spustiť pilot (jedna jednotka), následne ručne10%,50%,100%. Každá etapa
   musí bežať aspoň15min a predchádzajúce jednotky musia čerstvo potvrdiť
   zdravú cieľovú verziu aj cez heartbeat. Samotné kliknutie dopredu nestačí.
5. Zlyhanie kandidáta/návrat/strata ochrany v aktívnej skupine zastaví ďalšie
   vydávanie povolení. Bežiace alebo už prijaté povolenia nemožno okamžite
   odvolať: klient má krátku platnosť, kontrolu zdravia a rollback.
   Po chybe nie je dostupné tiché Pokračovať; treba vyriešiť príčinu a nové
   schválenie. Rovnaký zlý SHA má navyše lokálnu karanténu.
6. Až po overenom rozšírení publikovať presný kandidátsky SHA z testing do
   main cez existujúci promote_release. Portál sám nemá GitHub write kľúč
   a nič nepushuje. Po schválení teda main nemusí hneď obsahovať kandidáta:
   klienti sťahujú výhradne schválený nemenný commit, nie hlavu vetvy.

Nové/offline/nepripravené jednotky sa samy nepridávajú do rozbehnutej skupiny.
Ich neskoršia aktivácia dostane až finálny overený main. Širšia automatika
nemôže riadiť starý klient, ktorý ju ešte nepodporuje; preto main pri
postupnom uvoľňovaní nesmie byť povýšený predčasne. Prvé zavedenie novej
infraštruktúry musí byť zvlášť overené na001.

## Jednotka a ochrany

- User jan systemd oneshot `sema-automatic-update.service` a timer približne
  každých5min + náhodný posun do60s, od5min po štarte. Nie trvalý Python daemon.
- Nové unit súbory sa v budúcom release inštalujú s recovery guardom cez
  existujúci root bridge. Ručne disabled timer sa znovu nezapína.
- Klient používa identitu/token z existujúceho .env bez jeho prepisovania.
  Voliteľný súkromný ~/.config/sema/automatic-updates.json obsahuje iba
  enabled a portal_url (HTTPS root URL, predvolene https://portal.semaeco.sk).
- Overuje tokenovo chránené /api/device-updates/check. Plán je viazaný na
  device_id, kanál, konkrétny SHA a krátku platnosť. Redirecty sú zakázané.
  Neplatná identita, TLS, autentifikácia a4xx nevyužijú staré povolenie.
- Okná sú v Europe/Bratislava vrátane letného času, predvolene02–05.
  Rovnaká hodina začiatku/konca znamená celý deň; podporované aj cez polnoc.
- Viditeľný prihlásený frontend posiela minútový activity ping a pri udalostiach
  najviac raz30s. Stav je iba v /run/sema-automatic-updates, bez zápisov na SD. Aktualizácia
  čaká najmenej10min od poslednej viditeľnej aktivity. Neustále otvorený
  kiosk preto automatiku môže odkladať trvalo; explicitný servis ostáva možný.
  HA telemetria/heartbeat neoznačujú ľudskú aktivitu.
- Update engine znovu overí čas/aktivitu pod spoločným Git zámkom tesne pred
  zastavením aplikácie. Existujúci flock zdieľajú nočný, automatický, ručný
  update aj recovery. Pred automatickým resetom sa overí presný stiahnutý
  SHA aj predkovstvo, aby nevznikol neúmyselný downgrade.
- Štandardná DB/env záloha a API/HTML/JS kontroly ostávajú. Rollback mení
  kód, nezahodí nové údaje. Recovery kópia je root-owned mimo checkoutu.
- Sieť/Git fetch chyba: rastúce odstupy5,10,20,40min atď., najviac5 pokusov
  rovnakého SHA. Stav sa zapisuje iba pri pokuse/výsledku; nie pri každom
  zdravom poll. Po oprave siete možno ako jan použiť
  `python3 /home/jan/sema/scripts/auto_update.py --reset-network-retries`.
  Toto neodstráni karanténu chybných verzií.
- Krátka cache schválenia je iba v RAM a platí najviac30min. Pri výpadku
  portálu sa neinštaluje ľubovoľná nová hlava main. Po expirácii zariadenie
  ostane na existujúcej verzii; po boote bez cache tiež čaká na portál.
- Existujúci nočný spúšťač zostáva. Na zapojenom main zariadení používa ten
  istý plán/cache a ochrany, nie obídenie etáp cez najnovší GitHub main.
  Testing servis ostáva dostupný na manuálne overovanie nových kandidátov.
- Výslovný servisný update admina používa novú unit sema-update-manual.service
  s --manual, spoločným zámkom/zálohou/rollbackom, ale obíde čas/etapy.
  Pri starom zariadení ostáva pôvodná unit. Ručné zásahy preto robiť vedome;
  počas rollout najprv pozastaviť plán, aby sa manuálna verzia neprepisovala.
  Servisný restart/reboot sa odmietne, ak práve drží update flock automatika.

Denný zdravý poll zapisuje iba do RAM na zariadení. Malé stavové reporty sa
ukladajú na SSD portálu, nie do microSD telemetrie. Pri300 jednotkách ide
približne o1 základnú požiadavku/s v priemere; ďalšie potvrdenia sú obmedzené
intervalom a nevyvolávajú GitHub lookup z každého heartbeat.

## Nasadenie neskôr – nutné poradie

1. Opraviť potvrdené práva1.4.3 na008 a preveriť ochranu. Pozri incident nižšie.
2. Čerstvá konzistentná DB záloha; lokálna migrácia portálu10→12 je prídavná
   (11 zálohy/retencia a12 reporty aktualizácií). Pred reálnou migráciou overiť
   jej kópiu a zachovanie údajov. Žiadna živá migrácia v tejto etape.
3. Nasadiť portálové API a privátne UI. Do nginx SPA ciest pridať /updates
   a/changelog vrátane priamych URL, zachovať no-store. Plán nechať vypnutý.
4. Až potom vydať dashboard infraštruktúru do testing a na001 (nové .env sa
   nekopíruje), overiť root guard, permissions, systemd jednotky, fyzický boot,
   nečinnosť/aktivitu, manual a nočný update. Samotný lokálny test nie je
   potvrdenie zdravého fyzického RPi.
5. Až po samostatnom schválení infraštruktúrneho release zaviesť klienta na
   main jednotky. Staré jednotky bez klienta neposlúchajú portálové etapy.
   Potom možno ďalšie funkčné vydanie uvoľňovať postupne podľa postupu vyššie.
6. Overiť výpadok portálu/GitHub, cached approval, prerušený proces a rollback
   so záložným SSH prístupom. Nevyvolávať poruchy na zákazníckom čerpadle.

## Potvrdený problém1.4.3

Read-only kontrola23.11.2026 na008: verzia1.4.3, DERP sonda opravená, ale
/usr/local/lib/sema-update má root:root0700. Root inštalátor mal umask0077,
preto mkdir(mode0755) skončil0700. Recovery timer bol active, ale jeho
User=jan nedokázal čítať kód a service končila Permission denied/status2.
Aj samotný updater skončil local_io_error pred mutáciou aplikácie.
Dashboard fungoval. Nemožno tvrdiť, že aktívny timer znamenal funkčnú ochranu.

Lokálne opravené: explicitný chmod0755 iba adresára s kódom, súbory0644,
zachovanie private700/600 pre zálohy/stav, bezpečné spracovanie nečitateľného
starého adresára. Regresný test používa reálny umask0077. Na už zasiahnutom
1.4.3 môže byť potrebný jednorazový root chmod pred tým, než starý updater
vôbec dokáže stiahnuť novú opravu. Používateľ dostal presný samostatný príkaz;
aktuálne potvrdenie nápravy uvádza PROJECT_STATUS.md, nie tento návrh.

## Overovanie

Testy iba dočasné Git/SQLite a mock siete/systemd; bez pumpových príkazov.
Portal API kontroluje roly aj na backende, optimistické revízie, postup etáp,
čas pozorovania, viazanosť tokenu a automatické zastavenie. Device testuje
pinned SHA pri novšom main, zákaz downgradu, poslednú kontrolu aktivity,
retry limit, cache/expiry/denial a opravu práv pri restriktívnom umask.
Živá nová automatika ani fyzický boot sa zatiaľ neoverovali.

Posledné overenie tejto etapy:217 portálových testov bez skip,210 device
testov v izolovanej kópii bez .env/DB, oba frontend buildy, celý portal lint
a cielený dashboard lint App.jsx/api.js, Python/Bash syntax a diff check
prešli. Dashboard má pôvodné CSS @property upozornenie. Nový produkčný
release sa nevytvoril; browser/živý001/boot zostávajú na overenie.

Pri zostavovaní budúceho release nepoužiť celý rozpracovaný checkout naslepo:
obsahuje aj samostatné HA/retencia/hardvér zmeny. Vychádzať z overenej
produkčnej source vetvy a zahrnúť iba schválené zmeny, ako pri1.4.3.

RAM stav po fyzickom teste001 používa /run/sema-automatic-updates (tmpfs,
0700jan, vytvorenie cez root tmpfiles); /dev/shm bol nevhodný, pretože
logind RemoveIPC ho po SSH odhlásení vymazával.
