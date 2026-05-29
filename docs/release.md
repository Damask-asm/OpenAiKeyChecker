# Релизы и обновления

## Автосборка

GitHub Actions workflow `.github/workflows/release.yml` запускается при push тега вида `v*`.

```powershell
git tag v0.1.0
git push origin v0.1.0
```

Workflow выполняет:

- установку зависимостей;
- запуск `python -m unittest discover -s tests`;
- запуск `python -m compileall main.py openai_key_checker tests`;
- сборку `main.py` через PyInstaller в один оконный EXE;
- добавление `assets/app.ico` внутрь PyInstaller bundle;
- упаковку EXE в ZIP;
- загрузку ZIP в GitHub Release.

## Версия приложения

В исходном коде `openai_key_checker/version.py` содержит `APP_VERSION = "dev"`. Во время релизной сборки workflow заменяет значение на номер тега без префикса `v`.

## Проверка обновлений

Приложение проверяет `https://api.github.com/repos/Damask-asm/OpenAiKeyChecker/releases/latest`:

- автоматически при запуске;
- вручную через `Справка -> Проверить обновления...`.

Если найдена новая версия, приложение предлагает открыть страницу скачивания. EXE не заменяет себя автоматически.

## Иконка

Иконка приложения хранится в `assets/app.ico` и используется:

- в Tkinter-окне;
- в PyInstaller-сборке.
