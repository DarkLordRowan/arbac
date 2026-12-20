# Серии экспериментов

runner.py принимает конфигурацию ARBAC, storage.py записывает Parquet. metrics.py вычисляет показатели, analysis.py обрабатывает уже готовые данные. profiling.py, verify.py и audit.py отвечают за воспроизводимость и контроль операций.

```sh
python -m arbac_research run examples/research_smoke.json --output out/smoke --workers 1
python -m arbac_research gui
```

Для самостоятельного окна gui нужен Tk из комплекта Python.
