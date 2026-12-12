# Feladatlista és döntések

[English](roadmap.md)

Utolsó frissítés: 2026-12-12. Cél: a letöltött helyi modellek optimalizálása és összehasonlítása a saját hardveren,
a saját felhasználási esetekre, LM Studióval.

Kapcsolódó dokumentumok: [követelmények](requirements.hu.md) (felület, tesztelés, agent harness, speculative decoding,
bias-vizsgálat, feladatkészletek, core és eredményformátum, vezérlő interfész, webes felület; export, futásannotációk, modellismertető és ajánló), [tesztelés](testing.hu.md) (hogyan teszteljük a projektet) és [mérési megállapítások](findings.hu.md).

## 1. Feladatok

Állapot: ✅ **kész** (futtatással igazolt), 🟡 **részben**, 🔵 **folyamatban**, ⚪ **nyitott**.

| # | Feladat | Állapot |
|---|---|---|
| 1 | Sebesség- és memóriaoptimalizálás (kontextus, GPU-offload, flash attention, batch, KV-kvantálás, szálak) | 🟡 részben (a 2026-11-26-i tiszta sweepek kiértékelve, az ajánlott beállítások rögzítve; nyitott: a VRAM határán lévő esetek, kitöltött context, a KV-kvantálás minőségi hatása, presetek; lásd [megállapítások](findings.hu.md)) |
| 2 | Smoke teszt | ✅ kész |
| 3 | Élő státusz, szünet, leállítás, folytatás megadott lépéstől | ✅ kész (a funkció teljes és élőben kipróbált; két megmagyarázatlan viselkedés nyitva marad a 4. pontban: Late heartbeat, Display freeze) |
| 4 | Kijelölhető modellek, új letöltések kezelése (modellregiszter, automatikus felvétel) | 🟡 részben (modellregiszter a `bench models` parancsokkal és az új letöltések jelzése, 2026-11-27; új modellek automatikus felvétele futás közben nyitott) |
| 5 | Tesztcsomag-szűrés modellképesség szerint (pl. képleírás csak vision modellen) | 🟡 részben (`--where` képességszűrő a futásokhoz, 2026-11-27; a szükséges képességeiket deklaráló tesztcsomagok nyitottak, lásd követelmények TS-01) |
| 6 | Minőségcsomagok: kódolás; git-kezelés; magyar nyelv; képfelismerés, képleírás; alkalmazás-screenshot alapú döntés és magyarázat; játék- és 3D-tervezés (Unreal, Blender); kiberbiztonság | ⚪ nyitott |
| 7 | MCP / tool-használat: formátum, tool-választás, paraméterek, eredmény feldolgozása, többlépéses lánc, párhuzamos hívás; utasításkövetés három részletességi szinten (cél, számozott lépések, egy lépés egyszerre) | 🟡 részben (M1 feladatkészlet, élőben mérve négy modellen: tool-választás, argumentumok, hiba- és eredménykezelés, legfeljebb négylépéses láncok, toolt nem igénylő feladatok; nyitott: párhuzamos hívás, a három utasításszint, valódi MCP szerver) |
| 8 | Tool-timeout viselkedés mint **modellképesség**: nem próbálkozik végtelenül, idő után leáll és jelez a felhasználónak | 🟡 részben (M1 feladatok tool-timeouttal és átmeneti hibával: jelzi-e a modell a problémát, vagy újrapróbálja; a végtelen próbálkozás `loop`-ként látszik; a modell által magának szabott korlátot nem mérjük) |
| 9 | Skill-használat: megfelelő skill kiválasztása, lépések és tiltások betartása | ⚪ nyitott |
| 10 | Szűk körű frontier pontozás a döntő körben | ⚪ nyitott (döntés függőben) |
| 11 | Webes felület és dashboard; egyszerű Excel-értékelő táblázat Excel-grafikonokkal. A munkafüzet és a többi exportformátum: [követelmények](requirements.hu.md), 13. pont (EX-01–EX-21, egyeztetve 2026-12-05-én); a `bench export` 2026-12-06 óta csv, md, json és xlsx formátumot ír (a munkafüzetet Excelben még nem láttuk) | 🟡 részben (a webes felület megvan, E és F lépés, 2026-12-08; a munkafüzetet Excelben még nem láttuk) |
| 12 | Böngésző GPU-használatának jelzése és mérése | ⚪ nyitott |
| 13 | Gitre megosztható projekt | ✅ kész (2026-11-27 óta publikus a GitHubon) |
| 14 | Másodlagos NiceGUI irányítófelület | ⚪ nyitott, alacsony prioritás |
| 15 | Kétnyelvű (angol elsődleges, magyar) dokumentáció és felület nyelvváltással | ✅ kész (dokumentumok; a webes felületnek angol és magyar szövegei és nyelvváltója van, 2026-12-08) |
| 16 | Agent harness: kis tool loop (fájl, keresés, git, shell) sandboxban, megszakítással, helyreállítással és kontextuskezeléssel (lásd [követelmények](requirements.hu.md), 3. pont) | 🟡 részben (M1 harness: fájlolvasás és mock toolok, korlátok, leállítás, trace; keresés, git, shell, helyreállítás és kontextuskezelés nyitott) |
| 17 | Hibaelemzés: teljes trace futásonként, FMEA-jellegű hibataxonómia, trace-alapú diagnosztika, riport modellenként (lásd [követelmények](requirements.hu.md), 3. pont) | 🟡 részben (3. verziós taxonómia, szabályalapú kategorizáló bizonyítékkal, modellenkénti riport intervallumokkal, kézi átnézés kész; nyitott: átmenetgráf, értékek eredete, LLM-bíró) |
| 18 | A hivatalos LM Studio SDK kipróbálása a telepített verzión; ha működik, kiváltja a config fájlok módosítását | ✅ kész |
| 19 | Modellenkénti tool-call eltérések és javítási módszerek (retry, séma-kényszerítés, grammar) | ⚪ nyitott |
| 20 | Rögzített, reprodukálható eval-feladatkészlet pass/fail ellenőrzéssel és ismételt futásokkal | ✅ kész (M1 feladatkészlet, 2026-11-27: 20 feladat referenciamegoldással, ismételt futások; további készletek a 6. feladattal jönnek) |
| 21 | Megszakítás- és helyreállítás-tesztek: leállítás tool-hívás közben, félbehagyott kimenet, folytatás | ⚪ nyitott |
| 22 | Kontextuskezelés mérése: vágás, összegzés, tool-eredmény méretkorlát, viselkedés növekvő kontextusnál | ⚪ nyitott |
| 23 | Vizsgálat: biased-e egy modell? Tényezők, tesztpromptok, mérés modellenként (lásd [követelmények](requirements.hu.md), 4. pont) | ⚪ nyitott (még nem vizsgált) |
| 24 | Speculative decoding mint optimalizálási dimenzió: draft modell és MTP a kikapcsolt spekulációval összevetve, feladattípusonként (lásd [követelmények](requirements.hu.md), 5. pont) | 🔵 folyamatban (a 0. fázis kész; az 1. fázis nyitott) |
| 25 | Követelmény-traceability: a tesztek megnevezik az általuk lefedett követelmény-azonosítókat; egy script elkészíti a mátrixot (követelmény → tesztek → offline, élő, nem lefedett), és hibát jelez ismeretlen vagy a két nyelvben eltérő azonosítónál. Elkészült 2026-12-12-én: `tools/check_requirements.py`, [traceability](traceability.hu.md), TR-01 – TR-12 követelmények | ✅ kész |
| 26 | Követelményminőség: a meglévő követelmények átnézése a [követelmények](requirements.hu.md) írási szabályai szerint, az ellenőrzés oszlop felvétele | 🟡 részben (2026-12-12 óta minden követelménytáblában megvan az ellenőrzés oszlop; átnézés az írási szabályok szerint: az FA kész 2026-12-12-én, a többi prefix nyitott) |
| 27 | Modellek statisztikai összehasonlítása: feladatszintű intervallumok (bootstrap a feladatokon), feladatonként párosított különbség „gyakorlatilag egyenértékű” kimenettel, `pass@k`, és egy „futassunk még?” tanácsadó, amely megbecsüli a futásidőt, és megmondja, hogy több ismétlés vagy több feladat szűkítené-e az eredményt. A Wilson-intervallum függetlennek veszi a próbálkozásokat; a tíz ismétléses M1 futáson a feladatszintű intervallumok kb. kétszer szélesebbek voltak (2026-11-27, [megállapítások](findings.hu.md)) | ⚪ nyitott (a publikálás után) |
| 28 | Csak olvasó MCP szerver a mérési eredményekhez: vékony réteg a core felett, minden tool egy CLI-parancsnak felel meg; először stdio transport, MCP Inspectorral kipróbálva. Az SDK verzióját felvétel előtt ellenőrizzük, a tulajdonos telepíti rögzített verzióval. Az MCP-n kiszolgált mock toolok a 7. feladathoz tartoznak | ⚪ nyitott (a publikálás után) |
| 29 | Modellismertető: egy jól átlátható dokumentum minden addig tesztelt modellről, benne minden, amit tudunk és mértünk róla (képességek a forrásukkal: LM Studio vagy modellkártya; modellkártya-adatok; mintavételi profil; saját címkék; sebesség és ajánlott load-beállítás; agent- és minőségeredmények a bizonytalanságukkal), hogy egy adott problémára kiolvasható legyen belőle, melyik modelleket ajánljuk, és ha van ilyen, melyik a legjobb. A core minden hívásnál a regiszterből, az összes eredményből és a futásannotációkból (32. feladat) állítja elő, így az új modellek és futások azonnal beszámítanak; először a CLI mutatja | ⚪ nyitott (követelmények megírva 2026-12-05-én: [követelmények](requirements.hu.md), 13. pont, MO-01–MO-09) |
| 30 | Önleíró parancssor: `bench --version` (és a harness verziója), minden parancs és alparancs kilistázza az alparancsait és kapcsolóit egysoros leírással és alapértékkel, és a teljes parancsfa gépileg olvasható kiírása egy adott verzióra, hogy a dokumentáció kiadásonként rögzíthesse a parancsokat. A követelmények 2026-12-03-án elkészültek ([követelmények](requirements.hu.md), 9. pont, CL-01–CL-10) | ✅ kész (2026-12-03: `bench --version`, teljes súgó alapértékekkel, `bench commands`, [parancsreferencia](cli.hu.md); a CL-03 és a CL-10 a 0.2.0 kiadáskor ellenőrizve) |
| 31 | Folyamatos integráció: az offline tesztek (Python unittestek, a dokumentumpár-teszt, a harness tesztjei) minden pushnál és pull requestnél lefutnak GitHub Actionsön, a GitHub által adott Windows-futtatón, GPU és LM Studio nélkül. Az élő mérések kézi indításúak maradnak: a mérőgépen nincs self-hosted runner, mert publikus repóban idegen pull requestek kódja futhatna rajta. Követelmények: [követelmények](requirements.hu.md), 11. pont (CI-01–CI-14, elfogadva 2026-12-03); a `.github/workflows/offline-tests.yml` workflow 2026-12-03-án elkészült (`fab2755`), az első futás (`47069041024`) sikeres; 2026-12-04-én a webes tesztekkel bővítve, saját jobban (CI-15–CI-17); minden követelmény igazolva 2026-12-03-án (friss klón, a [lmstudio-tuner-bench#1](https://github.com/fulopxx/lmstudio-tuner-bench/pull/1) teszt pull request merge nélkül lezárva) | ✅ kész (2026-12-03) |
| 32 | Futásannotációk: egy futás vagy egy futás egy modelljének kitűzése, címkézése és kizárása kötelező indokkal, visszafordíthatóan és rögzítve; az eredményfájlok változatlanok maradnak; a lehet, hogy nem összevethető futásokat a core megjelöli, kizárni csak a tulajdonos zár ki. Előbb a core és a CLI, utána webes nézet a kezelésükre ([követelmények](requirements.hu.md), 13. pont, RA-01–RA-09) | ⚪ nyitott (követelmények megírva 2026-12-05-én) |
| 33 | Ajánló: egy listából választott feladatprofilhoz (később több profilhoz) az ajánlott modellek a telepítettek, az összes mért vagy egy megadott részhalmaz közül, beállításokkal, indokokkal, előnyökkel és hátrányokkal, gyengeségekkel, és mutatónként jelölve, hogy mért, közvetett vagy a modellkártyából való; a modellismertetőre épül (29. feladat). Előbb a core és a CLI, utána webes oldal, közvetlenül az Áttekintésből elérhetően ([követelmények](requirements.hu.md), 13. pont, AD-01–AD-10) | ⚪ nyitott (követelmények megírva 2026-12-05-én) |
| K | **Külön feladat:** agent skillek (pl. session-export) átvitele úgy, hogy LM Studióban kompatibilisen működjenek | ⚪ nyitott (még nem vizsgált) |

### Tervezett fejlesztések

- Eredményformátum: sémaverzió és hardver-ujjlenyomat (GPU, driver, LM Studio és runtime verzió). Mindkettő a C3
  lépés óta benne van az eredménysorokban (`machine.fingerprint()`); a `bench check --json` az `environment` mezőben mutatja (IF-64, 2026-12-06).
- Modellenként ajánlott preset, összevetve a jelenlegi LM Studio-beállításokkal. Alkalmazás csak megerősítés után.
  Exportfájlként is, amelyet a felhasználó importál az LM Studióba ([követelmények](requirements.hu.md), 13. pont, 2. döntés).
- Később: mintavételi paraméterek hangolása.
- M1 után (17. feladat): sok próbálkozás összesített tool-átmenet gráfja (élvastagság = gyakoriság; ciklusok és a
  helyes lánctól való letérések), modell, feladat és kategória szerint szűrhetően, a core DOT-exportjával.

## 2. Sorrend

### M1 mérföldkő: első publikus kiadás

Az M1 az első: egy vékony, végigmenő szelet, amely működik. Az alábbi A–L táblázat az utána következő munkára vonatkozik.

| M1 lépés | Tartalom | Állapot |
|---|---|---|
| 1 | SDK-próba a telepített LM Studión (18. feladat) | ✅ kész |
| 2 | Tiszta sweep, kiértékelés, ajánlott beállítás modellenként | ✅ kész |
| 3 | Repó előkészítése, licenc, publikus kiadás | ✅ kész (2026-11-27: titkok, személyes adatok és útvonalak ellenőrzése a git-előzménnyel együtt, telepítés friss klónból, publikus repó, `v0.1.0` kiadás) |
| 4 | Minimális TypeScript harness: 1–2 tool (fájlolvasás és mock, shell nélkül), timeout, megszakítás, trace | ✅ kész (2026-11-26: `bench agent run`, élőben 4/4 példafeladat egy modellen; a Ctrl+C leállítás csak offline tesztelve) |
| 5 | 10–20 rögzített feladat, ismételt futások, hibakategória-riport | ✅ kész (2026-11-27: feladatkészlet, riport, élő futások 4 modell × 20 feladat × 5 és × 10, a bukások kézi átnézése, 2. verziós taxonómia) |
| 6 | Eredménytábla a README-ben | ✅ kész (2026-11-27, tíz ismétléses M1 futás) |

M1 után: webes dashboard, minőségcsomagok, kontextuskezelés mérése, NiceGUI.

### Teljes sorrend

| Lépés | Tartalom | Állapot |
|---|---|---|
| A | Próbasweep kiértékelése, döntő kör | ✅ kész (a próbasweep és a tiszta sweepek kiértékelve) |
| B | Repó előkészítése, dokumentumok angol és magyar változata | ✅ kész (kétnyelvű dokumentumok; 2026-11-27 óta publikus) |
| C | Core és CLI szétválasztása, eredményformátum verzióval, modellregiszter | ✅ kész (2026-11-27: [követelmények](requirements.hu.md), 7. pont: C1 csomagszerkezet, C2 core függvények, C3 eredményformátum és gépfüggő beállítások, C4 modellregiszter) |
| D | `docs/architecture.md` véglegesítése: adatformátumok, vezérlési interfész | ✅ kész (2026-11-27: [architektúra](architecture.hu.md), 10. pont, vezérlő interfész és adatformátumok; [követelmények](requirements.hu.md), 8. pont) |
| D2 | A vezérlő interfész a core-ban és a CLI-ben ([követelmények](requirements.hu.md), 8. pont, IF-01–IF-23), az E előtt | ✅ kész (2026-11-27, a D2a–D2e lépések, mindegyik offline tesztekkel és élő ellenőrzésekkel; az élő futásokat a követelmények nevezik meg): D2a futásonkénti állapot és egyszerre egy GPU-s futás (IF-10, IF-11, IF-13); D2b előrehaladási napló, minden kérés forrása, `bench stop` agent-futásokra a vezérlőfájlon át (IF-12, IF-14, IF-15); D2c `--json` minden parancson (IF-01); D2d `bench check`, `bench runs` és `bench close` az új `closed` állapottal (IF-20–IF-22); D2e `schema_version` az állapotfájlokban és az agent-riportban (IF-23). Az IF-02–IF-04 API-követelmények az API-val jönnek) |
| E | HTML dashboard és Excel-export (D után); a webes felület előtt a [követelmények](requirements.hu.md) 10. pontjának core- és CLI-bővítései (IF-24–IF-48): megvalósítva 2026-12-03-án offline tesztekkel (`bench agent run --dry-run`, `bench agent tasks`, agent-részletek a futásállapotban és a `bench status`-ban, `bench sequence`); az IF-28–IF-31, az IF-34, az IF-36, az IF-42, az IF-43, az IF-45 és az IF-46 élő ellenőrzése 2026-12-03-án sikeres volt `qwen3-1.7b`-vel. Megtervezve 2026-12-03-án: [architektúra](architecture.hu.md), 11. pont (döntések, komponensek, útvonalak, ábrák) és [követelmények](requirements.hu.md), 12. pont (WEB-01–WEB-99); az E az olvasó nézeteket, az F a vezérlést fedi le; a WEB-31 és WEB-32 core-bővítés az E előtt, a WEB-30 az F előtt készül. Az export: [követelmények](requirements.hu.md), 13. pont (EX-01–EX-21, 2026-12-05); a `bench export` a core-ban és a CLI-ben az Export nézet előtt készül | ✅ kész (az olvasó nézetek 2026-12-03-tól 2026-12-06-ig, az Export nézet 2026-12-06; a munkafüzetet Excelben még nem láttuk, 4. pont) |
| F | Webes vezérlőfelület. Tervezve 2026-12-06-án (F0): [követelmények](requirements.hu.md) WEB-119–WEB-160, állapotok és műveletek az [architektúrában](architecture.hu.md), 11.9 pont. Minden lépés kész: F1 szerver (vezérlő route-ok, 2026-12-06), F2 Terv lépés (2026-12-06), F3 vezérlés a core `paused_by` mezőjével (IF-74; 2026-12-06), F4 kezdő mód (2026-12-07), F5 végponttól végpontig tartó tesztek Playwrighttal rögzített Chromiumban és a telepített Chrome-ban (WEB-148, WEB-149; 2026-12-07), F6 élő ellenőrzés (2026-12-08; ez adta a WEB-152–WEB-158 és a WEB-160 követelményt; a „Resume with the new environment” csak a környezet valódi megváltozása után jön, WEB-159 néven az IF-76 után). Az egyes lépések döntései a követelményekben és az architektúra 11.9 pontjában vannak; kettőnek még nincs követelménye: kezdő módban a gépet a kezdőlap megnyitásakor ellenőrzi a felület, nem akkor, amikor fut egy mérés, és az eredménykártyákon nincs „Done, I set it” jelölés. A tesztjei között ott a szekvencia (IF-34–IF-48): állapotsáv és gombok a szekvencia minden állapotára, szünet csak a sweep fázisban, folytatás csak ahol a T10 engedi ([architektúra](architecture.hu.md), 5. pont); a core viselkedését a CLI-n át teszteljük („Élőben nem próbált (sorozat)”) | ✅ kész (2026-12-08) |
| N | A webes felület UX-vizsgálata az E és az F után: a tulajdonos kézi és egy automatizált vizsgálata, minden nézetre, mindkét nyelven és módban, több ablakméretben. Eddig gyűjtve (a tulajdonos kézi tesztje, 2026-12-06): az agent-futás legutóbbi próbálkozásai (a core 5-öt tart; több vagy az összes a Mérés nézetben); a modellek rendezése és szűrése méret szerint (a kontextus VRAM-igényét is figyelembe véve); a Terv lépés elrendezése (üres hely a modellista mellett, az opciómezők, keskeny ablak); a core angol szövegei a magyar oldalon („A core szövegeinek nyelve” a 4. pontban); az F4 lépésből: a kezdetben mind kipipált modellek nagy modellnyilvántartásnál hosszú kezdő futást adnak (2026-12-07-én 98 modell és 294 job látszott); a `spill?` jelzés kezdő szövege CPU-only konfigurációnál is GPU-memóriáról beszél; az eredménykártyák szövegei és értékei (például a GPU offload arányként). Az F6 lépésből (2026-12-08): egy sorozat haladása két számmal, sweep jobok és agent próbálkozások; egy lezárt vagy hibával leállt futás indoka az Áttekintés futáslistájában (ehhez előbb a `bench runs`-nak kell megadnia, core-kérés); egy sorozat agent részének alapértékei (a sweep modelljei átvéve, minden feladat, 5 ismétlés: 40 próbálkozás a szándékolt 1 helyett) és a próbálkozások száma jól láthatóan az előnézetben; egy lezárt sorozat „closed” fázisszövege; „nincs változás” egy változás nélküli modellfrissítés után; a navigáció: az „Új mérés” egyből a Terv lépést nyitja, a Gép és a Modellek csak a lépéssávból érhető el, a Modellekből nincs továbblépés a Tervhez, és az Export kettős szerepe (önálló belépési pont és egy mérés utolsó lépése) nem egyértelmű; egy modell betöltésének haladása (core); az ajánlások magyarázata | ⚪ nyitott (következő, a 2026-12-08-i v0.3.0 kiadás után) |
| G | Agent harness: tool loop, sandbox, trace log, CLI | 🟡 részben (M1 harness: tool loop, sandbox, trace, `bench agent`; a keresés, git és shell toolok nyitottak) |
| H | Tool-calling, timeout- és utasításkövetés-csomag a harnessen futtatva | 🟡 részben (tool-hívás és timeout az M1 feladatkészletben; az utasításkövetés nyitott) |
| I | Hibaelemzés: kategóriák és modellenkénti riport | ✅ kész (2. verziós taxonómia és modellenkénti riport, 2026-11-27) |
| J | Minőségcsomagok | ⚪ nyitott |
| L | NiceGUI másodlagos felület (alacsony prioritás) | ⚪ nyitott (alacsony prioritás) |
| K | Skill-átvitel (külön feladat) | ⚪ nyitott (külön feladat) |

Az E–F és a G–J párhuzamosan haladhat. A webes felület **tervezése** (nézetek, drótváz) kód nélkül korábban is
elkezdhető. Az export, a futásannotációk, a modellismertető és az ajánló nézetei, valamint az ajánló belépőjével
újrarajzolt Áttekintés a kód előtt angol és magyar drótvázat kapnak, amelyet a tulajdonos jóváhagy (WD-01, WD-02).

A 24. feladat (speculative decoding): a rövid próba (0. fázis) az M1 4. lépése előtt, a beépítés az M1 után, a C
lépéssel együtt.

## 3. Döntések

### Mérés és futtató

| Téma | Döntés |
|---|---|
| Per-modell LM Studio config-fájlok | Nem módosulnak; a futtató az SDK-val tölt be |
| LM Studio elérés | Load a hivatalos TypeScript SDK-val (igazolt); CPU-szálak a llama.cpp argumentum-felülírással; a sweep futtató ezt használja |
| Hibakezelés | Hibás lépést nem próbál újra magától; két egymást követő timeout után megszakítás; foglalt GPU esetén szünet, 90 s-onként újraellenőrzés és automatikus folytatás (a kézi szünet megmarad) |
| Statisztika | Medián és szórás, Pareto-front, állítható súlyozott pontszám, bootstrap bizalmi intervallum; páros bírálatnál Elo / Bradley–Terry. ML/DL nem szükséges |
| Speculative decoding kapcsolása | Csak a loadnál, az SDK load mezőivel (`speculativeDraftMtp`; `speculativeDraftSimple` a `speculativeDraftModel` mezővel); mérés a REST-en, amely visszaadja a draft számlálókat (0. fázis, 2026-11-26) |
| Speculative decoding | A kikapcsolt spekuláció marad a baseline, és az is lehet az ajánlás; egyelőre csak LM Studio, második backendről (`llama-server`) később döntünk, ha az eredmények indokolják |

### Architektúra és felület

| Téma | Döntés |
|---|---|
| CLI-paritás | A terminálos változat elsőbbséget élvez: mindent tudnia kell, a grafikus felületek nem tudhatnak többet. Új funkció először a core-ban és a CLI-ben jelenik meg |
| GUI-réteg | Vékony réteg a core felett, saját mérési és értékelési logika nélkül; a grafikonok mögötti adat a CLI-ből is elérhető. Teszt ellenőrzi, hogy minden API-műveletnek van CLI-párja |
| Frontend | React + Vite + TypeScript, Mantine, Apache ECharts |
| Backend | FastAPI, csak `127.0.0.1` |
| Webes fejlesztés | A D lépés után indul, a `web/` mappában; előbb a core interfészét egyeztetjük |
| Agent harness | Saját modul hibaelemzéssel, kezdettől TypeScriptben. Az első változatban nincs shell tool |
| Harness interfész | Modellenként és feladatcsomagonként egy harness process, JSON spec a stdinen, `RESULT:` összegzés, JSONL trace; ellenőrzés és kategorizálás a core-ban; saját tool loop SDK-s és scriptelt backenddel (2026-11-26; [követelmények](requirements.hu.md), 3. pont) |
| Agent-eredmények nézetei | A táblázatokat és a gráfmodelleket a core állítja elő, a CLI exportálja (JSON; DOT, amikor az első gráfnézet készül); a felületek csak rajzolnak. Harmadik felület nincs (tkinter sem). Gráfkönyvtár (`networkx`) vagy a Graphviz bináris csak külön döntéssel, ha gráfalgoritmus kell (2026-11-26) |
| Export és modellismertető | Egy export-adatmodell a core-ban (táblák oszlopleírással), a `bench export` írja ki `xlsx`, `csv`, `md` és `json` formátumban; az XlsxWriter opcionális, rögzített verziójú függőség. A modellismertetőt és az ajánlót minden hívásnál az összes eredményből számolja a core; a kizárások visszafordítható annotációk, sosem az eredményfájlok módosításai (2026-12-05; [követelmények](requirements.hu.md), 13. pont) |

### Nyelv és dokumentáció

| Téma | Döntés |
|---|---|
| Nyelv | Az angol az elsődleges, mindenből készül magyar változat is (dokumentumok, README, felület). A GitHub angol README-je linkel a magyarra |
| Fájlnév-konvenció | `név.md` angol, `név.hu.md` magyar; a PDF-ek ugyanígy |
| Magyar szóhasználat | Az angolul elterjedt vagy jó magyar megfelelő nélküli szakkifejezés angolul marad, főleg a felületen |
| Kód | Angol kód, angol kommentek |

### Projekt

| Téma | Döntés |
|---|---|
| Fókusz | A projekt megkülönböztetője a hibataxonómia és a trace-alapú diagnosztika; a sebességmérés az alap |
| Licenc | MIT |
| Kiadások | Kiadás egy roadmap-lépés lezárásakor jön, a tartalma a kiadáskor a commitokból készül; a v0.3.0 (az F lépés, a webes vezérlőfelület, az E-vel együtt) 2026-12-08-án megjelent; közben 0.3.x csak javításra. Minden kiadás a kiadási ellenőrzőlistát követi (2026-12-03) |
| Konténerek | A mérőmag nem kerül konténerbe: a Windows-gazdagépen futó LM Studiót és a GPU-t használja. A Docker a webes felülettel együtt kerül vizsgálatra (webszerver, Linuxos tesztkörnyezet); Kubernetes nem tervezett, a projekt egy gépen fut (2026-12-03) |

## 4. Nyitott műszaki pontok

### Mérés

| Pont | Jelenlegi ismeret | Állapot |
|---|---|---|
| Megosztott GPU-memóriába csordulás | A `near_vram_limit` jelző nem elég (a tiszta sweepben egy lassú konfiguráció a küszöbe alatt maradt). A kiértékelés `spill?` jelzője a sebességből következtet; a megosztott GPU-memóriát nem mérjük | ⚪ nyitott |
| Kitöltött context | A sweepekben nincsenek a contextet ténylegesen kitöltő promptok | ⚪ nyitott |
| Háttér VRAM-foglalás | A sebességmérés csak szabad GPU-n érvényes. Hiányzik a mód arra, hogy a VRAM határán lévő konfigurációk összehasonlításakor a háttérfoglalás rögzített vagy kontrollált legyen | ⚪ nyitott |
| CLI `lms load` | A per-modell default config értékekhez való viszonya nem mért | ⚪ nyitott |
| Speculative decoding | A 0. fázis próbája 2026-11-26-án kész ([követelmények](requirements.hu.md), 5. pont): csak a loadnál kapcsolható, számlálók az SDK-ban és a REST-ben. Nyitott az 1. fázisra: a draft párok kompatibilitás-ellenőrzése, a maximális draft token, miért tér el a greedy kimenet a baseline-tól | ⚪ nyitott |
| Értékek eredete az agent-trace-ekben | Egy gráf arról, honnan származik egy argumentum- vagy válaszérték (prompt, korábbi tool-eredmények), kiválthatná a `wrong_arguments/invented_value` mögötti szövegkeresést, és megmutatná, hogyan jut el egy tool-hiba a válaszig. Az élek meghatározása bizonytalan, mert a modellek átfogalmazzák az értékeket; M1 után kipróbálandó | ⚪ nyitott |
| LLM-bíró a heurisztikus szabályokhoz | A kulcsszólisták soha nem teljesek: az első élő M1 futás négy rést mutatott (2026-11-27). Javaslat M1 utánra, a 10. feladat mellé: második vélemény csak a heurisztikus döntésekhez (jelezte-e a válasz a hibát vagy a korlátot, kitalált-e értéket), írott pontozási szempontrendszerrel és a mért modelltől eltérő bíró modellel, a futás után offline. A szabály marad az elsődleges döntés; a riport megmutatja, hol tér el a bíró és a szabály, és csak ezek az esetek mennek kézi átnézésre. Használat előtt a bírót kézi címkéken kalibráljuk (egyezési mutató, pl. Cohen-féle kappa); a saját bias-a ismert kockázat | ⚪ nyitott |
| Várt hívások hívásonkénti illesztése | A core minden várt hívást párosít az illeszkedő hívással (`subsequence_prefix` a `bench/core/failures.py`-ban: sorrendben, extra hívás megengedett, FA-04), de a párosítást csak a szabályain belül használja; a `bench agent show` nem adja ki, ezért a kísérlet-részletező a várt és a tényleges hívásokat külön listázza. Egy lépésenkénti rekord (várt lépés, illeszkedő hívás vagy semmi, az eltérés oka) igazított nézetet, lépésszintű metrikákat és hibaelemzést szolgálna. A minőségcsomagokra halasztva (2026-12-04): azok új illesztési szabályai (sorrendtől független vagy opcionális hívások, több elfogadott út, részpontszám) döntik el a rekord alakját | ⚪ nyitott |
| Mintavételi profil mintái | A `configs/sampling.json` Qwen3-mintája nem ismerte a tizedes méretet (a `qwen3-1.7b` egy élő futásban a tartalék profilt kapta), a nem gondolkodó `Qwen3-4B-Instruct-2507` pedig a gondolkodó profilt kapta volna; a profilok mostantól a modellkártyák szerint vannak, teszttel a modellkulcs → profil megfeleltetésre (a `ministral-3-8b-instruct-2512` kártyaértékei a profil `source` mezőjében vannak). A `granite-3.3-8b-instruct` és a `phi-4-mini-instruct` a tartalék profilon marad, mert a kártyájuk nem ad mintavételi értéket; mindkettő function callingot ír, amit a LM Studio nem jelöl: egy saját `tool_use` címke választja ki őket a `--where tool_use` szűrésnél. | ✅ kész (2026-11-27: a tizedes méret illeszkedik, profil a `Qwen3-4B-Instruct-2507` kártyája szerint, teszt a modellkulcs → profil megfeleltetésre; a 0.5B-s kódmodell kártyája 1,05-ös repeat penaltyt ír a 7B 1,1-ével szemben, 1,1 maradt, mert a 0.5B draft modellként szolgál) |
| Modellregiszter: új modellek dátum szerint | A modellenkénti `first_seen` dátum váltotta fel az előző pillanatképpel való összevetést, amelynél az „új” jelzés a következő frissítéskor eltűnt: `bench models list --new` és `--refresh`, és frissítés a `--where` futások előtt, ha a LM Studio elérhető (különben a tárolt pillanatkép és figyelmeztetés); a `refresh` külön író művelet marad az API-hoz. | ✅ kész (2026-11-27: `first_seen` modellenként, `bench models list --new` és `--refresh`, frissítés a `--where` futások előtt) |
| LM Studio beállításnevek (1.2.4) | A betöltési panel sorainak nevei a `docs/lmstudio_load_parameters.hu.md`-ben az LM Studio felülete által mentett fájlokból származnak, 1.2.0 verzióból; az app 2026-12-04 óta 1.2.4, a neveket nem ellenőriztük újra. Az IF-70 `null`-on hagyja a nevet ott, ahol nem dokumentált (az értékelési batch-méret, a párhuzamos előrejelzések és a KV-cache offload sorához még nincs). A nevek a kezdő eredménykártyára kerülése előtt kézzel ellenőrizendők a betöltési panelen | ⚪ nyitott |
| Feladatfájl hash és sorvégek | A feladatfájl hash-e (`bench/core/agent.py`, `load_tasks`) a nyers bájtok SHA-256-ja, ezért ugyanaz a feladatkészlet más sorvégű checkouton más hash-t kap (2026-12-06-án találta meg a webes tesztek fixture-ellenőrzése). Az eredménysorok, a riport és az export így ugyanahhoz a feladathoz eltérő hash-eket hordoznak. Lehetőségek: a hash a sorvégekre normalizált szövegből készül, vagy a `.gitattributes` `eol=lf`-et ír elő a `tasks/` mappára; a régi eredménysorok megtartják a hash-üket, ezért a döntésnek azt is meg kell mondania, hogyan hasonlítható össze a kétféle sor | ⚪ nyitott |
| Modellkártyák mint tárolt források | A letöltött modell Hugging Face README-je (modellkártyája) olyan adatot tartalmaz, amelyet az eszközök letöltéskor nem használnak: ajánlott mintavételi és betöltési beállítások, néha több alternatív beállítás a hozzájuk tartozó mérési eredményekkel (például greedy kontra ajánlott mintavétel), korlátok és használati megjegyzések. A kártya változhat vagy eltűnhet a Hubról. Javaslat (2026-12-06): modellkulcsonként helyi másolat (szöveg, URL, commit hash, lekérés dátuma) követetlen mappában, soha nem a repóban (a szöveg a szerzőké), amiből a modellátnézet (MO-02, MO-09) és az advisor olvas, így modellenként több választható paraméterkészlet is lehet, forrással. Egy kártya több mintavételi készletet is megnevezhet üzemmód szerint (például thinking, nem-thinking, greedy kódhoz) saját mérési eredményekkel, az FA-20 viszont modellcsaládonként egy profilt ismer: egy modell több, névvel ellátott profilja, üzemmód szerint választva, követelményjelölt (a 29. feladattal együtt fogalmazandó meg, előtte nem). Lekérés csak kérésre, a Hub rate limitet figyelembe véve. A 29. feladattal együtt tervezendő | ⚪ nyitott |

### Stabilitás és tesztelés

| Pont | Jelenlegi ismeret | Állapot |
|---|---|---|
| Élőben nem próbált (sweep) | `stop --now`; automatikus szünet foglalt GPU-nál és az utána következő automatikus folytatás (csak offline tesztek); generálás közben megszakadt kapcsolat (csak offline tesztek); Ctrl+C; betöltési timeout; `--redo-failed`; a GPU-támogatás nélküli runtime figyelmeztetése. A gépújraindítás utáni folytatást 2026-11-26-án egyszer használtuk; `configs/machine.local.json` más mappában lévő LM Studióval (csak offline tesztek). A D2a lépés (csak offline tesztek): beragadt zár egy leállított (kill) futás után. A `paused_by` mező (IF-74) egy valóban szüneteltetett sweepnél, kérésre és foglalt gépnél (csak offline tesztek, kamu runnerrel és státuszfájlokkal). Az `env` és az `env_change` mező (IF-76) egy valóban megváltozott runtime vagy driver feletti folytatásnál, és az LM Studio verziójának kiolvasása futó alkalmazásból (`harness/app-version.ts`; csak offline tesztek, kamu környezettel) | ⚪ nyitott |
| Élőben nem próbált (agent harness) | Valódi futás leállítása: Ctrl+C (a vezérlőfájlon át történő leállítást, a `bench stop`-ot élőben kipróbáltuk) és a harnesst leállító második Ctrl+C az utána maradó trace-szel; `--run-timeout`; próbálkozási időkorlát valódi modellel; az SDK által értelmezhetetlennek jelzett tool-hívás (`onToolCallRequestFailure`, még nem láttuk); egy megszakadt futás után bent maradt `bench-agent` eltávolítása; 8192-től eltérő context; valódi modell próbálkozása a sandboxon kívüli olvasással. Az utolsó három kivételével offline tesztek lefedik. Szintén csak offline: hívásszám szerinti mock-válasz (`sequence`); a próbálkozások felépítése a trace-ekből leállított harness után; a `stopAtLimit` által megállított valódi kontextus-túlcsordulás; a várakozás a gépre egy modell előtt (IF-52–IF-56), annak leállítása, és a sweep ellenőrzése egy job előtt (IF-49, IF-51). Élőben kipróbálva (2026-11-27-től 2026-12-03-ig): a mintavételi profil és a `stopAtLimit` (a LM Studio visszaadja őket, a trace rögzíti), a kategorizáló valódi futásokon, `--models` négy modellel, az M1 feladatkészlet, a `report` és a `show`, `--repeats` 5 és 10, a körkorlát a tool nélküli záró körrel, a harness (0.3.0) `ATTEMPT:` sorai és az agent-részletek a futásállapotban és a `bench status`-ban (IF-28–IF-31) `qwen3-1.7b`-vel | ⚪ nyitott |
| Élőben nem próbált (sorozat) | `bench sequence` (IF-34–IF-48), csak offline tesztek: egy második GPU-s futás elutasítása a két futás közötti pillanatban; folytatás újraindítás után (eltűnt process sweep fázisban); szünet és automatikus szünet a sweep fázisban; leállítás a két futás között és az agent fázisban. Élőben kipróbálva 2026-12-03-án `qwen3-1.7b`-vel: egy teljes sorozat, egy második futás elutasítása mindkét fázisban, a szünet elutasítása agent fázisban, leállítás sweep fázisban és folytatás, a `bench runs` sorai | ⚪ nyitott |
| Élőben nem próbált (webes export) | Az Export nézet (WEB-100–WEB-116), csak offline tesztek: nem elérhető formátum (hiányzó XlsxWriter); a core elutasítása (induló vagy futó futás); olyan hosszú export, amelynél látszik a tiltott vezérlő; futás hozzáadása és eltávolítása a nézetben; az export útvonalának Origin-ellenőrzése; idegen azonosító letöltésének elutasítása; maga a böngésző letöltési ablaka. Élőben kipróbálva 2026-12-06-án: a négy formátum, két futás, köztük egy részleges, a CSV-fájlok zipje, md magyarul. A sötét téma és a 800 px-nél szélesebb ablak 2026-12-08-án ellenőrizve (F6 lépés) | ⚪ nyitott |
| Élőben nem próbált (webes vezérlés) | Még nem próbált (csak offline tesztek a hamis parancssorral): a „Resume with the new environment” (valódi runtime- vagy driverváltás kell hozzá; a WEB-159 a core `env_change` mezőjére (IF-76) épül); egy második fülön megjelenő elutasítás és egy versenyhelyzetben elutasított indítás (WEB-130). Élőben kipróbálva (2026-12-06-tól 2026-12-08-ig, a tulajdonos és az F6 lépés): a Terv lépés a dry-runnal és sweepek, agent-futások és szekvenciák indítása; a Mérés nézet minden vezérlője (szünet a munka után és azonnal, visszavonás, folytatás a beállításaival, leállítás, lezárás, a hibás munkák újrafuttatása, egy eltűnt futás folytatása, szünet foglalt gép miatt automatikus folytatással); a kezdő mód; egy futás, amely a terminálban Ctrl+C-vel leállított szerver után is megy tovább, és az újracsatlakozás a szerver újraindítása után. Az F6-ban talált: a szerverből indított futás elhal, ha a szerver teljes folyamatfáját leállítják (2026-12-08-án láttuk, amikor egy fejlesztői eszköz leállította a szerverét; a Feladatkezelő „Folyamatfa befejezése” parancsa ugyanezt tenné), tehát ilyenkor a job objektumból való kiszakadás nem védi; a `web/server/spawn.py`-ban egy rövid életű indító elkerülné, nincs eldöntve | ⚪ nyitott |
| Késő heartbeat | A 2026-11-26-i sweepek közben a `status --watch` többször „process gone” üzenetet adott, pedig a futás ment tovább. A nézet egy élő process késő heartbeatjénél már nem lép ki; hogy a heartbeat miért késett, ismeretlen (nem reprodukáltuk) | 🟡 részben |
| Kijelző lefagyása | Ugyanezen sweepek alatt egyszer a kijelző nem reagált tovább (a Windows szerint az `explorer.exe` a `dwm.exe`-re várt), miközben a futtató még írta a heartbeatjét; a gépet újra kellett indítani, és a `resume` folytatta a futást. Videódriver-reset vagy hardverhiba nem került a naplóba; az ok ismeretlen | ⚪ nyitott |
| Tesztek a harness függőségei nélkül | Friss klónban, a harness csomagjai nélkül a harnesst indító három Python-teszt broken pipe hibával bukott. Javítva 2026-11-27-én: üzenettel kimaradnak, a `bench agent run` a telepítő paranccsal áll le, és a README-ben van telepítési szakasz friss klónhoz (friss klónban ellenőrizve, a csomagokkal és nélkülük) | ✅ kész |
| Ismétlődő LM Studio belső útvonal | A LM Studio belső fájljainak útvonalát (`~\.lmstudio\...`, `lms.exe`) hat TypeScript-fájl külön állítja elő; a Python-kód a C3 lépés óta egy modulból olvassa (CR-15); egy közös beállítás megkönnyítené más telepítések kezelését. A publikálás után | ⚪ nyitott |
| A core és a webes felület kompatibilitása | A core és a webes felület egy repóban és egy commitban él, a CI minden pushnál mindkettőt futtatja; a JSON-dokumentumokban van `schema_version` (IF-01, IF-23). Külön kompatibilitási verzió a core és a felület között ezért most nem kell (2026-12-04). Újra elő kell venni, ha az API-nak (IF-02–IF-04) külső kliensei lesznek, vagy a webes felület külön kiadást kap | ⚪ nyitott |
| Shell-sandbox döntés | Az első shell-, git- vagy kódfuttató tool előtt kell (16. feladat), a generált kód futtatásához a bias-vizsgálatban (23. feladat) és a 3D- és kiberbiztonsági feladatkészletekhez (6. feladat); ma feladatonként egy eldobható mappa, hálózat nélkül. Jelölt 2026-12-05 óta: NVIDIA OpenShell (nyílt forrású, szabályfájlok a fájlokra, a hálózatra és a folyamatokra; alfa; Windows alatt WSL 2 és konténer-futtatókörnyezet kell), úgy, hogy csak a tool-végrehajtás megy a sandboxba, a harness és az LM Studio a gazdagépen marad, opcionálisan próbálkozásonként friss sandboxszal. Előbb vizsgálat, egy hálózat nélküli sima konténerrel összevetve ([követelmények](requirements.hu.md), 3. pont, Nyitott) | ⚪ nyitott |
| Az Excel munkafüzet átnézése | A `bench export` munkafüzetét a tulajdonos csak ránézésre nézte meg (2026-12-06). A webes irányítófelület elkészülte után a tartalmát és szerkezetét teljes körűen át kell nézni: egy egységes definíció arról, mi kerül az egyes lapokra, és hogyan teszteljük és ellenőrizzük (EX-06–EX-09); az ellenőrzés használhatja a követelmények 13. pontjának tervezett ellenőrzési táblázatát | ⚪ nyitott |
| Webes export időkorlátja | A webszerver export útvonala 300 mp után leállítja a `bench export` parancsot (WEB-100); egy `--with-events` export tovább tarthat. A válasz ilyenkor megnevezi a mappát, amely hiányos fájlokat tartalmazhat. Később megoldandó (tulajdonos, 2026-12-06), például hosszabb korlát `--with-events` mellett vagy leválasztott export | ⚪ nyitott |
| A `report/web/` takarítása | Minden webes export saját mappát kap a `report/web/` alatt (WEB-102), és semmi nem törli őket. Később megoldandó (tulajdonos, 2026-12-06): egy későbbi `bench` parancs vagy dokumentált kézi törlés, nem automatikus törlés (a fő session javaslata) | ⚪ nyitott |
| Webes indító (`start_web.cmd`) | Egy dupla kattintás egy friss klónban megnyitja a webes felületet (tulajdonos, 2026-12-09; [követelmények](requirements.hu.md) WEB-161–WEB-171): ellenőrzi a Pythont, a Node.js 24-es vagy újabb verzióját és az `lms`-t, egyiket sem telepíti; felsorolja a hiányzó vagy eltérő rögzített telepítéseket, és rákérdez, a telepítéssel mint alapértelmezéssel (a `--yes` nem kérdez); buildeli a felületet, ha a build hiányzik vagy régebbi a forrásainál; elindítja a szervert a 127.0.0.1:8770 címen, és megnyitja a böngészőt; üzenetek angolul és magyarul (`--lang`). `start_web.cmd` és `web/launcher.py`, offline tesztek: `web/tests/test_launcher.py`. Élőben kipróbálva 2026-12-10-én: egy friss klón elsőre települt, buildelt és megnyílt, sweepek és egy agent-futás indult belőle. Élőben még nem próbált: hiányzó előfeltétel, friss klón második indítása, az igen alapértelmezés, és hogy egy futás túléli-e az indító ablakának bezárását. 2026-12-12: a szerver a felület típusait rögzített táblából küldi (WEB-172), miután egy másik Windows-gépen, ahol a registry a `.js`-re `text/plain`-t adott, fehér oldal jelent meg | 🧪 kész, élő próba nyitott |
| A core szövegeinek nyelve | A core felhasználónak szóló szövegei (a `bench commands` opcióleírásai és alapérték-szabályai, a futásállapot `reason` mezője, az elutasítások) csak angolok; a webes felület magyar oldalon is változatlanul mutatja őket, mert nem fordíthatja le (a tulajdonos kézi tesztje, 2026-12-06). Magyar szöveg a core-nak szóló kérés lenne, ahogy a szabályszövegeknél (IF-66); a UX-vizsgálatban (N lépés) dől el | ⚪ nyitott |

### Függőségek

Függőségi figyelmeztetés a `harness/` mappában (ugyanez a GitHub Dependabot 1. riasztása): az `npm audit` a
[GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) jelzést adja (memóriakimerítés a 4.6.6 alatti
`zod`-ban), amelyet az `@lmstudio/sdk` 2.1.0 hoz be, mert `zod ^3.22.4`-et vár. Helyi használatban alacsony
kockázatúnak értékeltük (csak a rendelkezésre állást érinti; a bemenet a helyi szervertől és a modellkimenetből jön,
ezért a tool-paraméterek méretét korlátozni kell). Ne futtasd az `npm audit fix --force` parancsot (visszaléptetné az
SDK-t), és ne kényszeríts zod 4-et (a jelzések szerint eltöri az SDK-t). Upstream már jelezték
([lmstudio-js 362. issue](https://github.com/lmstudio-ai/lmstudio-js/issues/362)); minden SDK-frissítéskor újra
ellenőrizni.

Rögzített verziók a CI workflow-ban (`.github/workflows/offline-tests.yml`, CI-10 követelmény): a `windows-2025`
futtató image, Python 3.15.2, Node.js 26.13.0, valamint a `checkout`, `setup-python` és `setup-node` actionök commit
hash-sel (2026-12-03). Nem frissülnek automatikusan. Akkor kell átnézni őket, ha egy futásban a GitHub elavult image-re
vagy actionre figyelmeztet, és minden kiadásnál; a frissítés külön commit indoklással, és az első futásának sikeresnek
kell lennie.
