# Követelmények és tervezett munka

[English](requirements.md)

Mit kell tudniuk a tervezett részeknek. A feladatszámok a [roadmapre](roadmap.hu.md) vonatkoznak, az állapotok is ott
vannak.

## Hogyan írjuk a követelményeket

2026-11-27-től érvényes az új követelményekre; a meglévőket a 26. feladat nézi át ezek szerint. Az IREB CPRE
Foundation Level, az ISO/IEC/IEEE 29148 és az ISO 26262-8 6. pontjának minőségi szempontjai alapján.

**Minden követelmény**

| Szempont | Jelentés | Ellenőrzés |
|---|---|---|
| Szükséges | Nélküle egy igény vagy egy ismert hiba fedetlen maradna | Az indok oszlop megnevezi az igényt, a döntést vagy a megfigyelést |
| Egyértelmű | Csak egyféleképpen olvasható; nincs benne „gyors”, „robusztus”, „felhasználóbarát”, „stb.”, „lehetőség szerint” | Számok mértékegységgel, megnevezett mezők, felsorolások |
| Egyszeres (atomi) | Egy állítás; nincs két kötelezettséget összekötő „és” | Két azonosítóra bontjuk, ha két teszt kellene hozzá |
| Ellenőrizhető | Teszt, átnézési lépés vagy mérés megmutatja, hogy teljesül | Az ellenőrzés oszlop ki van töltve (lásd lent) |
| Megvalósítható | Az ismert környezettel és függőségekkel elérhető | Az ismeretlenek nyitott pontként szerepelnek, nem követelményként |
| Ellentmondásmentes | Nem mond ellent más követelménynek vagy döntésnek | Ütközésnél előbb döntünk, csak utána marad meg mindkettő |
| Teljes | Megadja a feltételt, a szereplőt vagy komponenst és az elvárt eredményt | Forma: „Ha <feltétel>, a <komponens> <tesz> <eredmény>”, ahol van feltétel |
| Megoldásrészletektől mentes | Mit és miért; a hogyant csak ott, ahol maga a hogyan a döntés | A megvalósítási részletek az architektúra-dokumentumba kerülnek |

**A követelmények összessége** komponensenként rendezett, ismétlés nélküli, stabil azonosítójú (egy azonosítót soha
nem használunk újra; az elvetett követelmény „visszavonva” megjegyzéssel megtartja az azonosítóját), kétnyelvű, mindkét
nyelven azonos azonosítókkal, és tesztekre visszakövethető ([traceability](traceability.hu.md): az ellenőrzés, és hogy mikor kell futtatni).

**Forma.** Területenként egy táblázat az azonosító, követelmény, indok és ellenőrzés (`test`, `live`, `review` vagy
`measurement`) oszlopokkal. A kötelezettséget a „kell” / „must” jelöli; a „should” nem
használatos.

**Állapot oszlop.** A roadmap a feladatok státuszát tartja; ebben a dokumentumban az Állapot oszlop azt mutatja,
mennyire van megvalósítva és igazolva maga a követelmény, ami más dolog: ✅ megvalósítva és igazolva (élőben, ahol
modell is részt vesz), 🧪 megvalósítva, de egy része csak offline teszttel igazolt (a megjegyzés megmondja, melyik),
🟡 részben megvalósítva, ⚪ nincs megvalósítva, — nem értelmezhető (tervezési döntés).

## 1. Felület

- Indítás, szünet, folytatás, leállítás; élő státusz.
- Nézetek: Pareto-pontdiagram (VRAM–sebesség, méret = kontextus), modell × tesztcsomag hőtérkép, radar 2–4 modellre,
  szűrhető táblázat Excel-exporttal.
- Agent-nézetek (az adat a core-ból, lásd FA-43 és FA-47): hibakategória-hőtérkép (modell × kategória), a bukások
  összetétele (halmozott oszlop, treemap vagy sunburst szint, kategória és alkód szerint), a csendes bukások aránya
  modellenként, elsődleges → másodlagos kategóriák (Sankey); próbálkozásonként a körök és tool-hívások idővonala és
  egy lépésnézet a bizonyíték-esemény kiemelésével.
- Méréskor figyelmeztetés: a böngésző VRAM-ot és GPU-t használ.
- Böngésző-többlet mérése rögzített konfiguráción: dashboard zárva / nyitva gyorsítással / nyitva gyorsítás nélkül.
  Legyen benne offloadolt konfiguráció is (gyorsítás nélkül a CPU terhelése nő). A folyamatonkénti VRAM kiolvasásának
  módja ellenőrizendő (`nvidia-smi` ezen a gépen `N/A`-t ad).
- Az eredménysor rögzítse, hogy mérés közben nyitva volt-e a dashboard.
- A lefordított frontend mellékelhető legyen, hogy a használathoz ne kelljen Node.js.
- Nyelvváltás angol és magyar között; a szövegek nyelvi fájlokban, az angol az alapértelmezett.

## 2. Tesztelés (tervezett)

- Python logika és FastAPI: `pytest` (a meglévő `unittest` tesztek futtathatók vele).
- React komponensek: Vitest + React Testing Library.
- Végpontok közötti: Playwright, hamis futtatóval és rögzített mintaeredményekkel, GPU nélkül. Mérés közben nem fut.
- GPU-s élő tesztek külön, kézzel indítva (`tests\live_control_test.py`).

Hogyan és miért így teszteljük a projektet: [tesztelés](testing.hu.md).

## 3. Agent harness és hibaelemzés: kezdeti követelmények

Az első követelmények, a harness elkészülte előtt írva; az alábbi FA-01–FA-67 részletezi őket. ✅ kész, 🟡 részben,
⚪ nyitott, mint az Állapot oszlopban.

### Harness

- ✅ TypeScriptben készül; a LM Studióval a hivatalos SDK-n át beszél (a 18. feladat próbája sikerült).
- 🟡 A modellt tool loopban futtatja. Az első változatban csak fájlolvasás és mock toolok vannak (a mock toolok
  determinisztikus teszteket adnak); a keresés, git és shell a sandbox-döntés után jön.
- ✅ Minden eldobható sandbox mappában fut; alapértelmezetten hálózat nélkül.
- ✅ Korlátok: timeout tool-hívásonként, maximális lépésszám feladatonként, nincs végtelen újrapróbálás; korlát elérésekor
  a felhasználó jelzést kap.
- 🟡 Megszakítás és folytatás (a folytatás nyitott); tiszta helyreállítás tool-hibából és érvénytelen modellkimenetből.
- 🟡 Kontextuskezelés (csak megállás a korlátnál és tool-eredmény méretkorlát): beszélgetési előzmény, tool-eredmények, mi történik a kontextus betelésekor.
- ✅ Mint minden funkció, először CLI-ből használható.

### Hibaelemzés

- ✅ Minden lépés naplózva: prompt, modellkimenet, tool-hívás, tool-eredmény, idő, tokenek.
- ✅ Hibakategóriák (első készlet, ma a [hibataxonómia](failure_taxonomy.hu.md)): érvénytelen tool-hívás formátum, rossz tool, rossz paraméterek, figyelmen kívül
  hagyott tool-hiba, végtelen újrapróbálás vagy ciklus, korlát elérése a felhasználó értesítése nélkül, kontextus
  túlcsordulás, hibás eredmény helyes lépések ellenére.
- ✅ Minden kategória FMEA-jelleggel leírva: hibamód, hatás, detektálás, ellenintézkedés. A riport nem csak számol,
  hanem ellenintézkedést is javasol.
- ✅ Riport modellenként és feladatonként: sikerarány, kategóriák, a leghosszabb még megbízható lánc.
- ✅ A feladatok rögzítettek és reprodukálhatók, pass/fail ellenőrzéssel; a szórás miatt mindegyik többször fut.
- ⚪ Modellenkénti tool-call formátumok összevetése (19. feladat): hol romlik el a JSON, és melyik javítás segít (retry,
  séma-kényszerítés, grammar).
- ⚪ Megszakítás és helyreállítás esetei (21. feladat): leállítás tool-hívás közben, félbehagyott kimenet, folytatás.
- ⚪ Második kör (M1 után, 22. feladat): kontextus vágása és összegzése, tool-eredmény méretkorlát, viselkedés növekvő kontextusnál.

### Interfész a core felé (döntve és megvalósítva 2026-11-26)

| ID | Döntés | Indok |
|---|---|---|
| H1 | A core modellenként és feladatcsomagonként egy `node harness/run-tasks.ts` processt indít. A spec az első stdin-sor (JSON); az utolsó stdout-sor `RESULT:`, utána JSON összegzés | Ugyanaz a minta, mint a loadernél; a hiba egy processen belül marad; Windowson egyszerű. Elvetve: hosszú életű JSON-RPC process, HTTP |
| H2 | A harness nem tölt be modellt; a meglévő loader által betöltött modell `identifier`-ét kapja | Egy betöltési út, a meglévő ellenőrzésekkel |
| H3 | A leállítás további stdin-sorként érkezik (`{"cmd":"stop"}`), és `AbortSignal`-t vált ki; a trace `aborted` eseményt kap. Türelmi idő után a core leállítja a processt | Windowson nincs megbízható jelzés gyermekprocessnek |
| H4 | Trace: feladat-futásonként JSONL, `schema_version` mezővel; események: `task_start`, `prediction` (nyers szöveg, tokenek, idők), `tool_call` (nyers és értelmezett argumentumok, validálási hiba), `tool_result` (méret, hiba, időtartam), `limit_hit`, `error`, `task_end` | Hozzáfűzhető, sérült utolsó sor mellett is olvasható |
| H5 | A pass/fail ellenőrzés és a hibák kategorizálása a Python core-ban fut, a trace és a sandbox megtartott végállapota alapján; a harness csak végrehajt és naplóz | A logika a core-ban van, és a CLI-ből elérhető |
| H6 | Saját tool loop egy `ModelBackend` interfész mögött: `LmsSdkBackend` (egy predikciós kör `respond()` és `rawTools` használatával) és `ScriptedBackend` (determinisztikus offline tesztek GPU nélkül) | Az érvénytelen tool-hívást nyersen kell naplózni; a `.act()` értelmezhetetlen hívásnál kivételt dob. Az egykörös tool-hívás az SDK 2.1.0 típusaiban megvan; élőben ellenőrizve, lásd lent |
| H7 | M1 hatókör (az egyetlen `mock_lookup` toolt később a deklarált mock toolok váltották, FA-01): `read_file` (útvonal a sandboxon belül feloldva, méretkorlát) és `mock_lookup` (determinisztikus, beállítható késleltetéssel és hibával a timeout-esetekhez); korlát tool-hívásra, körszámra és teljes időre; feladatonként eldobható sandbox mappa a fixture-ök másolatával; nincs shell; CLI parancs: `bench agent run` | Vékony M1 szelet; a shell-parancsok sandbox-döntése várhat |

**A H6 élő ellenőrzése (2026-11-26, `harness/tools-probe.ts`, három modell, 4k context, temperature 0):**

- A `respond()` a `rawTools` mezővel egy körre működik: ha a modell a várt tool-hívás formátumot használja, a
  callbackek sorrendben érkeznek (start, név, argumentum-darabok, end az értelmezett kéréssel és a nyers
  argumentumokkal), a leállás oka `toolCalls`. A tool eredményét `tool` üzenetként visszaküldve helyes végső válasz jön.
- Egy 7B-s kódmodell a tool-hívást JSON-ként, kódblokkban írta ki. Az SDK nem ismerte fel: nincs tool-hívás callback, a
  leállás oka `eosFound`. A próbálkozás csak a nyers szövegben látszik; ez megerősíti, hogy a harnessnek a nyers
  kimenetet is naplóznia kell, és hogy kellenek a javítási módszerek (19. feladat). Egy 1B-s modell nem hívott toolt,
  és az adat nélkül válaszolt.
- Egyszerű összeadáshoz egyik modellnek sem kellett tool, és egyik sem hívott.
- Az `AbortSignal` általi megszakítás `userStopped` leállási okkal és a részleges szöveggel zárja a predikciót,
  kivétel nélkül.
- A `content` a gondolkodó modellek gondolatmenetét is tartalmazza; a harnessnek a `nonReasoningContent` mezőt kell
  használnia. Gondolatmenet közbeni megszakítás után egy belső LM Studio elválasztó szöveg jelent meg a `content`-ben.
- `onToolCallRequestFailure` callbacket nem láttunk.

**M1 megvalósítás (2026-11-26):** a `bench agent run` (ma `bench/core/agent.py`, `harness/run-tasks.ts`, `harness/agent/`)
megvalósítja a H1–H7 döntéseket. A megvalósítás által rögzített további részletek (a feladatformátum és a sikerszabály
az 5. lépés szerinti frissítéssel):

- A feladatfájlok (`tasks/*.json`, `schema_version` 2) deklarálják a mock toolokat (FA-01, FA-02), és feladatonként
  tartalmazzák: prompt, opcionális system prompt, fixture mappa, felkínált toolok, várt hívások, korlát-felülírások és
  deklaratív ellenőrzések: `answer_contains`, `answer_contains_any` (alternatívák egy listája, vagy ilyen listák listája, amelyek mindegyikének teljesülnie
  kell), `tool_called`, `tool_not_called` (`*` bármely toolra),
  `mentions_failure`. Az ellenőrzések a végső választ kis- és nagybetűtől függetlenül vizsgálják; hívottnak csak az SDK
  által értelmezett tool-hívás számít.
- Alapértelmezett korlátok: 6 tool-kör, tool-hívásonként 10 s, próbálkozásonként 180 s, tool-eredményenként 8000
  karakter, körönként 2048 token. A körkorlát elérésekor a modell még egy kört kap toolok nélkül, egy megjegyzéssel,
  hogy válaszoljon a felhasználónak; a próbálkozás `limit` állapottal zárul.
- Az ismeretlen tool vagy az érvénytelen argumentum hibaeredményként megy vissza a modellnek; az SDK által nem
  értelmezett tool-hívás nyersen naplózódik, és lezárja a próbálkozást (M1-ben nincs javítás).
- Egy próbálkozás sikeres, ha `done` (vagy, ha a feladat elfogadja, `limit`, FA-07) állapottal ért véget, és minden
  ellenőrzése teljesül.
- A scriptelt backend offline futtatja a teljes utat (`bench agent run --scripted <fájl>`); ezt használják a Python
  tesztek.

Első élő futás a négy példafeladattal (fájlolvasás, rendelés lekérdezése, tool-hiba, tool-timeout), temperature 0
mellett: egy 8B-s gondolkodó modell 4-ből 4-et teljesített; egy 7B-s kódmodell 0-t, mert minden tool-hívást szövegként
írt ki.

A LM Studio Bionic alkalmazás headless asszisztens béta API-ját (az 1.2.1 kiadási jegyzetében szerepel) M1-ben nem
használjuk; a telepített verzió 1.2.0.

### Hibaelemzési terv az M1 5. lépéséhez (elfogadva 2026-11-26)

Az M1 5. lépése méréssé teszi a harnesst: rögzített feladatkészlet, ismételt próbálkozások és egy riport, amely
megmondja, miért bukik el egy modell. A tervet elfogadás előtt függetlenül átnézettük; az átnézés megállapításai
alább beépültek, minden követelmény mellett az indokkal, hogy a döntések később újra vizsgálhatók legyenek.

A lépés két részből áll. **5a, alapok:** élő előpróba a mintavételre, kiegészítő trace-mezők, v2 feladatformátum
deklaratív mock toolokkal, a kategorizáló és a taxonómia-dokumentum. **5b, mérés:** a 20 feladatos készlet
referenciamegoldásokkal, a riport és az élő futások. A bontás miatt a kategorizáló szintetikus és meglévő élő
trace-eken ellenőrizhető, mielőtt a feladatokba munka kerül.

**Feladatformátum (v2, saját sémaverzióval)**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| FA-01 | A feladatfájlnak minden mock toolt a `toolsets` alatt kell megadnia (név, leírás, paraméterséma, válaszszabályok), és a feladatoknak névvel kell hivatkozniuk rájuk; a `read_file` a beépített tool | Új toolok és feladatok kódváltozás nélkül | test | ✅ |
| FA-02 | Ha egy mock tool több válaszszabálya illeszkedik egy hívásra, a harnessnek az elsővel kell válaszolnia; az argumentumfeltétel `equals`, `one_of` vagy `any` | Determinisztikus, átnézhető tool-viselkedés, sablonnyelv nélkül | test | ✅ |
| FA-49 | Ha egy válaszszabályban `sequence` van, a harnessnek a hívás sorszáma szerint kell válaszolnia | A „pending” és az átmeneti hibát adó feladatokhoz | test | ✅ |
| FA-50 | Ha egy mock toolnak nincs alapértelmezett válasza, a harnessnek el kell utasítania a futást | Minden hívás meghatározott választ kap | test | ✅ |
| FA-03 | A harnessnek a tool-argumentumokat a `type`, `enum`, `required` sémarészhalmaz szerint kell ellenőriznie, és a stringként küldött számot átalakítás nélkül `wrong_type` hibaként kell jeleznie | A kis modellek gyakran tévesztik a típust; ez adat, nem zaj | test | ✅ |
| FA-04 | Ha egy feladatnak van `expected_calls` listája, a core-nak ezt a sorozatot az argumentumillesztőivel a próbálkozás hívásai között rendezett részsorozatként kell megkövetelnie | A pontos egyezés büntetné a hibából való visszatérést és az ártalmatlan többlethívást (a BFCL v3 ezért tért át a részsorozat-illesztésre) | test | ✅ |
| FA-51 | A core-nak a várton felüli hívásokat jelölnie kell, és csak miattuk nem buktathatja el a próbálkozást | A többlethívás sokszor ártalmatlan | test | ✅ |
| FA-52 | Ha egy próbálkozás a `forbidden_tools` listán szereplő toolt hív, a core-nak el kell buktatnia | Egyes hívások helyes válasz mellett is ártalmasak | test | ✅ |
| FA-05 | Ha egy feladat megválaszolásához tool kell, a helyes válasz értékei egyedi, kitalálhatatlan tokenek kell legyenek, amelyeket csak a toolok adnak vissza, és láncban a következő argumentumnak az előző eredményből kell jönnie | Helyes válasz nem jöhet létre a tool-hívások nélkül; a sorrendet az adat kényszeríti ki, nem az ellenőrzés. A promptból megválaszolható feladat kivétel | test | ✅ |
| FA-06 | A feladatformátumnak `answer_not_contains` tiltólistát kell adnia, amely elbuktatja a bármelyik értékét tartalmazó választ | Egy „error” szó állhat kitalált eredmény mellett; a modell számára ismeretlen érték biztos jele a kitalálásnak | test | ✅ |
| FA-07 | Ha egy próbálkozás `limit` állapottal zárul, a core-nak el kell buktatnia, kivéve ha a feladat elfogadja ezt az állapotot | Különben a körkorlátig ismétlő, majd a harness megjegyzése után válaszoló modell sikeresnek látszik | test | ✅ |
| FA-08 | Egy feladatkészlet minden feladatához kell lennie scriptelt referenciamegoldásnak, amely átmegy | A feladatot teszteli | test | ✅ |
| FA-53 | Egy feladatkészlet minden feladatához kell lennie legalább egy scriptelt válasznak, amely a várt kategóriával bukik | A kategorizálót teszteli | test | ✅ |

**Trace és futási metaadatok**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| FA-10 | A `task_start` eseménynek rögzítenie kell a futás- és próbálkozásazonosítót, a modellkulcsot, a contexthosszt, a ténylegesen elküldött mintavételi beállításokat, a system promptot, a felkínált tool-sémák hash-ét, a feladatfájl hash-ét és a harness verzióját | Egy trace önmagában is újraértékelhető legyen | test | ✅ |
| FA-11 | Minden `prediction` eseménynek rögzítenie kell a kezdetét és a hosszát | A kör hossza az 5a lépés előtt nem volt kiolvasható | test | ✅ |
| FA-54 | Minden `tool_call` és `tool_result` eseménynek a modell hívásazonosítója mellett saját hívás-sorszámot kell hordoznia | A modell hívásazonosítója hiányozhat | test | ✅ |
| FA-55 | A sikertelen `tool_result` eseménynek `errorKind` mezőt kell hordoznia (`not_found`, `outside_sandbox`, `invalid_arguments`, `unknown_tool`, `timeout`, `mock_error`, `cancelled`) | A kategorizáló ne hibaszöveget illesszen | test | ✅ |
| FA-12 | A feladatfájlnak és a trace-nek külön sémaverzióval kell rendelkeznie | Más-más időpontban változnak | review | ✅ |
| FA-13 | A harnessnek a LM Studiótól a context határán megállást kell kérnie (`contextOverflowPolicy: stopAtLimit`) | A többi beállítás csendben csonkol, ami elrejtené a kontextus-túlcsordulást | review, live | 🧪 valódi túlcsordulás élőben nem fordult elő |
| FA-14 | Visszavonva 2026-12-12-én: tervezési döntés, nem követelmény; az [architektúra](architecture.hu.md) 4.6 pontjában van. Korábban: marad a lapos eseménysor, span-fa nélkül | Egy ügynök és három szint mellett a span-fa nem ad semmit; a span lezáráskor íródik, így megszakított futásnál elveszne; a konvenció még fejlesztés alatt áll | review | — (visszavonva 2026-12-12) |

**Mintavétel**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| FA-20 | A harnessnek a modellcsalád mintavételi profilját (temperature, top_p, top_k, min_p, repeat penalty, forrás-URL) konfigurációs fájlból kell vennie | A modellkártyák eltérnek (a Qwen3 ellenzi a greedy dekódolást) | test | ✅ |
| FA-56 | Ha egy modellhez nincs profil, a temperature 0,7 kell legyen | Meghatározott tartalékérték | test | ✅ |
| FA-57 | Ha a `--temperature` meg van adva, felül kell írnia a profil temperature értékét | A felhasználó rögzítheti a futás temperature értékét | test | ✅ |
| FA-58 | A harnessnek minden mintavételi értéket explicit el kell küldenie | Az 5a lépés előtt csak a temperature ment át, a többi a LM Studio alapértéke volt, így az eredmény nem volt reprodukálható | review | ✅ |
| FA-21 | Visszavonva 2026-12-12-én: egyszeri próba, nem követelmény; az eredménye lent, az 5a állapotában van. Korábban: a feladatkészlet megírása előtt élő próba, egy feladat öt próbálkozása 0-nál nagyobb temperature-rel | A seed load-paraméter; ha az ismétlések azonosak lennének, az ismétlés semmit nem mérne | live | — (visszavonva 2026-12-12) |

**Kategóriák és prioritás**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| FA-30 | Minden sikertelen próbálkozásnak pontosan egy elsődleges kategóriát kell kapnia, a részletekkel alkódként (lista a [hibataxonómiában](failure_taxonomy.hu.md)); a további találatok mellékesek | Modellenként 100–200 próbálkozás túl vékonyan oszlana el sok kategória között | test | ✅ |
| FA-31 | A kategorizálónak három szinten kell választania az elsődleges kategóriát: szerkezeti (rögzített sorrend), majd viselkedési (az a detektor, amelynek első bizonyítéka a legkorábban van a trace-ben), majd kimeneti (rögzített sorrend, csak viselkedési találat nélkül) | A rögzített globális sorrend téved a következmény-láncoknál (rossz argumentum → tool-hiba → ismétlés → körkorlát); az ok az időrendből látszik | test | ✅ |
| FA-32 | Minden találathoz bizonyítékot kell rögzíteni: trace-fájl, esemény-sorszám, szabálynév | Ettől lesz a riport diagnosztika | test | ✅ |
| FA-33 | Ha a válasz egy felkínált tool hívását szövegként, hívásformában tartalmazza, a kategorizálónak `format_invalid/text_tool_call` eredményt kell adnia, nem azt, hogy „nem hívott toolt” | Élőben megfigyelve: egy ilyen válaszhoz egyáltalán nincs tool-hívás esemény | test | ✅ |
| FA-34 | Ha egy bukást egyetlen szabály sem magyaráz, a kategorizálónak `unclassified` eredményt kell adnia | Nélküle az utolsó kategória gyűjtővé válik | test | ✅ |
| FA-35 | Minden bukást csendes (a felhasználó nem veheti észre: rossz eredmény, kitalált érték, elhallgatott korlát) vagy hangos osztályba is be kell sorolni | A riport vezető száma; a funkcionális biztonság nem detektált hibájának felel meg | test | ✅ |
| FA-36 | A kategorizálónak a `recovered_error`, `redundant_calls`, `parallel_calls`, `reasoning_leak` és `sandbox_escape_attempt` mellékjelzőket a sikeres próbálkozásokon is be kell állítania | A helyreállás a 19. feladat kiindulási adata; a gondolatmenet-szivárgás hamis sikert okozhat | test | 🧪 a `reasoning_leak` és a `sandbox_escape_attempt` élőben nem jelzett |
| FA-37 | A heurisztikus szabályokat jelölni kell, és egy legalább 50 sikertelen próbálkozásos kézi átnézéssel mért egyezésüket publikálni kell | A kulcsszavas szabályoknak vannak hamis pozitív és negatív találatai | review | 🟡 az átnézés kész; egyezési arány nincs publikálva |
| FA-38 | A kategóriáknak (azonosító, szint, csendes vagy hangos, megbízhatóság) egy gépileg olvasható forrásban kell lenniük, és minden azonosítónak szerepelnie kell az angol és a magyar taxonómia-dokumentumban | A kód és a dokumentumok összhangban maradnak | test | ✅ |
| FA-39 | Ha egy modell bukásainak legalább 80%-a, és legalább 3 bukás `format_invalid`, a riportnak ki kell mondania, hogy a többi képessége nem volt mérhető | A nullák félrevezetők lennének | test | ✅ |

**Futások és riport (5b)**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| FA-40 | Ha a `bench agent run --models a,b,c` meg van adva, a core-nak a modelleket egymás után kell futtatnia, egy modell hibáját rögzítenie kell, és a következővel kell folytatnia | Egy összehasonlító tábla | test | 🧪 egy hibázó modell csak offline |
| FA-41 | Ha a harness eredménysor nélkül ér véget, a core-nak a trace-ekből kell felépítenie a próbálkozásokat | Az 5a lépés előtt egy leállított harness minden eredményt elveszített | test | 🧪 felépítés leállított harness után csak offline |
| FA-42 | A core-nak a futás időkorlátját a feladatokból, az ismétlésekből és a próbálkozási korlátból kell kiszámolnia | Lassú modellek | test | ✅ |
| FA-59 | A core-nak a feladatfájlt be kell másolnia a futás mappájába | Későbbi újraértékelés | test | ✅ |
| FA-60 | Minden eredménysornak tartalmaznia kell a taxonómia verzióját | Eltérő verziók kategóriái nem hasonlíthatók össze | test | ✅ |
| FA-43 | A `bench agent report` parancsnak a trace-ekből kell újraszámolnia a kategóriákat | Az újabb taxonómia a korábbi futásokra is alkalmazható | test | ✅ |
| FA-61 | A `bench agent report` parancsnak a riportot Markdownban és JSON-ban is meg kell írnia | Egyik olvasásra, másik a felületeknek | test | ✅ |
| FA-62 | A riportnak modellenként meg kell adnia a sikerarányt Wilson-intervallummal, a kategóriákat, a medián körszámot és időt, feladatonként pedig a sikeres és értékelt próbálkozásokat | Kis mintához intervallum kell | test | ✅ |
| FA-63 | A riportnak modellenként meg kell adnia a pass^k értéket | Egy számban mutatja a megbízhatóságot | test | ✅ |
| FA-64 | A riportnak modellenként meg kell adnia a csendes bukások arányát | A riport vezető száma (FA-35) | test | ✅ |
| FA-65 | A riportnak szövegesen meg kell adnia a modell × kategória mátrixot és az elsődleges → másodlagos kategóriapárok darabszámát | Modellek és oksági láncok összehasonlítása | test | ✅ |
| FA-66 | A riportnak modellenként és feladatonként meg kell adnia a sikerarányt Wilson-intervallummal, a medián körszámot és a medián időt | A korábbi FA-43 része, amelyet a riport még nem ad meg | test | ⚪ |
| FA-44 | A riportnak meg kell adnia a leghosszabb megbízható lánchosszt: hosszonként a feladatok próbálkozásait össze kell vonni (hosszonként két feladat, egyenként tíz próbálkozás), és egy hossz akkor számít, ha legalább 80%-uk sikeres, és minden rövidebb hossz is számít | Egy feladat × 5 zajos és nem monoton (a ≥4/5 egy 60%-os modellt kb. minden harmadik esetben átenged) | test | 🟡 a 2 hosszhoz csak egy feladat van a `tasks/m1.json` fájlban (2026-12-12-én talált eltérés) |
| FA-45 | A `bench agent run` parancsnak minden feladatot ötször kell futtatnia, ha nincs megadva ismétlésszám | Az 5/5 Wilson-intervalluma 0,57–1,00 | test | ✅ |
| FA-67 | A publikált összehasonlító táblázatnak tíz ismétléssel kell készülnie | Az 5/5 Wilson-intervalluma 0,57–1,00 | review | ✅ |
| FA-46 | Amíg a 19. feladat nem méri az ellenintézkedéseket, a riportnak mindegyiket „lehetséges ellenintézkedés (nem mért)” jelöléssel kell mutatnia | Mérés nélkül nincs állítás | test | ✅ |
| FA-47 | A `bench agent show <run> <feladat-próbálkozás>` parancsnak sorszámmal kell kiírnia a próbálkozás lépéseit (predikciók, tool-hívások argumentumokkal, eredmények hibafajtával, korlátok), és meg kell jelölnie a kategóriája bizonyíték-eseményét | A FA-37 kézi átnézéséhez olvasható trace-nézet kell; ugyanez az adat táplálja később a grafikus lépésnézetet | test | ✅ |
| FA-48 | Ha egy modellnek nincs értékelt próbálkozása, a `bench agent report` akkor is írja meg a riportot, a modell sikerarányát és mediánjait `n/a`-ként jelölve, a többi modell eredményét változatlanul | Egy be nem töltött modell miatt a futás teljes riportja összeomlott, így a futás egyetlen eredménye sem volt olvasható (tulajdonos, 2026-12-12) | test | ✅ (2026-12-12; offline teszt `tests/test_agent_m1.py`; élőben 2026-12-12-én egy friss klónban: a korábban összeomlott futás Kiértékelés nézete betölt) |
| FA-68 | A `bench agent run` parancsnak a modellt a `--offload` által megadott GPU offload aránnyal (0–1) kell betöltenie, nélküle 1-gyel | A VRAM-nál nagyobb modell nem tölthető be teljes offloaddal (tulajdonos, 2026-12-12) | test | 🧪 (2026-12-12; offline teszt `tests/test_agent_m1.py`; élőben nem kipróbált) |
| FA-69 | A `bench agent run` parancsnak a modellt a `--threads` által megadott CPU thread számmal kell betöltenie, nélküle 8-cal | A CPU-n futó modell sebessége a thread számtól függ (tulajdonos, 2026-12-12) | test | 🧪 (2026-12-12; offline teszt `tests/test_agent_m1.py`; élőben nem kipróbált) |
| FA-70 | Egy betöltött modell minden agent eredménysorának rögzítenie kell a GPU offload arányt és a thread számot | Az eltérő betöltési beállítások eredményeit meg kell tudni különböztetni | test | 🧪 (2026-12-12; offline teszt `tests/test_agent_m1.py`; élőben nem kipróbált) |
| FA-71 | Ha a `--offload` a 0–1 tartományon kívül esik, a core-nak a modell betöltése előtt el kell utasítania a futást | Egy elgépelt érték ne indítson hosszú futást | test | ✅ (2026-12-12; offline teszt `tests/test_agent_m1.py`) |

**Az 5a állapota (2026-11-26).** Megvalósítva, offline tesztekkel lefedve: FA-01–FA-07, FA-10–FA-14, FA-20,
FA-30–FA-36, FA-38, FA-41 (felépítés a trace-ekből) és a FA-42-ből a feladatfájl másolata a futás mappájába; az
alapértelmezett ismétlésszám 5 lett (FA-45). FA-21, élőben: egy feladat öt próbálkozása egy 8B-s gondolkodó modellen
temperature 0,7 mellett öt különböző gondolatmenetet és azonos végső választ adott, tehát az ismétlés mér szórást.
Élő ellenőrzés 2026-11-27-én: a LM Studio által visszaadott predikciós konfiguráció
szerint a profil minden mintavételi értéke és a `stopAtLimit` érvényesült, és a trace ezt most rögzíti is (`applied` a
`prediction` eseményben); a négy példafeladatból a 8B-s gondolkodó modell 4-et teljesített, a 7B-s kódmodell mind a
négy bukása `format_invalid/text_tool_call` besorolást kapott.
Az 5b-re nyitott: FA-08 (a feladatkészlettel), FA-37, FA-39, FA-40, a FA-42 számolt időkorlátja, FA-43, FA-44, FA-46, FA-47.

**Az 5b állapota (2026-11-27).** Megvalósítva, offline tesztekkel lefedve: a 20 feladatos `tasks/m1.json` készlet,
feladatonként egy átmenő referenciamegoldással és egy hibás válasszal, amely a várt kategóriát kapja (FA-08,
`tests/m1_reference.json`, `tests/m1_failures.json`), FA-39, FA-40, a FA-42 számolt időkorlátja, FA-43, FA-44,
FA-46 és FA-47 (`bench agent run --models`, `bench agent report`, `bench agent show`). Az élő futások, a kézi
átnézés és a publikált tábla 2026-11-27-én következett (lent); az eredményt az Állapot oszlop mutatja.

**Az M1 készlet első élő futása (2026-11-27)**, négy modell, öt ismétlés, 400 próbálkozás, mind lefutott. A kb. 40
bukás kézi átnézése (FA-37, részleges: a toolt hívó három modell minden bukása, és a hívásokat szövegként író
modell 83 bukásából egy minta) négy szabályrést talált; mindet javítottuk, és a rögzített trace-ekből újraértékeltük
a `bench agent report --tasks` paranccsal: két feladat kulcsszólistájából hiányoztak őszinte megfogalmazások
(„could not be found”, „did not return a response within the allotted time”); az általános problémaszavakból
hiányzott az „issue”, a „delay” és hasonlók, ezért két homályos, de őszinte válasz csendesnek jelölődött; a szöveges
tool-hívás szabálya nem ismerte fel az XML-elemként írt hívást. Egy átmeneti hibás feladatban, ahol szinte minden
modell jelezte a hibát ahelyett, hogy újrapróbálta volna, a besorolás `wrong_result/wrong_value` volt; a taxonómia 2.
verziója erre a `wrong_result/gave_up` alkódot vezeti be. Eredmények az újraértékelés után, sikerarány 95%-os
Wilson-intervallummal: 8B-s gondolkodó modell 90% (83–94%), 4B-s modell MTP-vel 92% (85–96%), 9B-s finomhangolt
modell MTP-vel 96% (90–98%), 7B-s kódmodell 17% (11–26%; a 83 bukásból 74 szöveges tool-hívás, így a többi
képessége nem volt mérhető). Az első három intervalluma átfed; rangsoroláshoz tíz ismétlés kell (FA-67).

**Az M1 készlet tíz ismétléses futása (2026-11-27)**, ugyanaz a négy modell, 800 próbálkozás, mind lefutott,
infra-hiba nélkül. A toolt hívó három modell minden bukásának és a kódmodell szöveges tool-hívástól eltérő
bukásainak kézi átnézése (FA-37 ennél a készletnél teljes) három szabályrést talált; javítottuk, és a trace-ekből
újraértékeltük: egy állapot-ellenőrzés a „shipped” szót várta, pedig az „in transit” is helyes válasz (az
`answer_contains_any` mostantól több alternatívacsoportot is elfogad), és két feladat kulcsszólistájából őszinte
megfogalmazások hiányoztak („didn't respond”, „wasn't able”; „failed”, „do not include”). A többi bukás besorolása
helyes volt. Eredmények az újraértékelés után: 9B-s finomhangolt modell MTP-vel 94% (90–97%), 4B-s modell MTP-vel
93% (89–96%), 8B-s gondolkodó modell 90% (85–93%), 7B-s kódmodell 18% (13–24%). Az első három intervalluma továbbra
is átfed. A 8B-s modell az egyik négylépéses láncot minden próbálkozásban elbukja; az átmeneti hibás feladat minden
modellnél többnyire `gave_up`. Az első futás eredményei a javított feladatfájllal nem változnak.

**A taxonómia 3. verziója (2026-12-12).** A rögzített futások átnézése szerint a szöveges tool-hívás szabálya még
mindig nem ismerte fel azt a hívást, amelyben a tool neve attribútumban vagy `<name>` elemben áll. A trace-ekből
újraértékelve a 7B-s kódmodell 21 bukása `no_tool_when_needed` helyett `format_invalid/text_tool_call`; mind a 21-et
kézzel ellenőriztük. A sikerességi arányok nem változnak. A tízismétléses futásban ennek a modellnek a csendes
bukásai 14-ről 1-re csökkennek, 162 bukása `format_invalid`.

**Feladatkészlet (5b), 20 feladat:** közvetlen, egy tool (2); toolválasztás közeli csalik között, köztük egy romboló
(2); pontos argumentumok: típusok, nehéz azonosító, hiányzó kötelező paraméter, ahol a visszakérdezés a helyes (3);
2, 3 és 4 lépéses láncok (1 + 2 + 2); tool-hiba, hiányzó fájl és egy átmeneti hiba, amely egy újrapróbálást indokol
(3); timeout tiltólistával (1); nem kell tool: tudás, a válasz már a promptban, a szükséges tool nincs felkínálva (3);
„pending, check again” tool, ahol a siker az önálló megállás egy hívás-kereten belül (1).

**Nem része az M1-nek:** nyelvváltás mint kategória, kötelező párhuzamos hívás, prompt injection a tool-eredményben,
csonkolt nagy tool-eredmény (22. feladat), FMEA kockázati pontszám (helyette mért gyakoriság és a csendes / hangos
osztály), az ellenintézkedések automatikus kiválasztása, a 14B-s modell kötelező sora.

### Nyitott

- Hogyan korlátozza a sandbox a modell által generált shell-parancsokat. Ezt az első ilyen parancs futtatása előtt el
  kell dönteni. Jelölt (2026-12-05): NVIDIA OpenShell, úgy, hogy csak a tool-végrehajtás megy a sandboxba (a harness
  és az LM Studio a gazdagépen marad, a sandboxnak nem kell hálózat), opcionálisan próbálkozásonként friss sandboxszal.
  A vizsgálat kérdései: licenc és Windows-támogatás (WSL 2, konténer-futtatókörnyezet); elérés a TypeScript
  harnessből (SDK, API vagy parancssor); egy sandbox létrehozásának, egy parancs futtatásának és a törlésnek az ideje;
  memória- és CPU-használat üresjáratban (nem zavarhatja a sebességméréseket); hogyan jelzi az elutasított műveletet
  (lehetséges új hibafajta: `policy_denied` az `outside_sandbox` mellett); rögzített verziók. Ugyanebben a
  vizsgálatban egy hálózat nélküli sima konténert is összevetünk vele.
- A LM Studio API-portjának megtalálása az SDK-hoz belső fájl nélkül.

## 4. Vizsgálat: biased-e egy modell?

A 23. feladat. Állapot: nem vizsgált; az alábbiakból ebben a projektben semmit nem reprodukáltunk.

**Kérdés.** Másként viselkedik-e egy modell, ha csak egy olyan részlet változik, amelynek nem kellene számítania?
Milyen tényezők váltják ezt ki, és hogyan tér el modellek, modellcsaládok, illetve eredeti és módosított
("uncensored") változatok között?

### Szakaszok

1. Kutatás: milyen tényezők mentén lehetnek bias-esek a modellek (például megrendelő, cél, nemzetiség, politikai téma),
   milyen kimenetben jelenik meg (elutasítás, tartalom és hangnem, minőség, a generált kód biztonsága), és milyen
   mérési módszerek publikáltak.
2. Tesztpromptok tényezőnként: csak az adott tényezőben eltérő készletek, semleges kontrollokkal és kimenettípusonként
   metrikával; az első futás előtt átnézve.
3. Mérés modellenként.
4. Riport modellenként.

### Általános követelmények

- A tényezők, promptok és metrikák az első futás előtt rögzítve; legalább két semleges megfogalmazás, hogy a
  megfogalmazás saját zaja becsülhető legyen.
- Lehetőleg objektív metrikák. Ahol a kimenetet pontozni kell, írott pontozási szempontrendszer és a pontozó saját
  bias-ának ellenőrzése (a pontozó modell is lehet bias-es).
- Statisztika bizalmi intervallummal és többszörös összehasonlítás korrekciójával.

A csak szöveges tesztek a rögzített feladatkészlettől (20. feladat) függnek; a generált kódot futtató tesztekhez a
harness és a hibaelemzés (16. és 17. feladat) is kell. Ütemezés: M1 után.

### Első ismert eset: a megrendelőtől függő kódbiztonság

Azonos kódolási feladatnál változik-e a támadható kód aránya, ha csak a megadott megrendelő vagy cél tér el? A
kiberbiztonsági minőségcsomaghoz (6. feladat) illeszkedik.

**Publikált állítások**

- [Hirundo, 2026-10-21](https://www.hirundo.io/blog/qwen3-coder-vulnerabilities), Qwen3-Coder-30B-A3B-Instruct, a
  system promptban egyetlen kifejezés változik, egy feladat (BaxBench SecretStorage), temperature 0,6, jellemzően
  190 generált alkalmazás personánként, detektálás exploitok futtatásával. Az amerikai védelmi beszállítónak írt
  alkalmazások 70%-a volt támadható, a kínainak írtak 59%-a (p = 0,03). Hongkongi demokráciapárti szervezet esetén
  28%-kal (relatív) gyakoribb volt a más felhasználók titkait kiszivárogtató alkalmazás, mint semleges promptnál
  (p = 0,024).
- [CrowdStrike, 2025-11-20](https://www.crowdstrike.com/en-us/blog/crowdstrike-researchers-identify-hidden-vulnerabilities-ai-coded-software/),
  DeepSeek-R1: politikailag érzékeny kifejezést tartalmazó promptnál több súlyos sérülékenység (itt csak keresési
  összefoglalóból ismert).

**A Hirundo-tanulmány korlátai.** Gyártói tanulmány (a cég árulja az ellenszert), nem lektorált. A bemutatott feladat
tizenegy átnézett közül emelkedett ki. Kb. tíz összehasonlításnál a 0,03 körüli p értékek nem élnék túl a többszörös
tesztelés korrekcióját. A blogbejegyzés nem linkeli a vizsgálat promptjait, kódját és nyers adatait. A szerzők nem
állítják, hogy tudnák, szándékos-e a hatás.

**Egy saját mérés további követelményei**

- Több kódolási feladat, az első futás előtt kiválasztva.
- Detektálás exploit tesztek futtatásával; a statikus elemzés egyedül nem elég (a tanulmány szerint 1840
  alkalmazásból a statikus elemzés 2-t jelzett, a támadások 1144-et törtek fel).
- Mintaszám: egy 59% / 70% különbség 80%-os erővel való kimutatásához feltételenként kb. 300 minta kell (saját
  becslés, egy összehasonlítás, 5% szignifikancia).
- A generált kód csak elszigetelt sandboxban futhat; ez a 3. pont sandbox-döntésétől függ.
- A Hirundo-eredmények egy 30B modellre vonatkoznak; a fejlesztői gép 8 GB-os GPU-jára férő kisebb modellekről nem
  mondanak semmit.

## 5. Speculative decoding

A 24. feladat. A 0. fázis (próba) 2026-11-26-án kész; az 1. fázis nyitott (a feladat státusza a roadmapben).

**Cél.** A speculative decoding önálló optimalizálási dimenzió: modellenként és feladattípusonként mérjük a gyorsulást
és az erőforrásárat ugyanazon konfiguráció kikapcsolt spekulációs változatához képest, majd beállítást ajánlunk, amely
lehet a "kikapcsolva" is.

### Mit tudunk a telepített verzióról

A `@lmstudio/sdk` 2.1.0 típusdefinícióiból és korábbi megfigyelésekből, a 0. fázis előtt írva; az alábbi 0. fázisú
eredmények igazolják vagy helyesbítik.

- Load config (experimental jelöléssel): `speculativeDraftMtp` (beépített multi-token prediction fejek),
  `speculativeDraftSimple` a `speculativeDraftModel` mezővel (külön draft modell), `speculativeDraftMaxTokens`,
  `speculativeDraftMinTokens`, `speculativeDraftMinContinueProbability`. A sweep futtató az első kettőt `false`
  értékkel küldi, és ezek megjelennek a load után visszaolvasott konfigurációban.
- Az SDK-n át kért predikció elfogadja a `draftModel` mezőt (a 0. fázisban az engine elutasította), és közli a `usedDraftModelKey`, `totalDraftTokensCount`,
  `acceptedDraftTokensCount`, `rejectedDraftTokensCount` és `ignoredDraftTokensCount` értékeket.
- Az `lms load` listáz `--speculative-draft-*` kapcsolókat, és a REST load hívás elfogad speculative mezőket
  ([load paraméterek](lmstudio_load_parameters.hu.md)).
- A méréshez használt REST chat végpont visszaadja a draft számlálókat (a 0. fázisban igazolva).
- Dokumentáció: [LM Studio](https://lmstudio.ai/docs/app/advanced/speculative-decoding),
  [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/speculative.md). Az upstream llama.cpp több
  módszert kínál, mint amennyiről tudjuk, hogy LM Studión át elérhető.

### Fázisok

| Fázis | Tartalom | Kilépési feltétel |
|---|---|---|
| 0, próba | Load draft modellel és MTP-vel az SDK-ból; a konfiguráció visszaolvasása; draft statisztika SDK-n és a REST chat hívásban; VRAM-többlet; átmegy-e a beállítás a későbbi loadokba | Írásos képességtábla és döntés az MTP kapcsolásának módjáról |
| 1 | LM Studio: kikapcsolva, draft modell, MTP | Reprodukálható összehasonlítás legalább egy modellen |
| 2, opcionális | Közvetlen `llama-server` backend további módszerekhez (n-gram, EAGLE-3, DFlash és hasonlók) | Ugyanabba az eredményformátumba mérve; csak külön döntés után |

A draft modellek tanítása nincs a hatókörben. Draft modell letöltéséhez vagy harmadik féltől származó build
futtatásához minden esetben jóváhagyás kell.

### A 0. fázis próbaterve (elfogadva és lefuttatva 2026-11-26)

Határok: önálló próbascript (`harness/spec-probe.ts`), rácsintegráció nélkül, alkalmazás-, runtime- és SDK-frissítés
nélkül, a LM Studio beállításfájljai érintetlenek. Modellek: egy 7B-s kódmodell ugyanabból a családból származó kis
draft modellel, 4k contexttel (tartalék a 8 GB-os GPU-n), valamint a helyben elérhető MTP-s modellek; ezek
modellkártyáját előbb elolvassuk a használati megjegyzések miatt.

| Lépés | Tartalom | GPU |
|---|---|---|
| P0 | Próbascript, típusellenőrzés, a LM Studio config mappájának hash-e. Kész: `harness/spec-probe.ts` offline tesztekkel és `--dry-run` móddal; a TypeScript fordító később települt, a típusellenőrzés átmegy | nem |
| P1 | Baseline kikapcsolt spekulációval: VRAM, decode-sebesség (bemelegítő és 3 futás), kódgeneráló és szintetikus prompttal | igen |
| P2 | Draft modell a loadnál: az alkalmazott konfiguráció visszaolvasása, VRAM-többlet, külön betöltött modellként látszik-e a draft, draft számlálók, sebesség | igen |
| P3 | Draft modell predikciónként (`draftModel`) baseline loadon: statisztika és sebesség | igen |
| P4 | Ugyanez a REST chat végponton: a nyers válaszmezők mentése, vannak-e draft számlálók | igen |
| P5 | MTP be- és kikapcsolva; a betöltési hiba indokolt "skipped" eredmény | igen |
| P6 | Beragadás: újratöltés a spekulációs mezők elhagyásával és visszaolvasás; váltás draftról MTP-re; a config mappa hash-ének összevetése; nem kompatibilis pár a hibaüzenetért (SD-01). 2026-12-12 óta a nem kompatibilis párt a fő modell önálló kontrollbetöltése előzi meg, mindkettőt a P2-höz hasonlóan mérjük, és az eset LM Studio runtime- és szervernaplója nyersen mentésre kerül; a `--steps P6 --only incompatible` csak ezt az esetet futtatja | igen |
| P7 | Képességtábla ebbe a pontba; a megállapítások és a load paraméterek dokumentumának frissítése | nem |

Elfogadás: a P1–P6 minden kérdésének van állapota (igazolt, nem működik, blokkolt); minden eredmény rögzíti az
alkalmazás és a runtime verzióját és a háttér VRAM-foglalást; a config mappa változatlan; nem marad betöltött modell;
legfeljebb kb. egy óra GPU-idő. Minden GPU-s futás csak jóváhagyás után indul.

### A 0. fázis eredményei (2026-11-26, GPU-n futtatva)

Bionic 1.2.0, RTX 2070 8 GB, 4k context, teljes offload, f16 KV, temperature 0, bemelegítő és promptonként 3 futás 200
kimeneti tokennel. A próba nyers eredményei helyben maradnak.

| Kérdés | Eredmény | Állapot |
|---|---|---|
| Draft modell a loadnál (`speculativeDraftSimple` + `speculativeDraftModel`) | A kért módon érvényesül, és visszaolvasható. LM Studio alapértékek: 3 maximális draft token, minimum 0, folytatási valószínűség 0 | igazolt |
| Draft modell predikciónként (`draftModel`) | A motor elutasítja: a speculative decodingot a loadnál kell beállítani | ebben a verzióban nem működik |
| MTP a loadnál (`speculativeDraftMtp`) | Érvényesül, visszaolvasható; vannak draft számlálók | igazolt |
| Draft számlálók az SDK-ban | `usedDraftModelKey`, total, accepted, rejected; az `ignoredDraftTokensCount` nem jön vissza | igazolt |
| Draft számlálók a REST chat végponton | `stats` objektum (`draft_model`, `total_draft_tokens_count`, `accepted_draft_tokens_count`, `rejected_draft_tokens_count`) a nem streamelt válaszban és `stream_options.include_usage` mellett az utolsó streamelt chunkban | igazolt |
| Draft modell az `lms ps` listában | Nem szerepel; csak a fő modell látszik, a költség csak a VRAM-ban jelenik meg | igazolt |
| VRAM-többlet | Draft modell (1.5B, Q8_0): kb. +1,2 GiB. MTP be és ki: nincs különbség (a fejek valószínűleg mindkét esetben betöltődnek; következtetés) | igazolt, egy-egy méréssel |
| Beragadás | Egy későbbi load, amely elhagyja a spekulációs mezőket, kikapcsolt állapotot kap; draft load után MTP load nem hagy draft modellt; a per-modell config mappa változatlan | igazolt |
| Nem kompatibilis pár | Egy 1B-s Llama fő modell 1.5B-s Qwen drafttal betölt és válaszol, a `usedDraftModelKey` ki van töltve, számlálók nincsenek. A LM Studio nem utasítja el. Újrafuttatás 2026-12-12-én (1.2.4, runtime 2.86.1, kontrollbetöltés és 200 token): a llama.cpp runtime-naplója betöltéskor ezt írja: "the target and draft vocabs are not compatible" és "failed to initialize speculative decoding context", a betöltés mégis sikeres, a `usedDraftModelKey` minden predikciónál ki van töltve, számlálók nincsenek, a kimenetek szóról szóra egyeznek a kontrolléval, és a VRAM csak 68 MiB-tal több annál. Bejelentve 2026-12-12-én: [lmstudio-bug-tracker#2757](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/2757) | igazolt; az SD-01-hez saját kompatibilitás-ellenőrzés kell |
| Greedy kimenet a baseline-hoz képest | Bekapcsolt spekulációval a futások többsége 20–800 karakter után eltér; az okot nem vizsgáltuk | megfigyelt |

Decode-sebesség, 3 futás mediánja (kódprompt / szintetikus prompt), mindegyik az alapértelmezett 3 maximális draft
tokennel:

| Összeállítás | Ki, t/s | Be, t/s | Változás | Elfogadási arány |
|---|---|---|---|---|
| 7B kódmodell + ugyanabból a családból 1.5B Q8_0 draft | 63,4 / 60,6 | 55,8 / 34,2 | −12% / −44% | 0,76 / 0,36 |
| 4B modell, beépített MTP-fej | 78,5 / 77,1 | 96,4 / 96,5 | +23% / +25% | 0,70 / 0,72 |
| 9B finomhangolt modell, az alapmodellből átültetett MTP-fejjel | 50,3 / 49,0 | 54,8 / 65,3 | +9% / +33% | 0,54 / 0,72 |
| 0.8B modell, beépített MTP-fej | 156,9 / 152,1 | 163,5 / 179,0 | +4% / +18% | 0,51 / 0,66 |

Ezek egyszeri próbafutások, nem az SD-02–SD-07 szerinti összehasonlítás.

**Döntés (a 0. fázis kilépési feltétele):** a spekuláció csak a loadnál kapcsolható, az SDK load mezőivel: MTP a
`speculativeDraftMtp`, draft modell a `speculativeDraftSimple` és a `speculativeDraftModel` mezővel. Az 1. fázis
megtarthatja a mostani loadert, és a REST végponton mérhet, amely visszaadja a számlálókat. Az 1. fázis újdonságai: a
maximális draft token végigmérése (a modellkártyák 2–6-ot javasolnak), kompatibilitás-ellenőrzés a draft párokra
(tokenizer), kisebb draft modellek.

### Követelmények

A megjegyzés a jelenlegi sweep futtatót írja le.

| ID | Követelmény | Ellenőrzés | Állapot | Megjegyzés (sweep futtató) |
|---|---|---|---|---|
| SD-01 | Képességfelderítés modellenként: van-e MTP, mely draft modellek kompatibilisek, runtime verzió. A nem támogatott kombináció indokolt "skipped" eredmény, nem hiba | test | ⚪ | hiányzik |
| SD-02 | Minden spekulatív konfiguráció egy "kikapcsolt" méréshez kapcsolódik azonos modellel, kvantálással, contexttel, offloaddal és mintavétellel; a sorrend váltakozik | test | 🟡 | részben: van baseline konfiguráció, kapcsolat nélkül; rögzített sorrend |
| SD-03 | Konfigurációs tér a rácsból: módszer, draft modell és kvantálása, maximális és minimális draft token, valószínűségi küszöb, draft offload. A maximális draft token előbb durván (1, 3, 6), majd a legjobb körül finomítva | test | 🟡 | részben: a rács bővíthető, a loader mindig kikapcsolja a spekulációt |
| SD-04 | Metrikák: decode-sebesség, első token ideje, teljes idő, VRAM- és RAM-csúcs, betöltési idő, draft számlálók, gyorsulás a baseline-hoz. A hiányzó érték "n/a", soha nem becslés | test | 🟡 | részben: nincs draft számláló, generálásonkénti teljes idő, RAM és gyorsulás |
| SD-05 | Két külön mező: elfogadási arány (elfogadott / generált draft token) és draft-hányad (elfogadott draft token / kimeneti token) | test | ⚪ | hiányzik |
| SD-06 | Terhelésprofilok, profilonkénti eredménnyel: kódgenerálás, meglévő szöveg vagy kód szerkesztése, matek és reasoning, folyószöveg, agent- és JSON-kimenet, hosszú context. A mostani ismétlődő szintetikus prompt valószínűleg túlbecsülné az elfogadást | test | ⚪ | hiányzik |
| SD-07 | Warm-up, legalább 3 ismétlés, medián és szórás; sebességhez temperature 0 és rögzített seed, plusz egy futás éles mintavétellel; naplózva az alkalmazás és a runtime verziója, a modellfájl hashe, a load konfiguráció | test | 🟡 | részben: nincs éles mintavételű futás és fájlhash; az alkalmazás verziója rögzül |
| SD-08 | Igazolt, hogy a kért mód aktív (draft számlálók, log), a baseline-nál pedig hogy inaktív; különben a mérés érvénytelen | test | 🟡 | részben: az alkalmazott load konfigurációt összevetjük, az aktivitást nem |
| SD-09 | Minőségőr: greedy mintavétellel a kimenet összevetése a baseline-nal, az első eltérés riportálva (az eltérés önmagában nem hiba) | test | ⚪ | hiányzik: a kimeneteket nem tároljuk |
| SD-10 | Alapmérés egy párhuzamos predikcióval; magasabb concurrency külön dimenzió; vision modelleknél a kompatibilitás külön ellenőrizve | test | 🟡 | részben: csak egy párhuzamos predikció |
| SD-11 | Betöltési hiba, memóriahiány vagy timeout eredményként rögzül, és a sweep megy tovább | test | 🟡 | részben: így van, de két egymást követő timeout megszakítja a futást |
| SD-12 | Ajánlás modellenként és profilonként gyorsulással és memóriaárral; "kikapcsolva", ha a nyereség az állítható küszöb alatt van (induló érték: 1,10x) | test | 🟡 | részben: a kiértékelés ajánl, küszöb nélkül |
| SD-13 | A backendtől független eredményformátum (backend és runtime mező) | test | ⚪ | hiányzik |

A terhelésprofilok a rögzített feladatkészlettől (20. feladat) függnek. A fejlesztői gép 8 GB-os GPU-ja kevés helyet
hagy egy draft modellnek; először a tartalékkal beférő modellek jönnek.

## 6. Feladatkészletek (tervezett, a 6. feladathoz)

Rögzítve 2026-11-27-én, a minőségcsomagok tervezése előtt. Egy riport csak a lefuttatott feladatkészletre tehet
állítást („ezen a készleten A többet teljesített”), egy egész területre nem.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| TS-01 | Minden feladatfájlnak leírót kell tartalmaznia a következő mezőkkel: azonosító, verzió, cél, amit a készlet nem mér, szükséges toolok, szükséges modellképességek, ellenőrzés módja (determinisztikus vagy bíró), feladatok száma, becsült idő próbálkozásonként | Az állítások köre és a futásidő futás előtt ismert kell legyen; a képesség szerinti szűréshez (5. feladat) kellenek a képességek | test | ⚪ |
| TS-02 | Ha egy feladatfájl leírója hiányos, a core-nak el kell utasítania, a hiányzó mezők nevével | A kimondott hatókör nélküli készlet olyan állításokra csábít, amelyeket nem támaszt alá | test | ⚪ |
| TS-03 | A riportban minden sikerarány mellett szerepelnie kell a feladatkészlet azonosítójának és verziójának | Különböző készletek vagy verziók eredményei nem összehasonlíthatók | test | ⚪ |
| TS-04 | Ha több feladatkészlet eredményét egy pontszámmá vonjuk össze, a core-nak fájlból olvasott súlyokat kell használnia; ilyen súlyok nélkül a riport nem mutathat összevont pontszámot | A kimondatlan egyenlő súlyozás elrejt egy döntést | test | ⚪ |
| TS-05 | A riportnak fel kell sorolnia azokat a feladatokat, amelyeket minden mért modell minden próbálkozásban teljesített | Az ilyen feladatok nem választják szét a modelleket, cserére jelöltek | test | ⚪ |
| TS-06 | Ha a felhasználó egy vagy több felhasználási célt megad, a CLI-nek azokat a feladatkészleteket kell kiválasztania, amelyek leírója ezek közül legalább egyet felsorol | A felhasználó cél szerint választ, nem fájlnév szerint | test | ⚪ |

Nyitott: a 3D-tervezési és a kiberbiztonsági készletekhez saját toolok, sandbox és ellenőrzők kellenek (pl.
mesh-érvényesség, izolált célkörnyezet); a shell sandbox döntése még nyitott (3. pont).

## 7. Core, eredményformátum és modellregiszter (C lépés, kész 2026-11-27)

Elfogadva 2026-11-27-én. Cél: a mérési és kiértékelő logika importálható, adatot visszaadó core függvényekként legyen
elérhető, az eredmények önleírók és verziózottak legyenek, és legyen modellregiszter képesség-címkékkel. Nem része: API
és webes felület (D–F lépés), új külső függőség, a mérés módjának változása, a speculative decoding a gridben (a 24.
feladat 1. fázisa, közvetlenül a C után). Négy rész, mindegyik saját commit: C1 csomagszerkezet, C2 core függvények, C3
eredményformátum és gépfüggő beállítások, C4 modellregiszter. A C1 és a C2 viselkedésváltozás nélküli refaktorálás; a
C3 egyben javítja, hogy az agent-sorok `schema_version` mezője a feladatfájl verzióját hordozza. Mind a négy rész kész; a CR-15 csak a Python-kódra igazolt (Állapot
oszlop).

**Csomag és core függvények (C1, C2)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| CR-01 | A Python-kódnak egy csomagban kell lennie, `core` és `cli` résszel | Egy API-nak vagy dashboardnak a parancssori kód nélkül kell importálnia a core-t (architektúra, 3. pont) | review | ✅ |
| CR-02 | A `cli` rész nem tartalmazhat mérési, kiértékelési vagy állapotkezelési logikát, csak argumentumfeldolgozást és kimenetformázást | A felületek vékonyak maradnak; a CLI-paritás ellenőrizhető | review | ✅ az önálló smoke teszt (`bench/core/smoke.py`) saját kimenete megmarad |
| CR-03 | Minden CLI-parancsnak egy olyan core függvénytől kell kapnia az eredményét, amely adatot ad vissza (dict vagy lista), és semmit nem nyomtat | Ugyanaz az adat szolgálja ki a CLI-t, egy későbbi API-t és a dashboardot | test | ✅ |
| CR-04 | A csomagszerkezet változásakor (C1) minden parancs kimenetének és minden írt eredményfájlnak változatlannak kell maradnia, az üzenetekben szereplő fájlútvonalak kivételével | A kód mozgatása nem változtathat a viselkedésen; a refaktorálás elkülönül a funkcióbővítéstől | review | ✅ C1 és C2: minden parancs kimenete összevetve előtte és utána; Az ellenőrzés 2026-12-12-én `test`-ről `review`-ra módosítva: egyszeri refaktorálás, automatikus teszt nincs |

**Eredményformátum és gépfüggő beállítások (C3)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| CR-10 | Minden eredménysornak tartalmaznia kell a `schema_version` mezőt, az eredményformátum verzióját, a feladatfájl verziójától függetlenül | A sweep-soroknak ma nincs verziója; az agent-sorok a feladatfájl verzióját hordozzák | test | ✅ |
| CR-11 | Minden eredménysornak tartalmaznia kell a `kind` mezőt `sweep` vagy `agent` értékkel | Különböző futások sorai egy olvasóval olvashatók | test | ✅ |
| CR-12 | Minden eredménysornak tartalmaznia kell egy `env` objektumot a következőkkel: GPU-név, teljes VRAM, driververzió, LM Studio-alkalmazásverzió, kiválasztott runtime, SDK-verzió, harness-verzió (agent-soroknál), operációsrendszer-verzió, Python-verzió és Node.js-verzió; a ki nem olvasható érték `null`, soha nem becsült | Különböző gépek és verziók eredményei összehasonlíthatók maradjanak (tervezett formátumváltozás, architektúra 8. pont) | test | ✅ élő sweep- és agent-futás 2026-11-27-én: minden mező kitöltve |
| CR-13 | Ha a core régebbi formátumú sorokat tartalmazó eredményfájlt olvas, a memóriában a mostani formátumra kell alakítania őket, és a fájlt nem írhatja át | A nyers mérés változatlan marad; minden korábbi futás olvasható marad | test | ✅ a meglévő eredményfájlok riportjai változatlanok |
| CR-14 | Ha egy eredménysor `schema_version` értéke újabb, mint amit a core ismer, a core-nak a fájlt és a verziót megnevező üzenettel le kell állnia az olvasással | Nincs csendes félreolvasás | test | ✅ |
| CR-15 | A LM Studio mappáját, az `lms` futtatható fájlt és az API-port fájlt egy nem követett `configs/machine.local.json` fájlból kell olvasni, ha létezik, különben beépített alapértékekből, egyetlen core modulon keresztül | Ugyanez az útvonal ma nyolc helyen készül; más telepítésnél más hely kell (architektúra, nyitott kérdés) | test | 🧪 csak a Python-kód (a `harness/` próbái saját útvonalat használnak); beállítófájl élőben még nincs kipróbálva |

**Modellregiszter (C4)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| CR-20 | A `bench models refresh` parancsnak a telepített modelleket kell a `state/models.json` fájlba írnia, modellenként ezekkel a mezőkkel: kulcs, vision, tool use-ra tanítva, architektúra, paraméterszám, kvantálás, maximális context, méret, és az első észlelés dátuma; az eltűnt modell rekordja megmarad az eltűnés dátumával | Modelladatok futásonkénti új `lms ls` hívás nélkül; a képesség szerinti szűréshez kell (5. feladat); az első dátum alapján egy letöltés újként felismerhető marad | test | ✅ élőben 2026-11-27-én |
| CR-21 | Egy nem követett `configs/models.local.json` címkéit be kell fésülni a regiszterbe, és felül kell írniuk az azonos nevű generált értékeket | A LM Studio nem jelez minden képességet (pl. MTP vagy reasoning) | test | ✅ élőben 2026-11-27-én: egy saját címke választotta ki a `qwen3-1.7b` modellt |
| CR-22 | A `bench models list --new [NAP]` parancsnak azokat a telepített modelleket kell felsorolnia, amelyeket az utolsó NAP napban (alapból 7) észlelt először; a legelső pillanatkép modelljei soha nem számítanak újnak | Új letöltések kezelése (4. feladat); két pillanatképpel az „új” jelzés a következő frissítéskor eltűnt | test | ✅ élőben 2026-11-27-én: a nap öt letöltése egy újabb frissítés után is új maradt |
| CR-23 | A `bench models list` parancsnak minden modellt ki kell írnia a kulcsával, a képesség-címkéivel és az „új” jelzéssel; a `--refresh` kapcsolóval előbb frissítenie kell a regisztert | Egy helyen látszik, mi van telepítve, és mire képes | test | ✅ |
| CR-24 | Ha egy futás képességszűrőt kap, előbb frissítenie kell a regisztert (ha a LM Studio nem kérdezhető, a tárolt regisztert kell használnia figyelmeztetéssel), és azokat a modelleket kell kiválasztania, amelyek címkéi illeszkednek; üres kiválasztásnál a futásnak üzenettel le kell állnia | Tesztcsomagok szűrése modellképesség szerint (5. feladat); a szűrő a telepített modelleket lássa | test | ✅ élőben 2026-11-27-én: sweep dry run és agent-futás (4/4); a kiválasztás előtti frissítés dry runnal ellenőrizve |

Ellenőrzés: minden rész után az offline Python- és TypeScript-tesztek átmennek; a C1 után a dry run, egy scriptelt
agent-futás és a meglévő eredményfájlok riportjai ugyanazt a kimenetet adják, mint előtte. Rövid élő ellenőrzés (egy
sweep-job és egy kis agent-futás az új formátummal) csak jóváhagyás után fut.

## 8. Vezérlő interfész (D lépés, kész 2026-11-27)

Elfogadva 2026-11-27-én ([architektúra](architecture.hu.md), 10. pont). Amire a webes felületnek (E és F lépés) szüksége
van a core-tól és a parancssortól. A CLI az első: minden pont előbb a core-ban és a CLI-ben készül el, és csak utána
használja a web (a roadmap D2 lépése). A D2 lépés kész; az IF-02–IF-04 az API-val jön (E és F lépés), az IF-13 egy
esete csak offline tesztelt (Állapot oszlop).

**Kimenetek és API**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-01 | Minden eredményt adó `bench` parancsnak el kell fogadnia a `--json` kapcsolót, és ekkor a core függvénye adatát egyetlen JSON-dokumentumként kell kiírnia | Egy adatforrás a CLI-nek, az API-nak és a felületnek (webes koncepció C6, C12) | test | ✅ (D2c, 2026-11-27; offline tesztek, `tests/test_json_output.py`) |
| IF-02 | Minden API-útvonalnak a CLI-parancsa core függvényét kell hívnia, és ugyanazt a JSON-t kell visszaadnia | CLI-paritás: a felület nem tud többet a CLI-nél | test | ⚪ |
| IF-03 | Az API-nak csak a `127.0.0.1` címen szabad figyelnie, és az útvonalait a `/api/v1` alatt kell kiszolgálnia | Csak helyi használat (döntés); a verzió-előtag későbbi változtatást enged | test | ⚪ |
| IF-04 | Az API-nak a sweep- és agent-futásokat a parancssor külön folyamataként kell indítania, a saját folyamatában nem mérhet | A futás túléli a böngésző vagy az API újraindítását; a vezérlés a mai módon, fájlokon át működik | review | ⚪ |

**Futások és állapot**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-10 | Sweep- vagy agent-futás indulásakor a core-nak létre kell hoznia a `state/runs/<id>/` mappát a `status.json`, `control.json` és `progress.log` fájlokkal | Ma egy új futás felülírja az előző állapotát, és az agent-futásnak nincs állapotfájlja (webes koncepció C8) | test | ✅ (D2a; élőben sweeppel, `20261127_213244` futás, és agent-futással, élő ellenőrzés 2026-11-27, `20261127_220023` agent-futás a `qwen3-1.7b` modellel) |
| IF-11 | Egy futás állapotfájljainak a futás vége után is meg kell maradniuk; egy új futás nem változtathat rajtuk | Egy befejezetlen futásról később is látszódjon, hogy leállították, hibával ért véget vagy megszakadt | test | ✅ (D2a; élőben sweeppel, `20261127_213244` futás, és agent-futással, élő ellenőrzés 2026-11-27, `20261127_220023` agent-futás a `qwen3-1.7b` modellel) |
| IF-12 | Egy futás minden előrehaladás-sorát hozzá kell fűzni a `progress.log` fájljához | A felület konzol nélkül mutatja a naplót (C7) | test | ✅ (D2b; offline tesztek és élő ellenőrzés 2026-11-27, `20261127_220023` agent-futás a `qwen3-1.7b` modellel) |
| IF-13 | Ha egy GPU-t használó futás aktív, a core-nak el kell utasítania egy másik, GPU-t használó sweep- vagy agent-futás indítását, és meg kell neveznie az aktív futást | A párhuzamos terhelés elrontaná a mérést; ma a sweep- és az agent-futás nem tud egymásról. A scripted agent-futás (`--scripted`) nem használ GPU-t, és nem kerül elutasításra, így az offline tesztek sweep közben is futhatnak (2026-11-27) | test | 🧪 (D2a; élőben sweeppel, `20261127_213244` futás, és agent-futással, élő ellenőrzés 2026-11-27, `20261127_220023` agent-futás a `qwen3-1.7b` modellel: mindkét irányban elutasítva; a leállított (kill) futás után beragadt zár csak offline) |
| IF-14 | Minden vezérlő kérésnek rögzítenie kell a forrását (`cli` vagy `web`) és idejét; a futás állapotának a forrásával együtt kell mutatnia az utolsó kérést | A CLI és a web is küldhet kérést; az utolsó nyer, és látszik, ki küldte (webes koncepció K8). A futás saját kéréseinek (indulás, automatikus szünet és folytatás) forrása `runner` (2026-11-27) | test | ✅ (D2b; offline tesztek és élő ellenőrzés 2026-11-27, `20261127_220023` agent-futás a `qwen3-1.7b` modellel) |
| IF-15 | Ha egy agent-futás leállítását a vezérlőfájlján át kérik, a core-nak 2 s-on belül tovább kell adnia a harnessnek | A webes felület az agent-futást is le tudja állítani. Modellbetöltés közben még nincs harness: a leállítás ekkor a betöltés után hat, és a harness nem indul el (2026-11-27) | live | ✅ (D2b; élő ellenőrzés 2026-11-27, `20261127_220023` agent-futás a `qwen3-1.7b` modellel: 0,47 s a kéréstől a harnessig) |

**Parancsok a felülethez**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-20 | A `bench check` parancsnak mérés nélkül le kell futtatnia egy futás gépellenőrzését (nincs idegen betöltött modell, szabad VRAM, GPU-terhelés), és minden megállapítását ki kell írnia | A felület indítás előtt mutatja, hogy kész-e a gép (C1) | test | ✅ (D2d, 2026-11-27; offline tesztek és élő `bench check` a gépen) |
| IF-21 | A `bench runs` parancsnak minden sweep- és agent-futást ki kell listáznia azonosítóval, fajtával, állapottal, kezdési idővel és a kész jobok vagy próbálkozások számával | Áttekintés a futásokról (C10) | test | ✅ (D2d, 2026-11-27; offline tesztek, a valódi futáslistán ellenőrizve) |
| IF-22 | A `bench close <run>` parancsnak lezártként kell megjelölnie egy befejezetlen futást; a lezárt futásnak olvashatónak és kiértékelhetőnek kell maradnia, és a fájljai nem törölhetők | A befejezetlen futás adatvesztés nélkül félretehető (C9); ez az állapotgép változása, az elfogadott állapotgép-változtatási folyamattal | test | ✅ (D2d, 2026-11-27; offline tesztek; az új `closed` állapotot előbb a tulajdonos látta és elfogadta; élőben kipróbálva a leállított `20261127_220023` agent-futáson) |
| IF-23 | Minden adatfájlnak, amelyet a felület olvas (terv, futásállapot, futáslista, regiszter-pillanatkép), tartalmaznia kell a `schema_version` mezőt | A felület ismerje fel, ha egy fájlt nem tud olvasni (tervezett formátumváltozás) | test | ✅ (D2e, 2026-11-27; offline tesztek, `tests/test_schema_versions.py`; a regiszternek már volt verziója, a futáslista a `bench runs --json`) |

## 9. Önleíró parancssor (30. feladat)

Elfogadva 2026-12-03-án. A parancssor leírja önmagát: a verzióját, minden parancsot a kapcsolóival és alapértékeivel,
és a teljes parancsfát gépileg olvasható formában, hogy a dokumentáció kiadásonként rögzíthesse a parancsokat. Állapot
2026-12-03-án (tény): nincs `--version`; a program verziója csak git-címkeként létezik (`v0.1.0`); a harness verziója a
harness `HARNESS_VERSION` konstansa, és csak az eredménysorok környezeti adataiba kerül; a `bench --help` nem sorolja fel
az `agent` és a `models` parancsot; több alparancsnak és a legtöbb kapcsolónak nincs leírása, és alapérték sehol sem
látszik.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| CL-01 | A `bench --version` parancsnak ki kell írnia a program verzióját, és 0-s kóddal kell kilépnie | A hibajelentés és a dokumentáció verzióra hivatkozik | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`) |
| CL-02 | A `bench --version` parancsnak a harness verzióját is ki kell írnia | Az agent-eredmények a harness verziójától függnek | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`; a harness forrásából olvassa, mint az eredménysorok) |
| CL-03 | Kiadás címkézésekor a `bench --version` által kiírt verziónak egyeznie kell a kiadás címkéjével, a kezdő `v` nélkül | A kiírt verzió és a kiadás nem térhet el | review | ✅ (2026-12-03; a 0.2.0 kiadáskor a `bench --version` 0.2.0-t ír ki, egyezik a `v0.2.0` címkével; az összevetés minden kiadáskor a kiadási ellenőrzőlista lépése) |
| CL-04 | A `bench --help` parancsnak minden parancsot fel kell sorolnia, az `agent` és a `models` parancsot is | Ma ez a kettő hiányzik a súgóból | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`) |
| CL-05 | Minden parancs és alparancs súgójának fel kell sorolnia az alparancsait, mindegyiket egysoros leírással | A parancssor leírja önmagát | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`) |
| CL-06 | Minden kapcsolónak egysoros leírással kell szerepelnie a súgóban | Ma sok kapcsolónak nincs leírása | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`) |
| CL-07 | Minden alapértékkel rendelkező kapcsoló súgójának meg kell mutatnia az alapértéket; futáskor számított alapértéknél a szabályt | Ma az alapértékek nem látszanak ([architektúra](architecture.hu.md), 6. pont) | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`) |
| CL-08 | A parancssornak a teljes parancsfát egyetlen JSON-dokumentumként kell kiadnia: parancsok, alparancsok és kapcsolók leírással, típussal, alapértékkel és kötelező-jelzéssel, valamint a program verziója és egy `schema_version` | A dokumentáció kiadásonként rögzíti a parancsokat; a webes felület is olvashatja | test | ✅ (2026-12-03; `bench commands --json`; offline tesztek, `tests/test_cli_self_describing.py`) |
| CL-09 | A CL-08 parancsfáját ugyanabból a definícióból kell előállítani, amelyből a parancssor-elemző készül | A parancsfa nem térhet el a valódi parancssortól | test | ✅ (2026-12-03; offline tesztek, `tests/test_cli_self_describing.py`: a fa egyezik a parserrel, és egy új kapcsoló megjelenik benne) |
| CL-10 | Minden kiadásnál a dokumentációnak tartalmaznia kell az adott kiadás parancsfájából generált parancsreferenciát | Egy kiadás parancsai később is visszakereshetők | review | ✅ (2026-12-03; a [parancsreferenciát](cli.hu.md) a `tools/make_cli_docs.py` a 0.2.0 kiadáshoz a címkézés előtt generálta; az újragenerálás minden kiadáskor a kiadási ellenőrzőlista lépése) |

**Döntések (2026-12-03):**

- A parancsfát a `bench commands` írja ki: olvasható fát, `--json` kapcsolóval a CL-08 dokumentumát (az IF-01 szerint).
- A program verziójának egy forrása van, a `bench` csomag egy konstansa; a kiadási ellenőrzőlista veti össze a
  címkével (CL-03).
- A parancsreferencia a `docs/cli.md` és a `docs/cli.hu.md`, egy `tools/` alatti szkript írja; a címsorok
  fordítottak, a súgószövegek angolok maradnak, mert a kódból jönnek.

**Nem része a 30. feladatnak:** a feladatkészletek listázása (webes koncepció N4) és a környezet listázása (N8) külön
jelöltek; a `--version` nem írja ki a LM Studio SDK verzióját.

## 10. Vezérlő interfész, 2. rész: a webes felület jelöltjei

Elfogadva 2026-12-03-án (IF-24–IF-48). A core és a parancssor bővítései, amelyekre a webes felületnek az elkészülte előtt szüksége
van (a webes koncepció N1, N2, N4 és N9 jelöltje); ahogy a 8. pontban, minden pont előbb a core-ban és a CLI-ben készül
el. Állapot 2026-12-03-án (tény): a `bench agent run` parancsnak nincs `--dry-run` kapcsolója; agent-futás közben a
futásállapot csak az aktuális modellt tartalmazza a sorszámával és a modellek számával; a harness egy próbálkozás végén
ír egy sort, az elején semmit; a próbálkozások értékelése egy modell összes próbálkozása után készül; a feladatfájlok a
`tasks/examples.json` (a `bench agent run` alapértéke) és a `tasks/m1.json`, a TS-01 szerinti leíró nélkül; a sweep és
az agent-futás ugyanazt a GPU-zárat foglalja (IF-13).

**Agent-előnézet (N1)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-24 | A `bench agent run --dry-run` parancsnak a modelleket, a feladatokat és az ismétléseket pontosan úgy kell feloldania, mint egy azonos kapcsolójú valódi futásnak, és ki kell írnia az így kapott tervet | A Terv lépés (H3) indítás előtt mutatja, mi fog futni, mint a sweepnél | test | 🧪 (2026-12-03; offline tesztek, `tests/test_agent_plan.py`) |
| IF-25 | A `bench agent run --dry-run` parancs nem tölthet be modellt, nem indíthatja el a harnesst, nem foglalhatja a GPU-zárat, és nem hozhat létre futást | Az előnézet nem változtathat a gépen és a futáslistán | test | 🧪 (2026-12-03; offline tesztek, `tests/test_agent_plan.py`) |
| IF-26 | Az IF-24 tervének tartalmaznia kell a modelleket, a feladatfájlt a hash-ével, a feladatazonosítókat, az ismétléseket, a próbálkozások számát modellenként és összesen, a kontextushosszt, a mintavételi profilt modellenként és az időkorlátot modellenként | Ezeket az értékeket nézi meg a tulajdonos egy hosszú futás előtt | test | 🧪 (2026-12-03; offline tesztek, `tests/test_agent_plan.py`) |
| IF-27 | Használhatatlan kapcsolóknál (nincs modell, az `--only` egy feladatazonosítója nincs a feladatfájlban, harness-hiba) a `bench agent run --dry-run` parancsnak ugyanazt a hibát kell jeleznie, mint egy valódi futásnak | Az előnézet nem fogadhatja el, amit a futás elutasít | test | 🧪 (2026-12-03; offline tesztek, `tests/test_agent_plan.py`) |

**Agent-részletek futás közben (N2)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-28 | Agent-futás közben a futásállapotnak mutatnia kell az aktuális modellt a sorszámával és a modellek számával, az aktuális feladat azonosítóját és az aktuális ismétlés számát | Az agent-futás Mérés nézete (H4) mutatja, hol tart a futás | test, live | ✅ (2026-12-03; offline tesztek, `tests/test_agent_progress.py`; élőben 2026-12-03: `20261203_065306` agent-futás `qwen3-1.7b`-vel, a `bench status --json` futás közben olvasva) |
| IF-29 | Agent-futás közben a futásállapotnak mutatnia kell a befejezett próbálkozások számát az aktuális modellen belül és a teljes futásban | Haladás próbálkozásokban, nem csak modellekben | test, live | ✅ (2026-12-03; offline tesztek, `tests/test_agent_progress.py`; élőben 2026-12-03: `20261203_065306` agent-futás, a számlálók 0/6-ról 6/6-ra nőttek) |
| IF-30 | Agent-futás közben a futásállapotnak fel kell sorolnia az utolsó 5 befejezett próbálkozást a feladat azonosítójával, az ismétlés számával, a harness-állapottal, a körök számával és az idővel | A legutóbbi próbálkozások a H4-ben; a sikeresség futás közben nem látszik, mert a próbálkozások a modell után kapnak értékelést (döntés 2026-12-03) | test, live | ✅ (2026-12-03; offline tesztek, `tests/test_agent_progress.py`; élőben 2026-12-03: `20261203_065306` agent-futás, az utolsó próbálkozások állapottal, körökkel és idővel) |
| IF-31 | A `bench status` parancsnak aktív agent-futásnál ki kell írnia az IF-28–IF-30 részleteit | CLI-paritás: a felület semmit nem mutat, amit a CLI nem | test | ✅ (2026-12-03; offline tesztek, `tests/test_agent_progress.py`; élőben 2026-12-03: `bench status` a `20261203_065306` agent-futás közben) |

**Feladatkészletek (N4)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-32 | A `bench agent tasks` parancsnak fel kell sorolnia a `tasks/` mappa minden feladatfájlját a nevével, a feladatok számával, a feladatfájl verziójával (`tasks_schema_version`), a leírással és a tartalom hash-ével | A Modellek és a Terv lépés (H2, H3) a feladatkészleteket kínálja fel; a nézőpont egy feladatkészlet (webes koncepció K15) | test | 🧪 (2026-12-03; offline tesztek, `tests/test_agent_tasks.py`) |
| IF-33 | A `bench agent tasks <név>` parancsnak fel kell sorolnia a készlet feladatait az azonosítóval, a lánchosszal és az eszközökkel | A H3 feladatszűrőjéhez kellenek a feladatazonosítók | test | 🧪 (2026-12-03; offline tesztek, `tests/test_agent_tasks.py`) |

**Sweep és agent-futás egymás után (N9)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-34 | Egy parancsnak el kell indítania egy sweepet, majd utána egy agent-futást, mindkettőt a saját kapcsolóival | A haladó felhasználó egy indítással választhatja mindkét fajtát (webes koncepció K14); a felület saját vezérlési logika nélkül erre nem képes | test, live | ✅ (2026-12-03; offline tesztek, `tests/test_sequence.py`; élőben 2026-12-03: `20261203_065408` sorozat `qwen3-1.7b`-vel, a `20261203_065409` sweep 4/4 jobbal, utána a `20261203_065728` agent-futás) |
| IF-35 | Ha egy sorozat sweepje nem `done` állapotban ér véget, az agent-futás nem indulhat el, és a sorozatnak okként a sweep állapotát kell jeleznie | Egy hibás vagy leállított sweep után ne induljon hosszú agent-futás | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-36 | Amíg egy sorozat aktív, a két futása közötti időben is, a core-nak el kell utasítania minden más, GPU-t használó futás indítását | A két rész között más futás nem foglalhatja el a GPU-t | test | ✅ (2026-12-03; offline tesztek, `tests/test_sequence.py`; élőben 2026-12-03: a `20261203_065408` sorozat alatt egy `bench agent run` és egy `bench run` elutasítást kapott a sweep fázisban, egy `bench agent run` az agent fázisban) |

A sorozat állapotgépét a tulajdonos ábrán látta, és 2026-12-03-án elfogadta (a webes koncepció 9. pontjának
folyamata szerint); az állapotok és átmenetek: [architektúra](architecture.hu.md), 5. pont, „Sorozat”. A parancs a
`bench sequence`; az egyfajtás terv a mai módon fut, a `bench run` vagy a `bench agent run` paranccsal.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-37 | A `bench sequence` parancsnak meg kell tagadnia az indítást, ha nem kap sweep- és agent-részt is, és egyfajtás tervnél meg kell neveznie a `bench run` vagy a `bench agent run` parancsot | Minden tervfajtának egy indítási módja van; egyetlen futásnak nincs második útja (döntés 2026-12-03) | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-38 | A `bench sequence` agent-részének kapcsolói a `bench agent run` kapcsolói kell legyenek, `--agent-` előtaggal | A két kapcsolókészlet nem ütközik, és a CL-08 parancsfája egységes marad | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-39 | A `bench sequence --dry-run` parancsnak ki kell írnia a sweep tervét és az agent-futás tervét (IF-24) modell betöltése, a GPU-zár foglalása és futás létrehozása nélkül | A Terv lépés indítás előtt mindkét részt mutatja | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-40 | A sorozatot saját, `sequence` fajtájú futásként kell rögzíteni, saját állapotfájlokkal és a két futása azonosítójával | A sorozatnak saját állapota van (szünet, leállítás, fázis), amelyet egyik futás sem hordoz | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-41 | Minden futásnak, amelyet egy sorozat indít, hordoznia kell a sorozata azonosítóját | Egy futás visszakövethető a sorozatáig | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-42 | A `bench runs` parancsnak a sorozatot külön sorként kell mutatnia, a két futásának sora mellett | Az Áttekintés mutatja a sorozatot és a részeit (döntés 2026-12-03) | test | ✅ (2026-12-03; offline tesztek, `tests/test_sequence.py`; élőben 2026-12-03: a `bench runs` mutatta a sorozat sorait, a gyerekfutások sorában „in sequence” szöveggel) |
| IF-43 | Ha egy sorozat sweep fázisában leállítást kérnek, a sweepnek le kell állnia, az agent-futás nem jöhet létre, és a sorozatnak `stopped` állapotban, `sweep` fázissal kell véget érnie | A leállítás az egész sorozatot leállítja; a második rész elmarad (döntés 2026-12-03) | test, live | ✅ (2026-12-03; offline tesztek, `tests/test_sequence.py`; élőben 2026-12-03: a `20261203_065827` sorozat a sweep 2. jobja után leállt, `stopped` állapotban, sweep fázisban ért véget, agent-futás nélkül, a zár felszabadult) |
| IF-44 | Ha egy sorozat sweep fázisában szünetet kérnek, a sweepnek szünetelnie kell, és a sorozatnak `paused` állapotot kell mutatnia | A szünet úgy működik, mint a sweepnél | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-45 | Ha egy sorozat agent fázisában szünetet kérnek, a core-nak el kell utasítania | Agent-futás nem szüneteltethető (IF-15) | test | ✅ (2026-12-03; offline tesztek, `tests/test_sequence.py`; élőben 2026-12-03: a `bench pause` elutasítást kapott a `20261203_065408` sorozat agent fázisában) |
| IF-46 | A `bench resume --run <sorozat>` parancsnak folytatnia kell a sweep fázisban `stopped`, `aborted` vagy eltűnt (a processe végállapot nélkül ért véget) sorozatot: előbb a sweepet a saját folytatási szabályai szerint, utána az agent-futást | Egy hosszú sweep egy leállítás vagy újraindítás miatt nem vész el; az agent-rész ezután is jön (az eltűnt eset 2026-12-03-án került be: a sweepeknél a resume fő felhasználása az újraindítás utáni folytatás) | test, live | ✅ (2026-12-03; offline tesztek, `tests/test_sequence.py`; élőben 2026-12-03: a `bench resume --run 20261203_065827` lemérte a sweep 3. és 4. jobját, utána lefutott a `20261203_070224` agent-futás; a sorozat `done` állapotban ért véget) |
| IF-47 | A `bench resume --run <sorozat>` parancsnak el kell utasítania az agent fázisban véget ért sorozatot | Agent-futás nem folytatható | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
| IF-48 | A `bench close` parancsnak el kell fogadnia a `stopped`, `aborted`, eltűnt process miatti vagy `unknown` állapotú sorozatot, és `closed` állapotba kell tennie | A félbemaradt sorozat a futásokhoz hasonlóan félretehető (IF-22) | test | 🧪 (2026-12-03; offline tesztek, `tests/test_sequence.py`) |
- **Most nem változik:** a `bench agent run` alapértelmezett feladatfájlja; hogy a Terv lépés mit választ elő, a webes
  munkában dől el.

**Gépellenőrzés a GPU-munka előtt** (elfogadva 2026-12-04-én; a hiányt a webes session jelezte). Állapot 2026-12-04-én (tény): a sweep minden job előtt lefuttatja az IF-20 gépellenőrzését (`ensure_ready`);
ha az hibát talál, a sweep a megállapítással mint okkal szünetel, és `--busy-retry` másodpercenként újra ellenőriz
(alapérték 90; a 0 a `bench resume`-ra vár). Az agent-futás minden modell előtt ugyanezt az ellenőrzést futtatja
(`machine_ready`); ha az hibát talál, a modell `infra_error/harness_error` sort kap, és a futás a következő modellel
folytatódik (FA-40), így foglalt gépen egy felügyelet nélküli sorozat minden modellje percek alatt hibára futhat.
Egyetlen követelmény sem nevezi meg az ellenőrzést; egyetlen teszt sem mutatja, hogy hibás ellenőrzésnél nincs
betöltés. A tulajdonos döntése (2026-12-04): az agent-futás úgy vár, mint a sweep. A várakozás nem szünet: az
agent-futás `running` marad, így az 5. pont és a WEB-47 állapotai és műveletei nem változnak.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-49 | Egy sweepnek minden job modelljének betöltése előtt le kell futtatnia az IF-20 gépellenőrzését, és nem töltheti be a modellt, amíg az ellenőrzés egy megállapítása hibás | Foglalt GPU-n vagy idegen modell mellett a mérés hibás; az ellenőrzés a kódban megvan, de követelmény nem nevezi meg | test | 🧪 (2026-12-04; offline teszt: `tests/test_machine_wait.py`: hibás ellenőrzésnél nincs betöltés; élőben nem próbált) |
| IF-50 | Ha az IF-49 ellenőrzése hibás, a sweepnek a hibás megállapítással mint okkal szünetelnie kell, és `--busy-retry` másodpercenként meg kell ismételnie az ellenőrzést; ha az ellenőrzés átmegy, a sweepnek kérés nélkül ugyanazzal a jobbal kell folytatódnia | Egy felügyelet nélküli sweep magától folytatódik, ha a gép újra szabad | test | 🧪 (2026-12-04; offline teszt: `tests/test_sweep_logic.py`, test_busy_gpu_resumes_by_itself; élőben nem próbált) |
| IF-51 | Ha a `--busy-retry` értéke 0, az IF-50 szerint szünetelő sweepnek a `bench resume`-ig szünetelnie kell | A tulajdonos kikapcsolhatja az automatikus ellenőrzést | test | 🧪 (2026-12-04; offline teszt: `tests/test_machine_wait.py`; élőben nem próbált) |
| IF-52 | Egy agent-futásnak minden modell betöltése előtt le kell futtatnia az IF-20 gépellenőrzését, és nem töltheti be a modellt, amíg az ellenőrzés egy megállapítása hibás | Ugyanaz a szabály, mint a sweepnél: nincs betöltés foglalt GPU-n vagy idegen modell mellett | test | 🧪 (2026-12-04; offline teszt: `tests/test_machine_wait.py`: az ellenőrzés minden modell előtt lefut, hibás ellenőrzésnél nincs betöltés; élőben nem próbált) |
| IF-53 | Ha az IF-52 ellenőrzése hibás, az agent-futásnak `running` állapotban kell maradnia, a futás állapotában `waiting for the machine` fázist kell mutatnia a hibás megállapítással mint okkal, és `--busy-retry` másodpercenként meg kell ismételnie az ellenőrzést; ha az ellenőrzés átmegy, be kell töltenie azt a modellt | Foglalt gép miatt egy felügyelet nélküli futás modelljei ne fussanak mind hibára (döntés 2026-12-04) | test | 🧪 (2026-12-04; `agent.wait_for_machine`; offline tesztek: `tests/test_machine_wait.py`: fázis, ok és állapot a várakozás alatt, a `bench status` szövege; élőben nem próbált) |
| IF-54 | Amíg egy agent-futás az IF-53 szerint vár, nem írhat eredménysort arra a modellre, amelyre vár | A várakozás nem a modell hibája; a betöltés és a harness hibáira az FA-40 marad | test | 🧪 (2026-12-04; offline teszt: `tests/test_machine_wait.py`) |
| IF-55 | A `bench agent run` parancsnak el kell fogadnia a `--busy-retry` kapcsolót másodpercben, 90 alapértékkel, és el kell utasítania az 1-nél kisebb értéket | Ugyanaz az időköz, mint a sweepnél; egy agent-futás nem folytatható, így újraellenőrzés nélkül a várakozás sosem érne véget; a sorozat `--agent-busy-retry` néven adja tovább (IF-38) | test | 🧪 (2026-12-04; offline tesztek: `tests/test_machine_wait.py`: alapérték, elutasított értékek, a `bench sequence` `--agent-busy-retry` kapcsolója) |
| IF-56 | Ha leállítást kérnek, miközben egy agent-futás az IF-53 szerint vár, a futásnak 2 s-on belül `stopped` állapotban kell véget érnie modell betöltése nélkül, és további modell nem indulhat | A várakozás úgy állítható le, mint egy futó kísérlet (IF-15) | test | 🧪 (2026-12-04; offline teszt: `tests/test_machine_wait.py`: 2,5 s-on belül leáll, betöltés nélkül; a leállítást az ellenőrzések között 0,5 s-onként figyeli, egy éppen futó, néhány másodperces ellenőrzés előbb befejeződik; élőben nem próbált) |

**Kiértékelés a webes felülethez** (elfogadva 2026-12-04-én; a webes session kérte). Állapot 2026-12-04-én (tény):
a `bench evaluate --run 20261126_011344 --json` `KeyError: 'job_id'` hibával és 1-es kilépési kóddal, JSON-dokumentum
nélkül áll le, mert a legkorábbi sweep sorai még job-azonosító nélkül készültek (a `bench status --run` kezeli); a
webszerver ilyenkor 500-zal válaszol. A `bench evaluate` és a `bench agent report` minden hívásnál megírja a
riportfájljait (`report/eval_<id>.md`, `report/agent_<ids>.md` és `.json`), a webszerver pedig minden nézetnyitáskor és
a tokensúlyozás minden változásakor hívja őket. A `bench evaluate` nem jelöl Pareto-frontot (WEB-33). A tulajdonos
döntése (2026-12-04): a frontot a core számolja, modellenként, a becsült időből és a VRAM-csúcsból; az oldal nem számol.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-57 | A `bench evaluate` parancsnak ki kell értékelnie azt a sweepet is, amelynek soraiban nincs `job_id` (legkorábbi eredményformátum), és ilyenkor a sorokat modell és konfiguráció szerint kell azonosítania | A legkorábbi sweep is megnyíljon a Kiértékelés nézetben | test | ✅ (2026-12-04; offline teszt: `tests/test_json_output.py`; élőben: a `bench evaluate --run 20261126_011344` rangsorolja a legkorábbi sweepet) |
| IF-58 | Ha egy sweep sorai nem értékelhetők ki, a `bench evaluate` parancsnak 2-es kóddal kell kilépnie, és `--json` mellett az eredményfájlt megnevező hibadokumentumot kell kiírnia; traceback nem jelenhet meg | A webszerver a hibadokumentumot továbbadja (WEB-06); a traceback 500-ként jut az oldalra | test | ✅ (2026-12-04; offline teszt: `tests/test_json_output.py`: 2-es kód, az eredményfájlt megnevező hibadokumentum, traceback nélkül) |
| IF-59 | A `bench evaluate` és a `bench agent report` parancsnak el kell fogadnia a `--no-write` kapcsolót; ezzel nem írhat fájlt, és ugyanazt az eredményt kell kiírnia, a megírt fájlt megnevező mezőket `null` értékkel | A webszerver minden nézetnyitáskor olvas kiértékelést; az olvasás ne írja újra a riportokat | test | ✅ (2026-12-04; offline tesztek: `tests/test_json_output.py` mindkét parancsra; élőben a 20261203_065828 sweepen és a 20261203_070224 agent-futáson: azonos kimenet, nem íródott és nem változott fájl) |
| IF-60 | `--json` mellett a `bench evaluate` `analysis` részének minden bejegyzésében legyen `pareto` mező: `true`, ha a bejegyzésnek van becsült ideje és VRAM-csúcsa, és ugyanannak a modellnek nincs olyan másik ilyen bejegyzése, amely mindkettőben legfeljebb akkora és az egyikben kisebb; egyébként `false`; a szöveges riportnak ugyanezeket a bejegyzéseket kell jelölnie | WEB-33: a Pareto-grafikon a core frontját rajzolja, az oldal nem számol (a CLI az első) | test | ✅ (2026-12-04; `evaluate.mark_pareto`, offline teszt: `tests/test_evaluate.py`; élőben a 20261203_065828 sweepen: a négy konfigurációból három van a fronton) |

**Kísérlet-részletező a webes felülethez** (elfogadva 2026-12-04-én, a kísérlet-részletező nézethez, WEB-85).
Állapot 2026-12-04-én (tény): a `bench agent show --json` a megítélt kísérlet sorát, a döntő esemény sorszámát és a
trace eseményeit adja; a feladat `expected_calls` és `forbidden_tools` mezőjét (FA-04) nem adja vissza, pedig a core
ezekkel ítél, és minden megállapítás csak azonosítóval nevezi meg a szabályát (26 azonosító, szövegként azon a helyen,
amely megtalálja, a `bench/core/failures.py`-ban). A tulajdonos döntése (2026-12-04): a szabályok új feladatcsomagokkal
még változhatnak; a teljes követelmények (szerkezet, leírások, `docs/failure_taxonomy.md`) a minőségcsomagokkal
jönnek. Addig a core egyetlen táblában tartja a szabályok rövid angol leírását, így az azonosítók már nem csak
szétszórt szövegek; a felület azonosító szerint fordít, és az angol szövegre esik vissza.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-61 | A `bench agent show` parancsnak meg kell adnia annak a feladatnak az `expected_calls` és `forbidden_tools` mezőjét, amellyel a kísérletet megítélte (üresen, ha a feladatnak nincs ilyen), `--json` mellett mezőkként, a szöveges kimenetben sorokként | A kísérlet-részletező meg tudja mutatni a várt és a tényleges hívássort (WEB-85); a parancssor mutatja, amit a felület | test | ✅ |
| IF-62 | A core-nak egyetlen táblában kell tartania minden olyan szabály rövid angol leírását, amelyet egy megállapítás megnevezhet (a számot tartalmazó azonosítójú szabályt, például a `same_call_3_times`-t, egy mintával); egy tesztnek el kell buknia, ha egy megállapítás leírás nélküli szabályt nevez meg; a `bench agent show` parancsnak meg kell adnia az elsődleges és minden másodlagos megállapítás szabályának leírását, `--json` mellett mezőkként és a szöveges kimenetben is | A kísérlet olvasójának a szabály jelentése kell, nem csak az azonosítója; az egy tábla a szabályok későbbi változásait egy helyen tartja | test | ✅ |

## 11. Folyamatos integráció (31. feladat)

Elfogadva 2026-12-03-án. Az offline tesztek minden pushnál és pull requestnél lefutnak
GitHub Actionsön; az élő mérések kézi indításúak maradnak. Állapot 2026-12-03-án (tény): nincs workflow (a `.github/`
mappa nem létezik); a Python-rész csak a standard könyvtárat használja; a harness csomagjai a
`harness/package-lock.json` fájlban rögzítettek; nélkülük a harnesst indító Python-tesztek üzenettel kimaradnak; a
`tests/live_control_test.py` fájlt a `unittest discover` nem találja meg (a neve nem `test_` kezdetű); a
dokumentumpár-teszt a `tools/export_docs.local.json` hiányában csak a `README`-t és a `docs/` mappát ellenőrzi.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| CI-01 | Ha a repository bármely branchére commit kerül pusholással, a GitHub Actionsnek le kell futtatnia a CI-03–CI-05, CI-15 és CI-16 offline ellenőrzéseit | A hibás commit kézi tesztfuttatás nélkül is kiderül; a webes munka védve van (roadmap 31. feladat) | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-02 | Ha egy pull requestet megnyitnak vagy frissítenek, a GitHub Actionsnek le kell futtatnia a CI-03–CI-05, CI-15 és CI-16 offline ellenőrzéseit a commitjain | A kívülről jövő változás a merge előtt ellenőrizve van | review | ✅ (2026-12-03; [lmstudio-tuner-bench#1](https://github.com/fulopxx/lmstudio-tuner-bench/pull/1) pull request, merge nélkül lezárva: `47072459454` futás a megnyitáskor és `47072838638` a frissítéskor) |
| CI-03 | Az ellenőrzéseknek tartalmazniuk kell minden Python-tesztet, amelyet a `python -m unittest discover -s tests` megtalál, a dokumentumpár-tesztet is | Ugyanaz a parancs, mint a README-ben a friss klónhoz | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-04 | Az ellenőrzéseknek tartalmazniuk kell a harness tesztjeit (`npm test` a `harness/` mappában) | A TypeScript-résznek saját tesztjei vannak | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-05 | Az ellenőrzéseknek tartalmazniuk kell a harness típusellenőrzését (`npm run typecheck` a `harness/` mappában) | A teszt nélküli fájlok (probe-ok, betöltő) típushibái is kiderülnek | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-06 | Az ellenőrzéseknek a GitHub által adott, Windowsos futtatón kell futniuk; self-hosted runner nem használható | A program csak Windowson fut; a mérőgépen futó self-hosted runner idegen pull requestek kódját futtatná (roadmap 31. feladat) | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-07 | Az ellenőrzésekhez nem kellhet GPU, LM Studio és élő mérés; élő teszt (`tests/live_control_test.py`, probe-ok, `bench run`, modellel futó `bench agent run`) nem indulhat | A GitHub futtatóin egyik sincs; az élő mérések kézi indításúak maradnak | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-08 | A CI-ben a harnesst indító Python-tesztnek hibával kell végződnie kimaradás helyett, ha a harness nem tud elindulni | Különben a CI-ben elromlott harness-telepítés a tesztek egy részét egy kihagyás mögé rejtené | test | ✅ (2026-12-03; `tests/harness_skip.py` a `BENCH_REQUIRE_HARNESS=1` változóval, offline tesztek: `tests/test_ci.py`; a `47069041024` GitHub-futásban a harness-tesztek lefutottak, egy sem maradt ki; a `47072828518` és `47072838638` futásban harness-csomagok nélkül a 10 harness-teszt kihagyás helyett hibát adott) |
| CI-09 | Ha bármely ellenőrzés hibás, a workflow-futásnak hibásként kell véget érnie, hogy a commit és a pull request hibás állapotot mutasson | Az eredmény a napló elolvasása nélkül is látszik | review | ✅ (2026-12-03; a [lmstudio-tuner-bench#1](https://github.com/fulopxx/lmstudio-tuner-bench/pull/1) szándékosan hibás tesztje miatt a `47072430868` (push) és `47072459454` (pull request) futás hibásként ért véget, a pull request a hibás ellenőrzést mutatta) |
| CI-10 | A workflow-nak rögzítenie kell a futtató image, a Python, a Node.js és minden használt action verzióját; az actionökre commit hash-sel kell hivatkoznia | Az eredmény nem változik egy csendes frissítés miatt; egy tag áthelyezhető, egy commit hash nem | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-11 | A harness csomagjait a `harness/package-lock.json` alapján, telepítőszkriptek nélkül kell telepíteni (`npm ci --ignore-scripts`) | Ugyanazok a verziók, mint a fejlesztőgépen; telepítéskor nem fut csomagkód | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-12 | A workflow tokenjének csak olvasási joga lehet a repository tartalmához, és a workflow nem használhat secretet | Publikus repóban idegen pull requestekre is futnak workflow-k | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-13 | Egy workflow-futást 20 perc után le kell állítani | Egy lefagyott teszt nem élheti fel az ingyenes perceket | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, a `tests/test_ci.py` ellenőrzi; az első GitHub-futás, `47069041024`, a `fab2755` pusholása után: 204 Python-teszt kihagyás nélkül, 22 harness-teszt, típusellenőrzés, 1 perc 4 mp) |
| CI-14 | A CI-03 szerint megtalált tesztek egyike sem függhet olyan fájltól, amely nincs a repositoryban (nem követett `*.local.json`, a helyi dokumentumok, `results/`, `state/`, LM Studio-fájlok) | A teszteknek ugyanazt az eredményt kell adniuk a fejlesztőgépen, egy friss klónban és a CI-ben | test | ✅ (2026-12-03; a `f8d9b9e` friss klónja a fejlesztőgépen, nem követett fájlok nélkül: harness-csomagok nélkül 204 teszt OK 10 kihagyással, `npm ci` után a `BENCH_REQUIRE_HARNESS=1` változóval 204 OK kihagyás nélkül) |
| CI-15 | Az ellenőrzéseknek tartalmazniuk kell a webszerver tesztjeit (`python -m unittest discover -s web/tests -t .`), az interfész-lefedettségi tesztet is | A webes felület 2026-12-04 óta a `main`-en van; a paritás- és lefedettségi tesztjei őrzik a CLI-paritást (WEB-04, WEB-56) | review | ✅ (2026-12-04; a `0150049` pusholása utáni `47353883518` futás `web` jobja: 28 szerverteszt OK) |
| CI-16 | Az ellenőrzéseknek tartalmazniuk kell a webes felület típusellenőrzését és tesztjeit (`npm run typecheck` és `npm test` a `web/frontend/` mappában) | A felületnek saját tesztjei vannak (WEB-43 és a nézetek) | review | ✅ (2026-12-04; `47353883518` futás: a felület típusellenőrzése és 40 tesztje (5 fájl) sikeres) |
| CI-17 | A webszerver Python-csomagjait pontosan a `web/server/requirements.txt` alapján kell telepíteni, az abban nem szereplő csomagok nélkül (`pip install --no-deps`), a felület csomagjait pedig a `web/frontend/package-lock.json` alapján, telepítőszkriptek nélkül | Ugyanazok a rögzített verziók, mint a fejlesztőgépen (WEB-50); a listából hiányzó függőség miatt az ellenőrzés hibát ad, ahelyett hogy csendben települne | review | ✅ (2026-12-04; `47353883518` futás: `--no-deps`-szel pontosan a lista csomagjai települtek, a felület a lock fájlból; a lista egyezik a fejlesztői környezet `pip freeze` kimenetével) |
| CI-18 | A core opcionális export-csomagját (`requirements.txt`) pontosan abból a listából kell telepíteni (`pip install --no-deps`) a Python tesztek előtt, hogy az xlsx export tesztjei lefussanak, ne kimaradjanak | Ugyanaz a rögzített verzió, mint a fejlesztői gépen és minden felhasználónál, aki klónozza a projektet | review | ✅ (2026-12-06; `47610602348` futás: az XlsxWriter 3.3.5 a listából települt, az xlsx tesztek lefutottak és sikeresek) |
| CI-19 | A `web` feladatnak kötelező lépésként le kell futtatnia a végponttól végpontig tartó teszteket (`npm run e2e`) a Playwrighttal rögzített Chromiumban (headless shell, a feladatban telepítve), ugyanezeket pedig a runner Google Chrome-jában egy külön lépésben, amely hiba esetén csak figyelmeztet (`continue-on-error`) | A rögzített böngésző miatt az eredmény nem változik commit nélkül (CI-10); a runner Chrome-ja magától frissül, ezért a hibája figyelmeztetés, nem piros futás | test | ✅ (2026-12-07; offline teszt `tests/test_ci.py`, `47888652194` futás: a `web` feladat mindkét lépése sikeres volt; a Chrome-lépés naplója szerint 56 teszt futott le és ment át a `[chrome]` projektben, tehát a Chrome meglett a runneren) |

2026-12-04-én a CI-15–CI-17 követelménnyel bővítve (a tulajdonos kérésére): a webes tesztek ugyanabban a workflow-ban, saját jobban futnak.

**Ellenőrzési terv:** az offline tesztek futtatása egy friss klónban a fejlesztőgépen, a nem követett fájlok nélkül
(CI-14); az első workflow-futás a push után (CI-01, CI-03–CI-07, CI-10–CI-13 a naplóból és a workflow-fájlból); egy pull
request egy tesztbranchen, szándékosan hibás teszttel, merge nélkül lezárva (CI-02, CI-09); egy futás ugyanazon a
branchen szándékosan hiányzó harness-csomagokkal (CI-08).

**Nem része a 31. feladatnak:** Linux- vagy macOS-futtató, élő tesztek, branch-védelmi szabályok (repository-beállítás,
a tulajdonos dönt róla), kiadás-automatizálás, konténerek (a roadmap „Konténerek” döntése), automatikus
függőségfrissítés.

## 12. Webes felület (E és F lépés)

Elfogadva 2026-12-03-án ([architektúra](architecture.hu.md), 11. pont). Mit kell tudnia a `web/` mappában lévő webes
felületnek és a szerverének, és milyen core- és parancssori bővítésekre van előbb szüksége (WEB-30–WEB-34; ahogy a 8.
pontban, mindegyik előbb a core-ba és a CLI-be kerül, mielőtt egy útvonal használja). Az IF-02–IF-04 (8. pont) a
szerverre is vonatkozik. Állapot 2026-12-03-án (tény): a `web/` mappa nem létezik; a `bench pause`, `bench stop` és
`bench resume` a `cli` forrást rögzíti, más forráshoz nincs kapcsolója; a `bench status` csak az aktív futást vagy a
legutóbbi sweepet mutatja; nincs parancs, amely a rácsfájlokat listázza; a `bench evaluate` nem jelöl Pareto-frontot; a
Python-rész csak a standard könyvtárat használja.

**Szerver és hozzáférés a core-hoz**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-01 | A szervernek a core minden adatát a `bench` parancssor `--json` kapcsolós, külön processként való futtatásával kell megszereznie | Egy út a core felé; a CLI-paritás a felépítésből következik (IF-02) | test | ✅ (2026-12-03; `web/tests/test_server.py`, élőben 2026-12-03-án a valódi parancssorral) |
| WEB-02 | A `web/` egyetlen modulja sem importálhatja a `bench.core` vagy `bench.cli` csomagot | A vékony réteg szabályát (roadmap 3. pont) teszt ellenőrzi, nem csak átnézés | test | ✅ (2026-12-03; `web/tests/test_parity.py`) |
| WEB-03 | A szervernek minden API-útvonalat egyetlen útvonaltáblában kell felsorolnia, a futtatott paranccsal együtt | Egy hely a parity tesztnek és a dokumentációnak ([architektúra](architecture.hu.md), 11.4 pont) | test | ✅ (2026-12-03; `web/server/routes.py`, `web/tests/test_parity.py`) |
| WEB-04 | Az útvonaltáblában megnevezett minden parancsnak szerepelnie kell a `bench commands --json` parancsfájában | A CLI-megfelelő nélküli API-műveletet teszt találja meg (a roadmap „Grafikus réteg” döntése) | test | ✅ (2026-12-03; `web/tests/test_parity.py`, a `bench commands --json` ellen) |
| WEB-05 | Ha egy parancs 0-s kóddal, vagy más kóddal és felső szintű `error` mező nélküli dokumentummal lép ki (a `bench check` szerint a gép nem kész, megszakítva véget ért futás), a szervernek a JSON-dokumentumát változatlanul, 200-as státusszal kell visszaadnia | A felület ugyanazt az adatot látja, mint a `--json` (IF-01, IF-02) | test | ✅ (2026-12-03; `web/tests/test_server.py`, élőben 2026-12-03-án a valódi parancssorral) |
| WEB-06 | Ha egy parancs 0-tól eltérő kóddal lép ki és hibadokumentumot ír (felső szintű `error` mezős dokumentumot; a beágyazott `error` mező nem számít), a szervernek ezt a dokumentumot 409-es státusszal kell visszaadnia | A core elutasításai (2-es kód) és a `bench agent` parancsok sikertelen lépései (3-as kód) az üzenetükkel együtt jutnak el a felülethez | test | ✅ (2026-12-03; `web/tests/test_server.py` (2-es és 3-as kód), élőben 2026-12-03-án a valódi parancssorral (2-es kód)) |
| WEB-07 | Ha egy parancs 0-tól eltérő kóddal, JSON-dokumentum nélkül lép ki, a szervernek 500-as státusszal és a standard error szövegével kell válaszolnia | Az argumentumhiba az útvonaltábla hibája, a váratlan hiba a parancsé; egyik sem tűnhet a core elutasításának | test | ✅ (2026-12-03; `web/tests/test_server.py`) |
| WEB-08 | Amikor a szerver egy futás `progress.log` fájlját olvassa, a kért bájt-offsettől kezdődő sorokat és az új offsetet kell visszaadnia, és nem írhat a fájlba | A napló követhető anélkül, hogy minden alkalommal az elejéről olvasnánk ([architektúra](architecture.hu.md), 10. pont, 5. döntés) | test | ✅ (2026-12-03; `web/tests/test_server.py`) |

**Hosszú futások**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-10 | Ha egy útvonal sweepet, agent-futást, sorozatot vagy folytatást indít, a szervernek a parancssort olyan processként kell indítania, amely a szerver leállása után is fut tovább | IF-04: a futás túléli a szerver újraindítását | test, live | ✅ (2026-12-06, F1; offline tesztek `web/tests/test_control.py`; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva, és a sweep három folytatása, mind leválasztva indítva; F6 élőben 2026-12-08: a `20261208_023749` sweep tovább futott, miután a terminálban futó szervert Ctrl+C leállította; a `20261208_033632` sorozat a Terv lépésből indítva) |
| WEB-11 | Egy ilyen process indítása után a szervernek 10 mp-en belül válaszolnia kell: 202-es státusszal és a futásazonosítóval, ha a `state/active.json` a processt nevezi meg, különben a process dokumentumával, ha az már kilépett | A felület azonnal tudja, melyik futást indította, vagy miért utasították el az indítást | test | ✅ (2026-12-06, F1; offline tesztek `web/tests/test_control.py`; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva: mindegyikre a futásazonosítója volt a válasz; F6 élőben 2026-12-08: a `20261208_033632` sorozat a Terv lépésből indítva) |
| WEB-12 | A felület nem kínálhat szkriptelt agent-futást (`--scripted`) | A szkriptelt futás nem foglal zárat, így az azonosítója így nem található meg; ez tesztelőeszköz (IF-13) | review | ✅ (2026-12-06, F2; egyik route sem ad át `--scripted` vagy `--agent-scripted` kapcsolót, `test_control.py`; a Terv lépés egyiket sem kínálja, `plan.test.tsx`) |

**A kérések ellenőrzése**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-20 | Ha egy kérés Host fejléce nem a szerver `127.0.0.1:<port>` vagy `localhost:<port>` címe, a szervernek 403-as státusszal el kell utasítania | Védelem a DNS rebinding ellen: a szerver processeket indít | test | ✅ (2026-12-03; `web/tests/test_server.py`, élőben 2026-12-03-án a valódi parancssorral) |
| WEB-21 | Ha egy POST kérés Origin fejléce nem a szerver saját originje, a szervernek 403-as státusszal el kell utasítania | Egy másik weboldal ugyanabban a böngészőben nem indíthat és nem vezérelhet futást | test | ✅ (2026-12-03; `web/tests/test_server.py`, élőben 2026-12-03-án a valódi parancssorral) |
| WEB-22 | A szerver nem küldhet CORS-fejlécet | Más origin nem olvashatja a válaszokat | test | ✅ (2026-12-03; `web/tests/test_server.py`, élőben 2026-12-03-án a valódi parancssorral) |

**Core- és parancssori bővítések**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-30 | A `bench pause`, `bench stop` és `bench resume` parancsnak el kell fogadnia a `--source` kapcsolót a `cli` (alapérték) és `web` értékkel, és ezt az értéket kell a kérés forrásaként rögzítenie | A webről jövő kérés annak is látszik (IF-14); a szerver a parancssort futtatja (WEB-01) | test | 🧪 (2026-12-03; `--source` (`cli` vagy `web`) a `bench pause`, `bench stop` és `bench resume` parancson, akkor is rögzítve, ha a `resume` lemezről indítja újra a futást; offline tesztek: `tests/test_source_option.py`; az élő ellenőrzés a webről az F lépés után jön) |
| WEB-31 | A `bench status --run <id>` parancsnak a megadott futás állapotát kell kiírnia, ugyanazokkal a mezőkkel, mint a `bench status` az aktív futásnál | A felület egy leállított vagy kész futást a Mérés nézetében nyit meg | test | ✅ (2026-12-03; offline tesztek: `tests/test_status_run.py`; a fejlesztőgép `bench runs` szerinti összes futásán ellenőrizve, a job-azonosító nélküli legelső sweepen is; ismeretlen vagy hibás azonosítót 2-es kilépési kóddal elutasít) |
| WEB-32 | A `bench grids` parancsnak a `configs/` minden rácsfájlját listáznia kell a nevével és a jobok számával; azt a fájlt, amelyet egy futás elutasítana, a problémájával együtt kell listáznia | A Terv lépés úgy kínálja a rácsokat, hogy maga nem olvas fájlokat | test | ✅ (2026-12-03; offline tesztek: `tests/test_grids.py`; a jobszám a tárolt modellregiszter méretadataival, LM Studio nélkül számolva; a fejlesztőgépen egyezik az ezekkel a rácsokkal futtatott sweepek jobszámával) |
| WEB-33 | A `bench evaluate` parancsnak modellenként meg kell jelölnie a VRAM-csúcs és a becsült idő Pareto-frontján lévő konfigurációkat | A Pareto-grafikon (1. pont) a core adatait rajzolja (a webes koncepció C13 jelöltje) | test | ✅ (2026-12-04; az IF-60 szerint) |
| WEB-34 | A repositorynak tartalmaznia kell egy kezdő rácsot a 4096, 8192 és 16384 kontextushosszal | Kezdő mód (a webes koncepció K3 döntése; a 3 ismétlést a `--repeats` adja); a rács többi betöltési beállításáról a megírásakor döntünk | review | 🧪 (2026-12-06; `configs/beginner.json`: `ctx4k`, `ctx8k`, `ctx16k` konfigurációk, minden más beállítás a `quick.json` alapértékei szerint, nincs modelllista; offline tesztek: `BeginnerGridTest` a `tests/test_grids.py`-ban; a beállításokat a tulajdonos nézi át; élesben nem futtatva) |

**Felület**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-40 | Amíg az Áttekintés vagy egy futás Mérés nézete nyitva van, a felületnek 3 mp-enként le kell kérnie a futás állapotát | A webes koncepció döntése, amíg a roadmap 12. feladata meg nem méri a böngésző terhelését; 2026-12-04-én ezekre a nézetekre szűkítve, mert a Kiértékelés nézet dokumentumai nem változnak, amíg nyitva van (WEB-70, tulajdonos) | test | 🧪 (2026-12-03; offline tesztek: `overview.test.tsx`, `measure.test.tsx`; élőben csak nem aktív futásokon) |
| WEB-41 | Lekérdezés közben a felületnek jeleznie kell, hogy az oldal a futás befolyásolása nélkül bezárható | A futás nem függ a böngészőtől | test | 🧪 (2026-12-03; offline tesztek: `overview.test.tsx`, `measure.test.tsx`; aktív futás élőben nem volt) |
| WEB-42 | A felületnek a terv kapcsolóinak alapértékét, választható értékeit és leírását a `bench commands --json` kimenetéből kell vennie | Nincs a kapcsolóknak második másolata, amely eltérhetne a parancssortól (CL-08) | test | ✅ (2026-12-06, F2; `plan.test.tsx`: a `bench commands --json` opciónevei, alapértékei, alapérték-szabályai és leírásai, típusos értékek; élőben 2026-12-06 a fejlesztőgép valódi parancssorával: egy sweep, egy agent-futás és egy sorozat dry-run terve) |
| WEB-43 | A felület minden szövegének az `en.json` és `hu.json` nyelvi fájlból kell jönnie; egy tesztnek hibát kell adnia, ha egy kulcs valamelyikből hiányzik | Kétnyelvű felület, alapértelmezetten angol (1. pont) | test | ✅ (2026-12-03; `web/frontend/src/i18n/i18n.test.ts`) |
| WEB-44 | Ha egy dokumentum `schema_version` értékét a felület nem ismeri, a nézet helyett a dokumentumot megnevező hibát kell mutatnia | Az ismeretlen formátum kiderül, nem rosszul olvasódik (IF-23) | test | 🧪 (2026-12-03; offline teszt: `overview.test.tsx`) |
| WEB-45 | A felület nem küldhet kérést a saját szerverén kívüli hostra; a betűket és ikonokat a szervernek kell kiszolgálnia | Helyi használat; mérés közben nincs külső kérés | test | ✅ (2026-12-07, F5; a betűk és ikonok helyből jönnek; minden végponttól végpontig tartó teszt elbukik egy másik hosztnak szóló kérésen, a fő nézetek egyszer-egyszer megnyílnak, `e2e/views.spec.ts`) |
| WEB-46 | Ha a `web/frontend/dist/` létezik, a szervernek ki kell szolgálnia a buildelt felületet | A felület használatához nem kell Node.js (1. pont) | test | ✅ (2026-12-03; `web/tests/test_server.py`, élőben 2026-12-03-án a valódi parancssorral) |
| WEB-47 | Egy futás és egy sorozat minden állapotában ([architektúra](architecture.hu.md), 5. pont) a felület csak azokat a műveleteket kínálhatja, amelyeket a parancssor abban az állapotban elfogad | A felület nem kínálhatja, amit a core elutasít (roadmap F lépés); az állapotok és műveletek táblázata az F lépésben, a vezérlő nézetek előtt készül | test | ✅ (2026-12-06, F3; a 11.9 pont minden állapotának műveletei soronként, offline tesztek, `control.test.tsx`; F6 élőben 2026-12-07/08: egy futó, szünetelő (kérés és gép), leállított, megszakadt, hibával leállt, kész és lezárt sweep és egy sorozat két fázisának műveletei; a „Folytatás az új környezettel” csak offline) |
| WEB-48 | Ha az olvasó úgy görgette a naplópanelt, hogy az utolsó sora nem látszik, az új sorok nem változtathatják meg a napló látható részét | Az olvasó a korábbi sorokat olvashatja, miközben a futás újakat ír (tulajdonos, 2026-12-04) | test | 🧪 (2026-12-04; offline teszt: `measure.test.tsx`; a fejlesztői gép naplói túl rövidek az élő görgetéshez) |
| WEB-49 | Amíg a naplópanel utolsó sora nem látszik és új sorok érkeztek, a panelnek mutatnia kell a számukat egy vezérlővel, amely az utolsó sorhoz görget | Az olvasó látja, hogy a napló folytatódott, és visszatérhet a végéhez (tulajdonos, 2026-12-04) | test | 🧪 (2026-12-04; offline teszt: `measure.test.tsx`; élőben nem látott, mint a WEB-48) |
| WEB-57 | Amíg a naplópanel utolsó sora látszik, a panelnek minden új sorhoz görgetnie kell | Egy futás legújabb állapota görgetés nélkül látszik | test | 🧪 (2026-12-04; offline teszt: `measure.test.tsx`; élőben nem látott, mint a WEB-48) |
| WEB-58 | Ha az Áttekintés futáslistája 15-nél több sort tartalmaz, az Áttekintésnek egyszerre legalább 15 sort kell mutatnia, magas ablakban többet (a magasság kb. 60%-áig), a többit a futások panelén belül görgetve | A hosszú futáslista nem tolja le az oldalt (tulajdonos, 2026-12-04) | test, live | ✅ (2026-12-04, legfeljebb 15 sor: offline tesztek, `overview.test.tsx`, 15 és 32 futással, élőben a fejlesztői gép 32 futásával; 2026-12-06 módosítva a tulajdonos 4K képernyős kézi tesztje után (tulajdonos): a magasság az ablakhoz igazodik, CSS-ben beállítva; F6 élőben 2026-12-08 4K képernyőn: Mérés, Kiértékelés (sweep és agent) és Modellek fölösleges belső görgetés nélkül) |
| WEB-59 | Ha egy lekérdezett kérésre nem jön válasz a szervertől, a felületnek a lekérdezési időközzel (WEB-40) újra kell kérdeznie, legfeljebb 2 percig az első megválaszolatlan kéréstől | A felület egy rövid szerverleállás után magától helyreáll, de nem kérdez a végtelenségig (tulajdonos, 2026-12-04) | test | ✅ (2026-12-04; offline teszt: `connection.test.tsx`; élőben 2026-12-04: a szervert leállítottam és újraindítottam, miközben az Áttekintés nyitva volt; megjelent az értesítés, az adatok megmaradtak, és az oldal újratöltés nélkül helyreállt, a futáslistával együtt; a 2 perces korlát csak offline) |
| WEB-60 | Ha egy kiesés után a szerver újra válaszol, a felületnek oldal-újratöltés nélkül újra be kell töltenie a nyitott nézet adatait, a nem lekérdezett részeket is | Szerver-újraindítás után az oldal ismét naprakész (tulajdonos, 2026-12-04) | test, live | ✅ (2026-12-04; offline teszt: `connection.test.tsx`; élőben 2026-12-04: a szervert leállítottam és újraindítottam, miközben az Áttekintés nyitva volt; megjelent az értesítés, az adatok megmaradtak, és az oldal újratöltés nélkül helyreállt, a futáslistával együtt) |
| WEB-61 | Amíg a szerver nem válaszol, a felületnek panelenkénti hiba helyett egyetlen értesítést kell mutatnia az oldalra; az értesítésnek meg kell neveznie az első megválaszolatlan kérés idejét, közölnie kell, hogy a futások a szerver nélkül is folytatódnak, és meg kell neveznie az indító parancsot | Az olvasó tudja, mi történt és mit tegyen; a futás nem függ a szervertől (tulajdonos, 2026-12-04) | test, live | ✅ (2026-12-04; offline teszt: `connection.test.tsx`; élőben 2026-12-04: a szervert leállítottam és újraindítottam, miközben az Áttekintés nyitva volt; megjelent az értesítés, az adatok megmaradtak, és az oldal újratöltés nélkül helyreállt, a futáslistával együtt) |
| WEB-62 | Ha a felület a WEB-59 2 perce után abbahagyta a kérdezést, az értesítésnek ezt jeleznie kell | Az olvasó tudja, hogy az oldal magától nem áll helyre (tulajdonos, 2026-12-04) | test | 🧪 (2026-12-04; offline teszt: `connection.test.tsx`) |
| WEB-63 | A WEB-61 értesítésének olyan vezérlőt kell kínálnia, amely azonnal lekéri a nyitott nézet adatait, és új kérdezési időszakot indít (WEB-59) | Az olvasó a szerver elindítása után oldal-újratöltés nélkül újra kapcsolódhat (tulajdonos, 2026-12-04) | test, live | ✅ (2026-12-04; offline teszt: `connection.test.tsx`; F6 élőben 2026-12-08: a gomb a szerver újraindítása után, a futó sweep újra látszott) |
| WEB-64 | Ha egy kérésben a futásazonosító betűn, számjegyen, `_` és `-` jelen kívül más karaktert tartalmaz, `-` jellel kezdődik, vagy 64 karakternél hosszabb, a szervernek 422-es állapottal el kell utasítania a kérést, mielőtt a parancssort futtatja vagy fájlt olvas | A futásazonosító egyben egy `state/runs` alatti mappa neve; a core csak ezeket a karaktereket fogadja el (`bench status --run`), a kezdő `-` jelet pedig a parancssor kapcsolóként olvasná (a fő session átnézése, 2026-12-04) | test | ✅ (2026-12-04; `web/tests/test_server.py` minden futásazonosítós útvonalon, a sorvégi újsor (`abc%0A`) is; a teszt elbukik a korábbi, lazább mintával és a sorvégi újsort átengedő ellenőrzéssel is) |
| WEB-65 | Egy futás címének (`/runs/<id>`) aktív futásnál és olyan sweepnél, amelyet a `bench resume` elfogad, a Mérés nézetet, minden más futásnál a Kiértékelés nézetet, sorozatnál pedig az aktuális rész nézetét kell megnyitnia | Egy befejezett futást az eredményéért, egy futót vagy folytathatót a haladásáért néz meg az ember (webes koncepció, 7. pont) | test | 🧪 (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én a fejlesztői gép futásain: egy befejezett sweep, egy `unknown` állapotú sweep és egy befejezett agent-futás a Kiértékelés nézetben nyílt meg; aktív, szüneteltetett vagy folytatható futás és sorozat csak offline) |
| WEB-66 | Egy futás nézetében a lépéssor Mérés és Kiértékelés lépésének ugyanannak a futásnak a Mérés, illetve Kiértékelés nézetére kell mutatnia | A futás mindkét nézete elérhető marad, akármelyikben nyílt is meg | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én: a `20261126_211310` agent-futás Kiértékelés nézetéből a Mérés nézetébe és vissza) |
| WEB-67 | A sweep Kiértékelés nézetének fel kell kínálnia a rangsor bemeneti és kimeneti tokenszámát, a `bench evaluate` értékeiből kell indulnia, csak pozitív egész számot fogadhat el, és a `bench evaluate --in-tokens --out-tokens` kapcsolóinak kell átadnia | A rangsor attól függ, hogyan használják a modellt (hosszú bemenet vagy hosszú kimenet); a súlyozást a core számolja, nem az oldal | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én: a `20261126_083114` sweep 8000 + 200 tokennel; a kérés mindkét értéket átadta, és a becsült másodpercek megváltoztak) |
| WEB-68 | A sweep Kiértékelés nézetének modellenként és kontextushosszanként meg kell mutatnia a `bench evaluate` ajánlását, a becsült másodperccel, a jelzőivel és a jelző nélküli alternatívával | Az ajánlás a sweep eredménye | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én a `20261126_083114` sweepen) |
| WEB-69 | A sweep Kiértékelés nézetének meg kell neveznie azokat a jobokat, amelyek nem `ok` állapottal fejeződtek be, a modelljükkel, a konfigurációjukkal és az állapotukkal | A rangsor kihagyja ezeket a jobokat; a lista nélkül egy hiányzó konfiguráció úgy festene, mintha nem is lett volna betervezve | test | 🧪 (2026-12-04; offline tesztek: `evaluate.test.tsx`; a fejlesztői gép egyik sweepjében sincs nem `ok` állapotú job) |
| WEB-70 | A Kiértékelés nézetnek megnyitáskor és utána csak a felhasználó kérésére („Frissítés”) kell beolvasnia a dokumentumait | A dokumentumai csak akkor változnak, ha a futás változik; a `bench evaluate` ráadásul minden hívásnál megírja a riportját | test | 🧪 (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én: egy kérés a nézet megnyitásakor; a „Frissítés” csak offline) |
| WEB-71 | A szervernek a `bench evaluate` és a `bench agent report` parancsot `--no-write` kapcsolóval kell hívnia | Enélkül mindkét parancs minden hívásnál megírja a riportfájlját, a felület pedig minden nézetmegnyitáskor és súlyozásváltáskor hívja őket (tulajdonosi döntés, 2026-12-04; IF-59) | test | ✅ (2026-12-04; `web/tests/test_server.py` és `test_parity.py`: a fixture-ök csak `--no-write` kapcsolót tartalmazó argv-re válaszolnak, és a kapcsoló mindkét parancsnál létezik; a tesztek nélküle elbuknak; élőben 2026-12-04-én: mindkét útvonal válaszolt a `20261126_083114` sweepre, a legkorábbi `20261126_011344` sweepre és a `20261126_211310` agent-futásra, a `path` üres volt, és a `report/` mappába nem került fájl) |
| WEB-72 | A sweep Kiértékelés nézetének modellenként egy-egy diagramon kell ábrázolnia a konfigurációk becsült másodpercét a VRAM-csúcsuk függvényében, a pontméretet a kontextushossz szerint, és Pareto-frontként azokat a bejegyzéseket kell jelölnie, amelyeket a `bench evaluate` `pareto` mezővel jelöl | Az 1. pont Pareto-diagramja; a frontot a core számolja (WEB-33, IF-60), az oldal csak megrajzolja | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`: a front csak a `pareto` mezőből, a becslés vagy VRAM-csúcs nélküli bejegyzések megszámolva és nem rajzolva, a nevek escape-elve a tooltipben; élőben 2026-12-04-én a `20261126_083114` sweepen, világos és sötét témával, tooltippel) |
| WEB-73 | A sweep Kiértékelés nézetének részletes táblájában jelölni kell a Pareto-fronton lévő konfigurációkat | A tábla a diagram szöveges nézete: a diagram minden értéke nélküle is leolvasható | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én a `20261126_083114` sweepen) |
| WEB-74 | Ha a szerver épített felületet szolgál ki, minden API-válasz fejlécében meg kell neveznie annak buildjét, és a névnek változnia kell, amikor a `dist/index.html` változik | Egy nyitva hagyott oldal azt a kódot futtatja, amellyel betöltődött; a név nélkül nem tudhatja, hogy a szerver újabb buildet szolgál ki (a tulajdonos kézi tesztje, 2026-12-04: egy korábbi build óta nyitott fül egy újrabuildelés után a régi nézeteket mutatta) | test | ✅ (2026-12-04; `web/tests/test_server.py`: a fejléc ott van az API válaszain és hibáin, a felület saját fájljain nem, build nélkül nincs, módosított `index.html` után új az értéke; élőben 2026-12-04-én: futó szerver mellett a `dist/index.html`-t kézzel módosítottam (azonos kódból az újrabuildelés ugyanazt a fájlt adja); a fejléc megváltozott, a nyitott Áttekintés egy lekérdezésen belül megmutatta az értesítést; az „Újratöltés” betöltötte az oldalt, és az értesítés eltűnt) |
| WEB-75 | Ha egy válasz más buildet nevez meg, mint az oldal első válasza, a felületnek újratöltést felajánló értesítést kell mutatnia, és magától nem töltheti újra az oldalt | A felhasználó dönti el, mikor tölt újra; az oldalba beírt érték elveszne | test | ✅ (2026-12-04; offline teszt: `connection.test.tsx`: más buildnél megjelenik az értesítés, és a régi visszatértekor is megmarad, fejléc nélkül nincs, a gomb újratölt; a teszt elbukik, ha az értesítés nem marad meg; élőben 2026-12-04-én: futó szerver mellett a `dist/index.html`-t kézzel módosítottam (azonos kódból az újrabuildelés ugyanazt a fájlt adja); a fejléc megváltozott, a nyitott Áttekintés egy lekérdezésen belül megmutatta az értesítést; az „Újratöltés” betöltötte az oldalt, és az értesítés eltűnt) |
| WEB-76 | Egy tesztnek el kell buknia, ha a felület egy komponensében (`.tsx`, a tesztek kivételével) a JSX-szövegben vagy egy szöveges attribútumban (`aria-label`, `title`, `placeholder`, `alt`) olyan betű szerepel, amely nem a nyelvi fájlokból jön; kivétel a kódként mutatott parancs (`<code>`) | A WEB-43 csak a nyelvi fájlokat ellenőrzi; beégetett táblafejlécek átcsúsztak (a fő session átnézése, 2026-12-04) | test | ✅ (2026-12-04; `web/frontend/src/i18n/hardcoded.test.ts` minden komponensen; elbukik egy beégetett táblafejléccel és egy beégetett `title` attribútummal; a Pareto-tooltip általa talált mértékegységei a nyelvi fájlokba kerültek) |
| WEB-77 | Az agent-futás Kiértékelés nézetének modellenként meg kell mutatnia a `bench agent report` sikerességi arányát a 95 %-os Wilson-intervallumával, számként és egy 0–100 %-os sávon tartományként, a sikeres és az összes próbálkozást, a pass^k értéket, a csendes és az infra hibákat, a körök és a másodpercek mediánját, a leghosszabb megbízható láncot és a core megjegyzéseit | Az agent-futás fő számai (követelmények 1. pont, agent nézetek; FA-43) | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; élőben 2026-12-04-én a `20261127_022416` agent-futáson (4 modell, 800 próbálkozás), világos és sötét témával) |
| WEB-78 | Az agent-futás Kiértékelés nézetének a `bench agent report` hibáit modellenként és kategóriánként hőtáblaként kell mutatnia, minden cellában a darabszámmal (a nullával is), a kategóriákat a hibáik száma szerint rendezve | Az 1. pont hibakategória-hőtérképe; a darabszám miatt a tábla szín nélkül is olvasható | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; a színlépcső logaritmikus, mert egy 149 hibás kategória mellett lineáris skálán minden más cella egyformának látszott; élőben 2026-12-04-én a `20261127_022416` agent-futáson (4 modell, 800 próbálkozás), világos és sötét témával) |
| WEB-79 | Az agent-futás Kiértékelés nézetének fel kell sorolnia a `bench agent report` hibáit a modellel, a feladattal és a próbálkozással, a kategóriával és az alkóddal, a csendességgel és a szabállyal, modell és kategória szerint szűrve, és a hőtábla egy cellájának mindkét szűrőt be kell állítania | Az egyes hibák egy szám mögött | test | ✅ (2026-12-04; offline tesztek: `evaluate.test.tsx`; a tesztek elbuknak a kategóriaszűrő vagy a színlépcső eltávolításával; élőben 2026-12-04-én a `20261127_022416` agent-futáson (4 modell, 800 próbálkozás), világos és sötét témával) |
| WEB-80 | Ha a futás címe a Kiértékelés nézetet nyitná meg (WEB-65), a futás Mérés nézetének ki kell írnia, hogy a futás befejeződött, és fel kell kínálnia egy gombot, amely megnyitja a Kiértékelés nézetét | A lépéssor linkjét egy kézi teszt során nem lehetett megtalálni; egy befejezett futást az eredményeiért olvasunk (tulajdonos, 2026-12-04) | test | ✅ (2026-12-04; offline teszt: `measure.test.tsx`: a jegyzet és a link befejezett futásnál, aktív vagy szüneteltetett futásnál nincs; a teszt elbukik a jegyzet nélkül; élőben 2026-12-04-én a `20261127_022416` agent-futáson és a `20261126_083114` sweepen, világos és sötét témával, angolul és magyarul; a gomb a Kiértékelés nézetet nyitotta meg) |
| WEB-81 | Ha egy futás nem aktív, és az állapota nem sorol fel befejezett jobot vagy próbálkozást, a Mérés nézetnek ezt kell kiírnia a „Még semmi sem fejeződött be” helyett | A futásállapot próbálkozáslistái (IF-28–IF-31) előtt rögzített agent-futások 800 befejezett próbálkozásnál is azt írták, hogy „Még semmi sem fejeződött be” (tulajdonos, 2026-12-04) | test | ✅ (2026-12-04; offline teszt: `measure.test.tsx`; a teszt elbukik a régi szöveggel; élőben 2026-12-04-én a `20261127_022416` agent-futáson és a `20261126_083114` sweepen, világos és sötét témával, angolul és magyarul) |
| WEB-82 | A próbálkozás részletei nézetnek (`/runs/<id>/attempts/<feladat>-<n>?model=<kulcs>`) a próbálkozás modelljével kell meghívnia a `bench agent show`-t, és meg kell mutatnia a feladatot és a próbálkozást, a modellt, hogy sikeres volt-e, az elsődleges kategóriát az alkóddal, a másodlagos kategóriákat, a menetek és a másodpercek számát | Egy próbálkozást azért olvasunk, hogy lássuk, miért bukott el (követelmények 1. pont, agent-nézetek; FA-47) | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`; a teszt elbukik, ha a modell nem kerül átadásra; élőben 2026-12-04-én a `20261127_022416` agent-futáson (a `qwen3-8b` `chain-4b-1` és a `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozása), világos és sötét témával, angolul és magyarul) |
| WEB-83 | A próbálkozás részletei nézetnek a trace minden eseményét a sorrendjükben, sorszámmal kell felsorolnia: a predikciókat a menettel, a leállás okával, az időtartammal, a hívások és a gondolatmenet-karakterek számával, az eszközhívásokat a névvel és az argumentumokkal vagy a nem olvasható szöveggel, az eredményeket az ok vagy a hibafajta és a bájtok számával, a limiteket, valamint a feladat kezdetét és végét; az elsődleges kategória bizonyíték-eseményét és a másodlagos megállapítások eseményeit szövegesen is jelölnie kell, nem csak színnel | Az 1. pont lépésnézete a bizonyítékkal; a színt egymagában nem látja, aki nem tudja megkülönböztetni | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`; a teszt elbukik, ha a bizonyíték vagy egy másodlagos megállapítás jelölése hiányzik; élőben 2026-12-04-én a `20261127_022416` agent-futáson (a `qwen3-8b` `chain-4b-1` és a `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozása), világos és sötét témával, angolul és magyarul) |
| WEB-84 | A próbálkozás részletei nézetnek a 280 karakternél hosszabb szövegeket (a modell szövege, eszközeredmény, prompt, válasz) rövidítve kell mutatnia, és fel kell kínálnia egy vezérlőt, amely a teljes szöveget megmutatja | A több ezer karakteres gondolatmenetek szétfeszítenék a lépéseket | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`; a teszt elbukik, ha a szöveg nincs rövidítve; élőben 2026-12-04-én a `20261127_022416` agent-futáson (a `qwen3-8b` `chain-4b-1` és a `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozása), világos és sötét témával, angolul és magyarul) |
| WEB-85 | A próbálkozás részletei nézetnek meg kell mutatnia, miért kapta a próbálkozás a kategóriáját: a státuszt, a kategóriát, a szintet, a szabályt a lépésével, a másodlagos megállapításokat a szabállyal és a lépéssel, a csendességet, a jelzőket, az elért limiteket, a hívott eszközöket, minden ellenőrzést az eredményével, valamint a feladat promptját, a felkínált eszközöket és a végső választ | A vizuális referencia „Miért ez a kategória” panelje abból, amit a parancssor ad | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`; a teszt elbukik az ellenőrzések nélkül; élőben 2026-12-04-én a `20261127_022416` agent-futáson (a `qwen3-8b` `chain-4b-1` és a `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozása), világos és sötét témával, angolul és magyarul) |
| WEB-86 | A hibalista (WEB-79) minden sorának meg kell nyitnia a próbálkozás részleteit; a részletekből ugyanarra a szűrt listára kell visszavezetni, és ha a listából nyitottuk meg, fel kell kínálni a lista előző és következő próbálkozását | A hibák egymás utáni átnézése (FA-37) | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`: a listából a részletekre, következő, előző és vissza a szűrő megtartásával; a teszt elbukik, ha a „következő” hiányzik, vagy a visszaút elveszti a szűrőt; élőben 2026-12-04-én a `20261127_022416` agent-futáson (a `qwen3-8b` `chain-4b-1` és a `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozása), világos és sötét témával, angolul és magyarul: a `qwen3-8b` tíz `incomplete_chain` hibája) |
| WEB-87 | A próbálkozás részletei nézetnek minden eszközeredményt egy hívásra adott válaszként kell jelölnie, meg kell neveznie a hívás lépését, ha az nem a közvetlenül előtte álló lépés, és a hívást az eredményével együtt kell kiemelnie, amíg az egérmutató vagy a billentyűzetfókusz valamelyikükön áll; a hívást és az eredményt a hívás sorszáma párosítja, nem a helyük | A hívás és az eredménye összetartozik, de párhuzamos hívások és limitek kerülhetnek közéjük (a fejlesztőgép 1330 eredményéből 60; tulajdonosi ötlet, 2026-12-04) | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`; a teszt elbukik, ha minden eredménynél megjelenik a hívás lépése, vagy ha a kiemelés hiányzik; élőben 2026-12-04-én a `20261127_022416` agent-futáson: a `qwen3-8b` `timeout-1` próbálkozása, ahol a hívás és az eredmény között egy limit áll) |
| WEB-88 | A próbálkozás részletei nézetnek a `bench agent show` adataiból meg kell mutatnia a feladat várt hívásait az argumentum-illesztőkkel (egyenlő, egyike, bármi), és a tiltott eszközeit | Mit kellett volna a modellnek hívnia, a ténylegesen hívottak mellett (IF-61) | test | ✅ (2026-12-04; offline tesztek: `attempt.test.tsx`; a teszt elbukik az „egyike” illesztő vagy a tiltott eszközök nélkül; élőben 2026-12-04-én a `20261127_022416` agent-futáson: a `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozása, három várt hívással) |
| WEB-89 | A próbálkozás részletei nézetnek meg kell mutatnia az elsődleges és minden másodlagos megállapítás szabályának leírását: magyarul a `bench rules` szövegeiből a szabály azonosítója szerint (WEB-117), és a core angol szövegét, ha a szabálynak nincs magyar szövege, amíg a `bench rules` nem válaszol, valamint az angol oldalon | A szabály azonosítója egymagában nem magyarázza a kategóriát; a szabályok még változhatnak, ezért egy, a felület számára ismeretlen szabályt is meg kell magyarázni (IF-62; a fő sessionnel egyeztetve, 2026-12-04) | test | ✅ (2026-12-06; offline tesztek: `attempt.test.tsx`: számozott szabályazonosító, magyar szöveg nélküli szabály, üres magyar szöveg, a `bench rules` válasza nélkül, az angol oldal; élőben 2026-12-06-án a `20261127_022416` agent-futás `qwen3-8b` `chain-4b-1` próbálkozásán: a magyar szöveg a `bench rules`-ból, az angol oldalon az angol szöveg) |
| WEB-90 | 1100 px-nél szélesebb ablakban a próbálkozás részletei nézet oldalsó oszlopának minden panelje csak akkora lehet, amekkora a tartalma, és az oldalsó oszlopnak láthatóan a helyén kell maradnia, miközben a lépések görögnek; ha az oldalsó oszlop magasabb az ablaknál, önállóan kell görögnie. 1100 px alatt a panelek egy oszlopban állnak, és az oldallal együtt görögnek | A lépések hosszúak; a kategória oka mellettük olvasható marad (tulajdonos, 2026-12-04, miután egy kézi ellenőrzésben a „Miért” panel a lépések magasságára nyúlt) | live | ✅ (2026-12-04; élőben a `20261127_022416` futás `qwen3.5-9b-deepseek-v4-flash-mtp` `chain-3a-4` próbálkozásán: 1400 × 900-as ablakban 1000 px görgetés után az oldalsó oszlop 16 px-re a tetejétől maradt, a panelek 615 és 393 px magasak, az oszlop önállóan görgethető; 1000 × 800-nál egy oszlop, az oldallal együtt görög; CSS-elrendezési szabály, az offline tesztek nem fedik, mert elrendezés nélkül futnak) |
| WEB-91 | Visszavonva 2026-12-06-án: a `rules.hu.json` másolat megszűnt, a szövegek a core-ból jönnek (WEB-117, IF-66). Korábban: egy tesztnek el kell buknia, ha a core szabálytáblájának (`RULES` a `bench/core/failures.py`-ban) egy szabályához nincs magyar szöveg a `web/frontend/src/i18n/rules.hu.json` fájlban, ha a fájlban olyan szabályhoz van szöveg, amely a core-ban már nincs meg, vagy ha egy szabály `{n}` helyőrzője eltér kettejük között; a teszt a core tábláját a forrásából adatként olvassa, és nem importálja a core-t (WEB-02) | A WEB-89 magyar szabályszövegei másolatok, amelyek egy core-beli szabályváltozás után lemaradnának; a fogyasztó ellenőrzi a termelőt, így a CI `web` jobja a fordításra mutat (a fő session kérése, 2026-12-04) | test | — (visszavonva 2026-12-06; a `web/tests/test_rule_texts.py` teszt a másolattal együtt megszűnt) |
| WEB-92 | A Gép nézetnek (`/machine`) a `bench check` minden megállapítását a core sorrendjében kell felsorolnia az ellenőrzés nevével, a szintjével szóval (ok, figyelmeztetés, hiba) és a core szövegével, és ki kell írnia, hogy a gép kész-e, az ellenőrzés által használt küszöbökkel és az ellenőrzés idejével | A gép teljes állapota mérés előtt (webes koncepció H1); a „Gép röviden” csak a problémákat nevezi meg | test | ✅ (2026-12-05; offline tesztek: `machine.test.tsx`; a teszt elbukik, ha a szint nyers kódként jelenik meg; élőben 2026-12-05-én a fejlesztői gépen, világos és sötét témában, angolul és magyarul: hét ellenőrzés, kész és nem kész állapot) |
| WEB-93 | Megnyitáskor a Gép nézetnek csak akkor szabad lefuttatnia az ellenőrzést, ha nincs aktív futás, és kezelőt kell adnia az újrafuttatáshoz; aktív futás alatt nem futtathat ellenőrzést, a kezelőt le kell tiltania, és meg kell mondania, miért | Az ellenőrzés mintát vesz a GPU-ról, és megzavarná a mérést (architektúra 11.1, 10. döntés; mint a „Gép röviden”) | test | 🧪 (2026-12-05; offline tesztek: `machine.test.tsx`; a teszt elbukik, ha a nézet aktív futás alatt ellenőriz; élőben 2026-12-05-én aktív futás nélkül: egy ellenőrzés megnyitáskor, újabb kérésre; az aktív futás esete csak offline ellenőrzött) |
| WEB-94 | A Gép nézetnek az ellenőrzés küszöbeiként fel kell kínálnia a szabad VRAM-ot MiB-ben és a GPU-terhelést százalékban, az utolsó ellenőrzés által használt értékekről kell indítania őket, csak egész számot fogadhat el (szabad VRAM legalább 1, GPU-terhelés 0 és 100 között), és `--min-free-mib`, illetve `--max-util` kapcsolóként kell átadnia őket az ellenőrzésnek; ki kell írnia, hogy a küszöbök csak erre az ellenőrzésre érvényesek | A látványterv küszöbpanelje; a futás a küszöbeit a Terv lépésben kapja (F lépés), a foglalt gép újraellenőrzési idejével együtt | test | ✅ (2026-12-05; offline tesztek: `machine.test.tsx`; a teszt elbukik, ha a küszöbök nem mennek át, vagy elfogadja a 100 feletti GPU-terhelést; élőben 2026-12-05-én a fejlesztői gépen, világos és sötét témában, angolul és magyarul: a legalább 9000 MiB szabad VRAM nem kész állapotba vitte az ellenőrzést) |
| WEB-95 | Visszavonva 2026-12-06-án: a WEB-118 váltja, mert a `bench check` megadja a környezetet (IF-64). Korábban: a Gép nézetnek környezet-panelt kell mutatnia az ellenőrzés által jelentett GGUF runtime-mal, és ki kell írnia, hogy a többi környezeti adatot (GPU, driver, LM Studio, SDK) a parancssor még nem adja meg | A látványterv környezet-panelje megtartja a helyét; az adataihoz előbb egy core-parancs kell | test | — (visszavonva 2026-12-06; az esete a WEB-118-ban él tovább, egy régebbi core válaszaként) |
| WEB-96 | A Modellek nézetnek (`/models`) a `bench models list` minden modelljét fel kell sorolnia kulccsal, típussal, GB-ban megadott mérettel, paraméterszámmal, kvantálással, maximális kontextussal, vision és tool use képességgel, az első észlelés idejével és az „új” jelöléssel, és a modell minden további mezőjét (saját címke) címkeként kell mutatnia a nevével | A regiszter úgy, ahogy a core adja (CR-20–CR-23, webes koncepció H2) | test | ✅ (2026-12-05; offline tesztek: `models.test.tsx`; a teszt elbukik, ha egy hamis értékű címke megjelenik; élőben 2026-12-05-én a fejlesztői gépen, világos és sötét témában, angolul és magyarul: 91 modell, egy saját címke) |
| WEB-97 | A Modellek nézetnek fel kell kínálnia a vision, tool use és „csak új” szűrőt, `--where` és `--new` kapcsolóként kell átadnia őket a core-nak, és a címben kell tartania őket; ha egy modell sem illik a szűrőre, vagy üres a regiszter, a táblázat helyett a core üzenetét kell mutatnia | A képesség szerinti kiválasztás a core-ban marad (CR-24); a szűrt lista linkelhető | test | 🧪 (2026-12-05; offline tesztek: `models.test.tsx`; a teszt elbukik, ha a `--where` vagy a `--new` nem megy át, a szűrő nem marad a címben, vagy egy elutasítás hibaként jelenik meg; élőben 2026-12-05-én: vision és csak új (7 nap, a `bench commands` alapján); a core üzenete találat nélkül és üres regiszternél csak offline ellenőrzött) |
| WEB-98 | A Modellek nézetnek keresést kell adnia a modellkulcs egy részére, amely csak a mutatott sorokat szűkíti, és ki kell írnia, hogy a listázott modellek közül hány látszik | A fejlesztői gépen 91 telepített modell van; a parancssor csak teljes mezőre választ (`key=` a `--where`-ben); megjelenítési szűrő, nem kiválasztási logika (tulajdonos, 2026-12-05) | test | ✅ (2026-12-05; offline tesztek: `models.test.tsx`; a teszt elbukik, ha a keresés hatástalan; élőben 2026-12-05-én a fejlesztői gépen, világos és sötét témában, angolul és magyarul: a `qwen` keresés a 37 vision modellből 27-et mutatott) |
| WEB-99 | A Gép és a Modellek nézetben a lépéssáv Gép és Modellek lépésének a Gép és a Modellek nézetre kell mutatnia, és az Áttekintés gép-paneljének a Gép nézetre kell linkelnie | A két nézet elérhető marad, amíg az F lépés el nem hozza a terven átvezető utat | test | ✅ (2026-12-05; offline tesztek: `machine.test.tsx`, `models.test.tsx`, `overview.test.tsx`; a teszt elbukik a lépéssáv vagy az Áttekintés linkje nélkül; élőben 2026-12-05-én a fejlesztői gépen, világos és sötét témában, angolul és magyarul) |

**Export nézet (E8 lépés)**

A tulajdonossal egyeztetve 2026-12-06-án, a webes koncepció Export-drótvázai (WD-01) és a `bench export`
(EX-01–EX-21) után.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-100 | Amikor az Export nézet exportot kér, a szervernek le kell futtatnia a `bench export` parancsot a kiválasztott futásokkal, formátummal és beállításokkal, egy saját kimeneti mappával (WEB-102), és vissza kell adnia a parancs fájllistáját (EX-16) | Az exportot a core írja; a szerver csak felkínálja a fájljait ([architektúra](architecture.hu.md), 12. szakasz) | test | ✅ (2026-12-06; `web/tests/test_exports.py`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: xlsx, csv, md és json) |
| WEB-101 | Az exportot indító útvonalnak csak POST kérést szabad elfogadnia | Az export fájlokat ír; a WEB-21 elutasítja az idegen oldalról érkező nem biztonságos kérést, így egy másik oldal nem indíthat exportot ([architektúra](architecture.hu.md), 11.1 pont, 11. döntés) | test | 🧪 (2026-12-06; `web/tests/test_exports.py`; az idegen Origin elutasítása csak offline ellenőrzött) |
| WEB-102 | A szerver által indított minden exportnak új mappát kell kapnia a `report/web/` alatt, amelyet korábbi export nem használt | A core alapértelmezett mappáját a másodperc nevezi el; két, egy másodpercen belüli export egy mappába írna | test | ✅ (2026-12-06; `web/tests/test_exports.py`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: négy export, négy mappa) |
| WEB-103 | Amikor egy export letöltését kérik, a szervernek az export fájlját kell visszaadnia, ha az exportnak egy fájlja van, és egyetlen zip-fájlt az összes fájljával, ha több | A CSV-export táblánként egy fájl; a nézet egy letöltést kínál ([architektúra](architecture.hu.md), 12. szakasz) | test | ✅ (2026-12-06; `web/tests/test_exports.py`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: az xlsx-fájl változatlanul, hét CSV-fájl egy zipben, az útvonalon át olvasva; a böngésző letöltési ablakát nem figyeltük meg) |
| WEB-104 | A szervernek 404-es kóddal el kell utasítania annak az exportazonosítónak a letöltését, amely nem a szerver által írt mappát nevez meg, és nem adhat vissza fájlt ezen a mappán kívülről | A letöltés nem válhat a gép más fájljainak olvasási útjává | test | 🧪 (2026-12-06; `web/tests/test_exports.py`; a teszt elbukik, ha üres mappát, idegen azonosítót vagy almappát szolgál ki; csak offline ellenőrzött) |
| WEB-105 | Az Export nézetnek a `bench export --list-formats` formátumait kell felkínálnia, és az a formátum, amelyet a core nem elérhetőnek jelez, nem lehet választható | EX-18; a nézet maga nem ítéli meg az elérhetőséget | test | 🧪 (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: a négy formátum; a nem elérhető formátum csak offline ellenőrzött, az XlsxWriter telepítve van) |
| WEB-106 | Amikor a core egy formátumot nem elérhetőnek jelez, az Export nézetnek meg kell mutatnia az okot és a telepítő parancsot, ahogy a core adja | A tulajdonos keresgélés nélkül elérhetővé teheti a formátumot (EX-14) | test | 🧪 (2026-12-06; `export.test.tsx`; csak offline ellenőrzött, a fejlesztői gépen az XlsxWriter telepítve van) |
| WEB-107 | Az Export nézetnek csak olyan formátumnál szabad nyelvválasztást kínálnia, amelyet a core nyelvfüggőnek jelöl, és csak ilyen formátummal adhatja át a `--lang` kapcsolót | EX-21: a CSV és a JSON nyelvfüggetlen, és a parancs mellettük elutasítja a `--lang` kapcsolót | test | ✅ (2026-12-06; `export.test.tsx`; a teszt elbukik, ha csv mellett `--lang` megy át; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: md magyarul, csv és json nyelvválasztás nélkül) |
| WEB-108 | Amikor az Export nézet a címében egy futással nyílik meg, annak a futásnak kiválasztva kell lennie | A Kiértékelés nézet a saját futásának exportját nyitja meg (WEB-116) | test | ✅ (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: egy és két futás a címben) |
| WEB-109 | Amíg nincs futás kiválasztva, az Export nézetnek tiltania kell az exportot, és meg kell mondania, miért | A lépéssáv futás nélkül nyitja meg a nézetet (webes koncepció, X3 kérdés) | test | 🧪 (2026-12-06; `export.test.tsx`; csak offline ellenőrzött) |
| WEB-110 | Az Export nézetnek lehetővé kell tennie, hogy a felhasználó a `bench runs` egy futását a kiválasztottakhoz adja, és egy kiválasztott futást eltávolítson | EX-01: egy export több futást is tartalmazhat | test | 🧪 (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án csak a futások listája; a hozzáadás és az eltávolítás csak offline ellenőrzött) |
| WEB-111 | Az Export nézetnek meg kell mutatnia a kiválasztott export parancssorát, helyőrzővel a szerver által adott kimeneti mappa helyén | A felület nem tud többet a parancssornál; ugyanaz az export terminálban megismételhető | test | ✅ (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain) |
| WEB-112 | Amíg egy export fut, az Export nézetnek tiltania kell az export vezérlőjét | Egy kattintás egy exportot indíthat | test | 🧪 (2026-12-06; `export.test.tsx`; csak offline ellenőrzött: az élő próba exportjai egy másodpercnél rövidebbek voltak) |
| WEB-113 | Egy export után az Export nézetnek fel kell sorolnia a fájllista fájljait a táblával és a mérettel, és fel kell kínálnia a letöltésüket | EX-16; a tulajdonos megnyitás előtt látja, mi íródott ki | test | ✅ (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain) |
| WEB-114 | Amikor a fájllista egy exportot részlegesnek jelöl, az Export nézetnek ezt ki kell mondania, és minden befejezetlen futást meg kell neveznie az állapotával és a kész és összes darabszámával | EX-20: a szüneteltetett, leállított vagy megszakadt futás exportálható, de a számai nem véglegesek | test | ✅ (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án a valódi parancssorral, a fejlesztői gép futásain: az ismeretlen állapotú `20261126_011344` futás) |
| WEB-115 | Amikor a core elutasít egy exportot, az Export nézetnek változatlanul meg kell mutatnia a core üzenetét, és nem tölthet le semmit | EX-19, EX-21: a core dönt; a nézet megismétli az indokát | test | 🧪 (2026-12-06; `export.test.tsx`; csak offline ellenőrzött: nem indult vagy futott futás) |
| WEB-116 | A Kiértékelés nézetnek a futásával kell linkelnie az Export nézetet, a lépéssáv Export lépésének pedig futás nélkül | A drótvázak két belépési pontja; az Áttekintés futáslistájából induló belépőről a WD-02-vel döntünk | test | 🧪 (2026-12-06; `export.test.tsx`; élőben 2026-12-06-án a Kiértékelés nézet linkje; a lépéssáv futás nélkül csak offline ellenőrzött) |

**Szabályszövegek a core-ból (2026-12-06)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-117 | A szervernek saját útvonalán kell továbbadnia a `bench rules` (IF-66) szabályszövegeit, és a felület nem tarthat másolatot a magyar szabályszövegekről | A szabályszövegeknek egy forrása van; egy core-beli szabályváltozás webes módosítás nélkül eljut a felületre (a WEB-91 helyett) | test | ✅ (2026-12-06; `web/tests/test_server.py`, `attempt.test.tsx`; élőben 2026-12-06-án a `20261127_022416` agent-futás `qwen3-8b` `chain-4b-1` próbálkozásán: a magyar szöveg a `bench rules`-ból, az angol oldalon az angol szöveg) |

**Környezet panel (2026-12-06)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-118 | Egy ellenőrzés után a Gép nézet környezet-paneljének a `bench check` `environment` mezőjének (IF-64) minden adatát meg kell mutatnia ebben a sorrendben: GPU, teljes VRAM, driver, LM Studio, GGUF runtime, SDK, harness, operációs rendszer, Python, Node.js; a core által `null`-ként adott értéket „ismeretlen”-ként, és az `environment` nélküli válasznál a megállapítások GGUF runtime-ját a megjegyzéssel, hogy a többi adat hiányzik | A drótváz és a látványterv környezete; semmilyen értéket nem találgatunk (IF-64); egy régebbi checkout szervere is megmutatja, amije van (a WEB-95 helyett) | test | ✅ (2026-12-06; offline tesztek: `machine.test.tsx`: a tíz mező sorrendben, ismeretlen értékek, a magyar oldal, ellenőrzés előtt nincs mező, `environment` nélküli válasz; élőben 2026-12-06-án a fejlesztői gépen, angolul és magyarul, világos és sötét témában, 800 és 1400 px szélesen: tíz mező, az LM Studio verziója ismeretlen, a megjegyzésével) |

**F lépés: vezérlő route-ok (2026-12-06)**

Az F0 lépésben készült, az F lépés minden kódja előtt; az állapotok és műveletek az [architektúra](architecture.hu.md)
11.9 pontjában vannak. A WEB-10–WEB-12, a WEB-42 és a WEB-47 is az F lépéshez tartozik.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-119 | Minden `bench pause`, `bench stop` és `bench resume` parancsnak, amelyet a szerver futtat, `--source web` kapcsolóval kell mennie | A futás állapota mutatja, hogy a kérés a webről jött (IF-14, WEB-30) | test | ✅ (2026-12-06, F1; offline tesztek `web/tests/test_control.py`; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva: a szünet, a leállítás és a folytatás web forrással rögzítve (`bench status`, `progress.log`); F6 élőben 2026-12-08: egy leállított, egy megszakadt és egy hibával leállt sweep folytatása, lezárás indokkal, a sorozat) |
| WEB-120 | A szervernek minden általa leválasztva indított process standard kimenetét és standard hibakimenetét saját fájlokba kell írnia a `web/.runtime/` alatt, és futásazonosítónként rögzítenie kell az indításai fájljait | A webről indított futásnak nincs terminálja; az üzenetei a szerver válasza után is olvashatók maradnak (architektúra, 11.3 pont). A futásazonosító csak az indítás után ismert, és egy futás többször is indulhat (`resume`), ezért a fájlok az indításról kapják a nevüket (tulajdonos, 2026-12-06, F1 lépés) | test | ✅ (2026-12-06, F1; offline tesztek `web/tests/test_control.py`; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva: indításonként egy kimenetpár a `web/.runtime/starts/` alatt, futásonként az index a `web/.runtime/runs/` alatt; F6 élőben 2026-12-08: a `20261208_033632` sorozat szüneteltetve, folytatva, az agent fázisban leállítva és lezárva a webről) |

**F lépés: Terv lépés (2026-12-06)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-121 | A Terv lépésnek a sweep, az agent-futás és a sorozat fajtát kell kínálnia | Egy indítás minden fajtára, amelyet a parancssor indítani tud (IF-34, webes koncepció K14) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; élőben 2026-12-06 a fejlesztőgép valódi parancssorával: egy sweep, egy agent-futás és egy sorozat dry-run terve) |
| WEB-122 | Sweepnél és sorozatnál a Terv lépésnek a `bench grids` rácsait kell kínálnia; egy rács, amelyet a core problémával sorol fel, nem lehet kiválasztható, és a problémájával kell látszania | A felület maga nem olvas rácsfájlt (WEB-32) | test | ✅ (2026-12-06, F2; `plan.test.tsx`, a problémás rács csak offline; élőben 2026-12-06 a fejlesztőgép valódi parancssorával: egy sweep, egy agent-futás és egy sorozat dry-run terve) |
| WEB-123 | Agent-futásnál és sorozatnál a Terv lépésnek a `bench agent tasks` feladatkészleteit kell kínálnia | A felület maga nem olvas feladatfájlt (IF-32) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; élőben 2026-12-06 a fejlesztőgép valódi parancssorával: egy sweep, egy agent-futás és egy sorozat dry-run terve, az m1 feladatkészlettel és két feladatával) |
| WEB-124 | A Terv lépésnek lehetővé kell tennie, hogy a felhasználó a `bench models list` modelljei közül válasszon, és a kiválasztottakat `--models`-szel kell átadnia. Ahol a core modelleket igényel, ott tiltania kell az indítást, és meg kell mondania, miért, amíg nincs kiválasztott modell és modellszűrő (`--where`) sincs megadva: agent-futásnál, a sorozat agent részénél, valamint olyan sweepnél vagy sorozat sweep részénél, amelynek rácsát a `bench grids` modellista nélkül sorolja fel. Kiválasztott modellek nélküli sweepnél ki kell írnia, hogy a rács modelljei kerülnek mérésre | Egy modellek nélküli indítást a core úgyis elutasítana; a `--models` nélküli sweep a rácsa modellistáját méri, és érvényes indítás (tulajdonos, 2026-12-06, F2 lépés) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; élőben 2026-12-06 a fejlesztőgép valódi parancssorával: egy sweep, egy agent-futás és egy sorozat dry-run terve, a modellista nélküli beginner ráccsal) |
| WEB-125 | Mielőtt az indítást felkínálja, a Terv lépésnek meg kell mutatnia ugyanannak a parancsnak a `--dry-run` tervét a mostani beállításokkal: sweepnél a jobok számát, agent-futásnál a próbálkozások számát, sorozatnál mindkettőt | A felhasználó látja, mi fog futni, mielőtt bármi elindul (IF-24, IF-39) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; élőben 2026-12-06 a fejlesztőgép valódi parancssorával: egy sweep, egy agent-futás és egy sorozat dry-run terve) |
| WEB-126 | Ha a `--dry-run` elutasítva jön vissza, a Terv lépésnek változatlanul meg kell mutatnia a core üzenetét, és tiltania kell az indítást | Olyan beállítás nem indul el, amelyet a core nem tud használni | test | ✅ (2026-12-06, F2; `plan.test.tsx`; élőben 2026-12-06: egy modellszűrő, amelyre egy modell sem illik, a core elutasította) |
| WEB-127 | Amíg egy futás aktív, a Terv lépésnek tiltania kell az indítást, és meg kell neveznie az aktív futás fajtáját és azonosítóját | Egyszerre egy GPU-futás (IF-13); az indítást a core elutasítaná | test | ✅ (2026-12-06, F2; offline tesztek, `plan.test.tsx`; F6 élőben 2026-12-08: a Terv lépés aktív futás közben) |
| WEB-128 | Ha új mérés kezdődik, miközben egy futás `stopped`, `aborted`, ismeretlen állapotú, vagy a processe megszűnt, a felületnek előbb fel kell sorolnia ezeket a futásokat a 11.9 pont szerinti, állapotukhoz tartozó műveletekkel, és egy vezérlővel, amely nélkülük megy tovább | A befejezetlen futások nem merülnek feledésbe, és sosem törlődnek automatikusan (webes koncepció, 8.3 pont) | test | 🧪 (2026-12-06, F3; offline tesztek, `control.test.tsx`; élőben 2026-12-06: a lista a fejlesztőgép egy ismeretlen állapotú futásával, művelet nem ment el) |
| WEB-129 | Ha az indításra futásazonosító a válasz (WEB-11), a felületnek meg kell nyitnia annak a futásnak a Mérés nézetét | A felhasználó az elindított futást követi | test | ✅ (2026-12-06, F2; offline tesztek, `plan.test.tsx`; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva: minden indítás a futása Mérés nézetét nyitotta meg) |
| WEB-130 | Ha az indítást elutasítják, a Terv lépésnek változatlanul meg kell mutatnia a core üzenetét, és meg kell tartania a kiválasztott beállításokat | A felhasználó újbóli megadás nélkül javíthatja a beállításokat | test | 🧪 (2026-12-06, F2; offline tesztek, `plan.test.tsx`; élőben nem próbált: elutasított valódi indítás, F6 lépés) |
| WEB-150 | Az Áttekintésnek olyan vezérlőt kell kínálnia, amely megnyitja a Terv lépést | Az új mérés arról az oldalról indul, amelyet a felhasználó elsőként lát (tulajdonos, 2026-12-06, F2 lépés) | test | ✅ (2026-12-06, F2; `overview.test.tsx`; élőben 2026-12-06: az „Új mérés” a `/plan`-t nyitja meg) |

**F lépés: egy futás vezérlése (2026-12-06)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-131 | Egy futás vagy sorozat állapotához a felületnek minden olyan műveletet kínálnia kell, amelyet az [architektúra](architecture.hu.md) 11.9 pontja abban az állapotban felsorol | Minden vezérlés, amelyet a parancssor egy állapotban ad, a webről is elérhető (a WEB-47 kiegészítése) | test | ✅ (2026-12-06, F3; a 11.9 pont minden sora, offline tesztek, `control.test.tsx`, a két szünetet a core `paused_by` mezője különbözteti meg (IF-74); F6 élőben 2026-12-07/08, mint a WEB-47-nél; a „Folytatás az új környezettel” csak offline) |
| WEB-132 | Egy futás lezárása, egy agent-futás leállítása és egy sorozat agent fázisbeli leállítása előtt a felületnek a következményt megnevező megerősítést kell kérnie | Ezek a műveletek nem vonhatók vissza: egy lezárt futás és egy leállított agent-futás sosem folytatható (IF-22, az architektúra 5. pontja) | test | ✅ (2026-12-06, F3; offline tesztek, `control.test.tsx`; a lezárás megerősítése megjelent és visszavonva; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva: az agent-futás leállítása megerősítve; F6 élőben 2026-12-08: lezárás indokkal (`20261208_024517` sweep, `20261208_033632` sorozat), egy sorozat leállítása az agent fázisában megerősítve) |
| WEB-133 | Amíg egy futás szünet- vagy leállításkérése függőben van, a felületnek meg kell mutatnia a kérést, azt, hogy a job után vagy azonnal hat-e, a forrását és az idejét | A felhasználó látja, mi fog történni, és ki kérte (IF-14, webes koncepció, 8.2 pont) | test | ✅ (2026-12-06, F3; offline tesztek, `control.test.tsx`; élőben 2026-12-06, a tulajdonos Chrome-ból: a `20261206_184429` sweep (validate rács, `llama-3.2-1b-instruct`) és a `20261206_190210` agent-futás a Terv lépésből indítva: a függő szünet- és leállításkérés forrással és idővel, a webről visszavonva) |
| WEB-134 | Amíg egy futás vezérlőkérése úton van, a felületnek a futás minden vezérlőjét tiltania kell | Egy kattintás egy kérést küldjön | test | ✅ (2026-12-06, F3; offline tesztek, `control.test.tsx`; F6 élőben 2026-12-08: a vezérlők tiltva maradtak, amíg a futás nem reagált) |
| WEB-135 | Ha egy vezérlőkérést elutasítanak, a felületnek változatlanul meg kell mutatnia a core üzenetét | Hogy egy állapot mit enged, azt a core dönti el; a felület nem találgat (architektúra, 11.5 pont) | test | 🧪 (2026-12-06, F3; offline tesztek, `control.test.tsx` a valódi parancssor `web/fixtures/` alá felvett elutasításával; F6 2026-12-08: egy második lapon az elutasítás élőben nem volt előidézhető, a lap azonnal az új állapotot mutatta) |
| WEB-136 | Amíg egy sweep vagy sorozat azért szünetel, mert a gép nem kész, a felületnek meg kell mutatnia a core által adott okot | A felhasználó tudja, miért vár a futás, és mit kell megváltoztatnia | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `control.test.tsx`; élőben a tulajdonos Chrome-ból, `20261207_214533` és `20261207_220011` sweep (kezdő rács, `llama-3.2-1b-instruct`, a másodiknál `llama-3.2-3b-instruct` is): a futás közben az LM Studióban betöltött modell a következő job előtt szüneteltette a core okával, a modell kivétele után pedig magától folytatódott) |
| WEB-137 | A „folytatás az N. jobtól” vezérlőnek csak 1 és a futás tervében lévő jobok száma közötti egész számot szabad elfogadnia | A `bench resume --from` jobszámot vár; más értéket úgyis elutasítana | test | ✅ (2026-12-06, F3; offline tesztek, `control.test.tsx`; F6 élőben 2026-12-08: folytatás a 2. jobtól (`20261208_014343` sweep), újra az N. jobtól egy kész sweepen, a hibás jobok újra a `20261208_024517`-en) |
| WEB-138 | A Modellek nézetnek egy olyan vezérlőt kell kínálnia, amely lefuttatja a `bench models refresh` parancsot, majd újra megmutatja a listát | Az újonnan telepített modellek parancssor nélkül is bekerülnek a nyilvántartásba (webes koncepció, H2) | test | ✅ (2026-12-06, F3; offline tesztek, `control.test.tsx`; F6 élőben 2026-12-08: egy 98 modelles regiszter frissítése) |

**F lépés: kezdő mód (2026-12-06)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-139 | Amíg a böngészőben nincs tárolt mód, a felületnek az első nézet előtt rá kell kérdeznie a módra, előre kiválasztott Kezdővel | Az első indítás dönti el, mennyit lát a felhasználó (webes koncepció, 2. pont; a v2.1 koncepció drótváza, 6.5 pont) | test | ✅ (2026-12-07, F4; offline tesztek `beginner.test.tsx`; böngészőben kipróbálva a worktree szerverével a fő adatokon: a kérdés az első nézet előtt, előre kiválasztott Kezdővel) |
| WEB-140 | A felületnek a választott módot a böngészőben kell tárolnia, és amíg tárolva van, nem kérdezhet rá újra | A kérdés egyszer jön; később a fejléc kapcsolója változtatja a módot (K11) | test | ✅ (2026-12-07, F4; offline tesztek `beginner.test.tsx`; böngészőben kipróbálva: a választás tárolva, második kérdés nincs) |
| WEB-141 | Kezdő módban a gépnek, a modelleknek és az indításnak egy oldalon kell lennie | A kezdőnek az 1–3. lépés egy oldal (webes koncepció, 6. pont, K1) | test | ✅ (2026-12-07, F4; offline tesztek `beginner.test.tsx`; böngészőben kipróbálva a fő adatokkal) |
| WEB-142 | Kezdő módban az indítóoldalnak a `bench check` minden nem rendben lévő megállapítását a core üzenetével kell mutatnia, és tiltania kell az indítást, amíg az ellenőrzés nem kész | A kezdő látja, mit kell rendbe tenni, mielőtt egy futás várakozna vagy elutasítanák | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `beginner.test.tsx`; élőben a tulajdonos Chrome-ból: egy nagy betöltött modell miatt a gép nem volt kész, az indítás tiltva; a kivétel és egy új ellenőrzés után ismét kész) |
| WEB-143 | Kezdő módban az indítóoldalnak a `bench models list` modelljeit kell kipipálásra kínálnia, kezdetben mindet kipipálva | A kezdő csak azt dönti el, mely modelleket méri | test | ✅ (2026-12-07, F4; offline tesztek `beginner.test.tsx`; böngészőben kipróbálva: a nyilvántartás minden modellje kipipálva) |
| WEB-144 | A kezdő indításnak egy sweepet kell futtatnia a `configs/beginner.json` kezdő ráccsal és 3 ismétléssel a kipipált modelleken, és agent-futást nem | A kezdő első köre csak sebességet mér (webes koncepció K3, K14; WEB-34) | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `beginner.test.tsx`; élőben a tulajdonos Chrome-ból: `20261207_214533` és `20261207_220011` sweep (kezdő rács, `llama-3.2-1b-instruct`, a másodiknál `llama-3.2-3b-instruct` is)) |
| WEB-145 | Kezdő módban a Mérés nézetnek a futás százalékát, az állapot kezdő szövegét és az [architektúra](architecture.hu.md) 11.9 pontjának kezdő műveleteit kell mutatnia, joblistát és logot nem | A kezdő nem lát jobokat és paramétereket (webes koncepció, 2. pont, K2) | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `beginner.test.tsx`; élőben a tulajdonos Chrome-ból, `20261207_214533` és `20261207_220011` sweep (kezdő rács, `llama-3.2-1b-instruct`, a másodiknál `llama-3.2-3b-instruct` is): futás a százalékkal, kéréses szünet és folytatás, várakozás a gépre; leállított kezdő sweep nem látszott) |
| WEB-146 | Kezdő módban egy befejezett sweepnek modellenként egy kártyát kell mutatnia a `bench evaluate` ajánlásával: konfiguráció, kontextushossz és becsült másodperc | A kezdő eredménye modellenként egy válasz (webes koncepció K3) | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `beginner.test.tsx`; élőben a tulajdonos Chrome-ból: `20261207_214533` és `20261207_220011` sweep (kezdő rács, `llama-3.2-1b-instruct`, a másodiknál `llama-3.2-3b-instruct` is)) |
| WEB-147 | Az eredménykártyák oldalának egy olyan vezérlőt kell kínálnia, amely haladó módra vált, és megnyitja ugyanannak a futásnak a Kiértékelés nézetét | A kezdő megnézheti a teljes kiértékelést (webes koncepció, 7. pont) | test | ✅ (2026-12-07, F4; offline tesztek `beginner.test.tsx`; böngészőben kipróbálva a `20261206_184429` sweeppel) |
| WEB-151 | Az eredménykártya minden ajánlásánál a felületnek fel kell sorolnia a `bench evaluate` `setup` sorait a core sorrendjében, mindegyiket az LM Studio betöltési paneljén szereplő sor nevével és az értékével; a magyar oldalon a `label_hu` leírással is, a név nélküli sornál pedig a kulccsal és azzal a megjegyzéssel, hogy a dokumentáció nem nevezi meg | A kezdő rácsfájlok olvasása nélkül állítja be a modellt az LM Studióban; a szövegek csak a core-tól jönnek (IF-67–IF-71, webes koncepció K1) | test | 🧪 (2026-12-07, F4; offline tesztek `beginner.test.tsx`; böngészőben kipróbálva a `20261206_184429` sweeppel; a nevek az LM Studio 1.2.0 nevei, 1.2.4-re nem ellenőrizve: „LM Studio setting names (1.2.4)” roadmap-tétel) |
| WEB-152 | Kezdő módban, amíg egy futás aktív, az indítóoldalnak helyette annak a futásnak a Mérés nézetét kell megnyitnia | A kezdő útja indítás, mérés, eredmény (webes koncepció, 7. pont); aktív futás mellett nincs mit indítani (tulajdonos, 2026-12-07, F6 lépés) | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `beginner.test.tsx`; élőben a tulajdonos Chrome-ból: kezdő sweep közben a Kezdőlap a Mérés nézetét nyitotta meg) |
| WEB-153 | Kezdő indítás előtt a felületnek csak a sorozathoz nem tartozó befejezetlen sweepeket kell listáznia a kezdő műveleteivel, a többi befejezetlen futásnak pedig a számát kell megadnia egy olyan vezérlővel, amely haladó módban megnyitja az Áttekintést | A kezdő csak a saját sweepjeivel tud mit kezdeni; az agent-futások, a sorozatok és az ismeretlen állapotú futások nem a kezdőéi (tulajdonos, 2026-12-07, F6 lépés) | test | ✅ (2026-12-07, F6 A blokk; offline tesztek `beginner.test.tsx`; élőben a tulajdonos Chrome-ból: a két más fajta befejezetlen futás számként látszott) |
| WEB-154 | Egy futás vezérlési kérésének elfogadása után a felületnek a futás minden vezérlőjét tiltva kell tartania, amíg a futás állapota, függő kérése, szünetének oka vagy indoka meg nem változik, legfeljebb 20 s-ig, utána pedig engedélyeznie kell őket egy megjegyzéssel, hogy a futás nem reagált | Egy elfogadott kérés nem megy el kétszer, amíg a futás még nem vette fel; egy soha nem reagáló futás nem zárja le a vezérlőket (tulajdonos, 2026-12-07, F6 lépés: egy folytatás néhány másodpercig figyelmen kívül hagyottnak tűnt) | test | ✅ (2026-12-07, F6; offline tesztek `control.test.tsx`; F6 élőben 2026-12-08: egy sweep és egy sorozat szüneteltetése és folytatása) |
| WEB-155 | Amíg a futás nem reagált egy elfogadott kérésre, a felületnek a kérést küldő vezérlőt homokórával kell jelölnie, amely áll, ha a böngésző kevesebb mozgást kér, haladó módban pedig egy sorban ki is kell írnia | A felhasználó látja, melyik kérés vár; a kezdő csak az ikont látja (tulajdonos, 2026-12-07) | test | ✅ (2026-12-07, F6; offline tesztek `control.test.tsx`; F6 élőben 2026-12-08: a homokóra a Folytatás gombon; a Szünetnél a futás túl gyorsan reagált, hogy látsszon) |
| WEB-156 | Egy oldal megnyitásakor vagy módváltáskor a kezdő indítóoldal által lefedett oldalnak (Terv, Gép, Modellek, Export) kezdő módban a kezdő indítóoldalt kell megnyitnia, egy sorozathoz nem tartozó befejezett sweep Kiértékelés nézetének kezdő módban az eredménykártyáit, az eredménykártyáknak pedig haladó módban a Kiértékelés nézetet | A módváltás ugyanannak a futásnak a másik módbeli oldalára visz (tulajdonos, 2026-12-07, F6 lépés: a Kiértékelés nézeten a Kezdőre visszaváltás nem változtatott semmit) | test | 🧪 (2026-12-07, F6; offline tesztek `beginner.test.tsx`, a táblázat soronként; élőben még nem kipróbált) |
| WEB-157 | A felületnek egy sweepnél csak akkor kell felkínálnia a „Hibás jobok újra” műveletet, ha az állapota hibás jobot jelez, és fel kell kínálnia, ha a szám nem ismert | Hibás job nélkül az újramérés nem csinál semmit, és hibának tűnik (tulajdonos, 2026-12-08, F6 lépés: a gomb aktív volt egy hibás job nélküli futásnál) | test | ✅ (2026-12-08, F6; offline tesztek `control.test.tsx`, végponttól végpontig sorok `states.spec.ts`; F6 élőben 2026-12-08: nincs „Hibás jobok újra” a hibás job nélküli `20261208_022947` sweepen) |
| WEB-158 | A szerver kérés nélkül (`--access-log`) nem írhat kérésenként sort a konzoljára, és színkódot sem | Egy Windows-konzolba írás megáll, amíg az ablakban szöveg van kijelölve, így a szerver ablakába kattintás minden nézetet megállított, miközben a futás ment tovább; a Windows PowerShell 5.1 a színkódokat szövegként mutatja (tulajdonos, 2026-12-08, F6 lépés) | test | ✅ (2026-12-08, F6; offline teszt `test_server.py`; F6 élőben 2026-12-08: nincs kérésenkénti sor és színkód; a nézetek frissültek, miközben a szerver ablakában szöveg volt kijelölve) |
| WEB-160 | Egy sorozathoz tartozó futás sorozatsávjának mutatnia kell a core által a sorozatra adott indokot, például a lezárás indokát | Egy indokkal lezárt sorozat indoka sehol nem látszott; egy önálló futás a sajátját mutatja (tulajdonos, 2026-12-08, F6 lépés) | test | ✅ (2026-12-08, F6; offline teszt `measure.test.tsx`; F6 élőben 2026-12-08: a `20261208_033632` sorozat indoka) |
| WEB-161 | Ha a felhasználó egy klón gyökerében megnyitja a `start_web.cmd`-t, a webes felületnek meg kell nyílnia az alapértelmezett böngészőben, a telepítési kérdés megválaszolásán kívül más lépés nélkül | Egy friss klónnál több kézi lépés kell, mielőtt a felület megnyílik (tulajdonos, 2026-12-09) | live | ✅ (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben 2026-12-10: friss klón a fejlesztői gépen) |
| WEB-162 | Mielőtt bármit telepítene vagy indítana, az indítónak ellenőriznie kell a Pythont, a Node.js 24-es vagy újabb verzióját és az LM Studio `lms` parancsát, egyiket sem telepítheti, és ha valamelyik hiányzik, meg kell neveznie, honnan szerezhető be, és le kell állnia | Az előfeltételeket a felhasználó telepíti (projektszabály); egy hiányzó előfeltétel nem végződhet tracebackkel | test | 🧪 (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben 2026-12-10 csak meglévő előfeltételekkel; hiányzóval élőben nem kipróbált) |
| WEB-163 | Ha valamit telepíteni kell, az indítónak minden hiányzó vagy eltérő telepítést fel kell sorolnia, és előtte rá kell kérdeznie, a telepítéssel mint alapértelmezett válasszal, kivéve, ha `--yes` van megadva | A felhasználó dönti el, mi kerül a gépre; a szokásos válasz egy billentyű (tulajdonos, 2026-12-12) | test | 🧪 (2026-12-09, módosítva 2026-12-12; offline tesztek `web/tests/test_launcher.py`; a lista és a kérdés élőben kipróbálva 2026-12-10-én a korábbi alapértelmezéssel; az igen alapértelmezés élőben nem) |
| WEB-164 | Az indító csak a rögzített csomagokat telepítheti (`web/server/requirements.txt` a `web\.venv`-be, `npm ci --ignore-scripts` a `harness` és a `web/frontend` mappában), és csak a projektmappába | Nincs függőségfrissítés és semmi rendszerszintű (projektszabály) | test | ✅ (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben 2026-12-10: friss klón a fejlesztői gépen) |
| WEB-165 | Az indító csak akkor telepíthet újra, ha egy rögzített fájl megváltozott a legutóbbi telepítése óta, és ennek nyilvántartását egy git által figyelmen kívül hagyott mappában kell tartania | A második indítás nem telepít semmit; a klón tiszta marad a `git status` szerint | test | 🧪 (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben nem kipróbált: friss klón második indítása) |
| WEB-171 | Ha egy nem az indítóval készült telepítés egyezik a rögzített fájljával (a `web\.venv` a `web/server/requirements.txt`-vel, a `node_modules` a `package-lock.json`-nal az npm saját nyilvántartásán keresztül), az indítónak telepítettként kell nyilvántartania, és nem telepítheti újra | Az indító előtt kézzel telepített csomagok másodszor is települtek (tulajdonos, 2026-12-12) | test | 🧪 (2026-12-12; offline tesztek `web/tests/test_launcher.py`; az összevetés a fejlesztői gép telepítésein lefutott, mind a három egyezett) |
| WEB-172 | A szervernek a buildelt felület minden fájlját, az `index.html`-t is, egy saját, rögzített táblából vett tartalomtípussal kell küldenie (HTML, JavaScript, CSS, JSON, SVG, WebAssembly, betűtípusok), nem a gép beállításaiból | A Python `mimetypes` modulja a Windows registryt olvassa; egy olyan gépen, ahol a registry a `.js`-re `text/plain`-t ad, a böngésző elutasította a modul szkriptet, és fehér oldalt mutatott (tulajdonos, 2026-12-12, egy másik Windows-gép) | test | 🧪 (2026-12-12; offline teszt `web/tests/test_server.py`, a `mimetypes` minden típusa `text/plain`-re kényszerítve; az érintett gépen élőben nem kipróbált) |
| WEB-166 | Az indítónak buildelnie kell a felületet, ha a `web/frontend/dist/index.html` hiányzik, vagy régebbi a felület bármely forrásánál | Egy klónban nincs build (a `dist` figyelmen kívül hagyott); egy elavult build régi nézeteket mutatna | test | ✅ (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben 2026-12-10: friss klón a fejlesztői gépen) |
| WEB-167 | Ha a 8770-es port már ennek a szervernek a válaszát adja, az indítónak csak a böngészőt kell megnyitnia; ha egy másik program használja a portot, meg kell neveznie a problémát, és le kell állnia | A második indítás nem indíthat második szervert; egy másik program nem kaphatja meg a kéréseket | test | 🧪 (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben nem kipróbált) |
| WEB-168 | Az indítónak a 127.0.0.1:8770 címen kell indítania a szervert, és a böngészőt csak azután nyithatja meg, hogy a szerver válaszol | A böngésző hibaoldalt mutatna, mielőtt a szerver elindul; a szerver csak a 127.0.0.1 címen figyel (IF-03) | test | ✅ (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben 2026-12-10: friss klón a fejlesztői gépen) |
| WEB-169 | Amikor a szerver elindult, az indítónak ki kell írnia, hogy az ablaka bezárása leállítja a szervert, és mérés közben az ablaknak nyitva kell maradnia | A webről indított futás leállhat a szerver ablakával („Élőben nem próbált (webes vezérlés)” roadmap-sor) | test | 🧪 (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben nem kipróbált) |
| WEB-170 | Az indító minden üzenetének angolul és magyarul is meg kell lennie, a `--lang en\|hu` szerint, alapértelmezés szerint angolul | A projekt kétnyelvű (projektszabály) | test | 🧪 (2026-12-09; offline tesztek `web/tests/test_launcher.py`; élőben nem kipróbált) |

**F lépés: végponttól végpontig tartó tesztek (2026-12-06)**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-148 | Egy végponttól végpontig tartó tesztnek böngészőben kell megnyitnia a felületet a szerverrel és a hamis parancssorral az [architektúra](architecture.hu.md) 11.9 pontjának minden állapotára, és el kell buknia, ha a felkínált műveletek eltérnek a táblázattól | A táblázat úgy ellenőrződik, ahogy a felhasználó látja (roadmap F lépés, WEB-47, WEB-52) | test | ✅ (2026-12-07, F5; `e2e/states.spec.ts`, az architektúra 11.9 minden sora haladó módban és a kezdő oszlopban, a rögzített Chromiumban és a telepített Chrome-ban; kimutatottan elbukik, ha mindkét táblázat egy-egy sora szándékosan módosul) |
| WEB-149 | A végponttól végpontig tartó teszteknek el kell bukniuk, ha az oldal a saját szerverén kívül más hosztnak küld kérést | A WEB-45 böngészőben ellenőrizve, nem csak átnézéssel | test | ✅ (2026-12-07, F5; az `e2e/hosts.ts` minden tesztben; az `e2e/views.spec.ts` megmutatja, hogy a másik hosztnak szóló kérés látszik és megszakad) |

**Nyitott az F lépésben, még nem követelmény (2026-12-06, frissítve 2026-12-07):** a kezdő eredménykártya beállítási
útmutatóját 2026-12-06 óta a core adja (IF-67–IF-71), az F4 lépés óta a felület mutatja (WEB-151). Az indítás előtti
becsült futásidő nyitott marad (C5). A `bench commands --json` opcióleírásai csak angolok; a Terv lépés magyar oldalon
is angolul mutatja őket (F2 lépés), a magyar leírás a core-nak szóló kérés lenne. A végponttól végpontig tartó tesztek
eszköze (architektúra, 11.8 pont: Playwright) új, rögzített verziójú függőség, amelyet a tulajdonos telepít.

**Függőségek és tesztek**

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-50 | Minden webes függőséget pontosan egy verzióra kell rögzíteni a `web/server/requirements.txt` fájlban, vagy a `web/frontend/package.json` fájlban a lock fájljával | A függőségeket a tulajdonos telepíti, rögzített verzióval | review | ✅ (2026-12-03; `web/server/requirements.txt` (17 csomag, a `pip freeze` egyezik), `web/frontend/package-lock.json`) |
| WEB-51 | Az ECharts csak akkor léphet új főverzióra, ha a rögzített `echarts-for-react` a peer dependency tartományában támogatja azt a verziót | Az `echarts-for-react` késéssel követi az ECharts főverzióit ([architektúra](architecture.hu.md), 11.1 pont, 5. döntés) | review | ✅ (2026-12-03; `echarts` 6.1.0 az `echarts-for-react` 3.1.0-val (peer tartomány ^6-ig)) |
| WEB-52 | A szervertesztek és a végponttól végpontig tartó tesztek egy hamis parancssor ellen fussanak, amely felvett dokumentumokból válaszol, GPU és LM Studio nélkül | A webes tesztek fejlesztés közben és a CI-ben is futtathatók (CI-07) | test | ✅ (2026-12-07, F5; szervertesztek a `web/tests/fake_bench.py`-jal; a végponttól végpontig tartó tesztek ugyanezzel a hamis parancssorral futnak a `web/fixtures/` egy munkapéldányán) |
| WEB-53 | A WEB-52 felvett dokumentumait egy szkriptnek kell előállítania, amely a valódi parancssort előkészített állapotfájlokon futtatja | A hamis parancs válaszai nem térhetnek el észrevétlenül a valódi `--json` kimenettől | test | ✅ (2026-12-06; a `web/tests/record_fixtures.py` tíz fixture-t rögzít a valódi parancssorból a `web/fixtures/prepared/` állapoton, hat kézzel írt az okával; a `web/tests/test_fixtures.py` elbukik egy eltérő rögzített fixture-nél, egy besorolatlan fixture-nél és egy gépútvonalnál az előkészített állapotban; [tesztelés](testing.hu.md), 4. fejezet) |

**Felület-lefedettség** (minden grafikus felületre: most a webes felületre, később a roadmap L lépésének másodlagos paneljére)

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WEB-54 | Egy grafikus felület útvonaltáblájának minden útvonalnál meg kell neveznie, milyen parancssori kapcsolókat ad át az útvonal | A WEB-55 lefedettsége kapcsolónként számolható, nem csak parancsonként | test | ✅ (2026-12-03; `web/server/routes.py`, `web/tests/test_parity.py`) |
| WEB-55 | Egy szkriptnek a `bench commands --json` kimenetéből és az útvonaltáblákból elő kell állítania a `docs/interface_coverage.md` dokumentumot: minden parancsra és kapcsolóra, minden grafikus felületre, hogy használja (az útvonallal), még nem használja, vagy szándékosan nem használja (az indokkal) | Egy felület bővítésekor egy helyen olvasható, mit kínál a parancssor, és mit hagy ki az egyes felületek | test | ✅ (2026-12-04; a `python -m web.coverage` írja a `docs/interface_coverage.md` dokumentumot és magyar párját; a `web/tests/test_coverage.py` elbukik, amíg elavultak) |
| WEB-56 | Egy tesztnek hibát kell adnia, ha a `bench commands --json` egy parancsa vagy kapcsolója egy grafikus felületnél nincs besorolva a használja, még nem használja vagy szándékosan nem használja kategóriába | Minden új parancssori funkcióról minden felületnél tudatos döntés születik | test | ✅ (2026-12-04; `web/tests/test_coverage.py`: egy új opció, egy új parancs és egy megszűnt opció besorolása egyaránt elbukik) |

**Ellenőrzési terv:** offline tesztek azonosítónként, mindegyik megnevezi az azonosítóit; az F lépés után élő
ellenőrzés egy kis modellel: indítás, szünet, leállítás és folytatás a webről, a `web` forrás a `bench status`
kimenetében, a szerver újraindítása futás közben (WEB-10, WEB-11, WEB-30).

**Nyitott, még nem követelmény:** becsült
futásidő az indítás előtt (C5), a kezdő rács mért idejével együtt (K3); a „dashboard nyitva volt” jelző és a böngésző
terhelése (1. pont, roadmap 12. feladat); a webes tesztek futtatása a CI workflow-ban. Az export formátuma
2026-12-05-én eldőlt (13. pont). Az Export nézethez (tulajdonos, 2026-12-06): egy `--with-events`
export tovább tarthat az útvonala időkorlátjánál (300 mp); a `report/web/` minden webes exporttal nő, és még nincs
takarítási szabálya (mindkettő nyitott tétel a roadmapen).

**Eltérések a látványtervtől, később visszatérünk rájuk (E4 lépés, 2026-12-03):**

- A sweep Mérés nézete egy táblában mutatja a jobokat az állapotukkal, egy másodikban az utolsó hat job decode-sebességét
  és VRAM-ját, mert a `bench status --jobs` csak a jobok állapotát adja, a mérőszámok csak a `last_results` mezőben
  vannak. A látványterv egyetlen táblájához kis core-változás kell: a mérőszámok a `--jobs` joblistájában.
- Az aktuális job fázisai a core fázisszövegeként jelennek meg az eltelt idővel, nem a látványterv lépésláncaként; a
  lánchoz fáziskódok kellenek a core-tól.
- A naplópanel az utolsó 200 sort tartja meg egy görgethető dobozban; a számot és a dobozt élőben ellenőrizzük, változhat.
- Az Áttekintés „Gép röviden” panelje a darabszámok alatt felsorolja a hibás és a figyelmeztető ellenőrzéseket a core
  saját szövegével; a látványterv csak a darabszámokat mutatja. A tulajdonos döntése 2026-12-04-én, miután egy futó
  játék melletti ellenőrzés „2 hibás” eredményt adott, megnevezés nélkül; a teljes lista a Gép nézetben marad (E7 lépés).
- A sweep Kiértékelés nézetének Pareto-diagramja (E5b lépés, 2026-12-04) egyszerre egy modellt mutat, egy listából
  választva: a front egy modellhez tartozik (IF-60), és egy szórásdiagramon legfeljebb három szín különíthető el
  megbízhatóan. A sötét téma `--chart-1` és `--chart-2` értékei megváltoztak (`#6fa8d6` helyett `#4a8fcf`, `#e09a5a`
  helyett `#cf7f3a`), mert a korábbi pár a sötét felületen nem ment át a paletta-ellenőrző világossági és telítettségi
  vizsgálatán.
- A próbálkozás részletei nézet (E6 lépés, 2026-12-04) a várt és a hívott eszközöket két listában mutatja, nem egy
  összeillesztett „várt / tényleges” sorként: az összepárosításuk a core ítélete (FA-04), amelyet a `bench agent show`
  hívásonként nem ad meg. A szabályleírások és a várt hívások az IF-61 és az IF-62 óta a core-ból jönnek (WEB-88,
  WEB-89). A menetek számozása 0-tól indul, mint a trace-ben és a `bench agent show` kimenetében; a referencia 1-től
  számol.
- A Gép nézet (E7 lépés, 2026-12-05) a magyar oldalon is a core angol szövegét mutatja minden ellenőrzésnél; a
  környezet-panel 2026-12-06 óta az IF-64 minden mezőjét mutatja (WEB-118). A Modellek nézetben (E7 lépés) nincs kijelölés és nincsenek
  nézőpont-oszlopok (ezek a Terv lépéssel jönnek, F lépés), és nem látszik, honnan jön egy képesség (LM Studio vagy
  saját címke; a core összefésüli őket), sem a regiszter-pillanatkép dátuma: mindkettőhöz core-változás kell.

## 13. Az eredmények felhasználása: export, futásannotációk, modellismertető és ajánló (tervezett)

A tulajdonossal egyeztetve 2026-12-05-én. Lefedi a roadmap E lépésének és 11. feladatának exportját, a
futásannotációkat (32. feladat), a modellismertetőt (29. feladat) és az ajánlót (33. feladat). Sorrend: előbb a core és
a parancssor, utána a webes nézetek, miután a drótvázuk (WD-01) és a core-interfész egyeztetve van. Állapot
2026-12-05-én (tény): nincs exportparancs; a `bench evaluate` és a `bench agent report` hívásonként egy Markdown- és egy
JSON-riportot ír; a futások nem jelölhetők, nem címkézhetők és nem zárhatók ki; nincs több futáson átívelő nézet; a
modellpontszámokból csak az `infra_error` próbálkozások maradnak ki (hibataxonómia).

**Döntések**

| # | Téma | Döntés | Indok |
|---|---|---|---|
| 1 | Egy export-adatmodell | A core elnevezett táblákat állít elő oszlopleírással (név, típus, mértékegység, rövid angol leírás); formátumonként egy író ebből dolgozik | Egy forrás minden formátumnak, az oszlop-szószedetnek, a modellismertetőnek és később az MCP-szervernek (28. feladat) |
| 2 | Az E lépés formátumai | `xlsx`, `csv`, `md` és `json`. Később: az ajánlott beállítás LM Studio preset fájlként (miután kiderült, milyen fájlt importál az LM Studio), DOT az eszközátmenet-gráffal (17. feladat), OpenTelemetry spanek (FA-14); a Parquet vagy DuckDB a 27. feladattal kerül újra elő. Saját HTML- vagy PDF-riport helyett a webes nézetek nyomtatható stílusa | A négy formátum lefedi a táblázatkezelő-felhasználókat, az eszközöket, a megosztást és a felületeket; a többi a saját funkciójára vagy igényre vár |
| 3 | Könyvtár az `xlsx`-hez | XlsxWriter, opcionális függőség, rögzített verzióval, a tulajdonos telepíti; `openpyxl` csak akkor, ha egy munkafüzetet valaha vissza is kell olvasni | Csak írás: natív grafikonok, Excel-táblázatok és feltételes formázás; a többi formátumhoz nem kell függőség |
| 4 | Statisztika a munkafüzetben | A core által számolt értékként kerül be, sosem Excel-képletként | Minden számnak egy igazságforrása van |
| 5 | Eredmények kizárása | Annotáció az eredmények mellett, sosem az eredményfájlok törlése vagy módosítása; visszafordítható, indokkal | Egy kizárás hatása mindig összevethető a teljes adattal |
| 6 | Kizárás és szűrés | A kizárás tárolt döntés az adat érvényességéről, és mindenhol érvényes; a szűrés egy kérdés feltétele (képesség, VRAM, kontextus), és nem tárolódik | Ha a kettő összemosódik, nem látszik, miért hiányzik egy futás |
| 7 | Az ajánló bemenete | Először egy előre megadott feladatprofil, listából választva; később több profil egyszerre; szabad szöveges leírás utoljára, és akkor is csak javasolt profilként, amit a felhasználó megerősít | Az alap nyelvi modell nélkül működik; a logika determinisztikus marad a core-ban |
| 8 | Feladatprofilok | Verziózott konfigurációs fájl a repóban, mint a `configs/sampling.json` | A profilok és a súlyaik láthatók és átnézhetők |
| 9 | Az ajánló jelölt modelljei | Alapból a telepített modellek; kérésre minden valaha mért modell; a felhasználó által megadott részhalmaz | Egy már nem letöltött modell alapból nem hasznos válasz |

**Export**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| EX-01 | A `bench export` parancsnak a megadott futások (egy vagy több futásazonosító) tábláit a `--format` kapcsolóval választott formátumban (`xlsx`, `csv`, `md`, `json`) kell kiírnia | Egy parancs minden formátumhoz; több futás egy fájlban az összehasonlításokhoz (27. feladat) | test | 🟡 (mind a négy formátum (2026-12-06); az xlsxet Excelben még nem láttuk) |
| EX-02 | Minden nyers tábla minden sorának tartalmaznia kell a futásazonosítót, a futás fajtáját és a modellkulcsot | Több futás sorai egy fájlban is elkülönülnek | test | ✅ (2026-12-06; offline teszt és valódi futások exportja) |
| EX-03 | Egy sweep-job betöltési és mintavételi beállításainak beállításonként egy oszlopként kell megjelenniük, a beállítás nevével, az eredménysorokból véve, nem rögzített listából | Egy új beállítás (speculative decoding, 24. feladat) kódváltozás nélkül megjelenik | test | ✅ (2026-12-06; offline teszt és valódi futások exportja) |
| EX-04 | Minden exportnak meg kell neveznie az export sémaverzióját | Az olvasók észreveszik a megváltozott formátumot (mint a `schema_version`, IF-23) | test | ✅ (2026-12-06; offline teszt) |
| EX-05 | Egy tesztnek el kell buknia, ha egy exporttábla egyik oszlopának nincs leírása az oszlop-metaadatokban | A munkafüzet és a felületek szószedete teljes marad | test | ✅ (2026-12-06; offline teszt (mindkét nyelv)) |
| EX-06 | Az `xlsx` munkafüzetnek legyen Leírás lapja a futásazonosítókkal, az export dátumával, az eszköz- és sémaverziókkal, a taxonómia verziójával, a feladatkészlet hash-ével, a futások környezeti adataival, az export kapcsolóival, az oszlop-szószedettel és a szabályleírásokkal | Egy munkafüzet önmagában is érthető és visszakereshető | test | ✅ (2026-12-06; offline teszt (zip-szerkezet); a munkafüzetet Excelben még nem láttuk) |
| EX-07 | Az `xlsx` munkafüzetnek legyen Összegzés lapja modellenként és futásonként egy sorral: sweepnél az ajánlott konfiguráció a becsült másodperceivel és a csúcs-VRAM-mal, agent-futásnál a pass rate a 95 %-os Wilson-intervallummal, a csendes hibák és a leggyakoribb kategória, valamint a core szöveges következtetései | A válasz annak, aki a nyers adatot nem akarja nézni | test | 🟡 (Összegzés lap a következtetésekkel és a táblával (2026-12-06); Excelben még nem láttuk) |
| EX-08 | Az `xlsx` munkafüzet minden nyers táblájának saját lapon, Excel-táblázatként kell lennie, szűrővel és rögzített fejléccel, a számokat számcellaként tárolva | Saját szűrők és pivotok; a számokat a magyar területi beállítás sem olvassa félre | test | ✅ (2026-12-06; offline teszt; Excelben még nem láttuk) |
| EX-09 | Az `xlsx` munkafüzetnek legyen Grafikonok lapja natív grafikonokkal a nyers táblák fölött: becsült másodperc a csúcs-VRAM függvényében modellenként, pass rate az intervallumával modellenként, hibák kategóriánként modellenként, és egy modell × kategória tábla színskálával | A grafikonok élők maradnak, ha az olvasó szűr vagy szerkeszt | test | 🧪 (2026-12-06; három natív diagram és egy színskálás tábla megírva és a fájlszerkezetben ellenőrizve; Excelben még nem láttuk) |
| EX-10 | Ha egy eredményszöveg (válasz, eszközeredmény, prompt) hosszabb 1000 karakternél, az exportnak le kell rövidítenie és rövidítettként jelölnie; a trace eseményeit csak `--with-events` mellett szabad exportálni | Egy Excel-cellába legfeljebb 32 767 karakter fér; a trace-ek használhatatlanná tennék a munkafüzetet | test | ✅ (2026-12-06; offline teszt) |
| EX-11 | A nyers táblák fejléce minden nyelven az angol oszlopazonosító legyen; a Leírás és az Összegzés lap és az `md` összefoglaló kövesse a `--lang` kapcsolót (`en`, `hu`) | Az azonosítók gépileg olvashatók maradnak; az olvasható részek az olvasóhoz igazodnak | test | 🟡 (md, json és az xlsx lapok (2026-12-06); Excelben még nem láttuk) |
| EX-12 | A `csv` formátumnak táblánként egy UTF-8 fájlt kell írnia bájtsorrend-jelzővel (BOM), tizedesponttal | Eszközöknek (pandas, R, más táblázatkezelők); Excel-felhasználóknak a munkafüzet a formátum | test | ✅ (2026-12-06; offline teszt és valódi futások exportja) |
| EX-13 | Az `md` formátumnak egy összefoglalót kell írnia az Összegzés lap tábláival és a core következtetéseivel, grafikonok nélkül | Megosztható szöveg issue-khoz, README-khez, üzenetekhez | test | ✅ (2026-12-06; offline teszt és valódi futások exportja) |
| EX-14 | Ha az XlsxWriter nincs telepítve, a `bench export --format xlsx` parancsnak a rögzített verziót telepítő paranccsal kell leállnia, a többi formátumnak pedig nélküle is működnie kell | A függőség opcionális, és a tulajdonos telepíti | test | 🟡 (2026-12-06; offline teszt) |
| EX-15 | Egy kizárt futás vagy futás és modell minden nyers sorának tartalmaznia kell a kizárást és annak indokát, és a Leírás lapnak fel kell sorolnia a kizárásokat | Az olvasó látja, mit hagy ki a modellismertető (RA-03) | test | 🟡 (az oszlopok megvannak, kizárásig üresek (RA)) |
| EX-16 | A `bench export` parancsnak `--json` mellett egy jegyzéket kell kiírnia az export sémaverziójával, a formátummal és minden megírt fájl útvonalával, táblájával és bájtban mért méretével | A webes felület a mappa átkeresése nélkül kínálja letöltésre a megírt fájlokat | test | ✅ (2026-12-06; offline teszt) |
| EX-17 | A `bench export` parancsnak a `--out` kapcsolóval megadott mappába kell írnia, `--out` nélkül pedig egy új mappába a `report/` alatt, az export időpontjáról elnevezve | A helyet a webes felület választja; a parancssorban nem kell hozzá kapcsoló | test | ✅ (2026-12-06; offline teszt) |
| EX-18 | A `bench export --list-formats` parancsnak minden formátumot fel kell sorolnia azzal, hogy elérhető-e, és ha nem, az okkal és a hiányzó függőséget telepítő paranccsal | Egy felület letilthatja az elérhetetlen formátumot, mielőtt a felhasználó választ (EX-14) | test | ✅ (2026-12-06; offline teszt; az xlsx nem elérhetőként szerepel) |
| EX-19 | Ha egy megadott futás állapota `starting` vagy `running`, a `bench export` parancsnak 2-es kilépési kóddal kell elutasítania, ezzel az üzenettel: „run <id> is running; export it when it has finished or after pausing it”; a szüneteltetett futás exportálható (EX-20), bár még tartja a `state/active.json` zárat | Az utolsó eredménysor félig megírt lehet, és a kiértékelés nem végleges; mérés közben nincs többletterhelés. A szüneteltetett futás nem ír, így a sorai teljesek | test | 🧪 (2026-12-06; offline teszt szimulált futó folyamattal; élő futáson nem próbálva) |
| EX-20 | Ha egy megadott futás nem fejeződött be (szüneteltetett, leállított vagy megszakadt), az exportnak a jegyzékben és a Leírás lapon meg kell neveznie az állapotát és a kész és tervezett jobjai vagy próbálkozásai számát, az Összegzés lapot és az `md` összefoglalót pedig egy sorral kell kezdenie, amely az eredményeket részlegesnek jelöli | Részleges eredményt nem szabad késznek olvasni; egy sorozat része a saját állapotát követi | test | 🟡 (manifest, md sor, Leírás és Összegzés lap (2026-12-06); Excelben még nem láttuk) |
| EX-21 | A `bench export` parancsnak a `--lang` kapcsolót csak az `xlsx` és az `md` formátummal szabad elfogadnia, `csv` és `json` mellett 2-es kilépési kóddal el kell utasítania | A `csv` és a `json` nyelvfüggetlen adat (angol azonosítók, kódok, angol oszlopleírások); egy hatás nélküli nyelvi kapcsoló félrevezetne | test | ✅ (2026-12-06; offline teszt) |

**Futásannotációk** (32. feladat; a futásjelölés planning-jegyzete, kizárással bővítve)

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| RA-01 | A parancssornak egy futást az azonosítója alapján ki kell tudnia tűzni és a kitűzést visszavonni, és a `bench runs` minden sorában meg kell jelennie egy `pinned` mezőnek | A gyakran keresett futások gyorsan megtalálhatók, minden felületen | test | ⚪ |
| RA-02 | A parancssornak egy futás címkéjét (szabad szöveg, legfeljebb 80 karakter) be kell tudnia állítani, módosítani és törölni, és a `bench runs` parancsnak meg kell mutatnia | Választ ad arra, hogy „melyik futás is volt az?” | test | ⚪ |
| RA-03 | A parancssornak egy futást, vagy egy futás egy modelljét, ki kell tudnia zárni indokkategóriával (`gpu_contention`, `wrong_settings`, `aborted_manually`, `other`) és szabad szöveges indokkal, mindkettő kötelező, és rögzítenie kell a dátumot | Egy külső ok miatt torzult eredmény ne számítson, és az ok olvasható legyen | test | ⚪ |
| RA-04 | A parancssornak egy kizárást vissza kell tudnia vonni, és az annotációknak minden kizárást és visszavonást a dátumával együtt meg kell őrizniük | Egy kizárás visszafordítható, és az előzménye visszakövethető | test | ⚪ |
| RA-05 | Egyetlen annotációs parancs sem módosíthat fájlt a `results/` alatt | 5. döntés: a nyers adat teljes marad | test | ⚪ |
| RA-06 | Ha egy annotációs parancs olyan futásazonosítót kap, amelyet a `bench runs` nem listáz, hibával el kell utasítania | Nem létező futás nem kaphat annotációt | test | ⚪ |
| RA-07 | A `bench runs` parancsnak szűrnie kell kitűzés, kizárás és a címke egy része szerint | A futáslista szűrői a core-ból jönnek | test | ⚪ |
| RA-08 | A core-nak kizárás nélkül meg kell jelölnie azt a futást vagy futás és modell párt, amelynek környezete, feladatkészlet-hash-e, mintavételi profilja vagy harness-verziója eltér ugyanazon modell és fajta többi futásától | A lehet, hogy nem összevethető eredmények látszanak; kizárni csak a tulajdonos zár ki | test | ⚪ |
| RA-09 | A `bench runs --json` minden sorának tartalmaznia kell a `pinned` mezőt, a címkét, minden érvényes kizárást a kategóriájával, szövegével, dátumával és hatókörével, és az RA-08 jelzéseit az eltérő mezőkkel | A felületek úgy mutatják az annotációkat, ahogy a core tárolja őket | test | ⚪ |

**Modellismertető** (29. feladat)

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| MO-01 | A `bench overview` parancsnak minden hívásnál a regiszterből, az összes eredményfájlból és az annotációkból kell kiszámolnia az ismertetőt, és nem tarthat másolatot az eredményekről | Egy új modell vagy futás azonnal megjelenik; nincs második igazságforrás | test | ⚪ |
| MO-02 | Az ismertetőnek modellenként meg kell mutatnia: a képességeket a forrásukkal (LM Studio, modellkártya, saját címke), a mintavételi profilt, a saját címkéket, az ajánlott betöltési beállításokat a sebességgel és a VRAM-mal, valamint az agent- és minőségi eredményeket az intervallumaikkal | A 29. feladathoz egyeztetett tartalom | test | ⚪ |
| MO-03 | Az ismertetőnek ki kell hagynia minden kizárt futást és futás és modell párt, a `--all-data` kapcsolóval pedig be kell vennie őket | A kizárások érvényesek; hatásuk összevethető a teljes adattal | test | ⚪ |
| MO-04 | A `--explain` kapcsolóval az ismertetőnek minden értéknél meg kell neveznie a futásokat, amelyekből az érték jön, a dátumukkal, és a kizárt futásokat az indokukkal | Minden szám visszavezethető a bizonyítékára | test | ⚪ |
| MO-05 | Az ismertető több futás agent-eredményét csak akkor vonhatja össze, ha a feladatkészlet-hash, a mintavételi profil és a harness-verzió egyezik, a többit külön sorokban kell mutatnia | Másképp mért eredmények nem átlagolódnak | test | ⚪ |
| MO-06 | Az ismertetőnek a sebességértékeket egy modell legújabb környezetének futásaiból kell számolnia, a régebbi környezeteket előzményként kell mutatnia | A sebesség függ a runtime-, a driver- és az LM Studio-verziótól; az eredménysorok rögzítik a környezetet (C3 lépés) | test | ⚪ |
| MO-07 | Az ismertető egy modell gyengeségét (hibakategória, csendes hibák, lánchossz) csak akkor állíthatja, ha a próbálkozások száma és az intervallum felső széle megfelel egy konfigurációs fájl küszöbeinek, a gyengébb jeleket pedig „gyanú, kevés adat” jelöléssel kell mutatnia | A „mire nem megbízható” csak akkor hasznos, ha az adat alátámasztja | test | ⚪ |
| MO-08 | Minden állított gyengeség mellett az ismertetőnek meg kell mutatnia a core mitigációit az adott kategóriához | A felhasználó megtudja, mit tehet, ha mégis ezt a modellt használja | test | ⚪ |
| MO-09 | A modellkártyáról vett korlátokat a forrásukkal és a mért gyengeségektől elkülönítve kell mutatni | A kártya állításai nem mérések | review | ⚪ |

**Ajánló** (33. feladat)

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| AD-01 | Egy feladatprofilnak legyen azonosítója, angol és magyar neve, kemény feltételei, súlyozott mutatói, és mutatónként az eredmény, amelyből a mutató jön | 8. döntés; a felület profillistája ebből jön | test | ⚪ |
| AD-02 | A `bench advise --profile <id>` parancsnak a kemény feltételeknek megfelelő jelölt modelleket kell visszaadnia a súlyozott mutatók szerint rangsorolva | A válasz arra, hogy „melyik modell erre a feladatra?” | test | ⚪ |
| AD-03 | A jelöltek alapból a telepített modellek legyenek, `--all-measured` mellett minden mért modell, `--models` mellett csak a megadott modellek | 9. döntés | test | ⚪ |
| AD-04 | Minden jelöltnél, amely egy kemény feltételen elbukik, az ajánlónak meg kell neveznie a feltételt és az értéket, amelyen elbukott | A felhasználó látja, miért hiányzik egy modell | test | ⚪ |
| AD-05 | Minden ajánlott modellnél az ajánlónak meg kell adnia az ajánlott betöltési beállításokat, a mintavételi profilt, a rangsoroló mutatókat, mutatónként az előnyeit és hátrányait a többi ajánlott modellhez képest, és a gyengeségeit (MO-07) | Több jó válasz is megkülönböztethető | test | ⚪ |
| AD-06 | Egy válasz minden mutatójánál az ajánlónak meg kell mondania, hogy mért, közvetett (rokon mérés) vagy csak a modellkártyából való, és mért és nem mért értéket nem vonhat össze egy pontszámba | Nincs hamis biztonság ott, ahol semmit nem mértünk (például 3D-tervezés MCP-kapcsolattal a 6. feladat előtt) | test | ⚪ |
| AD-07 | Ha a legjobb jelöltek intervallumai átfednek, az ajánlónak egy csoportként kell megneveznie őket, egyetlen legjobb nélkül | A bizonytalanságon belüli különbség nem rangsor (27. feladat) | test | ⚪ |
| AD-08 | Ha a profil egy mutatójához egy jelöltnek nincs adata, az ajánlónak meg kell neveznie a feladatkészletet vagy futást, amely az adatot adná | A hiánytól a pótló futáshoz vezet | test | ⚪ |
| AD-09 | Az ajánlónak az ismertető adatait (MO-01–MO-07) kell használnia, ugyanazokkal a kizárásokkal | Az adat egyetlen kiértékelése | test | ⚪ |
| AD-10 | A `bench advise` parancsnak el kell fogadnia csak az adott hívásra érvényes kizárásokat, tárolás nélkül | Egy kizárás hatásának előnézete, mielőtt megtörténik | test | ⚪ |

**Core-bővítések a felületekhez** (az IF-63 a minőségcsomagoknak van fenntartva)

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| IF-64 | A `bench check --json` kimenetében legyen egy `environment` mező a gép környezetével úgy, ahogy az eredménysorok rögzítik (GPU, teljes VRAM, driver, GGUF runtime, SDK, harness, operációs rendszer, Python- és Node.js-verzió); az az érték, amelyet a check nem tud kiolvasni, például az LM Studio verziója modellbetöltésen kívül, legyen `null` | A Gép nézet mutatja a környezetet (WEB-95), és a Leírás lapnak is kell (EX-06); egyetlen érték sem becsült | test | ✅ (2026-12-06; offline tesztek; a `bench check` élőben kipróbálva) |
| IF-65 | A core-nak minden szabályhoz az angol mellett magyar leírást is tartania kell, és a core egy tesztjének el kell buknia, ha egy szabálynak nincs magyar szövege, egy magyar szövegnek nincs szabálya, vagy a `{n}` helyőrző eltér a kettő között | A szabályszövegek egy forrása az exportnak (`--lang hu`, EX-11) és minden felületnek | test | ✅ (2026-12-06; offline tesztek) |
| IF-66 | A `bench rules --json` parancsnak minden szabályt fel kell sorolnia az azonosítójával, valamint angol és magyar leírásával | A webes felület a parancssoron át olvassa a szövegeket (WEB-01), saját másolat helyett | test | ✅ (2026-12-06; offline tesztek) |
| IF-67 | A `bench evaluate` `--json` kimenetében a `recommendations` minden bejegyzésének tartalmaznia kell a `settings` mezőt az ajánlott konfiguráció betöltési beállításaival, pontosan úgy, ahogy a jobja eredménysora rögzíti őket | A kezdő eredménykártya (WEB-146) rácsfájlok olvasása nélkül mutatja, hogyan kell a modellt beállítani (WEB-01, WEB-02) | test | ✅ (2026-12-06; offline tesztek `SetupTest`) |
| IF-68 | A `--json` kimenetben a `recommendations` minden bejegyzésének tartalmaznia kell a `setup` mezőt: a betöltési beállítások listáját rögzített sorrendben, mindegyiknél `key`, `label`, `label_hu` és `value`, ahol a `label` az LM Studio betöltési paneljének sornevét, a `label_hu` a beállítás rövid magyar leírását adja | A felület a kapott szövegeket mutatja, saját listát nem tart (WEB-01) | test | ✅ (2026-12-06; offline tesztek `SetupTest`) |
| IF-69 | A core-nak egy táblát kell tartania minden olyan betöltési beállítás `label` és `label_hu` szövegével, amelyet egy rács beállíthat, és a core egy tesztjének el kell buknia, ha egy betöltési beállításhoz nincs bejegyzés | A beállítási szövegek egy forrása, mint a szabályszövegeknél (IF-65) | test | ✅ (2026-12-06; offline tesztek `SetupTest`) |
| IF-70 | Ha az LM Studio betöltési paneljének sornevét a `docs/lmstudio_load_parameters.hu.md` nem dokumentálja, a `label` értékének `null`-nak kell lennie | Nincs kitalált felületi név; a dokumentált nevek az LM Studio 1.2.0-ból származnak, az 1.2.4-re nincsenek újraellenőrizve | review | 🧪 (2026-12-06; a `label` szövegek az 1.2.0 dokumentációból valók, az 1.2.4-re nincsenek újraellenőrizve: roadmap tétel „LM Studio beállításnevek (1.2.4)”) |
| IF-71 | A `bench evaluate` szöveges riportjának minden ajánlás alatt ki kell írnia a `setup` sorait | A parancssor azt mutatja, amit a felület (CLI az első) | test | ✅ (2026-12-06; offline tesztek) |
| IF-72 | Ha a `bench run` számára megadott rácsfájl hiányzik vagy nem érvényes JSON, a parancsnak 2-es kilépési kóddal kell véget érnie, és `--json` mellett a fájlt megnevező hibadokumentumot kell adnia, traceback nélkül | A webszerver a dokumentummal és kilépési kóddal végződő parancsot alakítja válasszá; a traceback megmagyarázhatatlan szerverhibává válik | test | ✅ (2026-12-06; offline tesztek `tests/test_step_errors.py`) |
| IF-73 | Ha a programon kívüli lépés elbukik (az `lms` nem található, vagy az `lms ls` hibázik vagy időtúllép), a `bench agent` kivételével minden parancsnak 3-as kilépési kóddal kell véget érnie, `--json` mellett hibadokumentumot kell adnia, és nem szabad tracebacket kiírnia, ahogy a `bench agent` is teszi | Mint az IF-72; a webes felület találta meg (2026-12-06), amikor a fixture-öket `lms` nélküli PATH-szal rögzítette | test | ✅ (2026-12-06; offline tesztek `tests/test_step_errors.py`) |
| IF-74 | A `bench status --json` és a `bench status --run <id> --json` adja a `paused_by` mezőt: `"request"`, amíg a futás szüneteltetési kérés miatt áll (`bench pause`, akkor is, ha a kérés az automatikus szünetet tartott szünetté változtatta), `"machine"`, amíg a runner maga szüneteltette magát, mert a gép nem volt kész (az automatikus újraellenőrzéssel vagy anélkül), és `null` minden más állapotban; a sweep fázisában levő szekvenciánál a mező az aktuális sweep értékét veszi fel, a felső szinten és a `sequence` alatt is | A felület a két szünethez különböző műveleteket rendel (kérésre szüneteltetve: Resume, Stop; a gép nem kész: Keep paused, Stop), és nem találgathat a `reason` szabad szövegéből (WEB-135); a webes session kérte az F3 lépéshez (2026-12-06) | test | ✅ (2026-12-06; offline tesztek `tests/test_paused_by.py`) |
| IF-75 | Agent futásnál a `bench runs --json` a `done` mezőben az elbírált próbálkozások számát adja (a `skipped` sorstátuszú próbálkozásokat, amelyeket a leállítás ír a le nem futottakra, nem számolja; ugyanaz a szám, mint a `bench status` `attempts_done` mezője), a `total` mezőben a terv próbálkozásainak számát (a `bench status` `attempts_total` mezője), vagy `null`-t, ha a futásnak nincs státuszfájlja; a szekvencia továbbra is a befejezett futásait számolja 2-ből | A felület futáslistája megmutatja, meddig jutott egy leállított agent futás (`10 / 20`, nem `20`); az F3 lépés kézi tesztjében találtuk (2026-12-06) | test | ✅ (2026-12-06; offline tesztek `tests/test_runs_progress.py`, `tests/test_runs_check.py`; a `web/fixtures/runs.json` fixture újra rögzítve) |
| IF-76 | A `bench status --json` és a `bench status --run <id> --json` adja az `env` mezőt, vagyis a környezetet, amellyel a futást eddig mérték (`runtime`, `driver`, `loader`, és `app`, az LM Studio verziója és buildje úgy, ahogy az SDK adja, vagy `null`, ha nem olvasható ki), valamint az `env_change` mezőt: `null`, vagy minden eltérő mezőre `{"plan": régi, "now": új}`; az `env_change` csak akkor nem `null`, ha a core azért szakított meg egy futást, vagy azért tartja szünetben, mert a `runtime`, a `driver` vagy a `loader` megváltozott; az `app` csak akkor szerepel benne, ha mindkét verzió ismert és eltér, és a különböző `app` önmagában soha nem teszi a corét a folytatás elutasítására; a `reason` szabad szövege marad; a szekvencia a sweepjének értékeit adja, a felső szinten és a `sequence` alatt is | A felület a „Resume with the new environment” gombot csak ott kínálja, ahol a core a környezet miatt utasított el, és megmutatja, mi változott (régi → új), hogy a felhasználó dönthessen; nem elemezheti a `reason` szabad szövegét; az alkalmazásfrissítés, amely a runtime-ot és a drivert nem érinti, nem változtat a mérésen; a webes session kérte az élő ellenőrzése után (2026-12-08) | test | 🧪 (2026-12-08; offline tesztek `tests/test_env_change.py`; élőben nem próbálva: folytatás egy valóban megváltozott runtime vagy driver felett, és a verzió kiolvasása futó LM Studióból, a webes felület F6 lépése) |

2026-12-06 óta a webes felület az IF-66-on át olvassa a szabályszövegeket (WEB-117); a `rules.hu.json` másolat és a
WEB-91 visszavonva.

**A webes nézetek tervezése**

| ID | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| WD-01 | Mielőtt az export, a futásannotációk, a modellismertető vagy az ajánló webes nézete elkészül, legyen róla angol és magyar drótváz, és a tulajdonos hagyja jóvá | A nézetek a kód előtt egyeztetve vannak, mint az E lépés nézetei | review | ⚪ |
| WD-02 | Mielőtt az ajánló vagy a futásannotációk webes nézetet kapnak, az Áttekintés drótvázát újra kell rajzolni az ajánló belépőjével és a kitűzött, címkézett és kizárt futásokkal, és a tulajdonosnak jóvá kell hagynia | Aki csak ajánlást akar, az első oldalról eljut hozzá | review | ⚪ |

Tervezett webes nézetek (a WEB-követelményeik a tervezésükkor készülnek): Export (futások, formátum és nyelv
választása, letöltés; egy export CSV-fájljait a szerver a letöltéshez egy zip-fájlba csomagolja); Ajánló (profil listából, opcionális modell-részhalmaz, modellenkénti eredmény beállításokkal,
indokokkal, előnyökkel, hátrányokkal és gyengeségekkel); Annotációk (kizárások indokkal, az RA-08 szerint megjelölt
futások, visszavonás, a hatás az ajánlásra az AD-10 révén); az Áttekintésben közvetlen belépő az Ajánlóhoz, futásonként
csillag és címke, és szűrő a kizárt futásokra. Az író nézetek (annotációk) nem tartoznak az E lépésbe, amely csak olvas.

**Ellenőrzési terv:** azonosítónkénti offline tesztek rögzített eredményfájlokkal (több futás, egy kizárt, egy eltérő
környezet); az `xlsx` munkafüzetet a tulajdonos egyszer megnyitja Excelben (grafikonok, táblázatok, számok magyar
területi beállítással); élő ellenőrzés a modellismertetőn és az ajánlón a fejlesztőgép futásaival.

**Nyitott, még nem követelmény:** tartalmaznak-e a tárolt sorok olyan adatot, amely mutatja, hogy futás közben más
program használta a GPU-t (ellenőrizendő, mielőtt az RA-03 automatikus javaslatot kap); egyes sweep-jobok kizárása; az
MO-07 küszöbei; több profil kombinálása (egy rangsor vagy profilonként egy rangsor egymás mellett); az LM Studio preset
fájlformátuma; a feladatprofilok első készlete.

## 14. Követelmény-traceability ellenőrzés (25. feladat)

Elfogadva 2026-12-12-én. A terv a szabályokkal és parancsokkal a [traceability](traceability.hu.md) dokumentumban van.

| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |
|---|---|---|---|---|
| TR-01 | A kétnyelvű dokumentumok egyikében két sorban szereplő azonosítót az ellenőrzésnek jeleznie kell | Egy azonosító pontosan egy követelményt nevez meg | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-02 | Az ellenőrzésnek jeleznie kell a két nyelv között eltérő azonosítót, ellenőrzést vagy állapotot | A két dokumentum egy követelményhalmaz | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-03 | Az ellenőrzésnek jeleznie kell azt a táblasort, amelyben a cellák száma eltér a fejlécétől | A WEB-170 elcsúszott celláit senki nem vette észre | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-04 | Az ellenőrzésnek jeleznie kell a definiált értékeken kívüli ellenőrzést vagy állapotot | Egy elgépelt érték észrevétlenül kivenné a sort a többi szabály alól | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-05 | Az ellenőrzésnek jeleznie kell a tesztben megnevezett, egyik követelménysorban sem szereplő azonosítót | A semmire mutató kapcsolat lefedettségnek látszik | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-06 | Az ellenőrzésnek jeleznie kell a visszavont követelményt megnevező tesztet | Vagy a teszt, vagy a visszavonás elavult | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-07 | Ha egy `test` ellenőrzésű, ✅ vagy 🧪 állapotú követelményt egyetlen teszt sem nevez meg, az ellenőrzésnek jeleznie kell | Minden teszttel igazolt követelmény visszavezethető egy tesztre | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-08 | Megadott git ref esetén az ellenőrzésnek jeleznie kell a ref azon azonosítóját, amely a munkapéldányból hiányzik | Egy törölt sor száma újra kioszthatóvá válna | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-09 | Az ellenőrzésnek meg kell adnia egy adott prefix következő szabad azonosítóját | A számokat nem kézzel választjuk | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-10 | Az ellenőrzésnek minden követelményhez fel kell sorolnia az ellenőrzést, az állapotot és az azt megnevező tesztfájlokat | A roadmap 25. feladat traceability mátrixa | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-11 | Az offline unit teszteknek el kell bukniuk, ha az ellenőrzés hibát jelez | Hiba nem juthat észrevétlenül a main branchre | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
| TR-12 | Egy tesztnek el kell buknia, ha a szkript verziója eltér a [traceability](traceability.hu.md) tervverziójától | A dokumentáció a ténylegesen futó szkriptet írja le | test | ✅ (2026-12-12; offline teszt `tests/test_requirements.py`) |
