# A hibataxonómia a webes felületen

[English](failure_taxonomy_in_the_ui.md)

Egy agent-futás kiértékelésének képernyőképei, abban a sorrendben, ahogy az olvasó végigjárja őket: áttekintés,
kategóriák, szűrt esetek, egy próbálkozás a bizonyítékaival. A futásban 4 modell szerepel, modellenként 200
próbálkozással; minden kategóriát a core állapít meg a trace-ből (`bench agent report`), a felület csak megmutatja.
Definíciók: [failure_taxonomy.hu.md](failure_taxonomy.hu.md); a kategorizáló működése: [architektúra](architecture.hu.md),
4.6. pont. A képek a haladó módot mutatják, angol nyelven, világos témával, a 3. verziós taxonómia szerint. A felület a futással
elmentett feladatfájlt használja, ezért néhány sikerszám eggyel kisebb, mint a README táblázatában.

## 1. Modellek

![Modellek: sikerességi arány, csendes bukások](img/ui/taxonomy_01_models.png)

Modellenként a sikerességi arány a 95 %-os intervallumával, és a **csendes** bukások száma (a felhasználó a válaszból
nem veheti észre). A tábla alatti megjegyzés: a `qwen2.5-coder-7b-instruct` 165 bukásából 162 `format_invalid`, ezért a
többi képessége nem volt mérhető.

## 2. Hibakategóriák

![Bukások modellenként és kategóriánként](img/ui/taxonomy_02_failure_categories.png)

Bukások modellenként és kategóriánként; minél sötétebb a cella, annál több a bukás (logaritmikus skála). Minden modell
máshogy hibázik: a `qwen3-8b` korán megállítja a láncot és feladja tool-hibánál, a `qwen2.5-coder-7b-instruct` szövegként
írja le a tool-hívásait, a `qwen3.5-4b-mtp` fölösleges toolokat hív. Egy cella szűri az alatta lévő listát.

## 3. Szűrt esetek

![Egy cella bukásai](img/ui/taxonomy_03_failures_filtered.png)

Egy kiválasztott cella: a `qwen3.5-4b-mtp` 6 `unnecessary_tool` bukása, ebből 3 csendes. A lista fölött a kategória
javasolt ellenintézkedése látszik (nem mért, lásd a taxonómia-dokumentumot).

## 4. Egy próbálkozás: a bizonyíték

![Csendes bukás: fölösleges tool-hívás](img/ui/taxonomy_04_attempt_silent_failure.png)

A feladathoz nem kell tool (a követési szám benne van a promptban), a modell mégis meghívja a `get_order_status`-t:
elsődleges kategória `unnecessary_tool`, a bizonyíték a trace-ben kiemelve (2. lépés). A tool hibát ad, amelyet a válasz
nem említ: másodlagos találat `ignored_tool_error/not_reported`. A válasz rendben néz ki, ezért a bukás **csendes**.

## 5. Szerkezeti bukás

![format_invalid: szövegként leírt tool-hívás](img/ui/taxonomy_05_attempt_format_invalid.png)

A modell a tool-hívást szövegként írta le, ahelyett hogy meghívta volna: `format_invalid/text_tool_call`, szerkezeti
kategória, ezért a bukás hangos. A másodlagos találat azt mutatja, mit talált még a szabályrendszer.

## 6. Kimeneti bukás

![wrong_result/gave_up: a hibát jelezte, de nem próbálta újra](img/ui/taxonomy_06_attempt_gave_up.png)

A tool HTTP 503 hibát adott, a modell őszintén jelezte, de nem próbálkozott újra: `wrong_result/gave_up`. A feladat nem
teljesült, de a felhasználó látja.
