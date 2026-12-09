# Webes felület

[English](README.md)

Az lmstudio-tuner-bench webes felülete (roadmap E és F lépés; terv: [architektúra](../docs/architecture.hu.md), 11.
pont, követelmények: [követelmények](../docs/requirements.hu.md), 12. pont). Vékony réteg: a szerver minden útvonalat a
`bench` parancssor `--json` kapcsolós futtatásával szolgál ki, így a felület nem tud többet a parancssornál. Csak a
`127.0.0.1` címen figyel.

## Gyors kezdés

Kattints duplán a projektmappa `start_web.cmd` fájljára (kapcsolók: a `--yes` kérdés nélkül telepít, a `--lang hu`
magyar üzeneteket ad, `--no-browser`). Az indító

1. ellenőrzi a Pythont (3.15-tel tesztelve), a Node.js 24-es vagy újabb verzióját és az LM Studio `lms` parancsát, és
   ezek közül egyiket sem telepíti;
2. az első indításkor felsorolja, mit telepít, és rákérdez: a `web\.venv`-et a `web\server\requirements.txt`
   csomagjaival, és az `npm ci --ignore-scripts`-et a `harness` és a `web\frontend` mappában; újra csak akkor telepít,
   ha e rögzített fájlok valamelyike megváltozott;
3. buildeli a felületet, ha a `web\frontend\dist` hiányzik, vagy régebbi a forrásainál;
4. elindítja a szervert a <http://127.0.0.1:8770> címen, és megnyitja a böngészőt; ha a szerver már fut, csak a
   böngészőt nyitja meg.

Az ablak bezárása leállítja a szervert; mérés közben hagyd nyitva. Az alábbi lépések ugyanezt kézzel végzik el.

## Telepítés

A függőségek verziója rögzített; a telepítést te végzed.

Szerver (Python, saját virtuális környezetben; a core-nak egyik csomag sem kell):

```powershell
python -m venv web\.venv
web\.venv\Scripts\python -m pip install -r web\server\requirements.txt
```

Felület (Node.js 24 vagy újabb, telepítőszkriptek nélkül):

```powershell
cd web\frontend
npm.cmd ci --ignore-scripts
```

## Futtatás

A buildelt felület és a szerver a <http://127.0.0.1:8770> címen:

```powershell
cd web\frontend; npm.cmd run build; cd ..\..
web\.venv\Scripts\python -m web.server
```

A konzol nem mutat sort kérésenként (az `--access-log` bekapcsolja): amíg egy Windows-konzolablakban szöveg van
kijelölve, minden kiírás vár, így kérésenkénti sorokkal egy ablakba kattintás megállítaná a szervert. Ha az ablak címe
„Kijelölés” szóval kezdődik, nyomj Esc-et.

Fejlesztés közben a szerver a `--dev` kapcsolóval, és a Vite fejlesztői szerver a <http://127.0.0.1:5173> címen, amely
a `/api` kéréseket a szervernek adja tovább:

```powershell
web\.venv\Scripts\python -m web.server --dev
cd web\frontend; npm.cmd run dev
```

Egy worktree szervere egy másik checkout futásait is mutathatja: a `BENCH_WEB_CLI` JSON-listaként adja meg annak
parancssorát, a `BENCH_WEB_STATE` pedig a `state` mappáját, ahonnan a naplókat olvassa. A kettőnek ugyanahhoz a
checkouthoz kell tartoznia.

## Tesztek

```powershell
web\.venv\Scripts\python -m unittest discover -s web/tests -t .
cd web\frontend; npm.cmd run typecheck; npm.cmd test
```

A végponttól végpontig tartó tesztek böngészőben nyitják meg a megépített felületet, a szerverrel a 8771-es porton és
a hamis parancssorral (`docs/testing.hu.md`, 4.7 pont). Playwright-verziónként egyszer kell hozzájuk a Playwrighttal
rögzített Chromium, a második böngészőhöz pedig a Google Chrome; mérés közben nem futnak:

```powershell
cd web\frontend; npx.cmd playwright install chromium
npm.cmd run e2e
```

Az útvonaltábla vagy a `bench` parancsainak változása után írd újra a felületi lefedettséget
(`docs/interface_coverage.hu.md`, WEB-55); egy teszt elbukik, amíg elavult, vagy amíg egy opció nincs besorolva a
`web/coverage.py` fájlban (WEB-56):

```powershell
python -m web.coverage
```

A szervertesztek egy hamis parancssort (`web/tests/fake_bench.py`) használnak, amely a `web/fixtures/` mappa
dokumentumaiból válaszol; nem kell hozzájuk GPU és LM Studio.
