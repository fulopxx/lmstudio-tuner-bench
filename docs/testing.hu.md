# Tesztelés

[English](testing.md)

Hogyan teszteljük a projektet, és miért így: az alapelvek, a tesztrétegek, mit futtat a CI, hogyan helyettesítik a
webes tesztek a parancssort, hogyan végezzük és rögzítjük az élő ellenőrzéseket, és hogyan kötődnek a tesztek a
követelményekhez. Elkezdve 2026-12-06-án. A 4. fejezet kész; a többi fejezet még megírandó. A terv eszközválasztásai
a [követelmények](requirements.hu.md) 2. pontjában, a webes tesztrétegek az [architektúra](architecture.hu.md) 11.8
pontjában vannak.

## 1. Cél és alapelvek

Még megírandó.

## 2. Tesztrétegek

Még megírandó.

## 3. CI

Még megírandó.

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

Ábra (megrajzolandó): a két lánc egymás mellett.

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
gép és az ideiglenes mappa útvonalát tartalmazná.

Ábra (megrajzolandó): az előkészített állapot és a bemásolt kód egy ideiglenes mappában → valódi `bench` → a szkript
megírja a fixture-öket, vagy a `--check` móddal összehasonlítja és eltérésnél elbukik; mellette a kézzel írt
fixture-ök az okukkal.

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

## 5. Élő ellenőrzések

Még megírandó.

## 6. Követelmények és tesztek

Még megírandó.
