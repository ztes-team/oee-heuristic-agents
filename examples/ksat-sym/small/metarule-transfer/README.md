# Iz klauzula do gramatike i kriterijuma za prihvatanje particije

ZTES je na svakoj od četiri anonimne formule izveo istu malu gramatiku relacionih izraza i isti operativni kriterijum. Kada su ta dva objekta, rečnik i šema preneti na tri preostale formule, rešavač je zaista upotrebio simetriju u svih 12 usmerenih parova, od kojih osam prelazi između veličina. Naučeni kriterijum je na nezavisnim relacijama prihvatao i relacije koje nisu ekvivalencije. Uspeh u rešavanju i identifikacija matematičkog pojma imaju različite ishode.

## Šta je bilo dato i šta je naučeno

Zadati su operacije nad pozitivnim i negativnim pojavljivanjima promenljivih u klauzulama, mehanizam pretrage i uopštavanja oblika izraza, 11 mogućih svojstava binarne relacije i cilj da se iz redova relacije rekonstruišu opažene porodice klauzula iste veličine. U toj proveri redovi mogu da se preklapaju, a red dodeljen promenljivoj ne mora sadržati tu promenljivu. Učenje ne koristi oznake ispravne particije, imena golubova i pregrada ili informacije sa ciljnih ulaza. Autori su poznavali porodicu formula i prethodne oglede.

Na svakom izvoru od 41 početnog izraza deset je ispunilo uslov rekonstrukcije i opisalo dve različite relacije. Njihovi oblici dali su pravilo sa jednim parametrom za znak. Dva koraka vode od promenljive preko klauzule do promenljive sa istim znakom. Pošto prva kompozicija nije menjala relaciju, sistem je usvojio produkciju koja dozvoljava jedno, dva ili tri ponavljanja tog puta. Produkcija daje šest izraza, uključujući dve putanje od šest koraka izvan početne pretrage. Na ovim formulama svih šest izraza opisuju iste dve particije. Naučeno je jedno generativno pravilo u zadatom formalizmu; njegove operacije i ograničenje dubine ostaju zadati. Nezavisni sintetički primeri proveravaju nastanak drugačije gramatike ili izostanak gramatike.

Za učenje kriterijuma sistem je isprobao 231 konjunkciju do tri elementarna svojstva. Oznaka za svaki izvorni probni primer dolazi iz rekonstrukcije klauzula. Sva četiri izvora izabrala su ista dva uslova: bar jedan red sadrži više od jednog, ali manje od svih elemenata, a svaka dva reda sa zajedničkim elementom su jednaka. Relacija je predstavljena redovima, pri čemu red i navodi elemente sa kojima je element i u relaciji. Na svakom izvoru bilo je 15 različitih proba za učenje. Izabrani kriterijum je tačno klasifikovao 12 od 15 prema rekonstrukciji na prvom manjem izvoru i 11 od 15 na ostala tri.

## Provera značenja kriterijuma

Nezavisna provera nabraja sve binarne relacije na označenim skupovima do četiri elementa. Referentne pozitivne primere proizvodi nabrajanjem svih particija, izostavljajući podelu na pojedinačne elemente i podelu sa samo jednim blokom. Referentna definicija i ovi podaci nisu korišćeni pri učenju.

| Elemenata | Tačno prihvaćene | Pogrešno prihvaćene | Pogrešno odbijene | Tačno odbijene |
|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 0 | 2 |
| 2 | 0 | 0 | 0 | 16 |
| 3 | 3 | 54 | 0 | 455 |
| 4 | 13 | 1.447 | 0 | 64.076 |

Od 66.066 relacija naučeni kriterijum prihvatio je svih 16 pravih netrivijalnih ekvivalencija i dodatnih 1.501 drugih relacija. To je provera na konačnom opsegu.

Na primer, uzmimo validnu particiju sa blokovima {1,2} i {3,4}. Njena četiri reda su {1,2}, {1,2}, {3,4}, {3,4}. Ciklički pomak daje redove {1,2}, {3,4}, {3,4}, {1,2}. Redovi još pokrivaju sve promenljive i rekonstruišu iste klauzule, ali 2 i 4 više nisu u sopstvenim redovima. Naučeni kriterijum prihvata obe relacije. Ovaj par pokazuje zašto izabrani cilj učenja sam ne određuje matematičku ekvivalenciju.

Relacija i porodica blokova dobijena čitanjem njenih redova imaju različit uslov ispravnosti. U ovoj proveri samo naučeni predikat ocenjuje redove. Kada se naknadno doda zasebna, unapred zadata provera da je svaka promenljiva pokrivena, različiti neprazni redovi postaju pravi blokovi particije: po naučenom uslovu su disjunktni, a njihovim spajanjem dobija se ceo domen. To ne garantuje da je svaki red ispravno vezan za svoju promenljivu. Na gornjem primeru skup blokova je očuvan, a ekvivalencija na indeksiranim redovima narušena.

Na četiri stvarna cilja svaki od šest izraza generisanih prenetom gramatikom već daje netrivijalnu ekvivalenciju i kriterijum prihvata sve. Na tom skupu kandidata njegovi odgovori podudaraju se sa bezuslovnim prihvatanjem. Uslovi za upotrebu u šemi i završna provera svake permutacije na celom ulazu i dalje važe.

## Trošak učenja gramatike i kriterijuma

Jedinica je izvršena instrukcija CPython-a 3.12.16. U glavnoj grani oba objekta su izgrađena iz jednog izvora. Tri uparene kontrole dobijaju unapred isti objekat ili objekte, a njihov prijem i provera se naplaćuju. Kolona dodatnog rada za svaki korak poredi izvršavanje tog koraka kada je drugi objekat i dalje naučen. Izvorna formula ulazi u ove dve faze bez troška postavljanja ZTES specifikacija, koji je prikazan odvojeno.

| Izvor | Gramatika, izgradnja i prijem | Gramatika, dodatno prema zadatoj | Kriterijum, izgradnja i prijem | Kriterijum, dodatno prema zadatom |
|---|---:|---:|---:|---:|
| PHP(4,3), seme 1 | 60.953 | 49.102 | 233.272 | 129.963 |
| PHP(4,3), seme 2 | 60.953 | 49.102 | 232.534 | 129.596 |
| PHP(5,4), seme 1 | 102.553 | 83.412 | 459.748 | 243.203 |
| PHP(5,4), seme 2 | 102.553 | 83.412 | 466.166 | 246.412 |

Ukupna izmerena cena svakog koraka uključuje predlaganje, proveru i upis u ZTES. U kontroli u kojoj je kriterijum zadat njegova provera i dalje ocenjuje predikat na izvornim probama. Priprema izvršnih specifikacija, izvođenje rečnika i šeme i primena na cilju odvojeni su od gornje dve stavke.

## Ukupno do prve stvarne upotrebe

Za svaki usmereni par u celosti je naplaćeno učenje na jednoj izvornoj formuli. Na ciljnoj formuli uračunati su prenos i provera porekla, primena četiri zapisana objekta, sve provere mapa i nativni rešavač do prve propagacije ili konflikta čiji je razlog slika naučene klauzule. Kada su sistemi već pripremljeni, oduzeta je samo prethodno izmerena zasebna priprema izvornih i ciljnih specifikacija. Naknadna verifikacija i nastavak posle prve upotrebe ne ulaze u te iznose. Ugrađene rutine u C-u nisu merene na nivou njihovih pojedinačnih instrukcija.

| Način rada na izvoru | Priprema izvornog ZTES-a | Priprema ciljnog ZTES-a | Izvor + cilj do upotrebe, pripremljeni | Izvor + cilj, sa obe pripreme |
|---|---:|---:|---:|---:|
| Oba objekta naučena | 11.497.190 | 3.393.966 | 561.598–1.141.035 | 15.452.754–16.032.191 |
| Zadata gramatika | 10.854.214 | 3.393.966 | 512.496–1.057.623 | 14.760.676–15.305.803 |
| Zadat kriterijum | 10.486.761 | 3.393.966 | 431.635–897.810 | 14.312.362–14.778.537 |
| Oba objekta zadata | 9.843.785 | 3.393.966 | 382.533–814.398 | 13.620.284–14.052.149 |

Sa već pripremljenim sistemima, kada se oba objekta uče umesto da ih sistem dobije unapred, ceo put do prve upotrebe traži dodatnih 178.698–329.824 instrukcije po paru. Za svaki pojedinačni par taj višak jednak je zbiru posebno izmerenih razlika za gramatiku i kriterijum.

Ista izvorna formula jednom služi za učenje, a zatim za tri prenosa. U prethodnoj tabeli svaki par nosi punu cenu izvora; u narednoj se učenje zaista plaća samo jednom.

| Izvor | Jedno učenje + tri cilja, pripremljeni | Jedno učenje + tri cilja, sa pripremama |
|---|---:|---:|
| PHP(4,3), seme 1 | 1.216.398 | 22.895.486 |
| PHP(4,3), seme 2 | 1.234.010 | 22.913.098 |
| PHP(5,4), seme 1 | 1.438.319 | 23.117.407 |
| PHP(5,4), seme 2 | 1.438.341 | 23.117.429 |

Slede pojedinačni ishodi glavne grane. U linkovanom zapisu za svaki par nalaze se iznosi po fazama, razlog poteza i ishod izostavljanja baš te klauzule pri istoj dodeli. Oznaka h3 predstavlja PHP(4,3), a h4 PHP(5,4).

| Izvor → cilj | Ukupno, pripremljeni | Ukupno sa pripremom | Događaj upotrebe |
|---|---:|---:|---:|
| [h3-s1 → h3-s2](results/learn_both/h3-s1_to_h3-s2.json) | 561.598 | 15.452.754 | 27 |
| [h3-s1 → h4-s1](results/learn_both/h3-s1_to_h4-s1.json) | 746.322 | 15.637.478 | 33 |
| [h3-s1 → h4-s2](results/learn_both/h3-s1_to_h4-s2.json) | 752.718 | 15.643.874 | 30 |
| [h3-s2 → h3-s1](results/learn_both/h3-s2_to_h3-s1.json) | 579.210 | 15.470.366 | 36 |
| [h3-s2 → h4-s1](results/learn_both/h3-s2_to_h4-s1.json) | 745.584 | 15.636.740 | 33 |
| [h3-s2 → h4-s2](results/learn_both/h3-s2_to_h4-s2.json) | 751.980 | 15.643.136 | 30 |
| [h4-s1 → h3-s1](results/learn_both/h4-s1_to_h3-s1.json) | 968.243 | 15.859.399 | 36 |
| [h4-s1 → h3-s2](results/learn_both/h4-s1_to_h3-s2.json) | 949.893 | 15.841.049 | 27 |
| [h4-s1 → h4-s2](results/learn_both/h4-s1_to_h4-s2.json) | 1.141.013 | 16.032.169 | 30 |
| [h4-s2 → h3-s1](results/learn_both/h4-s2_to_h3-s1.json) | 974.661 | 15.865.817 | 36 |
| [h4-s2 → h3-s2](results/learn_both/h4-s2_to_h3-s2.json) | 956.311 | 15.847.467 | 27 |
| [h4-s2 → h4-s1](results/learn_both/h4-s2_to_h4-s1.json) | 1.141.035 | 16.032.191 | 33 |

Na svakom cilju sve četiri grane dale su isti niz mapa i isti potpuni sled poteza kao prošli ogled sa zadatim metajezikom. U svih 12 glavnih prenosa prva upotrebljena slika nalazi se u nezavisno proverenom završnom dokazu. Za prenos PHP(4,3) → PHP(5,4) sa semenom 1 na oba ulaza, uklanjanje samo upotrebljene klauzule C51 menja akciju na događaju 33 iz konflikta u propagaciju −15. Na jednom drugom cilju menja se samo identitet razloga konflikta. ZTES je izveo učenje i primenu i naknadno reprodukovao zapis do poteza; potez je izvršio nativni CDCL rešavač.

## Materijal i ponavljanje

- [Fiksirani protokol](PROTOCOL.md) i [otisak koda i ulaza](freeze.json)
- [Gramatika](grammar.py), [kriterijum](policy_rules.py) i [ZTES izvorni i ciljni sistem](runtime.py)
- [Svi rezultati, kontrolni primeri i provere](results/summary.json), [otisak dva ponavljanja](reproduction.json) i [prethodni ogled](../language-transfer/README.md)

Dve potpune serije, u nezavisnim procesima, dale su svih 225 datoteka sa rezultatima identičnih do poslednjeg bajta.

Koristiti isti CPython 3.12.16 i paket `vendor/ztes-pinned` iz lokalne arhive `ksat-sym-mali-ogled.zip`. Zadržati direktorijume prethodnih ogleda u repozitorijumu zbog provere njihovih otisaka. Iz ovog direktorijuma pokrenuti naredbe sa sopstvenom putanjom do raspakovanog ZTES-a. Izlazni direktorijum za izvršavanje mora biti nov.

```powershell
$env:PYTHONHASHSEED = '0'
$env:PYTHONPATH = (Resolve-Path 'PUTANJA/vendor/ztes-pinned').Path
python -B study_meta.py run --out ponavljanje --jobs 3
python -B study_meta.py audit --out ponavljanje
```
