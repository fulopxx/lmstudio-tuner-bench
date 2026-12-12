# Követelmény-traceability ellenőrzés

[English](traceability.md)

Annak a szkriptnek a terve, amely a [követelményeket](requirements.hu.md) és a tesztekhez vezető kapcsolataikat
ellenőrzi (roadmap 25. feladat). A szkript követelményei a követelmények 14. pontjában a TR-01 – TR-12.

**Tervverzió:** 0.1 (2026-12-12). **Állapot:** megtervezve, nincs elkészítve.

## 1. Mit ellenőriz

Az egyetlen forrás a követelménydokumentum marad. Nincs adatbázis és nincs második lista: a szkript a
`docs/requirements.md` és a `docs/requirements.hu.md` tábláit, valamint a tesztfájlokat olvassa, és nem ír beléjük.

| Adat | Hol van | Értékek |
|---|---|---|
| Azonosító | ID vagy Azonosító oszlop | prefix és szám, például WEB-12; soha nem használható újra |
| Életciklus | a követelmény szövegének eleje | él (nincs jelölés) vagy visszavont ("Visszavonva <dátum>", az angolban "Withdrawn on <date>: <reason>") |
| Ellenőrzés | Ellenőrzés oszlop | `test`, `live`, `review`, `measurement`, magyarul `teszt`, `élő`, `mérés` is; több érték vesszővel |
| Megvalósítás | Állapot oszlop | ✅ 🧪 🟡 ⚪ —, a követelmények szerinti jelentéssel |
| Tesztkapcsolat | egy tesztfájl megnevezi az azonosítót | egy azonosító, vagy tartomány, például "WEB-54 to WEB-56" |

Sort soha nem törlünk. A már nem szükséges követelmény visszavont lesz, és megtartja az azonosítóját.

Tesztfájlnak a `tests/` és a `web/tests/` Python fájljai, valamint a `web/frontend/` alatti `*.test.*`, `*.spec.*` és
`e2e/` fájlok számítanak. A forrásfájlban lévő említés nem számít.

## 2. Mikor kötelező a teszt

Minden követelmény megmondja, hogyan igazoljuk, és csak a `test` ellenőrzés kér automatikus tesztet.

| Ellenőrzés | Állapot | Tesztkapcsolat |
|---|---|---|
| tartalmazza: `test` | ✅ vagy 🧪 | kötelező: legalább egy teszt megnevezi az azonosítót |
| tartalmazza: `test` | 🟡 | a hiányzó kapcsolat figyelmeztetés |
| tartalmazza: `test` | ⚪ | még nem kötelező |
| csak `live`, `review` vagy `measurement` | bármi | nem kötelező; a bizonyíték az Állapot oszlop megjegyzése |
| visszavont | — | tilos: teszt nem nevezheti meg |

A kapcsolat azt mutatja, hogy egy teszt állítása szerint lefedi a követelményt, azt nem, hogy a teszt elég jó. Ez
továbbra is review feladat.

## 3. Szabályok

Hiba esetén a kilépési kód 1; a figyelmeztetés csak megjelenik.

| Szabály | Szint | Mit talál meg |
|---|---|---|
| Duplikált azonosító | hiba | ugyanaz az azonosító egy dokumentum két sorában |
| Nyelvi pár | hiba | az angol és a magyar változatban eltérő azonosító, ellenőrzés vagy állapot |
| Hibás sor | hiba | a sor celláinak száma eltér a fejlécétől |
| Ismeretlen érték | hiba | az 1. pont értékein kívüli ellenőrzés vagy állapot |
| Ismeretlen hivatkozás | hiba | egy teszt olyan azonosítót nevez meg, amely egyik sorban sincs |
| Visszavontra hivatkozás | hiba | egy teszt visszavont követelményt nevez meg |
| Hiányzó teszt | hiba | tesztkapcsolatot igénylő sornak (2. pont) nincs ilyenje |
| Eltűnt azonosító | hiba | `--base <git ref>` mellett: a bázisdokumentum egy azonosítója hiányzik |
| Részleges teszt nélkül | figyelmeztetés | `test` ellenőrzésű 🟡 sor kapcsolat nélkül |
| Nincs ellenőrzés | figyelmeztetés | Ellenőrzés oszlop nélküli tábla sora (a roadmap 26. feladatáig) |

## 4. Parancsok

A szkript a `tools/check_requirements.py` lesz, csak standard libraryvel.

| Parancs | Eredmény |
|---|---|
| `python tools\check_requirements.py` | minden szabály, találatonként egy sor az azonosítóval és a fájllal |
| `... --base origin/main` | az azonosítókat az adott git refhez is hasonlítja |
| `... --next WEB` | egy prefix következő szabad azonosítója (a legnagyobb szám plusz egy) |
| `... --matrix` | követelmény, ellenőrzés, állapot és az azt megnevező tesztfájlok |
| `... --version` | a szkript verziója, amely egyezik a fenti tervverzióval |

A `tests/test_requirements.py` a többi unit teszttel együtt futtatja a szabályokat, így a meglévő CI job is futtatja.

Két branch kioszthatja ugyanazt a következő azonosítót. Ezt a duplikátum-szabály a branchek összeérésekor találja meg.

## 5. A dokumentumok állapota 2026-12-12-én

Egyszeri szkripttel számolva, az 1. pont olvasási szabályaival; a valódi szkript kissé eltérő számokat is adhat.

- 365 követelménysor; nincs duplikált azonosító.
- 285 sor `test` ellenőrzésű, közülük 242 ✅ vagy 🧪. Tesztkapcsolat nélkül: CR-04, WEB-33, WEB-64, WEB-71, WEB-152,
  WEB-153, WEB-158 és WEB-172.
- 47 sorhoz nincs Ellenőrzés oszlop.
- Egy hibás sor: a WEB-170 szövegében escape nélküli `|` van, ami elcsúsztatja a cellákat.

A unit teszt bekapcsolása előtt rendezni kell a hibás sort és a nyolc hiányzó kapcsolatot: teszt vagy azonosító
pótlásával, vagy az ellenőrzés indokolt módosításával.

## 6. A terv változásai

| Verzió | Dátum | Változás |
|---|---|---|
| 0.1 | 2026-12-12 | Első terv |

Egy szabály, érték vagy parancs változása itt és a szkriptben is emeli a verziót, ugyanabban a commitban.
