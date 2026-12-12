# Аналитический отчёт по домашнему заданию № 6

## 0. Что исправил, чтобы проект запустился

- **`src/ru/hse/client/AccountManager.py`, метод `call_register()`.** Добавил четыре пробела перед объявлением метода. Из-за пропущенного отступа он оказался за пределами класса, и pytest останавливался при сборе тестов с `IndentationError`.
- **`src/ru/hse/Account.py`, метод `__init__()`.** Добавил `import random`. После исправления отступа тесты дошли до создания аккаунта, где `random.Random()` вызывал `NameError`. Позже, на этапе Bandit, убрал неиспользуемый блок генерации и этот импорт.
- **Сессия `0` при запуске на чистой базе.** Java-сервер выдал первой учётной записи номер сессии `0`. В `src/ru/hse/client/AccountManager.py` в методе `call_register()` заменил `if answer and isinstance(answer, int)` на `if isinstance(answer, int)`, чтобы регистрация возвращала аккаунт с таким номером. В `call_logout()` поменял `if not session` на `if session is None`, чтобы клиент мог завершить и нулевую сессию. В `tests/ru/hse/client/TestServerClientSystem.py` в тестах `test_client_register_success()` и `test_client_login_success()` заменил `assert account.active_session` на `assert account.active_session is not None`. До этих правок проверки на истинность отклоняли `0`, и последний прогон падал с `AssertionError: assert 0` (`1 failed, 70 passed`). После всех исправлений первый прогон на новой пустой базе показал `71 passed`.

## 1. Black

**До:** 13 файлов требовали форматирования. **После:** при повторной проверке `--check --diff` изменений не потребовалось.

- **`src/ru/hse/client/AccountManager.py`, `Client.py`, `ApiClient.py`.** Black оформил длинную сигнатуру конструктора и вызовы `OperationException`, списки кодов ответа и словари для HTTP-запросов.
- **`src/ru/hse/OperationResponse.py`, `Account.py`, `IAccountDataSource.py`, `IAuthorizationSource.py`, `OperationException.py`.** Black привёл в порядок оформление срезов, кавычек, пробелов и концов файлов.
- **`tests/ru/hse/client/`.** Black оформил комментарии `# arrange`, `# act`, `# assert` и переносы длинных выражений в пяти файлах: `TestServerClientSystem.py`, `TestServerlessAccountManagerAuth.py`, `TestServerlessAccountModuleData.py`, `TestServerlessClientIntegrationAuth.py` и `TestServerlessClientIntegrationData.py`.

## 2. Flake8

**До:** 52 замечания. **После:** 0.

- **`src/ru/hse/Account.py`.** Убрал неиспользуемый импорт `string`.
- **`src/ru/hse/OperationResponse.py`.** Убрал неиспользуемые импорты `Optional`, `Union`, `javaobj` и `JavaInt`. В `from_string()` вынес вычисление начала среза в `start` и сохранил тело ответа в `payload`. Срезы вида `string[start:]` проходят и Black, и Flake8.
- **`src/ru/hse/client/AccountManager.py`.** Убрал неиспользуемые импорты `atexit`, `threading`, `collections` и `Dict`. Из двух строк `from threading import Lock` оставил одну.
- **`src/ru/hse/client/ApiClient.py`.** Убрал импорты `closing` и `urlencode`. В `withdraw()` удалил блок `if timeout == -999` с `time.sleep("5")`. Необъявленная переменная могла вызвать ошибку даже после успешного запроса.
- **`.flake8` в корне проекта.** Поставил `max-line-length = 90`, чтобы принимать строки, полученные после форматирования Black. Проверка `E501` продолжает отмечать строки длиннее 90 символов. Правило `CCR001` запускал отдельной проверкой с порогом 7.

## 3. Когнитивная сложность

**До:** `withdraw()` — 11, `deposit()` — 8, `get_balance()` — 9, `from_string()` — 8. **После:** все методы уложились в порог 7.

Фактический вывод до рефакторинга сохранён в [complexity-before.txt](complexity-before.txt).
Лог повторно получен 12 декабря 2026 года на исходниках из `Task 6.zip` в отдельной
временной папке. Перед запуском исправлен только синтаксический отступ объявления
`AccountManager.call_register()`, описанный в разделе 0; тела проверяемых методов
не менялись. Команда и результат:

```bash
python -m flake8 src --select=CCR001 --max-cognitive-complexity=7
```

Код завершения до исправлений — `1`, четыре замечания `CCR001`. После рефакторинга
та же команда на текущем `src` завершается с кодом `0`; вывод публикуется в разделе
«3. Когнитивная сложность» CI-artifact `static-analysis-report`.
Сложность `withdraw()` стала равна 5, `deposit()` — 2, `get_balance()` — 3,
общего `return_response()` — 4, `from_string()` — 7. Восстановленные исходники
использованы только для получения лога «до» и не заменяют итоговую реализацию.

- **`src/ru/hse/Account.py`, методы `withdraw()`, `deposit()` и `get_balance()`.** Заменил повторяющуюся обработку ответов вызовом общего метода `return_response()`. В словаре `error_responses` оставил общие ошибки `CONNECTION_ERROR` и `NOT_LOGGED`. Чтобы сохранить исходное поведение, `NO_MONEY` обрабатывается только в `withdraw()`, а `INCORRECT_SESSION` — только в `withdraw()` и `get_balance()`. В остальных операциях эти ответы оборачиваются в `INCORRECT_RESPONSE`. Параметризованный `test_unsupported_response` проверяет три таких случая: до исправления все три падали, после проходят.
- **`src/ru/hse/OperationResponse.py`, метод `from_string()`.** Удалил недостижимый блок `elif False: return 42`.

## 4. Pyrefly

**До:** 16 ошибок и 1 предупреждение. **После:** `0 errors` с исходным `pyrefly.toml`.

- **`src/ru/hse/Account.py`.** Уточнил тип поля `active_session` и результата `get_active_session()` как `int | None`. Для `_private_key` указал `list[str | None]`, потому что список сначала содержал `None`, а потом туда записывались строки. На этапе Bandit этот список убрал целиком.
- **`src/ru/hse/OperationResponse.py`.** Заменил начальные значения `None` у `CONNECTION_ERROR_RESPONSE`, `INCORRECT_SESSION_RESPONSE` и `NOT_LOGGED_RESPONSE` на аннотации `ClassVar["OperationResponse"]`. Готовые объекты по-прежнему создаются внизу файла. В `__str__()` исправил `return sb()` на возврат строки. Удалил неиспользуемый `helper_function()` с недостижимым `print`.
- **`src/ru/hse/client/AccountManager.py`.** В `register()` и `login()` проверил, что `hashed` содержит строку перед передачей пароля дальше. В `register()`, `login()` и `logout()` исправил создание исключения: теперь `OperationException` получает один объект `OperationResponse`. В `call_logout()` сохранил номер сессии в переменную перед проверкой и вызовом сервера. Для `get_exceptions()` указал `list[OperationException]` вместо `Collection[OperationException]`, потому что в `Client.py` результат используется в срезах `[size:]`.
- **`src/ru/hse/client/ApiClient.py`, метод `deposit()`.** Переименовал параметр `amount` в `balance`, как в `IAccountDataSource.py`. Ключ `"amount"` в JSON сохранил. Для предупреждения на импорте `requests` установил пакет аннотаций `types-requests`.

## 5. Vulture

**До:** 23 замечания в `src`. **После:** код возврата 0.

- **`src/ru/hse/client/ApiClient.py` и `src/ru/hse/IAuthorizationSource.py`.** Удалил методы `ping_server()` и `ping()` из клиента, а также объявление `ping()` из интерфейса. Вместе с ними ушли неиспользуемые `retry_count` и импорт `subprocess` в клиенте.
- **`src/ru/hse/client/Client.py`.** Удалил `get_account_manager()`, потому что вызовов в проекте и тестах нет. Сам класс `Client` добавил в `vulture_whitelist.py`. Он используется в тестах, а основная проверка охватывает `src`.
- **`src/ru/hse/OperationResponse.py`.** Удалил объявления и присваивания восьми готовых объектов: `ACCOUNT_MANAGER_RESPONSE`, `NO_USER_INCORRECT_PASSWORD_RESPONSE`, `UNDEFINED_ERROR_RESPONSE`, `SUCCEED_RESPONSE`, `NO_MONEY_RESPONSE`, `ENCODING_ERROR_RESPONSE`, `ALREADY_INITIATED_RESPONSE` и `NULL_ARGUMENT_EXCEPTION`. Числовые коды ответов сохранил.

## 6. Bandit

**До:** 13 замечаний в `src` (1 высокого, 6 среднего и 6 низкого уровня). **После:** `No issues identified`, код возврата 0, одно обоснованное исключение.

- **`src/ru/hse/client/ApiClient.py`.** В `withdraw()`, `deposit()`, `get_balance()`, `register()`, `login()` и `logout()` добавил к `requests.post()` параметр `timeout=10`. В `deposit()` убрал `verify=False`, чтобы HTTPS-сертификаты снова проверялись.
- **`src/ru/hse/client/AccountManager.py`.** В `get_encoded_password()` заменил значение по умолчанию `""` на `None`. В `call_register()`, `call_login()` и `call_logout()` заменил `assert` проверкой с `RuntimeError`, которая работает и при запуске Python в режиме оптимизации.
- **`src/ru/hse/Account.py`, метод `__init__()`.** Удалил поле `_private_key`, блок с `random.Random()` и импорт `random`. Результат генерации нигде не использовался.
- **`src/ru/hse/OperationResponse.py`.** Оставил `# nosec B403` только на импорте `pickle`. В `_response_to_string()` используется `pickle.dumps()` для сохранения прежнего формата записи. Входящие данные в проекте через `pickle` не читаются.

## 7. Дополнительная проверка тестов

- **Vulture: 117 → 85 замечаний.** В `TestServerlessAccountManagerAuth.py`, `TestServerlessClientIntegrationAuth.py` и `TestServerlessClientIntegrationData.py` убрал неиспользуемые переменные `encoded_password` и `encodedIncorrect`. В первом файле также удалил `manager = None`. В `TestServerlessClientIntegrationAuth.py`, в тесте `test_client_logout_not_logged_local()`, убрал присваивание `activeSession` и ставшие лишними `session_id` и `correct_password`. В двух интеграционных файлах убрал импорт `AccountManager`, который использовался только для этих вычислений.
- **Почему оставил замечания Vulture.** `return_value` и `side_effect` используются библиотекой моков для возврата заданных ответов. Фикстуру `server_for_tests` в `TestServerClientSystem.py` автоматически вызывает pytest через `autouse=True`.
- **Bandit: 181 → 178 замечаний.** В `TestServerClientSystem.py`, в фикстуре `server_for_tests`, заменил короткую команду Java на абсолютный путь и перенёс остановку процесса в `finally` с явной обработкой таймаута. В двух системных тестах заменил `randint()` на суффикс UUID, чтобы реже повторялись имена учётных записей.
- **Почему оставил замечания Bandit.** `B101` относится к проверкам `assert`, `B105` — к вымышленным паролям, а `B404` и `B603` — к запуску комплектного Java-сервера в `TestServerClientSystem.py`. Для запуска передаю список аргументов в `Popen` без оболочки.

Новый `test_unsupported_response` добавляет одну настройку `return_value` и два
`assert`: это ещё одно ложное срабатывание Vulture и два `B101` Bandit, учтённые
в итоговых числах и сохранённых логах.

После правок все шесть локальных проверок завершились успешно; полный pytest
с Java-сервером показал `74 passed`.

### Автоматизация дополнительного анализа

Vulture проверяет исходники и тесты одной командой:

```bash
python -m vulture src tests vulture_whitelist.py
```

В существующий whitelist добавлены `Mock.return_value`, `Mock.side_effect` и
`TestServerClientSystem.server_for_tests`: это динамические атрибуты моков и
автоматически вызываемая pytest-фикстура, разобранные выше.

Bandit запускается напрямую в workflow:

```bash
python -m bandit -r src
python -m bandit -r tests -s B101,B105,B404,B603
```

Исключения действуют только для `tests`: `B101` — проверки pytest через assert,
`B105` — вымышленные тестовые пароли, `B404`/`B603` — импорт subprocess и запуск
комплектного Java-сервера списком аргументов без shell. Для `src` все правила
сохранены. Эти исключения не распространяются на другие категории замечаний;
при добавлении новых тестов с subprocess или паролями их нужно пересмотреть.
Полные результаты анализа тестов без исключений сохранены в
[vulture-with-tests.txt](vulture-with-tests.txt) и [bandit-tests.txt](bandit-tests.txt).

Команды CI завершаются с кодом `0` после применения описанных исключений.
Их вывод входит в Markdown-отчёт, Summary и artifact; дополнительных скриптов
и сравнения с эталонными логами нет.

Для сдачи ссылка на публичный репозиторий также сохранена в
[GitHubURL.txt](GitHubURL.txt).
