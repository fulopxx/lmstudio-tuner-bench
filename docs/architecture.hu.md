# Architektúra

[English](architecture.md)

Utolsó frissítés: 2026-12-03. **Állapot:** a vezérlő interfész és az adatformátumok a roadmap D lépésében elfogadva
(10. pont), a webes felület 2026-12-03-án (11. pont, még nincs megvalósítva); a többi "Jelenlegi" rész a meglévő
kódot írják le, a "Cél" és "Tervezett" részek még nincsenek megvalósítva. A feladatlista: `docs/roadmap.hu.md`.

## 1. Alapelvek

- **CLI-paritás:** a webes és bármely más grafikus felület nem tudhat többet a CLI-nél. Új funkció először a core-ban
  és a CLI-ben jelenik meg.
- **Vékony felület:** mérés, állapotkezelés, értékelés és számítás (pl. Pareto-front, pontszám) a core-ban van.
- **Kevés függőség:** a Python kód csak a standard könyvtárat használja. A modelleket egy TypeScript segédprogram tölti
  be, ezért a sweephez Node.js és a hivatalos LM Studio SDK is kell. További külső csomag a felületekhez, az exporthoz
  és a harnesshez kerülhet be.
- **Biztonságos futás:** minden külső lépésnek időkorlátja van; a hibás lépést nem próbálja újra magától; foglalt GPU
  esetén szünet, időszakos újraellenőrzéssel; csak a futás által betöltött modell kerül eltávolításra; a LM Studio
  beállításfájljai nem módosulnak.
- **Helyi:** a (tervezett) webes szerver csak `127.0.0.1`-en figyel.
- **Kétnyelvűség (tervezett):** az angol az elsődleges, a magyar teljes értékű második nyelv. A felületek szövegei
  nyelvi fájlokból jönnek (nincs beégetett szöveg), a nyelv váltható. A kód, a kommentek, az azonosítók és az
  adatformátumok mezőnevei angolok, és nem fordulnak.

## 2. Jelenlegi felépítés

![A program felépítése](img/structure.hu.svg)

Az ábrát a `tools/make_diagrams.py` generálja, és minden modul-, belépésipont- vagy külsőprocess-változáskor
frissül.

| Fájl | Szerep |
|---|---|
| `bench.cmd` | Rövid parancs: a projektmappát a Python útvonalára teszi, és a `python -m bench.cli` parancsot futtatja |
| `start_web.cmd`, `web/launcher.py` | A webes felületet indítja friss klónból: ellenőrzi a Node-ot, a Pythont és az `lms`-t (az utóbbit a `bench check --json` útján), megerősítés után telepíti a rögzített függőségeket (`web\.venv`, `npm ci --ignore-scripts` a `harness`-ben és a `web/frontend`-ben), buildeli a felületet, ha hiányzik vagy régebbi a forrásnál, elindítja a `web.server`-t és megnyitja a böngészőt; WEB-161–WEB-170 |
| `bench/cli/main.py` | A `bench` parancssor: csak argumentumfeldolgozás és kimenetformázás; minden eredmény egy core függvényből jön (a `bench/cli/__main__.py` indítja) |
| `bench/core/progress.py` | A hosszú műveletek előrehaladás-kimenete (a CLI kiírja a sorokat, egy API összegyűjtheti őket) és a `CoreError` a core által elutasított kérésekhez |
| `bench/core/results.py` | Eredményformátum: minden sor közös borítéka, a régebbi sorok átalakítása olvasáskor, az újabb formátumok elutasítása |
| `bench/core/machine.py` | Gépfüggő útvonalak (`configs/machine.local.json`, minta: `configs/machine.example.json`) és az eredménysorok környezet-ujjlenyomata |
| `bench/core/models.py` | Modellregiszter a `state/models.json` fájlban: a telepített modellek az első észlelés dátumával, az eltűnt modellek, saját címkék a `configs/models.local.json`-ból, az „új” jelzés, képesség szerinti kiválasztás (`--where`, futás előtt frissítve) |
| `bench/core/runstate.py` | Futásonkénti állapotfájlok (`state/runs/<id>/`: állapot, vezérlés, előrehaladás-napló) és a `state/active.json` zár, amely egyszerre egy GPU-futást enged, sweep- és agent-futásnál is |
| `bench/core/check.py` | Egy futás gépellenőrzése megállapításokként (`ok`, `warn`, `fail`): betöltött modellek, szabad VRAM, GPU-terhelés, runtime, harness, aktív futás; a `bench check` számára csak olvasó, a sweep- és az agent-futtató ugyanezeket a szabályokat használja |
| `bench/core/runs.py` | Minden sweep- és agent-futás az állapotával (`bench runs`) és egy befejezetlen futás lezárása (`bench close`) |
| `bench/core/sequence.py` | Egy sweep, majd egy agent-futás egyetlen indítással (`bench sequence`): a `sequence` fajtájú futás, az állapotgépe, a kérések továbbítása a fázis futásának |
| `bench/core/sweep.py` | Adatot visszaadó sweep-műveletek (`plan_run`, `start_run`, `resume_run`, `run_status`, `request_control`, `evaluate_run`), futtató, szünet és folytatás kezelése, táblázatos riport |
| `bench/core/export.py` | `bench export`: a futások táblái oszlopleírással (egy adatmodell), xlsx, csv, json és md formátumban (EX-01–EX-21) |
| `bench/core/evaluate.py` | A sweep eredményeinek kiértékelése: becsült válaszidő, figyelmeztetések, ajánlások |
| `bench/core/smoke.py` | A futtató által használt közös segédfüggvények (parancsfuttatás, HTTP, streamelt mérés, VRAM-mintavétel) és egy önálló smoke teszt |
| `harness/load-model.ts` | Egy modellt tölt be az SDK-val, majd kilép; a futtató hívja |
| `harness/app-version.ts` | Kiírja az LM Studio alkalmazás verzióját és buildjét (SDK), majd kilép; a sweep indításakor és folytatásakor hívja a futtató (IF-76) |
| `harness/load-config.ts` | A sweep beállításainak leképezése az SDK load configra, az alkalmazott értékek ellenőrzésével |
| `harness/load-config.test.ts` | A leképezés offline tesztje |
| `harness/sdk-probe.ts` | A hivatalos SDK próbája: alkalmazott beállítások, VRAM és sebesség |
| `harness/sdk-persist.ts` | Próba: a modell a betöltő process kilépése után is betöltve marad |
| `harness/spec-probe.ts` | Speculative decoding próba (24. feladat, 0. fázis): load draft modellel és MTP-vel, visszaolvasás, draft számlálók, REST-mezők, beragadás; a terv mintája a `configs/spec-probe.example.json` (saját példány: `spec-probe.local.json`) |
| `harness/tools-probe.ts` | Az egykörös tool-hívás próbája `respond()` és `rawTools` használatával: callbackek, a tool eredményének visszaküldése, tool nélküli eset, megszakítás |
| `harness/spec-probe-lib.ts`, `harness/spec-probe-lib.test.ts` | A próba tiszta részei (tervellenőrzés, módonkénti load config, draft arányok) és offline tesztjük |
| `bench/core/agent.py` | Adatot visszaadó agent-műveletek (`run_tasks`, `report`, `show_attempt`): betölt egy modellt, elindítja a harnesst, továbbítja a leállítást, és minden próbálkozást a trace-e alapján, a feladat ellenőrzéseivel ítél meg |
| `bench/core/failures.py` | Hibataxonómia (az egyetlen gépileg olvasható forrás) és az agent-próbálkozások szabályalapú kategorizálója; tiszta függvények |
| `bench/core/agent_report.py` | Az agent-futások riportja: a trace-ekből újraszámolja az eredményt és a kategóriákat, modellenként és feladatonként összesít (Wilson-intervallum, pass^k, lánchosszak, csendes arány), Markdownt és JSON-t ír |
| `configs/sampling.json` | Modellcsaládonkénti mintavételi profilok az agent-futásokhoz, forrással |
| `harness/run-tasks.ts` | Az agent harness belépési pontja: spec a stdinen, tool loop feladat-próbálkozásonként, `ATTEMPT:` sor egy próbálkozás kezdetekor és végén, `RESULT:` összegzés |
| `harness/agent/` | A harness moduljai: spec, modell-backendek (SDK-s és scriptelt), tool loop, toolok, sandbox, trace, haladássorok; offline tesztek az `agent.test.ts`-ben |
| `tasks/examples.json`, `tasks/fixtures/` | Példa agent-feladatok (v2 formátum: deklaratív mock toolok, várt hívások, ellenőrzések), és a sandboxukba másolt fájlok |
| `tasks/m1.json` | Az M1 feladatkészlet: 20 feladat nyolc csoportban; referenciamegoldások és hibás válaszok a `tests/m1_reference.json` és a `tests/m1_failures.json` fájlban |
| `tests/fixtures/traces/` | Rögzített élő trace-ek a kategorizáló regressziós mintáiként |
| `harness/package.json` | Node.js verziókövetelmény, a rögzített SDK verzió, TypeScript típusellenőrzés és teszt scriptek |
| `configs/*.json` | Mérési rácsok (4.1) |
| `tools/export_docs.py` | A dokumentumok (angol és magyar) PDF-exportja |
| `tools/make_diagrams.py` | A `docs/img/` SVG ábráinak generátora |
| `tests/` | Offline tesztek és egy GPU-t használó élő vezérlési teszt |

### Processek

```
bench run / resume  (futtató process)
  |-- lms.exe            modellista, runtime, betöltött modellek, szerver, unload
  |-- node load-model.ts loadonként egy rövid életű process, LM Studio SDK
  |-- HTTP szerver       generálás és mérés (REST, streamelve)
  |-- nvidia-smi         VRAM, GPU-kihasználtság, driver
bench status / pause / resume / stop  (külön processek, a futás fájljain át beszélnek a futtatóval)
bench agent run  (agent process; ugyanazt a GPU-zárat veszi fel, mint a sweep)
  |-- node load-model.ts  betölti a modellt (identifier: bench-agent)
  |-- node run-tasks.ts   a harness: spec és leállítás a stdinen, haladás, ATTEMPT és RESULT a stdouton, próbálkozásonként egy trace
  |-- lms.exe             betöltött modellek, unload
bench sequence  (egy process: a sweep, majd az agent-futás, mindkettő a fentiek szerint; végig tartja a GPU-zárat)
```

### Egy job

Futás indításakor és folytatásakor (és dry runnál) a futtató figyelmeztet, ha a kiválasztott GGUF runtime-nak nincs
GPU-támogatása, miközben a jobok a GPU-ra offloadolnak.

Egy job egy modell egy konfigurációval. A futtató a jobokat egymás után hajtja végre:

1. **A gép ellenőrzése** (`checking GPU`): egy megszakadt futás után bent maradt `bench-sweep` modell eltávolítása; más
   modell nem lehet betöltve; a szabad VRAM legalább `min_free_mib`; három minta medián GPU-kihasználtsága legfeljebb
   `max_util`. Különben a futás szünetel.
2. **Szerver:** ha nem fut, elindítja a LM Studio szervert, és kiolvassa a portját.
3. **Load** (`loading model`) a segédprogrammal (4.4). A job hibás, ha más fájl töltődött be, vagy egy kért beállítás
   nem jelenik meg az alkalmazott konfigurációban.
4. A VRAM-növekedés rögzítése.
5. **Bemelegítő generálás** (`warm-up generation`), az eredménye eldobva.
6. **Mért generálások** (`measuring i/n`), `repeats` alkalommal: `prompt_lines` soros szintetikus prompt egyedi első
   sorral (prompt cache ellen), temperature 0, seed 1, legfeljebb `gen_tokens` token, streamelve. Generálás közben VRAM
   mintavétel. Az első token ideje adja a prompt-sebességet (`prompt_tokens / ttft_s`), a további tokenek a
   decode-sebességet.
7. A futás saját modelljének **eltávolítása**.
8. Az eredménysor hozzáfűzése (az ismétlések mediánja) és a táblázatos riport újraírása.

A hibás vagy időtúllépett lépés a jobot `fail` vagy `timeout` állapotba teszi, és a futás megy tovább; két egymást
követő timeout megszakítja.

## 3. Cél felépítés (tervezett)

```
bench/
  core/   környezet, LM Studio kliens, tervező, futtató, eredménytár, értékelés
  cli/    parancsok; minden funkció itt elérhető
  api/    FastAPI, a core vékony burkolata
harness/  TypeScript: modellbetöltő, agent tool loop, sandbox, toolok, trace log
web/      React + Vite + TypeScript, Mantine, ECharts
```

Az agent harness feladatokat futtat egy betöltött modellen és trace-t ír; a core-ban lévő hibaelemzés a trace-ekből
kategóriákat és riportot készít. A core felé az interfész 2026-11-26-án eldőlt, és még aznap megvalósult M1-re
(`docs/requirements.hu.md`, 3. pont, H1–H7):

```
core --stdin: load spec--------> node load-model.ts  --> LM Studio (SDK)
core --stdin: task spec, stop--> node run-tasks.ts   --> LM Studio (SDK, predikciónként egy kör)
     <--stdout: RESULT: összegzés--    |--> sandbox mappa feladatonként (read_file, mock_lookup)
                                       |--> trace JSONL feladat-futásonként
core: pass/fail ellenőrzés és hibakategóriák a trace-ekből és a sandbox végállapotából
```

```
core  ->  CLI
core  ->  FastAPI  ->  React
core  ->  NiceGUI (alacsony prioritás)
```

## 4. Adatformátumok és interfészek (jelenlegi)

### 4.1 Rácsfájl (a futás bemenete)

| Kulcs | Tartalom |
|---|---|
| `comment` | Szabad szöveg |
| `models` | Modellkulcsok listája az `lms ls` szerint; a `--models` felülírja |
| `defaults` | Minden jobra érvényes load beállítások (lenti tábla) |
| `configs` | Konfigurációk listája: `id`, opcionális `only_params` (modellméretek, pl. `"12B"`, az `lms ls` által közölt mérettel összevetve), és bármely, az alapértéket felülíró beállítás |

| Beállítás | Jelentés |
|---|---|
| `context_length` | Contexthossz tokenben |
| `offload_ratio` | GPU-offload, 0 (csak CPU) és 1 (minden a GPU-n) között |
| `flash_attention` | true / false |
| `eval_batch_size`, `physical_batch_size` | Batch méretek |
| `parallel` | Párhuzamos predikciók maximuma |
| `offload_kv_cache_to_gpu` | true / false |
| `unified_kv` | Unified KV cache, true / false |
| `threads` | CPU-szálak |
| `kv_quant` | `null` (f16) vagy `"q8_0"` a K és a V cache-re egyaránt |

A speculative decoding még nem rácsbeállítás: a loader minden loadnál explicit kikapcsolja.

A jobok modellenként, a `configs` sorrendjében jönnek létre; a job azonosítója `<modell>|<config id>`, a számozás 1-től
indul. A `configs/*.local.json` fájlok a felhasználó saját, nem követett rácsai; a `bench run` a
`configs/quick.local.json` fájlt használja, ha létezik, különben a `configs/quick.json` fájlt.

### 4.2 Fájlok a processek között

| Fájl | Tartalom |
|---|---|
| `state/active.json` | `schema_version` (az alábbi JSON-fájlokban is; 10. pont). A GPU-t foglaló futás: `run`, `kind` (`sweep` / `agent` / `sequence`), `pid`, `pid_created`, `started`; induláskor kizárólagosan jön létre, a végén törlődik; az a zár, amelynek folyamata már nem él, szabadnak számít |
| `state/runs/<run>/status.json` | `run`, `kind`, `state`, `phase`, `phase_since`, `reason`, `paused_by` (IF-74), `env_change` (IF-76), `total`, `started`, `job_started`, `current` (sweep: `n`, `model`, `config`; agent: `n`, `model`, `task`, `repeat`, valamint a modell `attempts_done` és `attempts_total` értéke), `heartbeat` (2 s-onként íródik), `pid`, `pid_created`, `warning`; a sorozat által indított futásnál `parent` is (a sorozat azonosítója); agent-futásnál `scripted`, a futás `attempts_done` és `attempts_total` értéke, valamint `last_attempts` is (az utolsó 5 befejezett próbálkozás: `model`, `task`, `repeat`, a harness `status` értéke, `rounds`, `seconds`; sikeres vagy sikertelen nincs benne, a próbálkozásokat a modelljük után bírálja el; IF-28–IF-30) |
| `state/runs/<run>/control.json` | Az utolsó kérés: `cmd` (`run` / `pause` / `stop`), `now`, `source` (`cli` / `web` a felhasználótól, `runner` magától a futástól: indulás, automatikus szünet és folytatás), `ts`; ha a futtató nyugtázza a felhasználó `resume` kérését, a forrás megmarad |
| `state/runs/<run>/progress.log` | A futás minden előrehaladás-sora úgy, ahogy a parancssor mutatja, `HH:MM:SS` időbélyeggel (a dátum a futás azonosítójában van), a harness soraival együtt; csak a futás saját processze fűz hozzá |
| `state/latest.txt` | A legutóbbi sweep azonosítója (az indulás ideje, `YYYYMMDD_HHMMSS`) |
| `state/status.json`, `state/control.json` | A D2a lépés előtti változatok írták; csak olvasásra, annak a futásnak az állapotaként, amelynek nincs saját fájlja |
| `state/runs/<run>/plan.json` | `grid`, `jobs` (`n`, `id`, `model`, `config`, `settings`), `options`, `env` (`runtime`, `driver`, `loader`) |
| `results/sweep_<run>.jsonl` | Soronként egy job eredménye; azonos `job_id` esetén az utolsó sor érvényes |
| `report/sweep_<run>.md` | Táblázatos riport |
| `report/eval_<run>.md` | Kiértékelő riport (4.5) |

Az `options` a futás parancssori beállításait tárolja: `repeats`, `gen_tokens`, `prompt_lines`, `load_timeout`,
`gen_timeout`, `min_free_mib`, `max_util`, `busy_retry_s`, folytatás után pedig `allow_env_change`. A futás ezekkel az
értékekkel folytatódik; ha az `env` eltér a gép mostani állapotától, `--allow-env-change` nélkül leáll.

A sweep- és az agent-futások azonosítója közös névtér (az indulás ideje); ha az azonosító foglalt, a futás a
következő másodpercig vár. Egy futás fájljai a vége után is megmaradnak, és egy új futás nem ír beléjük (IF-10, IF-11).
A scripted agent-futás (`--scripted`) megkapja az állapotmappáját, de GPU-zárat nem vesz fel, mert nem használ GPU-t.

### 4.3 Eredménysorok

A C3 lépés óta minden sor a `schema_version` (az eredményformátum, most 1; független a feladatfájl verziójától, amelyet az agent-sorok `tasks_schema_version` néven őriznek), a `kind` (`sweep` vagy `agent`) és a `run` mezővel kezdődik, és az `env` mezővel zárul: `gpu`, `vram_total_mib`, `driver`, `lmstudio_app`, `runtime`, `sdk`, `harness`, `os`, `python`, `node` (a ki nem olvasható érték `null`). A korábban írt soroknak nincs `kind` mezője; a core olvasáskor alakítja át őket (`migrated_from: 0`), a fájlt soha nem írja át. Újabb formátumú sornál az olvasás a fájl nevével és a verzióval leáll. Kód: `bench/core/results.py`.

Sikeres sor mezői: `job_id`, `run`, `model`, `config`, `settings`, `model_path`, `runtime`, `driver`, `loader`,
`status`, `load_s`, `applied`, `loaded_path`, `app_version` (a loadot kiszolgáló alkalmazás), `vram_before_mib`, `vram_delta_mib`, `runs`, `ttft_s`, `decode_tok_s`,
`prompt_tok_s`, `vram_peak_mib`, `near_vram_limit` (a csúcs 250 MiB-on belül a teljes mérethez), `job_s`, `finished`. A
`runs` minden eleme: `ttft_s`, `decode_tok_s`, `prompt_tok_s`, `prompt_tokens` és `vram_peak_mib`.

A `status` értéke `ok`, `fail`, `timeout` vagy `invalidated`. A hibás sorban `error` van, és a mérési mezők
hiányozhatnak; ha a gép nem volt használható, csak `job_id`, `run`, `model`, `config`, `status` és `error` szerepel. A
`resume --from` csak `job_id` és `invalidated` tartalmú sorokat fűz hozzá.

### 4.4 Loader segédprogram

A futtató minden jobhoz a `node load-model.ts` parancsot indítja a `harness/` mappában.

- **Bemenet** (JSON a standard inputon): `model` (a fájl útvonala az `lms ls` szerint), `identifier`, `settings`,
  `timeoutMs`.
- **Siker:** az utolsó kimeneti sor `RESULT:`, utána JSON: `path`, `identifier`, `loadSeconds`, `applied` (a LM
  Studióból visszaolvasott konfiguráció), `mismatches` és `app` (a kiszolgáló alkalmazás verziója).
- **Hiba:** nem nulla kilépési kód, az üzenet a standard erroron. Semmit nem próbál újra.
- Az SDK API-portját egy belső LM Studio fájlból olvassa; az útvonalát az `LMS_API_FILE` környezeti változó felülírja. A
  modell a segédprogram kilépése után is betöltve marad. Részletek: `docs/lmstudio_load_parameters.hu.md`.

### 4.5 Kiértékelés

A `bench evaluate` egy eredményfájlt olvas, offline. Rangsorolási metrika: egy kérés becsült ideje másodpercben,
`in_tokens / prompt_tok_s + out_tokens / decode_tok_s` (alapból 2000 és 500). Modellenként és contexthosszanként a
leggyorsabb konfigurációt ajánlja, és ha a győztesen jelző van, megnevezi a leggyorsabb jelző nélkülit is. A jelzők
heurisztikák: `spill?` (a prompt-sebesség a modell legjobbjának fele alatt, vagy teljes offloadnál a decode a legjobb
60%-a alatt) és `unstable` (az ismétlések decode-ban 10%-nál, prompt-sebességben 25%-nál jobban eltérnek). A riport
figyelmeztet, ha a loadok előtti VRAM-foglalás 500 MiB-nál többet ingadozott.

### 4.6 Az agent-próbálkozások hibataxonómiája

A sikerességi arány azt mondja meg, milyen gyakran hibázik egy modell, azt nem, hogyan. A taxonómia minden sikertelen
agent-próbálkozásnak egy **elsődleges kategóriát** ad alkóddal, hogy az eredmény megmutassa, *mi* ment félre: hibás
tool-hívás, rossz argumentum, ismétlődő hívás, vagy egy tool-hiba, amelyet a modell nem jelzett. A kategorizáló a
`bench/core/failures.py` `classify()` függvénye; egy próbálkozás trace-ét, a feladatdefiníciót és a harness összegzését
olvassa, és visszaadja a kategóriát, a **bizonyítékot** (eseményszám és szabályazonosító), a többi találatot és a
**jelzőket**. Ezeknek a bemeneteknek tiszta függvénye: nem modell ítéli meg a modellt, és a régi futások kategóriái a
trace-ekből újraszámolhatók a taxonómia újabb verziójával (`bench agent report`).

![Hogyan kap hibakategóriát egy agent-próbálkozás](img/taxonomy_flow.hu.svg)

A 14 kategória három szintre oszlik. A szerkezeti bukások (a harness elromlott, megtelt a context, elfogyott a
tokenkeret, a hívás nem lett felismerve) a modell viselkedéséről nem mondanak semmit, és rögzített sorrendben nyernek.
A viselkedési találatokat az idő rendezi: a hibák egymásból következnek (a rossz argumentum tool-hibát ad, a modell
ismétli a hívást, a körkorlát megállítja), és az első láncszem az, amelyet érdemes jelenteni. A kimeneti találatok
csak akkor érvényesek, ha viselkedési találat nincs.

![A 14 hibakategória szintenként](img/taxonomy_categories.hu.svg)

A legtöbb szabályt a trace szerkezete dönti el. Három kategória szövegillesztéstől függ, ezeket heurisztikusként
jelöljük; az eredményük kevésbé biztos.

A legfontosabb származtatott érték az, hogy a bukás **csendes**-e: a futás rendben véget ért, és a válaszban semmi
nem jelzi a felhasználónak, hogy valami elromlott. A csendes bukás a funkcionális biztonság nem detektált hibájának
felel meg; az aránya az agent-riport vezető száma.

![Csendes vagy hangos: észreveheti a felhasználó a hibát?](img/taxonomy_silent.hu.svg)

Egyetlen források a `bench/core/failures.py`-ban: `CATEGORIES` (azonosítók, szintek, megbízhatóság, alkódok), `RULES`
(a bizonyíték szabályazonosítói angol és magyar leírással) és `TAXONOMY_VERSION`; tesztek ellenőrzik a dokumentumokat
velük szemben. A teljes táblázat (hibamód, hatás, detektálás, lehetséges ellenintézkedés) és az alkódok:
[failure_taxonomy.hu.md](failure_taxonomy.hu.md).

**A trace alakja.** Lapos eseménysor, span-fa egyelőre nincs: egy ügynök és három szint mellett a span-fa nem ad
semmit; a span lezáráskor íródik, így megszakított futásnál elveszne; a konvenció még fejlesztés alatt áll. Az
események mezői miatt a későbbi export OpenTelemetry GenAI spanekbe veszteségmentes (próbálkozás → `invoke_agent`,
predikció → `chat`, tool-hívás és eredmény → `execute_tool`, `errorKind` → `error.type`).

## 5. Futási állapotok (jelenlegi)

![Futási állapotgráf](img/run_states.hu.svg)

| Állapot | Jelentés | Innen merre |
|---|---|---|
| `starting` | Előkészítés | `running`, `stopped`, `aborted` |
| `running` | Mérés folyik | `paused`, `stopped`, `done`, `aborted` |
| `paused` | Modell eltávolítva, a futás által indított szerver leállítva | `running` (`resume` parancsra, vagy foglalt GPU után magától), `stopped` |
| `stopped` | A felhasználó leállította (`stop` vagy Ctrl+C) | `resume` új processt indít |
| `done` | Minden job lefutott | `resume --from` / `--redo-failed` új processt indít |
| `aborted` | Hiba vagy két egymást követő timeout | `resume` új processt indít |
| `closed` | A `bench close` félretette (`stopped`, `aborted`, halott process vagy ismeretlen állapotú régi futás után); a fájlok megmaradnak, a futás olvasható és kiértékelhető marad | nincs: a `resume` elutasítja |

- **Pause és stop** az aktuális job után hat; `--now` esetén a következő ellenőrzési ponton, és a félbehagyott job
  újramérésre kerül. A folyamatban lévő modellbetöltést megvárja.
- **Automatikus szünet** (a gép nem áll készen) `busy_retry_s` másodpercenként újraellenőriz, és magától folytatódik; a
  `pause` parancs kikapcsolja az újraellenőrzést.
- **Élő futtató:** akkor számít élőnek, ha a `heartbeat` 20 másodpercnél frissebb, vagy ha még létezik az a process,
  amelyik írta (azonos `pid` és `pid_created`, így egy újra kiosztott PID nem számít). Egy élő process késő heartbeatje
  csak figyelmeztetésként jelenik meg.
- **Egy GPU-futás:** a sweep- vagy agent-futás csak a `state/active.json` zár felvétele után indul; amíg egy másik
  futás tartja, az indítást a core elutasítja, és megnevezi az aktív futás fajtáját és azonosítóját (IF-13). Egy élő,
  szüneteltetett sweep `resume`-ja csak kérést küld, zár nem kell hozzá. A `bench status` az aktív futást mutatja
  (sweep vagy agent), különben a legutóbbi sweepet, és az utolsó kérést a forrásával (IF-14).
- **Agent-részletek (IF-28–IF-31):** a harness egy `ATTEMPT:` sort ír, amikor egy próbálkozás elindul és amikor
  véget ér; a core a futás `status.json` fájljában tartja az aktuális feladatot és ismétlést, a modell és a futás
  befejezett próbálkozásainak számát és az utolsó 5 befejezett próbálkozást (4.2. szakasz). A `bench status` ezeket
  mutatja; a sikerességet futás közben nem, mert egy modell próbálkozásait a modell után bírálja el.
- **Agent-leállítás:** a `bench stop` (`--now`-val vagy anélkül) `stop` kérést ír az agent-futás vezérlőfájljába; a
  core 0,5 s-onként olvassa, és elküldi a harnessnek a leállító parancsot, ugyanazon az úton, mint a Ctrl+C (IF-15). Az
  aktuális próbálkozás leállítottként ér véget, további modell nem indul, és a futás `stopped` állapotban zárul. A
  modell betöltése alatt érkező leállítás a betöltés után hat: a harness ekkor nem indul el. Agent-futásnál a
  `bench pause` hibát ad.
- **Gépellenőrzés (IF-49–IF-56):** a sweep minden job előtt lefuttatja a `bench check` gépellenőrzését, és amíg az
  hibás, szünetel, `--busy-retry` másodpercenként újraellenőrizve. Az agent-futás minden modell előtt futtatja; amíg
  hibás, a futás `running` marad `waiting for the machine` fázissal és a hibás megállapítással mint okkal,
  `--busy-retry` másodpercenként (legalább 1) újraellenőriz, és a várakozásra nem ír eredménysort; a `bench stop`
  véget vet a várakozásnak.
- **Meghalt process:** ha végállapot nélkül ér véget (kill, újraindítás), ezt a `status` mutatja, és a `resume` új
  processt indít, amely először eltávolítja a megszakadt futás után bent maradt modellt.
- A `status --watch` két egymást követő, aktív futás nélküli olvasás után lép ki.
- A **process gone** nem tárolt állapot: a `bench runs` és a `bench status` abból következteti ki, hogy az állapot aktív, de a process már nem él. Befejezett (`done`) vagy élő futás nem zárható le; a lezárás csak a futás `status.json` fájlját írja (`closed_at`, `closed_from`, `reason`). Az állapotfájl nélküli (a D2a lépés előtti) futás `done`, ha a terve minden jobjának van eredménye (sweep), vagy ha vannak eredménysorai, és egyik próbálkozása sem állt le, maradt ki vagy épült újra a trace-ekből (agent); különben `unknown`.

A gráfot a `tools/make_diagrams.py` generálja.

### Ki szüneteltette a futást: `paused_by` (IF-74)

![paused_by állapotok](img/paused_by.hu.svg)

- **Cél:** a sweep (és a sweep fázisában levő szekvencia) státusza mezőként, nem szabad szövegként mondja meg, ki
  szüneteltette.
- **Miért:** mindkét szünet `paused` állapotú és `paused` fázisú. A webes felület eltérő műveleteket kínál (11.9
  szakasz): kérésre szüneteltetve Resume és Stop; azért szüneteltetve, mert a gép nem kész, Keep paused és Stop. Eddig
  csak a `reason` szabad szövege ("paused by user" szemben a "(checking again every N s)" üzenettel) különböztette
  meg őket, a felület pedig nem találgathat szövegből (WEB-135).
- **Mi változik:** a `bench status --json` és a `bench status --run <id> --json` adja a `paused_by` mezőt. A
  `Runner.wait_paused` (`bench/core/sweep.py`) a szüneteltetéskor beírja a futás `status.json` fájljába, a folytatáskor
  visszaállítja. A sweep fázisában levő szekvencia az aktuális sweep értékét mutatja, a felső szinten és a `sequence`
  alatt is.
- **Mi nem változik:** az állapotnevek, a vezérlőfájl és kéréseinek köre, az automatikus újraellenőrzés és az
  agent-futás, amely nem szüneteltethető (a mező `null`).

| Érték | Jelentés | Ki állítja | Mi törli |
|---|---|---|---|
| `"machine"` | A runner maga szüneteltette magát: a gép nem kész (az automatikus újraellenőrzéssel vagy anélkül) | `wait_paused(..., auto=True)` | folytatás (automatikus vagy `bench resume`) |
| `"request"` | Szüneteltetési kérés: `bench pause`, akkor is, ha automatikus szünet közben érkezik (az újraellenőrzés kikapcsol, a futás szünetel marad) | `wait_paused(...)` `auto` nélkül, vagy `pause` automatikus szünet közben | `bench resume` |
| `null` | Nincs szüneteltetve (minden más állapot, így a fájlban maradt régi érték sosem látszik) | | |

### A futás környezete és ami megváltozott: `env` és `env_change` (IF-76)

- **Cél:** a sweep (és a sweep fázisában levő szekvencia) státusza mezőkként, nem szabad szövegként mondja meg, mivel
  mérték a futást, és ha a core azért nem folytatta, mert a környezet megváltozott, azt is, mi változott.
- **Miért:** a webes felület a „Resume with the new environment” gombot (`bench resume --allow-env-change`) csak ott
  kínálja, ahol a core a környezet miatt utasított el, és mellette mutatja a régi és az új értéket. Eddig ezt csak a
  `reason` szabad szövege mondta meg ("runtime/driver changed: plan {...} vs now {...}"), és egy más okból (például két
  időtúllépés miatt) megszakított futás ugyanúgy nézett ki.
- **Mi változik:** a sweep terve rögzíti az `app` értéket, az LM Studio verzióját és buildjét az SDK-ból
  (`harness/app-version.ts`), a `runtime`, a `driver` és a `loader` mellett; az ilyen nélküli terv `null`-t ad. Az
  `execute()` az indításkor és minden folytatáskor összeveti a `runtime`, a `driver` és a `loader` értékét; eltérésnél
  `--allow-env-change` nélkül beírja az `env_change` mezőt a `status.json` fájlba, és a korábbiak szerint megszakít. A
  futtató szünet-ciklusa ugyanezt teszi, ha a környezet szünet közben változik (a futás szünetelve marad). A `bench
  status` adja az `env` (a terv környezete) és az `env_change` mezőt, és minden megváltozott mezőről egy sort ír ki. A
  sweep fázisában levő szekvencia az aktuális sweep értékeit mutatja, a felső szinten és a `sequence` alatt is.
- **Mi nem változik:** az elutasítás csak a `runtime`, a `driver` és a `loader` értékétől függ. Az `app` tájékoztató: a
  különböző verzió önmagában soha nem utasít el folytatást (az alkalmazásfrissítés, amely a runtime-ot és a drivert nem
  érinti, nem változtat a mérésen), és csak elutasításkor jelenik meg az `env_change` mezőben, ha mindkét verzió
  ismert. Ha a verzió nem olvasható ki, `null`, soha nem találgatás. A `reason` és az állapotnevek maradnak.

| Mező | Érték |
|---|---|
| `env` | A terv `{"runtime", "driver", "loader", "app"}` értéke; agent-futásnál `null` |
| `env_change` | `null`, vagy `{mező: {"plan": régi, "now": új}}` az eltérő mezőkre; akkor áll be, amikor a futás a környezet miatt megszakad vagy szünetelve marad, és törlődik, amikor a futás folytatódik; `aborted` és `paused` kivételével minden állapotban `null` |

### Sorozat: sweep, majd agent-futás

Elfogadva 2026-12-03-án (a webes koncepció N9 jelöltje, [követelmények](requirements.hu.md) IF-34–IF-48); megvalósítva
2026-12-03-án (`bench/core/sequence.py`). A `bench sequence` egy processben futtat egy sweepet, majd egy agent-futást; a process a GPU-zárat az
egész sorozatra tartja, a két futás között is. A sorozat saját futás (`sequence` fajta); a két futása megtartja a saját
állapotfájljait és állapotgépét (fenti táblázat), és hordozza a sorozat azonosítóját. Az egyfajtás terv nem sorozat: a
`bench run` vagy a `bench agent run` paranccsal fut.

![A sorozat állapotai](img/sequence_states.hu.svg)

| # | Honnan → hová | Esemény |
|---|---|---|
| T1 | `starting` → fut, sweep fázis | indítás, a zár megszerzése |
| T2 | fut, sweep fázis → fut, agent fázis | a sweep `done` állapotban ér véget; a zár marad |
| T3 | fut, agent fázis → `done` | az agent-futás `done` állapotban ér véget; a zár felszabadul |
| T4 | fut, sweep fázis → `paused` | szünet vagy foglalt gép |
| T5 | `paused` → fut, sweep fázis | folytatás, vagy a gép újra szabad |
| T6 | fut, sweep fázis → `stopped` | leállítás; az agent-futás nem jön létre |
| T7 | fut, sweep fázis → `aborted` | a sweep `aborted` állapotban ér véget; az agent-futás nem jön létre |
| T8 | fut, agent fázis → `stopped` | leállítás |
| T9 | fut, agent fázis → `aborted` | az agent-futás `aborted` állapotban ér véget |
| T10 | sweep fázisban `stopped`, `aborted` vagy eltűnt process → fut, sweep fázis | `bench resume --run <sorozat>`: új process folytatja a sweepet a saját szabályai szerint, utána indítja az agent-futást |
| T11 | bármely aktív állapot → process gone | levezetett, mint a futásoknál |
| T12–T14 | `stopped`, `aborted`, process gone → `closed` | `bench close` |

- Agent fázisban a szünetkérés elutasítást kap; az agent fázisban véget ért sorozat nem folytatható, csak lezárható.
- A `stopped` és az `aborted` megőrzi a fázist (`sweep` vagy `agent`), amelyben a sorozat véget ért.
- **Fájlok.** A `state/runs/<sorozat>/plan.json` mindkét részt tartalmazza (`sweep`: grid, modellek, `where` és a
  `bench run` kapcsolói; `agent`: a `bench agent run` kapcsolói); a `status.json` az állapotot, a fázist (`phase`:
  `starting`, `sweep`, `agent`), valamint a `sweep_run` és az `agent_run` értéket. A `state/active.json` zár az
  elejétől a végéig a sorozatot nevezi meg (`sequence` fajta). A két futás állapotában és a sweep tervében ott a
  `parent`.
- **Indítás.** Indulás előtt mindkét rész feloldódik: a sweep terve úgy, mint a `bench run --dry-run`, az agent-rész
  úgy, mint a `bench agent run --dry-run`. Használhatatlan kapcsolóknál a kilépési kód 2, és futás nem jön létre. A
  sweep rész a `--grid`, a `--models` vagy a `--where` megadásával számít megadottnak (IF-37). Az agent-kapcsolók a
  `bench agent run` feldolgozójából jönnek létre (IF-38), a `--dry-run` és a `--json` nélkül, mert ezek az egész
  parancsra vonatkoznak. Az `--agent-scripted` mellett is lefoglalja a sorozat a GPU-zárat, mert a sweep része
  használja a GPU-t (a scriptelt `bench agent run` nem foglalja, IF-13).
- **Kérések.** A `bench pause`, a `bench stop` és a `bench resume` a sorozat vezérlőfájljába ír; a sorozat figyelő
  szála minden új kérést a forrásával együtt továbbad az aktuális fázis futásának, amint annak megvannak az
  állapotfájljai (0,25 s-onként néz rá), és a sweep állapotát (fut vagy szünetel) a sorozat állapotaként mutatja. A
  `bench pause` és a `bench stop` parancsnak nincs `--run` kapcsolója: mindig az aktív futáshoz, vagyis a sorozathoz
  megy; az élő sorozat egyik futásának azonosítójával kiadott `bench resume --run` szintén a sorozathoz megy.
- **Leállítás a két futás között.** Ha a leállítási kérés azután érkezik, hogy a sweep `done` állapotban véget ért,
  de az agent-futás még nem jött létre, a sorozat agent fázisban `stopped` állapotban ér véget, agent-futás nélkül
  (T8); az oka megnevezi, hogy az agent-rész a `bench agent run` paranccsal önmagában elindítható.
- **Folytatás.** A `bench resume --run <sorozat>` a `--from`, a `--redo-failed` és az `--allow-env-change`
  kapcsolót a sweepre alkalmazza. Az a sorozat, amelynek a processe a sweep fázisban tűnt el (újraindítás után), úgy
  folytatható, mint egy leállított; ez az eset 2026-12-03-án került a T10-be, mert a sweepeknél a `resume` fő
  felhasználása az újraindítás utáni folytatás. Az agent fázisban eltűnt sorozat csak lezárható. A `--run` nélküli `bench resume` az élő, szünetelő sorozatot kéri a folytatásra. A kilépési kódok olyanok,
  mint a `bench run` parancsnál: 0 lefutott vagy leállították, 3 megszakadt, 2 használhatatlan argumentumok.
- **Megjelenítés.** A `bench status` a fázis futása fölött egy sorban mutatja a sorozatot (a legutóbbi sweepnél is,
  ha sorozat indította); a `bench runs` a sorozatot a fázisával, a futásai azonosítójával és a `done` állapotban
  véget ért futásai számával listázza, a futásait pedig `in sequence <azonosító>` jelöléssel.

## 6. Parancsok és tervezett API

Az API-útvonalak javaslatok, még nincsenek megvalósítva; a webes felület útvonalai a lépésükkel a 11.4 pontban
szerepelnek.

| CLI (jelenlegi) | API (tervezett) |
|---|---|
| `bench run --dry-run` | `POST /plans` |
| `bench run [--grid] [--models] [--where] [--repeats] [--gen-tokens] [--prompt-lines] [--load-timeout] [--gen-timeout] [--min-free-mib] [--max-util] [--busy-retry]` | `POST /runs` |
| `bench status [--run] [--watch] [--jobs]` | `GET /runs/current`, `GET /runs/{id}/status` |
| `bench pause [--now] [--source]` | `POST /runs/current/pause` |
| `bench resume [--run] [--from N] [--redo-failed] [--allow-env-change] [--source]` | `POST /runs/{id}/resume` |
| `bench stop [--now] [--source]` (sweep- és agent-futás) | `POST /runs/current/stop` |
| `bench evaluate [--run] [--in-tokens] [--out-tokens]` | `GET /runs/{id}/evaluation` |
| `bench agent run [--model \| --models] [--where] [--tasks] [--only] [--repeats] [--context] [--temperature] [--scripted] [--dry-run]` | `POST /agent-runs` |
| `bench sequence [a bench run kapcsolói] [--agent-<a bench agent run kapcsolója> ...] [--dry-run]` | `POST /sequences` |
| `bench agent tasks [<name>]` | `GET /task-sets`, `GET /task-sets/{name}` |
| `bench agent report [--run ...] [--k] [--reliable]` | `GET /agent-runs/{id}/report` |
| `bench agent show <run> <task-attempt> [--model]` | `GET /agent-runs/{id}/attempts/{task-attempt}` |
| `bench models refresh` / `list [--where] [--new] [--refresh]` | `POST /models/refresh`, `GET /models` |
| `bench check [--min-free-mib] [--max-util]` (kilépési kód 1, ha egy futás nem indulhatna) | `GET /machine/check` |
| `bench runs` | `GET /runs` |
| `bench grids` | `GET /grids` |
| `bench rules` | `GET /rules` |
| `bench export <run>... [--format] [--lang] [--with-events] [--list-formats]` | `POST /exports`, `GET /exports/formats` |
| `bench close <run> [--reason]` | `POST /runs/{id}/close` |

**Agent-előnézet (IF-24–IF-27).** A `bench agent run --dry-run` kiírja a futás tervét: a modelleket, a feladatfájlt
a hash-ével, a feladatazonosítókat, az ismétléseket, a próbálkozások számát modellenként és összesen, a
kontextushosszt, valamint modellenként a mintavételi profilt és az időkorlátot. Az előnézet és a futás ugyanabban a
core-függvényben (`agent.resolve`) oldja fel a kapcsolókat, ezért az előnézet ugyanazzal az üzenettel utasítja el,
amit a futás elutasít; modellt nem tölt be, harnesst nem indít, zárat nem foglal, futást nem hoz létre.

**Feladatkészletek (IF-32, IF-33).** A `bench agent tasks` listázza az összes `tasks/*.json` fájlt a nevével (a
fájlnév `.json` nélkül), a feladatok számával, a formátumverzióval, a megjegyzéssel és azzal a hash-sel, amelyet egy
agent-futás rögzít; a futás által elutasított fájl a hibájával szerepel. A `bench agent tasks <név>` egy készlet
feladatait listázza azonosítóval, lánchosszal és toolokkal. A `--json` dokumentumban a feladatfájl formátumverziója
`tasks_schema_version`, mint az eredménysorokban, mert a `schema_version` magának a dokumentumnak a verziója.

A `run` és a `resume` kilépési kódja: 0, ha a futás lefutott vagy a felhasználó állította le, 3, ha megszakadt, 2
használhatatlan argumentumoknál. A `bench <parancs> --help` listázza az alparancsokat és a kapcsolókat, mindegyiket
egysoros leírással és az alapértékével; a futáskor számolt alapértéknél a szabályt mutatja (30. feladat). A
`bench commands` kiírja a teljes parancsfát (`--json`-nal egyetlen JSON-dokumentumként, ugyanazokból a
parserdefiníciókból), a `bench --version` a program verzióját (a `bench` csomag `__version__` állandója) és a harness
verzióját. A [parancsreferenciát](cli.hu.md) a `tools/make_cli_docs.py` generálja a `bench commands --json` kimenetéből.

**`--json` (IF-01, D2c lépés).** Minden fenti parancs elfogadja a `--json` kapcsolót, és ekkor pontosan egy
JSON-dokumentumot ír a standard outputra: a core függvénye adatát, a legfelső szinten `schema_version` mezővel (most
1), pl. `{"schema_version": 1, "run": "…", "kind": "sweep", "state": "done", …}`; az útvonalak szövegek. Egy elutasított
kérés kimenete `{"schema_version": 1, "error": {"message": "…", "code": 2}}`, ugyanazzal a kilépési kóddal, mint
`--json` nélkül. A `run`, a `resume` és az `agent run` előrehaladás-sorai ekkor a standard errorra mennek (és a futás
`progress.log` fájljába), az `agent run` pedig nem ír összegző táblát. A `status --watch --json` hibát ad: egy hívás
egy dokumentumot ad. Az `evaluate` a modellenkénti elemzést és az ajánlásokat is visszaadja, az `agent report` a
`report/agent_<run>.json` tartalmát (`data`), így egy felület az adatot kapja, nem csak a Markdown szöveget. Az
argparse argumentumhibái szövegként maradnak a standard erroron.

Egyéb belépési pontok: `python bench/core/smoke.py` (egy modell smoke tesztje: leltár, GPU-ellenőrzés, load a CLI-vel,
generálás, tool-hívás próba; a `results/smoke_*.json` fájlt és egy modellistát ír az `inventory/` mappába),
`python tools/export_docs.py`, `python tools/make_diagrams.py` és a `harness/` próbái.

## 7. Külső függések

| Függés | Mire |
|---|---|
| Python (3.15.2-vel tesztelve) | futtató, kiértékelés, segédeszközök, tesztek |
| Node.js 24 vagy újabb | loader segédprogram és a harness próbái |
| `@lmstudio/sdk` | load explicit paraméterekkel (`harness/load-model.ts`) |
| LM Studio alkalmazás | futnia kell |
| `lms.exe` | modellista (`ls`), runtime-lista, betöltött modellek (`ps`), szerver indítása és leállítása, unload; load csak a smoke tesztben |
| REST `POST /v1/chat/completions` | generálás és mérés |
| `nvidia-smi` | VRAM, GPU-kihasználtság, driver |
| A LM Studio `http-server.json` fájlja (belső) | API-port az SDK-hoz; részletek: `docs/lmstudio_load_parameters.hu.md` |
| Microsoft Edge | csak a dokumentumok PDF-exportja |

A futtató Windows-specifikus (`lms.exe` útvonala, process-ellenőrzés).

## 8. Tervezett formátumváltozások

Az első két pont a C lépésben tervezett ([követelmények](requirements.hu.md), 7. pont).

- `schema_version` minden tervben (az eredménysorokban a C3 lépés óta megvan).
- A modellenként ténylegesen használt runtime (a C3 lépés ujjlenyomata a kiválasztott runtime-ot rögzíti).
- Tesztcsomag-eredmények (minőség, tool-használat) a sebességmérés mellett.
- Jelző, hogy mérés közben nyitva volt-e a dashboard.
- Speculative decoding (24. feladat): rácsbeállítások, draft statisztikák, terhelésprofil és backend mező.

## 9. Nyitott kérdések

- Az SDK API-portjának megtalálása belső LM Studio fájl nélkül.
- A megosztott GPU-memóriába csordulás felismerése.
- Tesztrétegek véglegesítése (pytest, Vitest, Playwright).
- Kell-e második inferencia-backend (`llama-server`) a további speculative decoding módszerekhez.
- Gépfüggő beállítások: a Python-kódban a C3 lépésben kész (`configs/machine.local.json`, CR-15); a `harness/` próbái
  még maguk állítják elő a LM Studio útvonalait.

## 10. Vezérlő interfész (elfogadva 2026-11-27, D lépés)

![Vezérlő interfész](img/control.hu.svg)

A parancssor és az API ugyanazokat a core függvényeket hívja; egy core függvény egy CLI-parancs és egy API-útvonal, a
`--json` pontosan azt írja ki, amit az API visszaad. Követelmények: [követelmények](requirements.hu.md), 8. pont
(IF-01–IF-23). Megvalósítás a roadmap D2 lépésében, a webes munka előtt.

| # | Téma | Döntés | Indok |
|---|---|---|---|
| 1 | Hosszú futások indítása az API-ból | A parancssor külön folyamataként (`python -m bench.cli run …`, `… agent run …`) | A futás túléli a böngésző vagy az API újraindítását; a szünet, a leállítás és a folytatás már fájlokon át működik |
| 2 | Kimenet a felületeknek | `--json` minden eredményt adó parancson; az API ugyanezt az adatot adja | Egy adatforrás; a CLI-paritás tesztelhető |
| 3 | Egy futás állapota | Futásonként `state/runs/<id>/` a `status.json`, `control.json`, `progress.log` fájlokkal, sweep- és agent-futásnál is; az aktív futást a `state/active.json` nevezi meg, a közös `state/status.json` már nem íródik, a régebbi futásoknál olvasható marad (a D2a lépésben pontosítva) | Egy új futás már nem írja felül a régebbi állapotát; az agent-futás is kap állapotot |
| 4 | Több futás egyszerre | Egyszerre egy GPU-futás, a `state/active.json` fájlon át, sweep- és agent-futás között is | A párhuzamos terhelés elrontja a mérést |
| 5 | Élő napló | Futásonként `progress.log`; az API olvassa, később folyamatos stream is jöhet | A core előrehaladás-kimenetének csak egy fájl kell |
| 6 | CLI- és webes vezérlés egyszerre | Az utolsó kérés nyer; a `control.json` rögzíti a forrását (`cli`, `web`) és idejét, és az állapot mutatja | Egyszerű, és látszik, ki kérte |
| 7 | Agent-futás leállítása | A vezérlőfájlon át is, a stdin-leállítás mellett; szünet nincs, egy próbálkozás nem darabolható | A felület le tudja állítani az agent-futást |
| 8 | Az API stílusa | REST és JSON a `/api/v1` alatt, csak `127.0.0.1` címen | Korábbi döntések: FastAPI, helyi használat |

**Pontosítva 2026-12-03-án** (11. pont): az API minden útvonalnál külön processként a parancssort futtatja `--json`
kapcsolóval, és nem importálja a core függvényeit; egy útvonal és a CLI-parancsa továbbra is ugyanazt a JSON-t adja.

**Adatformátumok és verzióik** (2026-11-27-i állapot):

| Formátum | Hol | Verzió | Megjegyzés |
|---|---|---|---|
| Eredménysor | `results/*.jsonl` | `schema_version` 1 | Boríték `kind` és `env` mezővel; a régebbi sorok olvasáskor átalakulnak (4.3 pont) |
| Agent-trace | `results/agent/<run>/…/traces/*.jsonl` | 2 (harness) | Soronként egy esemény |
| Feladatfájl | `tasks/*.json` | 2 | A követelmények 3. pontja szerinti formátum |
| Harness futásleíró | a `run-tasks.ts` stdin-je | 2 | A core-tól a harnessnek |
| Harness próbálkozássorok | a `run-tasks.ts` stdoutja, `ATTEMPT:` és JSON | harness 0.3.0 | `{"event": "start", "task", "attempt"}` és `{"event": "end", "task", "attempt", "status", "rounds", "toolCalls", "seconds"}`; a core a futás állapotában tartja őket, a `progress.log` fájlba nem másolja (helyettük `<feladat>-<n>: started`) |
| Mintavételi profilok | `configs/sampling.json` | 1 | |
| Modellregiszter | `state/models.json` | 2 | Az 1-es formátum (két pillanatkép) olvasáskor átalakul |
| Agent-riport | `report/agent_<run>.json` | `schema_version` 1 (a D2e lépés óta), `taxonomy_version` 3 | A dashboard olvassa |
| Parancskimenet | `--json` a standard outputon | `schema_version` 1 | 6. pont; az API ugyanezt a dokumentumot adja vissza |
| Rácsfájl | `configs/*.json` | nincs | Felhasználói bemenet; a formátum a 4.1 pont |
| Futásterv, futásállapot, vezérlés, zár | `state/runs/<id>/plan.json`, `status.json`, `control.json`, `state/active.json` | `schema_version` 1 (a D2e lépés óta) | A verzió nélküli fájlt a D2e előtt írták: 0-s verzió, úgy olvasható, mint az 1-es, és nem íródik át (a `resume` a tervét a verzióval írja vissza). Újabb verziónál az olvasás a fájl nevével megáll |

## 11. Webes felület (tervezett, E és F lépés)

Elfogadva 2026-12-03-án, a webes felület kódja előtt. Követelmények: [követelmények](requirements.hu.md), 12. pont
(WEB-01–WEB-99). A webes felület a `web/` mappában van; saját mérési, kiértékelési vagy vezérlési logikája nincs, és
nem tud többet a parancssornál (1. pont).

### 11.1 Döntések

| # | Téma | Döntés | Indok |
|---|---|---|---|
| 1 | Hozzáférés a core-hoz | A szerver minden útvonalnál külön processként futtatja a `python -m bench.cli <parancs> --json` parancsot, és annak JSON-dokumentumát adja vissza; a `web/` semmit nem importál a `bench.core`-ból | A CLI-paritás a felépítésből következik (IF-02); a vékony réteg szabálya teszttel ellenőrizhető; egy core-hiba nem állíthatja le a szervert |
| 2 | Közvetlen fájlolvasás | Három csak olvasó kivétel: egy futás `progress.log` fájlja egy bájt-offsettől (10. pont, 5. döntés), a `state/active.json` annak a futásnak az azonosítójához, amelyet a szerver épp elindított, és a szerver által indított export fájljai a letöltésükhöz (WEB-103, 2026-12-06) | Egyikhez sincs CLI-parancs; a fájlokat csak olvassa |
| 3 | Hosszú futások | A `run`, `agent run`, `sequence` és `resume` a szervertől leválasztott processként indul; a szerver 10 mp-en belül a futásazonosítóval vagy a hibával válaszol (11.5 pont) | IF-04: a futás túléli a szerver vagy a böngésző újraindítását |
| 4 | Frontend | React, Vite és TypeScript; Mantine; Apache ECharts az `echarts-for-react` csomagon át; ikonok: `lucide-react`; útválasztás: `react-router`; a szövegek egy saját `t()` függvényen át az `en.json` és `hu.json` fájlból | Korábbi döntések (roadmap 3. pont); minden futásnak saját címe van; ennyi szöveghez nem kell fordítókönyvtár |
| 5 | ECharts-főverziók | Az ECharts csak akkor lép új főverzióra, ha a rögzített `echarts-for-react` támogatja (a peer dependency tartománya szerint); addig a régi főverzió marad, vagy külön döntéssel saját wrapper váltja az `echarts-for-react` csomagot | Az `echarts-for-react` közösségi projekt, és késéssel követi az ECharts főverzióit; egy saját wrapper kicsi, de több munka |
| 6 | Backend | FastAPI, uvicornnal kiszolgálva (az a HTTP-szerver, amely a FastAPI-alkalmazást futtatja); a webes függőségek csak a `web/server/requirements.txt` és a `web/frontend/package.json` fájlban szerepelnek, rögzített verzióval, a tulajdonos telepíti őket | A core és a parancssor továbbra is csak a standard könyvtárat használja |
| 7 | Buildelt frontend | Nincs gitben; a szerver kiszolgálja a `web/frontend/dist/` mappát, ha létezik; a tulajdonos buildeli, később release-asset lehet | A gitben tartott build-kimenet elavul; a felület használatához nem kell Node.js (követelmények 1. pont) |
| 8 | Címek | A szerver és a buildelt felület a `127.0.0.1:8770` címen; a Vite fejlesztői szerver a `127.0.0.1:5173` címen, amely a `/api` kéréseket a szervernek adja tovább | Csak helyi használat (IF-03) |
| 9 | Kérések ellenőrzése | A szerver elutasítja azt a kérést, amelynek a Host fejléce nem a saját címe, és azt a POST-ot, amelynek idegen az Origin fejléce; CORS-fejlécet nem küld | Különben egy másik weboldal ugyanabban a böngészőben kéréseket küldhetne egy processeket indító helyi szervernek |
| 10 | Lekérdezés | Amíg egy futás nézete nyitva van, a felület 3 mp-enként lekéri a futás állapotát, és jelzi, hogy az oldal bezárható | Amíg a roadmap 12. feladata meg nem méri a böngésző terhelését |
| 11 | Sorrend | E lépés: az olvasó nézetek és útvonalak (GET), valamint az export (POST, 2026-12-06): új mappát ír a `report/web/` alá, és egyetlen futást sem változtat meg; F lépés: a vezérlő útvonalak (POST), a Terv lépés és a kezdő mód | Az E lépésben semmi nem változtathat egy futáson; a vezérlés az ellenőrzött nézetek után jön; az export azért POST, hogy a 9. döntés Origin-ellenőrzése vonatkozzon rá (WEB-101) |

### 11.2 Komponensek és kommunikáció

![Webes felület: komponensek és kommunikáció](img/web_components.hu.svg)

- A böngésző csak a szerverrel beszél, HTTP-n és JSON-nal a `/api/v1` alatt.
- Egy rövid parancs (állapot, futáslista, kiértékelés, riport, gépellenőrzés, modellista, egy kérés, például a szünet)
  processként fut; a szerver megvárja a standard outputon a dokumentumát és a kilépési kódját.
- Egy hosszú futás leválasztott processként fut; a szerver csak elindítja és megkeresi az azonosítóját (11.5 pont).
- Mindkét fajta process ugyanazokat a core függvényeket hívja, mint parancssori használatkor; a core a mai módon írja az
  állapotfájlokat (5. és 10. pont).

### 11.3 Mappaszerkezet

| Útvonal | Feladat |
|---|---|
| `web/server/__main__.py` | Elindítja a szervert: `python -m web.server [--port 8770] [--dev]`, csak a `127.0.0.1` címen |
| `web/server/app.py` | A FastAPI-alkalmazás: regisztrálja az útvonalakat, ellenőrzi a Host és Origin fejlécet, kiszolgálja a buildelt felületet |
| `web/server/bench_cli.py` | Az egyetlen út a core felé: futtatja a `bench <parancs> --json` parancsot, a dokumentumából és kilépési kódjából HTTP-választ készít |
| `web/server/routes.py` | Az útvonaltábla: melyik útvonal melyik parancsot futtatja milyen kapcsolókkal; a parity teszt ezt olvassa |
| `web/server/exports.py` | Elindít egy `bench export` exportot egy saját mappába a `report/web/` alatt, és letöltésre visszaadja a fájljait (WEB-100–WEB-104) |
| `web/server/spawn.py` | Leválasztott processként indítja a hosszú futásokat, és a `state/active.json` fájlban megkeresi a futásazonosítót (F1 lépés, 2026-12-06) |
| `requirements.txt` | A core opcionális Python-csomagja (XlsxWriter az xlsx exporthoz), rögzített verzióval |
| `web/server/requirements.txt` | A szerver Python-függőségei, rögzített verzióval |
| `web/frontend/src/api/` | Az útvonalak típusos kliense; a lekérdező hook |
| `web/frontend/src/i18n/` | `en.json`, `hu.json` és a `t()` függvény |
| `web/frontend/src/theme/` | A design tokenek Mantine-témaként és CSS-változóként, világos és sötét változatban |
| `web/frontend/src/components/` | Közös elemek: állapotsáv, lépéssor, állapotcímke, panel, grafikonkeret |
| `web/frontend/src/views/` | Nézetenként egy mappa: áttekintés, gép, modellek, terv, mérés, kiértékelés, próbálkozás, kezdő nézetek |
| `web/frontend/public/` | A szerver által kiszolgált betűk és ikonok |
| `web/fixtures/` | Felvett `bench … --json` dokumentumok a tesztekhez és a hamis parancssorhoz |
| `web/fixtures/prepared/` | Az előkészített állapot, amelyen a fixture-ök rögzülnek (WEB-53; [tesztelés](testing.hu.md), 4. fejezet) |
| `web/tests/` | Szervertesztek, a parity teszt és az importteszt; `fake_bench.py`, a hamis parancssor; `record_fixtures.py`, amely a valódi parancssorból rögzíti a fixture-öket |
| `web/.runtime/` | Az elindított futások standard outputja és hibakimenete, indításonként egy fájlpár a `starts/` mappában, és futásazonosítónként az indítások listája a `runs/<futás>.jsonl` fájlban (WEB-120; nincs gitben) |

### 11.4 Útvonalak

Minden útvonal a `/api/v1` alatt van. A „Feltétel” oszlop azt a core- vagy parancssori bővítést nevezi meg, amelynek
előbb el kell készülnie.

| Útvonal | Parancssor | Lépés | Feltétel |
|---|---|---|---|
| `GET /runs` | `bench runs` | E | |
| `GET /runs/current` | `bench status [--jobs]` | E | |
| `GET /runs/{id}/status` | `bench status --run <id> [--jobs]` | E | WEB-31 |
| `GET /runs/{id}/log?offset=` | a `progress.log` közvetlen olvasása | E | |
| `GET /runs/{id}/evaluation` | `bench evaluate --run <id> --no-write [--in-tokens] [--out-tokens]` | E | IF-59 |
| `GET /agent-runs/{id}/report` | `bench agent report --run <id> --no-write [--tasks] [--k] [--reliable]` | E | IF-59 |
| `GET /agent-runs/{id}/attempts/{attempt}` | `bench agent show <id> <attempt> [--model]` | E | |
| `GET /machine/check` | `bench check` | E | |
| `GET /models` | `bench models list` | E | |
| `GET /task-sets`, `GET /task-sets/{name}` | `bench agent tasks [<name>]` | E | |
| `GET /grids` | `bench grids` | E | WEB-32 |
| `GET /commands` | `bench commands` | E | |
| `GET /rules` | `bench rules` | E | IF-66 |
| `GET /exports/formats` | `bench export --list-formats` | E | EX-18 |
| `POST /exports` | `bench export <run>... --format [--lang] [--with-events] --out report/web/<id>` | E | EX-16 |
| `GET /exports/{id}/download` | az export fájljainak közvetlen olvasása (egy fájl, vagy több fájl egy zipben) | E | WEB-103 |
| `POST /plans`, `/agent-plans`, `/sequence-plans` | `bench run`, `bench agent run`, `bench sequence` a `--dry-run` kapcsolóval | F | |
| `POST /runs`, `/agent-runs`, `/sequences` | `bench run`, `bench agent run`, `bench sequence` (leválasztva) | F | |
| `POST /runs/{id}/resume` | `bench resume --run <id> --source web` (leválasztva) | F | WEB-30 |
| `POST /runs/current/pause`, `POST /runs/current/stop` | `bench pause`, `bench stop` a `--source web` kapcsolóval | F | WEB-30 |
| `POST /runs/{id}/close` | `bench close <id>` | F | |
| `POST /models/refresh` | `bench models refresh` | F | |

A Terv lépés az űrlapjait a `bench commands --json` kimenetéből építi (alapértékek, választható értékek, leírások), így
a felület nem tart saját másolatot a kapcsolókról. Az üres mező a core alapértékét jelenti, amelyet az űrlap kiír; a
rácsot és a feladatkészletet a felület nem választja ki előre. A `--dry-run` terve az utolsó változás után 0,8 s-mal
újra lekérődik, és az indítás csak a látható terv beállításaira engedélyezett (F2 lépés). A rács- vagy feladatfájl úgy
kerül a parancssorhoz, ahogy a `bench grids` és a `bench agent tasks` felsorolja: relatívan vagy abszolút útvonallal
(Windows-meghajtóval, fordított perjelekkel és szóközökkel együtt); minden más szöveges érték azonosító, amely nem
kezdődhet „-” vagy „.” karakterrel. Az export útvonalai (E8 lépés, 2026-12-06) a
[követelmények](requirements.hu.md) 13. pontját és a WEB-100–WEB-116 követelményt követik. Hogy az egyes grafikus felületek mely parancsokat és kapcsolókat használják, melyeket még nem,
és melyeket hagyják ki szándékosan, azt egy szkript az útvonaltáblákból generálja a `docs/interface_coverage.md`
dokumentumba (WEB-54–WEB-56).

### 11.5 Hosszú futás indítása

![Webes felület: hosszú futás indítása](img/web_start.hu.svg)

A szerver leválasztott processként indítja a parancssort, majd 0,25 mp-enként, legfeljebb 10 mp-ig olvassa a
`state/active.json` fájlt. Ha a zár az általa indított processt nevezi meg, 202-vel és a futásazonosítóval válaszol. Ha
a process előbb kilép, a process dokumentumával válaszol (elutasítás, például mert másik futás aktív). A szerver nem
dönti el, hogy egy `resume` egy élő, szüneteltetett futást folytat-e vagy új processt indít: ezt a core dönti el, a
szerver azt adja vissza, ami történt. A szkriptelt agent-futás nem foglal zárat (IF-13), a felület nem kínálja.

A zárat az ideje alapján ismeri fel, nem a processazonosító alapján (F1 lépés, 2026-12-06): olyan zár, amely az
indítás előtt nem létezett, és az indítás után jött létre. Windowson egy virtuális környezet Pythonja saját
gyerekprocessként indítja az interpretert, így annak a processnek az azonosítója, amelyet a szerver indított, nem
egyezik a zárban lévővel. Ha ugyanezekben a másodpercekben a parancssorról is indul egy futás, azt a core elutasítja,
így nem téveszthető össze a webes indítással. A process saját processcsoportot és konzolt kap, ablak nélkül, és
kilép a szerver job objektumából, ha a job ezt engedi, így a szerver leállítása nem állítja le a futást (WEB-10).

### 11.6 Vezérlő kérések és lekérdezés

![Webes felület: vezérlő kérés és lekérdezés](img/web_control.hu.svg)

A szünet-, leállítás- és folytatáskérés a parancssoron át megy a `--source web` kapcsolóval, így a futás állapota
mutatja, hogy a kérés a webről jött (IF-14). A futtató a kérést a következő ellenőrzőpontján olvassa, mint a
parancssorból jövő kérést; a felület az eredményt a következő lekérdezéskor látja.

**Ha a szerver nem válaszol** (WEB-59–WEB-63): minden kérés jelzi egy közös kapcsolatállapotnak, kapott-e választ. Válasz
nélkül a lekérdezett nézetek 3 mp-enként, de legfeljebb 2 percig kérdeznek újra; a fejléc alatt egyetlen értesítés
jelenik meg „Újrapróbálás most” gombbal. A gomb és a kiesés utáni első válasz minden nézetadatot újratölt. A felület a
szervert nem tudja elindítani, mert egy böngészőoldal nem indíthat folyamatot a gépen; az értesítés az indító parancsot
nevezi meg. A futások a szervertől függetlenül folytatódnak (WEB-10).

**Ha az oldal régebbi, mint a szerver buildje** (WEB-74, WEB-75): egy nyitva hagyott oldal azt a kódot futtatja,
amellyel betöltődött; az újracsatlakozás az adatait tölti újra, a kódját nem. Ezért minden API-válasz tartalmazza az
`X-Bench-Web-Build` fejlécet: a kiszolgált `dist/index.html` rövid hash-ét (ez a fájl nevezi meg a build hash-elt
fájljait), amelyet a szerver a fájl változásakor újraszámol. Az oldal megjegyzi az első válasza értékét; ha egy későbbi
válasz más buildet nevez meg, a fejléc alatti értesítés újratöltést ajánl fel. Magától sosem tölt újra, így semmi nem
vész el abból, amit az oldalba beírtak. Build nélkül (fejlesztés a Vite-szerverrel) nincs fejléc és nincs ellenőrzés.

### 11.7 Válaszok és hibák

| A parancs kimenete | HTTP-státusz | Tartalom |
|---|---|---|
| 0-s kilépési kód | 200 | A parancs dokumentuma |
| Más kilépési kód eredménydokumentummal, felső szintű `error` mező nélkül (`bench check` 1: a gép nem kész; megszakítva véget ért futás: 3) | 200 | A dokumentum; a mezői mutatják az eredményt |
| Más kilépési kód hibadokumentummal, azaz felső szintű `error` mezős dokumentummal; a beágyazott `error` mező, mint az eredménysorokban, nem számít (a core elutasítása: 2; a `bench agent run`, `tasks`, `report` vagy `show` sikertelen lépése: 3) | 409 | A hibadokumentum |
| Más kilépési kód JSON-dokumentum nélkül (a parser argumentumhibája, váratlan hiba) | 500 | A standard error szövege: hiba a szerver útvonaltáblájában vagy a parancsban |
| Egy elindított hosszú futás a várakozási időn belül véget ért | 200 vagy 409 | A dokumentuma, a fenti sorok szerint |
| Nincs válasz az útvonal időkorlátján belül | 504 | A szerver hibadokumentuma |
| Érvénytelen vagy ismeretlen kérésparaméter (a parancs futása előtt ellenőrizve; futásazonosító: WEB-64) | 422 | A szerver hibadokumentuma |
| Ismeretlen útvonal | 404 | A szerver hibadokumentuma |
| Elutasított Host vagy Origin fejléc | 403 | A szerver hibadokumentuma |

### 11.8 Tesztek

| Réteg | Eszköz | Mit |
|---|---|---|
| Szerver | `unittest` a FastAPI tesztkliensével | Útvonalak, hibaleképezés, a kérések ellenőrzése; a parancssor helyett egy hamis parancs, amely a `web/fixtures/` mappából válaszol |
| Paritás | `unittest` | Az útvonaltábla minden útvonala olyan parancsot nevez meg, amely szerepel a `bench commands --json` kimenetében; a `web/` semmit nem importál a `bench.core`-ból |
| Komponensek | Vitest és React Testing Library | Nézetek és komponensek felvett dokumentumokkal; minden szövegkulcs mindkét nyelven |
| Végponttól végpontig | Playwright (F5 lépés), a rögzített Chromium és a telepített Google Chrome | A megépített felület a szerverrel és a hamis parancssorral, GPU és LM Studio nélkül: a 11.9 pont minden állapotának műveletei, nincs kérés más hosztnak; mérés közben nem fut ([tesztelés](testing.hu.md), 4.7 pont) |

A tesztek megnevezik az általuk lefedett követelmény-azonosítókat (roadmap 25. feladat). Hogyan és miért így teszteljük a projektet: [tesztelés](testing.hu.md).

### 11.9 A futások állapotai és a felület műveletei (F lépés)

2026-12-06-án, az F0 lépésben készült, a vezérlő nézetek előtt (WEB-47, WEB-131, WEB-145, WEB-148). A felület minden
állapotban az alábbi műveleteket kínálja, mást nem; minden művelet a megnevezett parancsot futtatja a 11.4 pont
route-jain át. A szünet, a leállítás és a folytatás `--source web`-bel megy (WEB-119); az a folytatás, amely új
processt indít, leválasztva indítja (11.5 pont). A „Részeredmények” és a „Kiértékelés” a Kiértékelés nézetet nyitja
meg, és semmit nem változtat. A döntés a core-é marad: egy általa elutasított kérésnél az üzenete látszik (WEB-135). A webes felület ezeket a táblázatokat egy
helyről veszi (`web/frontend/src/views/control/actions.ts`, soronként tesztelve); ezt használja a futás Mérés nézete és a
Terv lépés befejezetlen futásainak listája (F3 lépés). A kezdő oszlop a `web/frontend/src/views/beginner/beginner.ts`
fájlból jön, szintén soronként tesztelve; ezt használja a kezdő Mérés nézet és a kezdő indítóoldal befejezetlen
futásainak listája (F4 lépés).

**Sweep, és egy sorozat a sweep fázisában.** Az élő futásnak szóló kérés az aktív futáshoz megy (a `bench pause` és a
`bench stop` parancsnak nincs `--run` kapcsolója); a lemezről folytatás sorozatnál a sorozatot nevezi meg.

| Állapot | Műveletek (haladó) | Parancs | Kezdő szöveg és műveletek |
|---|---|---|---|
| `starting` | Leállítás, Leállítás most | `bench stop [--now]` | „Indul…”; Leállítás |
| `running` | Szünet, Szünet most, Leállítás, Leállítás most | `bench pause [--now]`, `bench stop [--now]` | százalék; Szünet, Leállítás |
| `running`, függő szünet- vagy leállításkérés | A kérés visszavonása; Leállítás most, hacsak nem egy azonnali leállítás függ | `bench resume`; `bench stop --now` | „Hamarosan szünetel” vagy „Hamarosan leáll” |
| `paused` kérésre | Folytatás, Leállítás | `bench resume`, `bench stop` | „Szünetel”; Folytatás, Leállítás |
| `paused`, a gép nem kész | Szünetben tartás, Leállítás | `bench pause` (leállítja az automatikus újraellenőrzést), `bench stop` | „A gépre vár” az okkal; Leállítás |
| `stopped`, vagy a processe megszűnt | Folytatás, Folytatás az N. jobtól, A hibásak újramérése¹, Részeredmények, Lezárás | `bench resume --run <id> [--from N] [--redo-failed]`; `bench close <id>` | „Leállítva” vagy „Megszakadt”; Folytatás, Lezárás |
| `aborted` | Folytatás, A hibásak újramérése¹, Folytatás az új környezettel, Részeredmények, Lezárás | `bench resume --run <id> [--redo-failed] [--allow-env-change]`; `bench close <id>` | az ok; Folytatás, Lezárás |
| `done` | Kiértékelés, Újra az N. jobtól, A hibásak újramérése¹ | `bench resume --run <id> --from N`, `bench resume --run <id> --redo-failed` | az eredménykártyák (WEB-146) |
| `closed` | Kiértékelés (csak olvasás) | – | „Lezárva” |
| `unknown` | Részeredmények, Lezárás | `bench close <id>` | csak haladó |

¹ Csak ha az állapot hibás jobot jelez (a `failed` 0-nál nagyobb, WEB-157); ha a szám nem ismert (a futáslista egy
sora, egy sorozat), felkínálja.

**Agent-futás, és egy sorozat az agent fázisában.** Egy agent-futás sosem szüneteltethető és nem folytatható (5. pont).

| Állapot | Műveletek (haladó) | Parancs | Kezdő |
|---|---|---|---|
| `starting`, `running` (a gépre várással együtt) | Leállítás, megerősítéssel (WEB-132) | `bench stop` | a kezdő nem indít ilyet (WEB-144) |
| `running`, függő leállítás | nincs: a leállítás nem vonható vissza | – | |
| `stopped`, `aborted`, vagy a processe megszűnt | Részeredmények, Lezárás | `bench close <id>` | |
| `done` | Kiértékelés | – | |
| `closed` | Kiértékelés (csak olvasás) | – | |
| `unknown` | Részeredmények, Lezárás | `bench close <id>` | |

**A sorozat egészként.** Egy sorozat két futása a sorozat műveleteit mutatja, nem a sajátját. A sweep fázisában
`stopped`, `aborted` vagy megszűnt állapotban véget ért sorozat `bench resume --run <sorozat>` paranccsal folytatható
(T10, a sweepre a `--from`, `--redo-failed` és `--allow-env-change` kapcsolóval); az agent fázisában véget ért csak
Részeredményeket és Lezárást kínál (`bench close <sorozat>`). Egy `done` sorozat mindkét futására Kiértékelést kínál.

**Új mérés.** Amíg egy futás aktív, az indítás tiltott (WEB-127). Amíg egy futás `stopped`, `aborted`, `unknown`
állapotú, vagy a processe megszűnt, egy új mérés előbb ezeket a futásokat sorolja fel a fenti műveletekkel (WEB-128).

## 12. A core adattermékei és fogyasztóik

Rajzolva 2026-12-05-én a követelmények 13. pontjához: mit állít elő a core, melyik parancson át adja ki, és ki
használja. Az ábrát a `tools/make_diagrams.py` generálja (`data_flow`); ha új parancs, forrás vagy fogyasztó jön,
frissíteni kell.

![A core adattermékei és fogyasztóik](img/data_flow.hu.svg)

**Az ábra szabályai**

- Minden fogyasztó parancson át kapja a core adatait, sosem a core importálásával: a terminál a szöveges kimenetet
  olvassa, a webszerver ugyanazt a parancsot futtatja `--json` kapcsolóval (WEB-01, WEB-02), és egy későbbi
  MCP-szerver (28. feladat) is így tesz. A core egy függvénye egy parancs.
- A forrásokat csak a core olvassa. A tervezett parancsok közül csak az annotációk (RA) írnak forrást; ezek írási
  műveletek, ezért nem részei az E lépésnek, amely csak olvas.
- Az exportot (EX) a core írja fájlokba; a webszerver csak letöltésre kínálja őket, és egy export CSV-fájljait egy
  zip-fájlba csomagolja.
- A modellismertető (MO) és az ajánló (AD) minden hívásnál az összes forrásból számolja a válaszát, így egy új modell
  vagy futás azonnal beszámít; az ajánló az ismertető adatait használja, ugyanazokkal a kizárásokkal (AD-09).

**Termékek**

| Termék | Parancs | Fogyasztók | Állapot |
|---|---|---|---|
| Sweep-kiértékelés: ajánlás modellenként és kontextusonként, Pareto-front | `bench evaluate --json` | terminál, Kiértékelés nézet, export | megvan |
| Agent-riport és próbálkozás-részletek: pass rate intervallummal, hibakategóriák, trace a szabályokkal | `bench agent report --json`, `bench agent show --json` | terminál, Kiértékelés és próbálkozás nézet, export | megvan |
| Szabályszövegek | `bench rules --json` | webes nézetek, export (`--lang hu`) | angol és magyar szövegek a core-ban (`failures.RULES`, `RULES_HU`); a parancs megvan (IF-65, IF-66) |
| Futáslista | `bench runs --json` | terminál, Áttekintés | megvan; az annotációk a sorokban tervezettek (RA-09) |
| Futásannotációk: kitűzés, címke, kizárás | `bench runs --pin`, `--label`, `--exclude` | terminál, Annotációk nézet, modellismertető, export | tervezett (RA-01–RA-08) |
| Gépellenőrzés és környezet | `bench check --json` | terminál, Gép nézet, az export Leírás lapja | megvan, az `environment` mezővel (IF-64) |
| Modellregiszter | `bench models list --json` | terminál, Modellek nézet, modellismertető | megvan |
| Exporttáblák oszlopleírással | `bench export` | exportfájlok, Export nézet | megvan a négy formátumban (EX-01–EX-21) |
| Modellismertető | `bench overview` | terminál, ismertető nézet, ajánló | tervezett (MO-01–MO-09) |
| Ajánlás feladatprofilonként | `bench advise` | terminál, Ajánló nézet | tervezett (AD-01–AD-10) |
| LM Studio preset fájl, MCP-szerver | nincs eldöntve | LM Studio, MCP-kliensek | később (követelmények 13. pont, 2. döntés; roadmap 28. feladat) |
