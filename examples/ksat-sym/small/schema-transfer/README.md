# Od jedne anonimne formule do prve upotrebe prenete simetrije

Svaki od četiri ulaza jednom je bio jedini izvor za učenje. Iz sva četiri je nastala ista šema. Svaki od preostala tri cilja primio je samo šemu i adresu njenog prihvatanja. U svih 12 usmerenih prenosa nativni rešavač upotrebio je proverenu simetriju za propagaciju ili konflikt. Četiri prenosa su između preimenovanja iste veličine, a osam između različitih veličina. To su ponovljena poređenja na četiri formule.

## Šta je sistem naučio

Pozitivne klauzule opisuju cele blokove prve particije. Negativne klauzule opisuju sve parove unutar blokova druge particije. Svaka dva bloka iz različitih particija imaju tačno jednu zajedničku promenljivu. Tako promenljiva dobija dve koordinate koje opravdavaju kandidate za zamene. ZTES je ovaj opis izveo i prihvatio na izvornim klauzulama. Zatim je na svakoj ciljnoj formuli proverio da opis važi i da predložene permutacije čuvaju ceo skup klauzula.

Opis nema promenljive, dimenzije ni permutacije sa izvornog ulaza. Jezik za opis particija, pravilo izbora između opisa i postupak kojim se iz njih predlažu permutacije bili su zadati. Autori su već znali porodicu formula i prethodne rezultate. Ovo pokazuje da se prenosiva šema simetrije može izgraditi unutar tog jezika. Zakon da je broj golubova za jedan veći od broja pregrada i trošak pronalaženja samog jezika izvan su ovog merenja.

## Cena do prve stvarne upotrebe

Jedinica je izvršena instrukcija CPython-a 3.12.16. D obuhvata pripremu novog izvornog ZTES sistema i svo izvršavanje do upisane šeme. T obuhvata pripremu novog ciljnog sistema, prijem šeme, generisanje i proveru svih permutacija, zajednički prijem i rad rešavača zaključno sa događajem prve propagacije ili konflikta za koji je razlog slika naučene klauzule. Svi iznosi su za istu konvenciju kao u prethodnom ogledu. Datotečni ulaz, uvoz modula i naknadna verifikacija ne ulaze u ove iznose. Priprema označava inicijalizaciju sistema i upis i proveru specifikacija pri pokretanju.

| Izvor | Priprema izvornog ZTES-a | Izvođenje, provera i upis šeme | D ukupno | D + zbir T za tri cilja | Prosečno po cilju |
|---|---:|---:|---:|---:|
| PHP(4,3), seme 1 | 1.292.103 | 18.091 | 1.310.194 | 6.764.982 | 2.254.994 |
| PHP(4,3), seme 2 | 1.292.103 | 18.091 | 1.310.194 | 6.783.332 | 2.261.111 |
| PHP(5,4), seme 1 | 1.292.103 | 29.811 | 1.321.914 | 6.628.890 | 2.209.630 |
| PHP(5,4), seme 2 | 1.292.103 | 29.811 | 1.321.914 | 6.622.494 | 2.207.498 |

Sledeća matrica daje D + T. Svaka ćelija naplaćuje otkrivanje u celosti. Dijagonala nije deo ogleda. Svaka veza vodi do troškova po fazama, proverenog razloga i kontrola.

| Izvor ↓ / cilj → | PHP(4,3), seme 1 | PHP(4,3), seme 2 | PHP(5,4), seme 1 | PHP(5,4), seme 2 |
|---|---:|---:|---:|---:|
| PHP(4,3), seme 1 | — | [3.015.550](results/h3-s1_to_h3-s2.json) | [3.181.712](results/h3-s1_to_h4-s1.json) | [3.188.108](results/h3-s1_to_h4-s2.json) |
| PHP(4,3), seme 2 | [3.033.900](results/h3-s2_to_h3-s1.json) | — | [3.181.712](results/h3-s2_to_h4-s1.json) | [3.188.108](results/h3-s2_to_h4-s2.json) |
| PHP(5,4), seme 1 | [3.045.620](results/h4-s1_to_h3-s1.json) | [3.027.270](results/h4-s1_to_h3-s2.json) | — | [3.199.828](results/h4-s1_to_h4-s2.json) |
| PHP(5,4), seme 2 | [3.045.620](results/h4-s2_to_h3-s1.json) | [3.027.270](results/h4-s2_to_h3-s2.json) | [3.193.432](results/h4-s2_to_h4-s1.json) | — |

Priprema ciljnog ZTES sistema iznosila je 1.584.801 instrukciju u svakom prenosu. Kada su specifikacije oba sistema već postavljene, zbir preostalog stvarno izmerenog rada iznosi 138.646–322.924 instrukcije po paru, uključujući celo izvođenje na izvoru. Sa pripremom oba sistema prvi potez košta 3.015.550–3.199.828 instrukcija. Svi troškovi u tabelama potiču od izvršenih faza. Prosek po cilju deli samo jedno izvorno učenje na tri cilja i zaokružen je na instrukciju.

## Koja je klauzula promenila potez

Na svakom cilju sva tri izbora izvora dala su istih 12 permutacija istim redosledom. Permutacije i ceo sled događaja odgovaraju ranijem izvršavanju sa unapred zadatom PHP šemom. U svim prenosima upotrebljena klauzula učestvuje u nezavisno proverenom završnom dokazu. Oznaka C je redni broj klauzule u pojedinačnom izvršavanju.

| Cilj | Prva stvarna upotreba | Sledeći potez kada se izostavi samo ta klauzula |
|---|---|---|
| PHP(4,3), seme 1 | Događaj 36, konflikt preko C26 | Konflikt preko C33 |
| PHP(4,3), seme 2 | Događaj 27, konflikt preko C25 | Propagacija −12 preko C16 |
| PHP(5,4), seme 1 | Događaj 33, konflikt preko C51 | Propagacija −15 preko C5 |
| PHP(5,4), seme 2 | Događaj 30, propagacija −11 preko C50 | Rešavač prelazi na slobodan izbor |

ZTES je izveo indukciju i instanciranje šeme. Nativni CDCL rešavač je doneo potez. Provera ZTES-om je potom na ciljnom zapisu reprodukovala lanac od preuzete šeme i permutacije preko naučene klauzule do njenog korišćenja na stvarnoj dodeli. Taj naknadni replay je van vremenske granice posmatrane odluke. U posebnoj kontroli sa uskraćenom šemom rešavač je ponovo izveo dokaz bez upotrebe ijedne simetrije. Uklanjanjem jedne negativne binarne klauzule iz svakog cilja dobijen je nepotpun blok i instanciranje je odbilo šemu.

## Poređenje sa ranijim ogledom

Za poređenje uz iste nativne granice posebno smo izmerili funkcije indukcije i provere, primenu šeme, prijem i isti rešavač. Sa celom cenom učenja po paru dobijeno je 110.119–277.397 instrukcija. Na istom cilju to je 13.065–24.089 instrukcija više od ranijeg specijalizovanog prepoznavača sa datom PHP šemom. Raniji opšti prepoznavač trošio je 6,64–12,85 puta toliko koliko ovaj nativni postupak sa učenjem. Ovi odnosi porede nativne implementacije. Odvojeni kompletni iznosi D + T gore uključuju ZTES i imaju drugačiju granicu izvršavanja.

## Provera i ponavljanje

Protokol i programi zamrznuti su pre prvog poziva na četiri ulaza u ovom ogledu. Dve serije u novim procesima dale su 57 po bajt identičnih datoteka, uključujući zbirnu analizu. Izvorni zapis, ciljni zapis i njegova dopuna svedokom prve upotrebe čuvaju se u komprimovanom JSON-u. Sirovi događaji rešavača i potpuni dokazi takođe su sačuvani.

- [Protokol](PROTOCOL.md), [otisci ulaza i programa](freeze.json) i [implementacija indukcije](induction.py)
- [Svih 12 prenosa i troškovi po fazama](results/summary.json) i [otisak svake ponovljene datoteke](reproduction.json)
- [Prethodno poređenje opšteg i specijalizovanog prepoznavača](../recognizer-comparison/README.md)

Za ponavljanje koristiti CPython 3.12 sa uključenim proverama. U pratećoj arhivi `ksat-sym-mali-ogled.zip` nalaze se prethodni ogled i odgovarajući ZTES pod `vendor/ztes-pinned`. U komandama zameniti putanju do tog raspakovanog direktorijuma i pokrenuti ih iz direktorijuma ovog ogleda. Izlazni direktorijum mora biti nov.

```powershell
$env:PYTHONPATH = (Resolve-Path 'PUTANJA/vendor/ztes-pinned').Path
$env:PYTHONHASHSEED = '0'
python -B experiment.py run --out novo-izvrsavanje
python -B analyze.py novo-izvrsavanje
```
