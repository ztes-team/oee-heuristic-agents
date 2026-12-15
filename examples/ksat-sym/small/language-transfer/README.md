# Izgradnja rečnika za opis particija iz anonimnih klauzula

ZTES je na svakom od četiri izvorna ulaza izveo isti rečnik od dve izvršive definicije. Zatim je iz tog rečnika i izvornih klauzula izveo šemu. Svaki izvor prenet je na druga tri ulaza. Na svih 12 usmerenih parova nativni rešavač prvi put je upotrebio simetriju kao razlog za propagaciju ili konflikt. Osam prenosa povezuje različite veličine. Dvanaest parova predstavljaju ponovljene upotrebe na četiri formule.

## Šta je izvedeno iz podataka

Osnovni podatak je pojavljivanje promenljive u klauzuli sa pozitivnim ili negativnim znakom. Svaki od 40 kandidata bio je izraz nad tim pojavljivanjima. Kriterijum proverava da li izraz na skupu promenljivih daje relaciju ekvivalencije sa bar dve klase, od kojih je bar jedna višeelementna. Na svakom izvoru deset izraza zadovoljilo je taj uslov i dalo dve različite particije. Za svaku je zadržana prva definicija prema unapred utvrđenom redosledu.

- Prva definicija povezuje dve promenljive ako se pozitivno javljaju u istoj klauzuli. U zapisu je to putanja `[+1,+1]` od promenljive, preko klauzule, do promenljive.
- Druga definicija koristi negativna pojavljivanja u istoj klauzuli, putanju `[-1,-1]`.

Naknadno izvedena šema navodi da pozitivne klauzule zahvataju cele blokove prve particije, negativne sve parove unutar blokova druge, a svaki blok prve i svaki blok druge imaju jednu zajedničku promenljivu. Definicije i šema imaju zasebne događaje i adrese prihvatanja u ZTES-u. Cilj prima ova dva opisa i njihove adrese, sam izvodi konkretne blokove i proverava permutacije na svim ciljnim klauzulama. U ciljnoj biblioteci nema rutine za ponovno učenje.

Autori su znali prethodne rezultate na ovim formulama. Programske operacije metajezika, budžet od 40 izraza, kriterijum ekvivalencije, način uklanjanja duplikata, operacije za izvođenje šeme i postupak predlaganja zamena bili su zadati. Izvedeni rečnik je izbor izvršivih definicija sa značenjem na novom ulazu. Kako odabrati ili izgraditi same primitive i kriterijum, i da li je izabrani rečnik jedinstven izvan ovih ulaza, ostaje otvoreno.

## Koliko je koštao rečnik

Jedinica je izvršena instrukcija CPython-a 3.12.16. U koloni otkrivanja ulaze potraga, provera i upis rečnika u zapisu. Kontrola kroz poseban ulazni događaj dobija identičan rečnik sa istog izvora i takođe plaća njegovu proveru i upis. Cena pribavljanja tog unapred datog rečnika izostavljena je po definiciji kontrole. Obe grane potom izvode šemu, primenjuju je i pokreću rešavač.

| Izvor | Otkrivanje, provera i upis rečnika | Prijem, provera i upis datog rečnika | Razlika na koraku rečnika | Izvođenje, provera i upis šeme u grani sa otkrivanjem |
|---|---:|---:|---:|---:|
| PHP(4,3), seme 1 | 52.009 | 9.475 | 42.534 | 28.448 |
| PHP(4,3), seme 2 | 52.009 | 9.475 | 42.534 | 28.448 |
| PHP(5,4), seme 1 | 86.933 | 15.729 | 71.204 | 49.729 |
| PHP(5,4), seme 2 | 86.933 | 15.729 | 71.204 | 49.729 |

Priprema novog izvornog ZTES sistema koštala je 3.543.630 instrukcija u grani sa otkrivanjem i 3.099.783 u kontroli. Priprema novog ciljnog sistema koštala je 2.497.459 instrukcija. Ovi iznosi obuhvataju sastavljanje izvršne biblioteke, inicijalizaciju i upis specifikacija. Razlike u pripremi odvojene su od razlike između nalaženja i prijema rečnika.

## Od izvorne formule do stvarne upotrebe na ciljnoj formuli

Od otkrivanja na izvoru do prve stvarne upotrebe na cilju utrošeno je **210.939–446.364 instrukcije** sa već postavljenim specifikacijama, odnosno **6.252.028–6.487.453 instrukcije** kada se uključi priprema oba nova sistema. U uparenoj kontroli sa datim rečnikom ušteda posle pripreme bila je tačno 42.534 ili 71.204 instrukcije po paru, u zavisnosti od veličine izvora.

Po paru naplaćeni su celo izvorno učenje i izvoz, ciljna primena, provere svih permutacija i rad rešavača kroz prvi događaj koji kao razlog navodi sliku naučene klauzule. Kada su sistemi već pripremljeni, odbijene su samo zasebno izmerene pripreme izvora i cilja. Naknadni replay, nezavisna provera završnog dokaza, čitanje datoteka sa ulazima i zapisivanje rezultata izvan su obračuna. Brojač instrukcija ne meri svaku pojedinačnu operaciju unutar izvornih C funkcija.

| Izvor → cilj | Otkrivanje, uz pripremljene sisteme | Kontrola, uz pripremljene sisteme | Otkrivanje, sa obe pripreme | Kontrola, sa obe pripreme | Događaj prve upotrebe |
|---|---:|---:|---:|---:|---:|
| [h3-s1 → h3-s2](results/discover/h3-s1_to_h3-s2.json) | 210.939 | 168.405 | 6.252.028 | 5.765.647 | 27 |
| [h3-s1 → h4-s1](results/discover/h3-s1_to_h4-s1.json) | 382.585 | 340.051 | 6.423.674 | 5.937.293 | 33 |
| [h3-s1 → h4-s2](results/discover/h3-s1_to_h4-s2.json) | 388.981 | 346.447 | 6.430.070 | 5.943.689 | 30 |
| [h3-s2 → h3-s1](results/discover/h3-s2_to_h3-s1.json) | 229.289 | 186.755 | 6.270.378 | 5.783.997 | 36 |
| [h3-s2 → h4-s1](results/discover/h3-s2_to_h4-s1.json) | 382.585 | 340.051 | 6.423.674 | 5.937.293 | 33 |
| [h3-s2 → h4-s2](results/discover/h3-s2_to_h4-s2.json) | 388.981 | 346.447 | 6.430.070 | 5.943.689 | 30 |
| [h4-s1 → h3-s1](results/discover/h4-s1_to_h3-s1.json) | 286.672 | 215.468 | 6.327.761 | 5.812.710 | 36 |
| [h4-s1 → h3-s2](results/discover/h4-s1_to_h3-s2.json) | 268.322 | 197.118 | 6.309.411 | 5.794.360 | 27 |
| [h4-s1 → h4-s2](results/discover/h4-s1_to_h4-s2.json) | 446.364 | 375.160 | 6.487.453 | 5.972.402 | 30 |
| [h4-s2 → h3-s1](results/discover/h4-s2_to_h3-s1.json) | 286.672 | 215.468 | 6.327.761 | 5.812.710 | 36 |
| [h4-s2 → h3-s2](results/discover/h4-s2_to_h3-s2.json) | 268.322 | 197.118 | 6.309.411 | 5.794.360 | 27 |
| [h4-s2 → h4-s1](results/discover/h4-s2_to_h4-s1.json) | 439.968 | 368.764 | 6.481.057 | 5.966.006 | 33 |

Oznaka h3 predstavlja PHP(4,3), a h4 PHP(5,4). Sufiks s1 ili s2 označava preimenovanje. Za pregled samo jednom naplaćenog izvornog učenja preko tri odvojena cilja koristi se sledeći zbir. Svaki cilj ima svoju inicijalizaciju.

| Izvor | Jedno učenje + tri cilja, već pripremljeni | Jedno učenje + tri cilja, sa pripremama |
|---|---:|---:|
| PHP(4,3), seme 1 | 814.841 | 11.850.848 |
| PHP(4,3), seme 2 | 833.191 | 11.869.198 |
| PHP(5,4), seme 1 | 718.928 | 11.754.935 |
| PHP(5,4), seme 2 | 712.532 | 11.748.539 |

## Šta potvrđuju zapisi

U svakom od 12 parova obe grane su isporučile iste permutacije istim redom, a rešavač je proizveo isti potpuni sled događaja kao u prethodnom ogledu sa unapred zadatim jezikom particija. Na tri od četiri različita cilja izostavljanje samo prve upotrebljene slike na istoj dodeli menja vrstu sledećeg poteza ili propagirani literal. Na preostalom cilju konflikt ostaje, uz drugu već falsifikovanu klauzulu. Za svaki prenos prva upotrebljena slika pripada nezavisno proverenom dokazu prazne klauzule.

Kada izostavimo ceo rečnik, jednu od dve definicije na koju se zamrznuta šema poziva, ili samu šemu, instanciranje na ovim ciljevima daje nula mapa. Nakon brisanja jedne negativne binarne klauzule iz cilja izvorni opis takođe daje nula mapa. Ta kontrola govori o primenljivosti zabeležene šeme. Zasebni veštački primeri pokazuju da iz istog skupa operacija može nastati i četvorokoračna relacija, unija identiteta i putanje sa različitim znacima, ili nijedan prihvatljiv izraz.

S1 ontologije izvode rečnik i šemu na izvoru i konstruišu mape na cilju. Nativni CDCL prihvata mape, generiše rezolucioni dokaz i donosi potez. Naknadni puni ZTES replay ponovo izvodi kandidatne događaje i proverava njihove uslove do prve upotrebe. Provereni su poreklo oba preneta opisa i potpuni nativni dokaz.

## Materijal i reprodukcija

- [Protokol](PROTOCOL.md), [zamrznuti programi i ulazi](freeze.json) i [relacioni metajezik](meta_rules.py)
- [Svi troškovi po fazama, kontrole i upareni ishodi](results/summary.json) i [provera ponovljivosti](reproduction.json)
- [Prethodni ogled sa unapred zadatim jezikom](../schema-transfer/README.md)

Dve kompletne serije u novim procesima dale su svih 113 rezultatskih datoteka identičnih do poslednjeg bajta.

Koristiti CPython 3.12 sa uključenim proverama i odgovarajući ZTES iz `vendor/ztes-pinned` u lokalnoj arhivi `ksat-sym-mali-ogled.zip`. Oba ogleda iz repozitorijuma treba da budu u svojim izvornim direktorijumima. Sledeće naredbe pokrenuti iz direktorijuma ovog ogleda. Zameniti putanju do raspakovanog ZTES-a; izlazni direktorijum mora biti nov.

```powershell
$env:PYTHONPATH = (Resolve-Path 'PUTANJA/vendor/ztes-pinned').Path
$env:PYTHONHASHSEED = '0'
python -B run_study.py run --out ponavljanje
python -B run_study.py audit --out ponavljanje
```
