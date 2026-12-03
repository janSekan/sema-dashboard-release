# Sema-002 – testing od 3. 12. 2026

Na výslovný pokyn používateľa trvalo prepnuté zmain na testing. Spolu so
sema-001 tvoria testovaciu dvojicu. SSHjan@100.72.157.20. Kanál je mimoGit:
/home/jan/.config/sema/update-channel (testing), systémový súbor neexistuje.
Nainštalované1.4.7-testing.4 /6bea67dfc1b27d5cee3e27008fe0b2d8972ba324.
Súkromná SQLite/env/config záloha:
/home/jan/sema-backups/before-device-tabs-20261203-071509.
Účty/env/nastavenia aDBquick_check overené. Backend/watchdog/recovery aoba
update timery active. RAM experiment zostáva iba001;002 ukladá pôvodne.

Nové testing vydania sú určené pre001 aj002. Na portáli nové schválené test
plány obsahujú obidve; staré001-only plány sa nerozširujú bezschválenia.
Ručný update používa scripts/update.sh --manual a cieľtesting, nie main.
Distribučný main e4ca042 ostal nezmenený.
