# Архитектура проекта

## Точка входа

- `main.py` вызывает `openai_key_checker.app.main()`.
- `openai_key_checker/app.py` содержит контроллер `KeyCheckerApp`, который связывает UI, SQLite-хранилище, HTTP-клиент и фоновый сканер.

## Основные модули

- `openai_key_checker/storage.py` отвечает за SQLite, таблицы `keys` и `settings`, шифрование записей, сохранение результатов проверки и очистку данных.
- `openai_key_checker/openai_client.py` выполняет HTTP GET на настроенный API URL с заголовком `Authorization: Bearer ...` и сохраненным таймаутом.
- `openai_key_checker/scanner.py` запускает многопоточную очередь проверки и сообщает прогресс.
- `openai_key_checker/key_generator.py` генерирует тестовые строки старого и нового формата.
- `openai_key_checker/update_checker.py` проверяет последнюю версию через GitHub Releases API.
- `openai_key_checker/crypto.py` содержит создание Fernet-ключа из мастер-пароля, SHA-256 хэш ключа и маскирование ключа.
- `openai_key_checker/models.py` содержит dataclass-модели `KeyRecord` и `CheckResult`.

## UI-модули

- `openai_key_checker/ui/main_view.py` строит основное окно, таблицу, меню, статистику и кнопки.
- `openai_key_checker/ui/settings_dialog.py` содержит окно настроек URL, количества потоков и таймаута.
- `openai_key_checker/ui/generator_window.py` содержит мастер генерации тестовых строк.
- `openai_key_checker/ui/dialogs.py` содержит диалоги для неверного мастер-пароля и удаления базы.
- `openai_key_checker/ui/theme.py` содержит цвета и ttk-стили.

## Поток проверки

1. Пользователь запускает проверку из UI.
2. `KeyCheckerApp.start_scan()` читает сохраненные настройки.
3. `KeyScanner.start()` ставит ключи в очередь и запускает worker-потоки.
4. Worker вызывает `OpenAIKeyClient.check_key()`.
5. Результат сохраняется через `KeyStorage.save_result()`.
6. UI обновляет таблицу, статистику и progressbar.

Если во время активной проверки мастер генерации добавляет новые ключи, `KeyCheckerApp.add_keys_to_running_scan()` сохраняет новые записи в SQLite и вызывает `KeyScanner.add_keys()`. Сканер увеличивает общий размер текущей задачи и докладывает ключи в уже работающую очередь.
