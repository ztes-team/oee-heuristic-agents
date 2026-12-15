# Rad do prve neposredne upotrebe simetrije

Na četiri sačuvane anonimne formule prepoznavaču koji zna oblik PHP formule bilo je potrebno približno **8,0–13,5 puta manje izvršenih instrukcija CPython-a** do prve upotrebe proverene simetrije. U sva četiri para oba kraka su predala tačno 12 proverenih, različitih permutacija istom rešavaču.

R je opšti prepoznavač koji pretražuje graf incidencija. S poznaje šemu PHP, rekonstruiše redove i kolone iz klauzula i redom predlaže zamene i njihove kompozicije. Oba dobijaju samo anonimnu formulu i broj promenljivih. Rešavač svaku mapu može koristiti za izvođenje slike naučene klauzule. Za prvi neposredni učinak računali smo prvi događaj u kojem je takva slika bila razlog propagacije ili konflikta. Kontrolu promene sledećeg poteza prikazujemo odvojeno.

## Poređenje na istom ulazu

Ukupan broj instrukcija obuhvata obradu formule i ceo paket u prepoznavaču, zajednički prijem svih permutacija i izvršavanje rešavača zaključno sa beleženjem prve neposredne upotrebe. Rešavačev deo uključuje njegovu ponovnu proveru svih primljenih permutacija.

| Anonimni ulaz | R ukupno | S ukupno | Odnos R/S | Događaj upotrebe R / S |
|---|---:|---:|---:|---:|
| PHP(4,3), seme 1 | 923.016 | 115.416 | 8,00 | 36 / 36 |
| PHP(4,3), seme 2 | 1.154.690 | 97.054 | 11,90 | 45 / 27 |
| PHP(5,4), seme 1 | 3.237.274 | 246.864 | 13,11 | 39 / 33 |
| PHP(5,4), seme 2 | 3.428.476 | 253.308 | 13,53 | 35 / 30 |

## Gde nastaje razlika

Prve dve brojčane kolone su kumulativne kontrolne tačke za onu permutaciju koja će se prva stvarno upotrebiti. Njihov identitet utvrđen je naknadno iz traga. Poslednje tri kolone su međusobno disjunktne faze i njihov zbir daje primarni ishod. Obe implementacije prvo sastave paket, pa se ceo rad prepoznavača naplaćuje i kada se kasnije upotrebi prva permutacija u paketu.

| Izvršavanje i potpun trag | Do interne potvrde korisne mape | Od početka do njenog prijema | Ceo prepoznavač | Prijem celog paketa | Rešavač do upotrebe |
|---|---:|---:|---:|---:|---:|
| [h3-s1-R](results/h3-s1-R.json) | 829.471 | 845.583 | 829.570 | 16.018 | 77.428 |
| [h3-s1-S](results/h3-s1-S.json) | 8.844 | 26.679 | 22.510 | 16.018 | 76.888 |
| [h3-s2-R](results/h3-s2-R.json) | 214.676 | 1.061.070 | 1.058.217 | 16.018 | 80.455 |
| [h3-s2-S](results/h3-s2-S.json) | 7.377 | 25.363 | 22.510 | 16.018 | 58.526 |
| [h4-s1-R](results/h4-s1-R.json) | 1.435.438 | 3.046.684 | 3.030.104 | 32.737 | 174.433 |
| [h4-s1-S](results/h4-s1-S.json) | 28.823 | 62.848 | 43.576 | 32.737 | 170.551 |
| [h4-s2-R](results/h4-s2-R.json) | 260.200 | 3.221.161 | 3.218.041 | 32.737 | 177.698 |
| [h4-s2-S](results/h4-s2-S.json) | 25.923 | 60.156 | 43.576 | 32.737 | 176.995 |

Razlika u radu prepoznavača čini od 97,93% do 99,98% ukupne uštede po paru. U prvom paru oba rešavača su stigla do iste vrste akcije na događaju 36, iako se ukupan rad razlikuje približno osam puta. Predznanje u S obuhvata oblik formule. Trošak rekonstrukcije iz konkretnih klauzula je uračunat. Dva kraka mogu predložiti različite mape ili ih predati različitim redom, što utiče na ponašanje rešavača.

## Šta je stvarno upotrebljeno

P označava redni broj primljene permutacije, C broj klauzule, a e broj događaja, počev od 1. Identifikatori pripadaju pojedinačnom izvršavanju. U poslednjoj koloni izostavljena je samo upotrebljena slika. Stanje dodele, redosled ostalih klauzula i pravilo skeniranja su isti.

| Izvršavanje | Mapa | Izvor | Objavljena slika | Prva direktna akcija | Akcija bez slike |
|---|---:|---|---|---|---|
| h3-s1-R | P12 | C23 (e14) | C35 (e26) | e36 · konflikt C35 | propagacija -12 preko C15 |
| h3-s1-S | P3 | C23 (e14) | C26 (e17) | e36 · konflikt C26 | konflikt C33 |
| h3-s2-R | P2 | C36 (e35) | C37 (e36) | e45 · propagacija -9 preko C37 | propagacija -12 preko C38 |
| h3-s2-S | P2 | C23 (e14) | C25 (e16) | e27 · konflikt C25 | propagacija -12 preko C16 |
| h4-s1-R | P6 | C46 (e22) | C51 (e27) | e39 · konflikt C51 | propagacija +13 preko C4 |
| h4-s1-S | P7 | C46 (e22) | C51 (e27) | e33 · konflikt C51 | propagacija -15 preko C5 |
| h4-s2-R | P1 | C46 (e22) | C47 (e23) | e35 · propagacija -11 preko C47 | propagacija -6 preko C52 |
| h4-s2-S | P6 | C46 (e22) | C50 (e26) | e30 · propagacija -11 preko C50 | slobodan izbor |

U svih osam izvršavanja prva neposredno upotrebljena slika pripada i proveravanom dokazu prazne klauzule. U sedam slučajeva izostavljanje slike menja vrstu akcije ili propagirani literal. U preostalom slučaju S na PHP(4,3), seme 1, rešavač posle uklanjanja C26 nalazi drugu već falsifikovanu klauzulu C33. Menja se razlog konflikta. Iz ovoga se ne može izvesti kako bi se nastavila cela pretraga.

## Provera procesorskim ciklusima

Brojač CPython-a meri izvršene instrukcije interpretera sa uključenim postojećim dijagnostičkim kodom. Ugrađeni poziv za sortiranje ili rad sa skupovima može obaviti mnogo operacija u jeziku C. Zato je isti prefiks dodatno ponovljen bez praćenja instrukcija. Ispod je medijana miliona ciklusa radne niti po prefiksu, na ovom računaru. Svaka od devet smenjivanih grupa imala je osam ponavljanja po kraku. Sva merenja su lokalna i nativna.

| Anonimni ulaz | R, milioni ciklusa | S, milioni ciklusa | Odnos R/S |
|---|---:|---:|---:|
| PHP(4,3), seme 1 | 74,75 | 8,53 | 8,76 |
| PHP(4,3), seme 2 | 70,93 | 4,76 | 14,89 |
| PHP(5,4), seme 1 | 199,43 | 12,02 | 16,60 |
| PHP(5,4), seme 2 | 215,96 | 13,10 | 16,49 |

## Proverljivost

Ista četiri ulaza su dva preimenovanja svake od dve veličine. Opšti krak i njegovi prethodni ishodi bili su poznati pri definisanju ovog poređenja. Politika za S, granica upotrebe i mera rada fiksirane su pre novih ciljnih pokretanja. Ovde su utvrđene razlike na tim formulama pod navedenim pravilima. Rezultati ne procenjuju opštu brzinu rešavanja SAT-a ili složenost pronalaženja šeme koju prepoznavač prethodno nema.

- [Protokol](PROTOCOL.md) i [otisak izvornog koda i ulaza](freeze.json)
- [Nalazi nezavisne provere i maskirane odluke](results/verification.json)
- [Svi blokovi procesorskih merenja](results/thread_work.json)
- [Generički prepoznavač](../recognizer.py), [prepoznavač šeme](php_schema.py) i [zajednički rešavač](../solver.py)

Prethodno sačuvana četiri opšta zapisa reprodukovana su sa istim permutacijama, događajima i dokazima. Svi novi primarni zapisi ponovo su generisani u svežim procesima. Osam JSON datoteka bilo je bajt-po-bajt identično prvoj seriji. Nezavisni nativni proveravač validirao je potpuno opovrgavanje i tačno stanje pre prve upotrebe. Naknadna nezavisna provera celog dokaza izvan je merenog online prefiksa.

Za proveru sačuvanih podataka i ponavljanje iz ovog direktorijuma, koristiti CPython 3.12 sa uključenim proverama (ovde 3.12.16). Izlazni direktorijum za ponavljanje mora biti nov.

```powershell
python -B verify_results.py results
python -B compare.py run --out repeat-results
$env:PYTHONHASHSEED = '0'
python -B thread_work.py repeat-results
```
