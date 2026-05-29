# Тестирование

Тесты используют стандартный `unittest` и не требуют реальных сетевых запросов.

## Запуск всех тестов

```powershell
python -m unittest discover -s tests
```

## Дополнительная проверка импорта и синтаксиса

```powershell
python -m compileall main.py openai_key_checker tests
python -c "import openai_key_checker.app; print('import ok')"
```

## Что покрыто

- `tests/test_key_generator.py` проверяет формат и количество сгенерированных тестовых строк.
- `tests/test_storage.py` проверяет SQLite-хранилище, дедупликацию, сохранение результатов, настройки и очистку.
- `tests/test_openai_client.py` проверяет HTTP-клиент через mock `requests.get`.
- `tests/test_update_checker.py` проверяет сравнение версий и обработку GitHub Releases API.

## Дисклеймер

Даже при наличии тестов программа остается учебным инструментом. Автор не несет ответственности за использование программы.
