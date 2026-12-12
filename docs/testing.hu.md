# Tesztelés

[English](testing.md)

Hogyan teszteljük a projektet, és miért így: az alapelvek, a tesztrétegek, mit futtat a CI, hogyan helyettesítik a
webes tesztek a parancssort, hogyan végezzük és rögzítjük az élő ellenőrzéseket, és hogyan kötődnek a tesztek a
követelményekhez. Elkezdve 2026-12-06-án. A terv eszközválasztásai a [követelmények](requirements.hu.md) 2. pontjában, a webes
tesztrétegek az [architektúra](architecture.hu.md) 11.8 pontjában vannak.

## 1. Cél és alapelvek

A tesztek egy kérdésre felelnek: elront-e egy változtatás valamit, ami működött? Erre bármely gépen válaszolnak, a
GPU és a mérésre használt LM Studio telepítés nélkül is. Amire nem tudnak válaszolni, azt az élő ellenőrzések (5.
fejezet) vizsgálják, és nem igazoltként van feljegyezve.

- **Alapból offline.** Minden teszt, amit a CI futtat, GPU, LM Studio és élő mérés nélkül fut (CI-07). A modellt
  szkriptelt válaszok, a futást rögzített eredmények helyettesítik.
- **Rejtett függőség nélkül.** A teszt nem olvas olyan fájlt, amely nincs a repositoryban: sem helyi beállítást, sem
  valódi futások eredményét (CI-14). Az ügynök-harnesst indító teszt a CI-ben elbukik, nem kimarad, ha a harness nem
  indul (CI-08).
- **Az élő ellenőrzések kézi indításúak.** A valódi modellel végzett ellenőrzést kézzel indítjuk, kis modellen, és soha
  nem fut mérés közben, mert megváltoztatná a mérést.
- **Minden állapot jelölt.** Egy követelményt teszt, élő ellenőrzés, átnézés vagy mérés igazol; ami csak offline
  tesztelt, az jelölt és az „élesben nem kipróbált” sorokban szerepel, így a zöld tesztfutást sosem olvassuk úgy, hogy
  „működik a valódi gépen”.
- **A dokumentumokat is teszteljük.** Minden dokumentum angol és magyar változatának ugyanolyan szerkezetűnek kell
  lennie, a parancssor felületét pedig magából a parancssorból olvassuk ki.

## 2. Tesztrétegek

### 2.1 A rétegek

| Réteg | Eszköz | Hol | Mit véd | CI-feladat |
|---|---|---|---|---|
| Core és parancssor | `unittest` | `tests/` | A sweepek, futások, állapot, vezérlés, eredmények, hibaszabályok és az export logikája; a JSON-kimenet és sémaverziói; az önleíró parancssor | `test` |
| Ügynök-harness, Python oldal | `unittest` szkriptelt modellválaszokkal | `tests/test_agent*.py` | Az ügynök futása, a trace-ek és a kísérletek újraépítése megölt harness után | `test` |
| Ügynök-harness, TypeScript | `node --test`, `tsc` | `harness/` | A konfiguráció betöltése, az ügynökhurok; a típusellenőrzés | `test` |
| Dokumentumpárok | `unittest` | `tests/test_doc_pairs.py` | Az angol és a magyar dokumentum ugyanolyan szerkezete | `test` |
| Webszerver | `unittest` a FastAPI tesztkliensével | `web/tests/test_server.py`, `web/tests/test_exports.py`, `web/tests/test_launcher.py` | Útvonalak, hibaleképezés, kérésellenőrzések; a parancssort hamis helyettesíti (4. fejezet) | `web` |
| Paritás és lefedettség | `unittest` | `web/tests/test_parity.py`, `web/tests/test_coverage.py` | Minden útvonal létező parancsot és csak annak opcióit nevezi meg; a `web/` nem importálja a core-t; minden parancs és opció be van sorolva (WEB-54–WEB-56) | `web` |
| Fixture-ök | `unittest` | `web/tests/test_fixtures.py` | A rögzített dokumentumok megegyeznek a valódi parancssor válaszaival (WEB-53) | `web` |
| Felületkomponensek | Vitest React Testing Library-vel, `tsc` | `web/frontend/` | Nézetek és komponensek rögzített dokumentumokkal; minden szöveg mindkét nyelven | `web` |
| Végponttól végpontig | Playwright | `web/frontend/e2e/` | A vezérlési tábla (architektúra 11.9) minden állapota az épített felületen, a valódi webszerverrel és a hamis parancssorral, a rögzített Chromiumban és a telepített Chrome-ban; nincs kérés másik gazdagépre (WEB-148, WEB-149) | `web` |
| Élő teszt | kézzel indított szkript | `tests/live_control_test.py` | Szüneteltetés, folytatás és leállítás valódi modellen; utána a gép tiszta | nincs |

![Tesztrétegek és a CI-feladat, amely futtatja őket](img/testing_layers.hu.svg)

### 2.2 Amit egy réteg nem igazol

- A szerverteszt azt igazolja, hogy a szerver helyesen kezel egy dokumentumot, azt nem, hogy a core még ezt a
  dokumentumot írja ki; ezt a rést a fixture-ellenőrzés zárja (4.5 pont).
- Az offline tesztek a logikát igazolják szkriptelt válaszok mellett, azt nem, hogyan viselkedik az LM Studio és egy
  valódi modell; erre valók az élő ellenőrzések.
- A komponenstesztek tesztkörnyezetben renderelnek, nem a felhasználó böngészőjében; a külalakot kézzel nézzük meg. A végponttól végpontig tartó tesztek valódi böngészőt futtatnak, de a hamis parancssor ellen, ezért a felületet igazolják, a core-t nem.
- Az élő teszt fájlját a CI tesztkeresése nem találja meg: a neve nem `test`-tel kezdődik.

## 3. CI

### 3.1 A feladatok

A GitHub Actions minden pushnál és minden pull requestnél két feladatot futtat (CI-01, CI-02), a GitHub által
üzemeltetett Windows futtatón, titkok nélkül és csak olvasási joggal a repositoryhoz (CI-06, CI-12). A futás 20 perc
után leáll (CI-13).

| Feladat | Mit futtat | Csomagok |
|---|---|---|
| `test` | A `tests/` összes Python tesztje (a dokumentumpárokkal együtt), a harness tesztjei és a harness típusellenőrzése | Harness: a lock fájlból, telepítő szkriptek nélkül; az opcionális export-csomag: a `requirements.txt`-ből, pontosan |
| `web` | A `web/tests/` webszerver-tesztjei (a paritás, a lefedettség és a fixture-ellenőrzés is), a felület típusellenőrzése, tesztjei és a végponttól végpontig tartó tesztek (CI-19: a rögzített Chromium dönt, a telepített Chrome csak figyelmeztet) | Szerver: pontosan a `web/server/requirements.txt`-ből; felület: a lock fájlból, telepítő szkriptek nélkül; a rögzített Playwright-verzió Chromiumja (headless shell) |

### 3.2 Rögzített verziók és amit a CI nem csinál

- A futtató image, a Python, a Node.js és minden action rögzített, az actionök commit hash szerint, így egy eredmény
  commit nélkül nem változik (CI-10).
- A CI soha nem futtat élő tesztet, próbát, sweepet vagy valódi modellel végzett ügynökfutást (CI-07).
- A zöld CI-futás azt mondja, hogy az offline tesztek tiszta checkouton átmennek; az 5. fejezet élő ellenőrzéseiről
  nem mond semmit.

## 4. A webes tesztek hamis parancssora és a fixture-ök

### 4.1 Miért kell hamis parancssor

A webszerver sosem importálja a core-t. Minden kérésnél külön processként futtatja a `bench <parancs> --json`
parancsot, és a JSON-dokumentumát adja tovább ([architektúra](architecture.hu.md), 11.1 pont, 1. döntés; WEB-01,
WEB-02). A valódi parancssornak olyan adatok kellenek, amelyek egy tesztgépen nincsenek meg: GPU, LM Studio és valódi
futások eredményei. Ezért a szervertesztek egy hamis parancssor, a `web/tests/fake_bench.py` ellen futnak, amely semmit
nem számol: minden hívásra egy korábban felvett dokumentummal válaszol (WEB-52).

| Oldal | Lánc |
|---|---|
| Valódi használat | böngésző → webszerver → `bench <parancs> --json` → core → állapot- és eredményfájlok |
| Szervertesztek | teszt → webszerver → `fake_bench.py` → egy fixture a `web/fixtures/` mappából |

![Valódi használat és szervertesztek egymás mellett](img/testing_chains.hu.svg)

### 4.2 Fixture-ök

Egy fixture egy JSON-fájl a `web/fixtures/` mappában: egy hívás argumentumai, a kilépési kódja és a dokumentum, amelyet
kiír, például a `runs.json` a `bench runs --json` hívásé. Ha egy teszt miatt a szerver ezt a hívást futtatja, a fake ezt
a dokumentumot írja ki, és ezzel a kóddal lép ki. Egy fixture nélküli hívás 2-es kilépési kóddal, dokumentum nélkül ér
véget, ahogy a valódi parancsértelmező egy argumentumhibánál.

A hamis parancs kockázata, hogy úgy válaszol tovább, ahogy a parancssor a fixture megírásakor válaszolt. Ha a core
megváltoztat egy kimenetet (új vagy átnevezett mező), a webes tesztek zöldek maradnak, miközben a valódi felület már
hibás lehet. Ezt a rést zárja be a WEB-53.

### 4.3 Rögzítés a valódi parancssorból (WEB-53)

A `web/tests/record_fixtures.py` a valódi parancssor futtatásával írja a fixture-öket:

```
python -m web.tests.record_fixtures           # megírja a rögzített fixture-öket
python -m web.tests.record_fixtures --check   # 1-es kilépési kód, ha valamelyik eltér a valódi választól
```

**Előkészített állapot.** Sok válasz a futások fájljaiból (`state/`, `results/`) és a modellnyilvántartásból
(`state/models.json`) jön. A fejlesztői gép fájljai minden futással változnak, a CI-ben pedig egyáltalán nincsenek.
Ezért a rögzítés egy kicsi, rögzített állapotot használ, amely a tesztekkel együtt commitolva van, a
`web/fixtures/prepared/` mappát: a válaszok rajta minden gépen és a CI-ben ugyanazok. Tartalma:

- a fejlesztői gép egy sorozata a két futásával: a `20261203_065828` sweep (a `qwen3-1.7b` négy jobja) és a
  `20261203_070224` agent-futás (a `qwen3-1.7b` négy próbálkozása, trace-ekkel);
- a `state/latest.txt`, amely azt a sweepet nevezi meg, amelyet a `bench status` a `--run` nélkül mutat;
- egy modellnyilvántartás-pillanatkép három modellel: `qwen3-1.7b`, `qwen3-8b`, `qwen3-vl-8b-instruct`.

A futások bemásolásakor két dolog változott: az eredménysorokban a trace-ek és a sandboxok útvonala, valamint a
progress logokban a riportok útvonala a repositoryhoz viszonyított, nem a fejlesztői gép abszolút útvonala. A core a
trace-eket a sor útvonala szerint nyitja meg, így az állapot bármely mappában működik.

**Ideiglenes repository.** A core a mappáit a saját kódja mellett keresi, és nincs kapcsolója más helyhez. Ezért a
szkript a kódot úgy, ahogy a git követi (`bench/`, `configs/`, `tasks/`, `harness/`; helyi fájlok, például
`*.local.json`, és `node_modules` nélkül) egy ideiglenes mappába másolja, mellé teszi az előkészített állapotot, és ott
futtatja a `python -m bench.cli <parancs> --json` parancsot. A core-ból semmit nem importál (WEB-02). Minden
szövegfájl azokkal a sorvégekkel másolódik, ahogy a git tárolja (LF): egy Windows-checkout CRLF-et tartalmazhat, a
core pedig néhány fájlt bájtonként hash-el, például a `bench agent tasks` feladatkészlet-hash-ét, így a válasz különben
a checkouttól függne.

**Egyetlen változtatás a válaszon.** Az a szöveg, amely az ideiglenes mappával kezdődik (egyes parancsok, például a
`bench agent tasks`, abszolút útvonalat írnak ki), ahhoz viszonyítva, `/` jellel íródik. Különben a fixture a rögzítő
gép és az ideiglenes mappa útvonalát tartalmazná. A szkript az ideiglenes mappa feloldott útvonalát használja: a
Windows rövid, 8.3-as névvel is megadhatja (a CI-ben `C:\Users\RUNNER~1\...`), a core viszont a hosszút írja ki, és
az előtag nem egyezne.

![A fixture-ök rögzítése a valódi parancssorból](img/testing_recording.hu.svg)

### 4.4 Kézzel írt fixture-ök

Néhány fixture nem jöhet az előkészített állapotból. A szkript `HAND_WRITTEN` listája mindegyiket felsorolja az
okával, és egy teszt elbukik, ha egy fixture se nem rögzített, se nincs a listán; ugyanaz a szabály, mint a felületi
lefedettségnél (WEB-56).

| Fixture | Miért kézzel írt |
|---|---|
| `check_not_ready.json` | A `bench check` a gép GPU-ját és LM Studióját olvassa, így a válasza gépenként más |
| `export_formats.json` | Attól függ, hogy ahol fut, telepítve van-e az XlsxWriter |
| `models_slow.json` | 5 mp-cel késleltetett válasz a felület időkorlátjához; a valódi parancs azonnal válaszol |
| `agent_report_failed.json` | A `bench agent report` egy sikertelen lépése (3-as kilépési kód); az előkészített futások ilyen nélkül adnak riportot |
| `agent_show_nested_error.json` | Egy próbálkozás beágyazott `error` mezővel (WEB-05); egyik előkészített próbálkozásnak sincs ilyen |
| `evaluate_argument_error.json` | Argumentumhiba JSON-dokumentum nélkül (WEB-07) |
| `plan_sweep.json`, `plan_agent.json`, `plan_sequence.json` | A tervekhez LM Studio (`lms ls`) vagy Node.js kell; a fejlesztői gépről |
| `start_sweep.json`, `start_agent.json`, `start_sequence.json` | Egy futás, amely megfogja a GPU-zárat; egy valódi futáshoz GPU kell |
| `start_refused.json`, `start_silent.json` | Egy indítás, amelyet egy aktív futás miatt elutasítanak, és egy, amely se zárat nem fog, se nem ér véget időben; az előkészített állapotban nincs aktív futás |
| `resume_paused.json`, `pause_ok.json`, `stop_now_ok.json`, `close_stopped.json` | Kérések, amelyeket egy élő vagy leállított futás elfogad; az előkészített állapotban nincs ilyen |
| `models_refresh.json` | Az LM Studio modellistáját olvassa, amely gépenként más |

### 4.5 Az ellenőrzés a CI-ben, és mi a teendő, ha elbukik

A `web/tests/test_fixtures.py` a CI `web` jobjában fut. Elbukik, ha:

- egy rögzített fixture eltér attól, amit a valódi parancssor most válaszol az előkészített állapoton;
- egy fixture se nem rögzített, se nem kézzel írt, vagy mindkettő;
- az előkészített állapot egy fájlja egy gép meghajtóbetűjelét vagy felhasználói mappáját tartalmazza.

Ha az ellenőrzés egy core-változás után bukik el:

1. Futtasd a `python -m web.tests.record_fixtures` parancsot.
2. Nézd át minden fixture változását a `git diff web/fixtures` paranccsal: szándékos-e az új válasz?
3. Futtasd a webes teszteket; az a nézet, amelynek a tesztje most elbukik, kövesse az új kimenetet.
4. A fixture-öket azzal a változtatással együtt commitold, amely miatt eltértek.

### 4.6 Szabályok az előkészített állapotra

- Kicsi: csak a tesztekhez szükséges futások.
- Nincs benne gépútvonal és személyes adat; az útvonalakat a 4.5 tesztje ellenőrzi.
- Modellnév csak a projekt által mért modellekből.
- Csak a belőle rögzített fixture-ökkel együtt változik.

### 4.7 A végponttól végpontig tartó tesztek (WEB-148, WEB-149)

A `web/frontend/e2e/` Playwrighttal böngészőben nyitja meg a megépített felületet. A valódi webszerver szolgálja ki a
8771-es porton, a parancssora pedig e fejezet hamis parancssora. A hamis parancssor a `web/fixtures/` egy munkapéldányát
olvassa a gép ideiglenes mappájában, a rögzített fájlokat soha.

- **Mit ellenőriznek.** Az architektúra 11.9 pontjának minden állapotára (sweep, agent-futás, sorozat) a Mérés nézet
  pontosan a táblázat műveleteit kínálja, haladó módban és a kezdő oszlopban is. A várt feliratokat a teszt a
  táblázatból veszi, nem az azt megvalósító kódból. A teszt az oldal megnyitása előtt beírja állapotának
  státuszdokumentumát a munkapéldányba, ezért a tesztek egymás után futnak.
- **Nincs külső kérés.** Minden teszt elbukik, ha az oldala a saját szerverén kívül más hosztot kérdez; az ilyen kérés
  megszakad, mielőtt elhagyná a gépet. Egy teszt szándékosan küld ilyen kérést, és megmutatja, hogy az ellenőrzés
  észreveszi; a fő nézetek egyszer-egyszer megnyílnak (WEB-45).
- **Két böngésző.** A Playwrighttal rögzített Chromium a viszonyítási alap. A telepített Google Chrome azt mutatja, hogy
  a felület a felhasználó böngészőjében is működik; magától frissül, ezért a CI-ben a hibája csak figyelmeztet.
- **Futtatás.** A `web/frontend/` mappában az `npm run e2e` megépíti a felületet, és mindkét böngészőn lefuttatja a
  teszteket. Playwright-verziónként egyszer kell hozzá a rögzített Chromium (`npx playwright install chromium`), és a
  webszerver Pythonja (a `web/README.md` virtuális környezete vagy a `BENCH_E2E_PYTHON`). Mérés közben nem fut.
- **Kimutatott hiba.** 2026-12-07-én szándékosan módosult a haladó táblázat egy sora és a kezdő oszlop egy sora; pontosan
  ezeknek a soroknak a tesztjei buktak el (a haladó sor a sorozatnál is), a változtatás visszavonása után pedig ismét
  sikeresek lettek.

## 5. Élő ellenőrzések

### 5.1 Mikor és hogyan

Élő ellenőrzés akkor kell, ha egy változtatás olyat érint, amit az offline tesztek csak utánoznak: az LM Studiót, a
GPU-t, a valódi harnesst valódi modellel, vagy egy valódi leállítást és folytatást. Kézzel indítjuk, kis modellen, és
nem mérés közben. A legutóbbi élő ellenőrzések `qwen3-1.7b` modellt használtak; a vezérlési teszt egy nagyon kicsit.

### 5.2 Az élő vezérlési teszt

A `tests/live_control_test.py` úgy vezérli a parancssort, ahogy egy felhasználó: szüneteltetés, folytatás, leállítás és
újabb folytatás valódi modellen, néhány perc GPU-idővel. Minden átmenet után ellenőrzi, hogy a gép tiszta: nincs
betöltött modell, és az LM Studio konfigurációs mappája bájtra azonos a teszt előtti állapottal.

### 5.3 Ami nincs kipróbálva, annak feljegyzése

- Minden élesben ki nem próbált utat feljegyzünk a roadmapba, a „Stabilitás és tesztelés” szakasz „Élesben nem
  kipróbált” soraiba (sweep, ügynök-harness, sequence, webes export).
- Egy sor megmondja, mit fednek csak offline tesztek, és ha valamit éles próbáltunk, akkor melyik napon és melyik
  modellel.
- Ha egy élő ellenőrzés sikeres, az út kikerül a sorból, és a követelmény Állapot oszlopa változik (6. fejezet).

## 6. Követelmények és tesztek

### 6.1 Követelményazonosítók

A követelményeknek azonosítójuk van a [követelményekben](requirements.hu.md) (például `CI-07`, `WEB-53`, `EX-16`). A
teszt a leírásában megnevezi, mely azonosítókat fedi le, így a követelménytől a tesztjeihez és vissza lehet jutni. Az
új követelmények megmondják, hogyan igazolhatók: `test`, `live`, `review` vagy `measurement`.

### 6.2 Az Állapot oszlop

A követelmények Állapot oszlopa azt mutatja, mennyire megvalósított és igazolt egy követelmény, ami nem azonos a
roadmap-feladat állapotával:

- ✅ megvalósítva és igazolva, élesben, ahol modell érintett;
- 🧪 megvalósítva, de egy részét csak offline tesztek igazolják (a megjegyzés mondja meg, melyiket);
- 🟡 részben megvalósítva;
- ⚪ nincs megvalósítva.

### 6.3 Traceability ellenőrzés

A `python tools/check_requirements.py` összeveti a követelményeket a tesztekkel: duplikált vagy ismeretlen azonosítók,
a két nyelv eltérései, és a teszttel igazolandó követelmények, amelyeket egy teszt sem nevez meg. A unit tesztekkel
együtt fut (`tests/test_requirements.py`); a szabályok és parancsok a [traceability](traceability.hu.md)
dokumentumban vannak.
