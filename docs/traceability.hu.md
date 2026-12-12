# Követelmény-traceability ellenőrzés

[English](traceability.md)

Annak a szkriptnek a terve, amely a [követelményeket](requirements.hu.md) és a tesztekhez vezető kapcsolataikat
ellenőrzi (roadmap 25. feladat). A szkript követelményei a követelmények 14. pontjában a TR-01 – TR-12.

**Tervverzió:** 0.5 (2026-12-12). **Állapot:** elkészült: `tools/check_requirements.py`.

## 1. Mit ellenőriz

Az egyetlen forrás a követelménydokumentum marad. Nincs adatbázis és nincs második lista: a szkript a
`docs/requirements.md` és a `docs/requirements.hu.md` tábláit, valamint a tesztfájlokat olvassa, és nem ír beléjük.

| Adat | Hol van | Értékek |
|---|---|---|
| Azonosító | ID vagy Azonosító oszlop | prefix és szám, például WEB-12; soha nem használható újra |
| Életciklus | a követelmény szövegének eleje | él (nincs jelölés) vagy visszavont ("Visszavonva <dátum>", az angolban "Withdrawn on <date>: <reason>") |
| Ellenőrzés | Ellenőrzés oszlop | `test`, `live`, `review`, `measurement`, a magyar dokumentumban is ezek; több érték vesszővel |
| Megvalósítás | Állapot oszlop | ✅ 🧪 🟡 ⚪ —, a követelmények szerinti jelentéssel |
| Tesztkapcsolat | egy tesztfájl megnevezi az azonosítót | egy azonosító, tartomány, például "WEB-54 to WEB-56", vagy tesztnév, például `test_web_64_...` |

Sort soha nem törlünk. A már nem szükséges követelmény visszavont lesz, és megtartja az azonosítóját.

Tesztfájlnak a `tests/` és a `web/tests/` Python fájljai, valamint a `web/frontend/` és a `harness/` alatti `*.test.*`, `*.spec.*` és
`e2e/` fájlok számítanak. A forrásfájlban lévő említés nem számít. Csak a követelményekben használt prefixeket
olvassa, így a "SHA-256" nem hivatkozás, az elgépelt prefixet viszont nem veszi észre. A tartomány lefedi a benne lévő
számokat; hivatkozásként csak a két végét ellenőrzi.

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

A szkript a `tools/check_requirements.py`, csak standard libraryvel.

| Parancs | Eredmény |
|---|---|
| `python tools\check_requirements.py` | minden szabály, találatonként egy sor az azonosítóval és a fájllal |
| `... --base origin/main` | az azonosítókat az adott git refhez is hasonlítja |
| `... --next WEB` | egy prefix következő szabad azonosítója (a legnagyobb szám plusz egy) |
| `... --matrix` | követelmény, ellenőrzés, állapot és az azt megnevező tesztfájlok |
| `... --version` | a szkript verziója, amely egyezik a fenti tervverzióval |

A `tests/test_requirements.py` a többi unit teszttel együtt futtatja a szabályokat, így a meglévő CI job is futtatja.

Két branch kioszthatja ugyanazt a következő azonosítót. Ezt a duplikátum-szabály a branchek összeérésekor találja meg.

## 5. Mikor kell futtatni

| Mikor | Mit |
|---|---|
| Új követelmény felvétele előtt | `--next <PREFIX>`; azonosítót nem kézzel választunk |
| Követelmény vagy tesztben lévő azonosító módosítása után, a commit előtt | az alap futtatás, hiba nélkül |
| Sorok mozgatása vagy a követelménytáblák átrendezése után, a merge előtt | `--base origin/main` |
| Feladat lezárásakor | `--matrix`: a feladat tesztet igénylő követelményeit megnevezi-e teszt |
| Követelmény elhagyásakor | "Visszavonva <dátum>: <indok>" jelölés; a sort nem töröljük |

Az alap ellenőrzést a unit tesztek futtatják, így a CI is. A `--base` módot egyik sem: az eltűnt azonosító csak a parancs
kézi futtatásakor derül ki.

## 6. Első futás, 2026-12-12

A szkript első futása ezeket találta, és ugyanez a változtatás javította őket:

- WEB-170: egy escape nélküli `|` elcsúsztatta a sor celláit (escape-elve);
- egy tesztkomment a visszavont WEB-95-öt nevezte meg (átfogalmazva);
- WEB-33, WEB-152 és WEB-153: lefedte őket egy teszt, amely nem nevezte meg őket (azonosító pótolva);
- CR-04: `test` ellenőrzés automatikus teszt nélkül (`review`-ra módosítva).

Hiba nem maradt. Az Ellenőrzés oszlop nélküli sorok a roadmap 26. feladatáig figyelmeztetések maradnak.

## 7. A terv változásai

| Verzió | Dátum | Változás |
|---|---|---|
| 0.1 | 2026-12-12 | Első terv |
| 0.2 | 2026-12-12 | A tesztnév is kapcsolat; a magyar `átnézés` a `review`; a prefixek és tartományok olvasása |
| 0.3 | 2026-12-12 | Mikor kell futtatni az ellenőrzést |
| 0.4 | 2026-12-12 | A harness tesztjeit is olvassa |
| 0.5 | 2026-12-12 | Az ellenőrzés értékei mindkét nyelven angolok |

Egy szabály, érték vagy parancs változása itt és a szkriptben is emeli a verziót, ugyanabban a commitban.
