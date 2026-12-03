# Webes felület

[English](README.md)

Az lmstudio-tuner-bench webes felülete (roadmap E és F lépés; terv: [architektúra](../docs/architecture.hu.md), 11.
pont, követelmények: [követelmények](../docs/requirements.hu.md), 12. pont). Vékony réteg: a szerver minden útvonalat a
`bench` parancssor `--json` kapcsolós futtatásával szolgál ki, így a felület nem tud többet a parancssornál. Csak a
`127.0.0.1` címen figyel.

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

Fejlesztés közben a szerver a `--dev` kapcsolóval, és a Vite fejlesztői szerver a <http://127.0.0.1:5173> címen, amely
a `/api` kéréseket a szervernek adja tovább:

```powershell
web\.venv\Scripts\python -m web.server --dev
cd web\frontend; npm.cmd run dev
```

## Tesztek

```powershell
web\.venv\Scripts\python -m unittest discover -s web/tests -t .
cd web\frontend; npm.cmd run typecheck; npm.cmd test
```

A szervertesztek egy hamis parancssort (`web/tests/fake_bench.py`) használnak, amely a `web/fixtures/` mappa
dokumentumaiból válaszol; nem kell hozzájuk GPU és LM Studio.
