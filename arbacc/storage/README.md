# Хранение результатов

save.py координирует запись, manifest.py описывает состав результата. jsonl.py и parquet.py сохраняют историю, export.py отвечает за экспорт. Для высокой точности проверяйте представление значений и шаг сохранения в tests/test_storage_precision.py и tests/test_storage_stride.py.
