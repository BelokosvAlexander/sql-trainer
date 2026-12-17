# Запуск и публикация SQL BOOTCAMP

Проект: учебный Flask 3.1 + SQLite. Ниже `USERNAME` — имя пользователя PythonAnywhere, а `<URL-репозитория>` — адрес вашего репозитория на GitHub. Угловые скобки в команды не копируйте.

## 1. Как поделиться с напарником

**После публикации** достаточно отправить обычную ссылку на сайт, например `https://USERNAME.pythonanywhere.com/` — с фактическим именем вашего аккаунта. Напарнику нужен только браузер; устанавливать Python, Flask или Node.js не требуется. Такая ссылка появится и будет работать только после успешного развёртывания.

**До публикации** отправьте ссылку на GitHub-репозиторий. Напарник сможет запустить проект локально.

## 2. Локальный запуск из GitHub

Сначала установите Git и Python 3.12, затем выполните:

```bash
git clone <URL-репозитория> sql-trainer
cd sql-trainer
```

### Windows

Команды ниже — для `cmd.exe` или PowerShell:

```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py --host 127.0.0.1 --port 7100
```

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py --host 127.0.0.1 --port 7100
```

Откройте `http://127.0.0.1:7100/`. Для остановки нажмите `Ctrl+C`.

Не включайте `TRUST_PROXY_HEADERS` вручную при локальном запуске: его устанавливает только корневой `wsgi.py` для production-запуска за прокси PythonAnywhere.

## 3. Развёртывание на PythonAnywhere Beginner

### 3.1. Подготовьте GitHub

Убедитесь, что в репозитории есть `requirements.txt`, `run.py`, `wsgi.py`, код приложения и `data/chinook.db`. Каталог `.venv/` и содержимое `instance/` не должны попадать в Git: они уже перечислены в `.gitignore`.

Если проект ещё не опубликован, создайте пустой репозиторий на GitHub без README и выполните в корне проекта:

```bash
git init
git add .
git commit -m "Initial SQL trainer"
git branch -M main
git remote add origin <URL-репозитория>
git push -u origin main
```

Перед коммитом проверьте `git status`: в списке не должно быть `.venv/`, `instance/app.db`, `instance/secret_key` или других секретов.

### 3.2. Создайте Web App

1. Войдите в PythonAnywhere и откройте вкладку **Web**.
2. Нажмите **Add a new web app**.
3. Выберите **Manual configuration**, затем **Python 3.12**.
4. Откройте **Bash console** и склонируйте проект:

```bash
git clone <URL-репозитория> /home/USERNAME/sql-trainer
cd /home/USERNAME/sql-trainer
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Node.js и npm на PythonAnywhere не нужны: проект запускается как Flask-приложение, отдельной сборки frontend нет.

5. На вкладке **Web** в поле **Virtualenv** укажите:

```text
/home/USERNAME/sql-trainer/.venv
```

### 3.3. Настройте WSGI и секреты

Сгенерируйте отдельный постоянный `SECRET_KEY` в Bash console:

```bash
/home/USERNAME/sql-trainer/.venv/bin/python -c "import secrets; print(secrets.token_hex(32))"
```

Сохраните вывод в своём менеджере паролей. На вкладке **Web** откройте служебный **WSGI configuration file** и замените его содержимое на следующее, подставив имя аккаунта и сгенерированный ключ:

```python
import os
import sys

project_home = "/home/USERNAME/sql-trainer"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ["SECRET_KEY"] = "ВСТАВЬТЕ_СГЕНЕРИРОВАННЫЙ_КЛЮЧ"
os.environ["TRUSTED_HOSTS"] = "USERNAME.pythonanywhere.com"

from wsgi import application
```

Строки `os.environ` должны находиться **до** `from wsgi import application`. Явный `sys.path` здесь является страховкой: наш `wsgi.py` сам добавляет свой каталог в `sys.path`. Он также устанавливает `APP_ENV=production` и `TRUST_PROXY_HEADERS=true`, поэтому повторно задавать их в WSGI-файле не нужно.

В `TRUSTED_HOSTS` указываются только имена хостов через запятую, без `https://` и путей. Для Beginner достаточно `USERNAME.pythonanywhere.com`.

Не вносите реальный `SECRET_KEY` в репозиторий. Если ключ не задан, приложение создаёт постоянный `instance/secret_key`, но явная переменная окружения надёжнее при обслуживании и переносе.

### 3.4. Static files и запуск

В разделе **Static files** добавьте соответствие:

| URL | Directory |
|---|---|
| `/static/` | `/home/USERNAME/sql-trainer/app/static` |

Нажмите зелёную кнопку **Reload** на вкладке **Web**, затем откройте HTTPS-адрес приложения. В production приложение принудительно использует HTTPS, выставляет защищённые session-cookie и добавляет HSTS на HTTPS-ответах.

## 4. Обновление уже развёрнутого сайта

В Bash console PythonAnywhere:

```bash
cd /home/USERNAME/sql-trainer
git pull && .venv/bin/pip install -r requirements.txt
```

После успешного выполнения команд откройте **Web → Reload**. Без Reload работающий процесс может продолжить использовать старый код.

### 4.1. Автообновление после каждого push (настраивается один раз)

После настройки любой push в `main` сам обновляет сайт: GitHub отправляет подписанный запрос на `/deploy/github`, сервер делает `git pull --ff-only`, при изменении `requirements.txt` ставит зависимости и обновляет дату WSGI-файла — это то же самое, что **Reload**. Делать это должен владелец аккаунта PythonAnywhere и репозитория.

1. Сначала обычным способом (раздел 4) обновите сайт до версии, в которой есть автообновление.
2. В Bash console сгенерируйте секрет:

   ```bash
   /home/USERNAME/sql-trainer/.venv/bin/python -c "import secrets; print(secrets.token_hex(32))"
   ```

3. В **WSGI configuration file** (вкладка **Web**) добавьте строку рядом с остальными `os.environ`, до `from wsgi import application`, и нажмите **Reload**:

   ```python
   os.environ["DEPLOY_WEBHOOK_SECRET"] = "ВСТАВЬТЕ_СЕКРЕТ"
   ```

4. На GitHub: репозиторий → **Settings → Webhooks → Add webhook**:

   | Поле | Значение |
   |---|---|
   | Payload URL | `https://USERNAME.pythonanywhere.com/deploy/github` |
   | Content type | `application/json` |
   | Secret | тот же секрет, что в WSGI-файле |
   | Which events | **Just the push event** |
   | Active | включено |

5. После сохранения GitHub сразу шлёт тестовый `ping`. В **Recent Deliveries** у него должен быть ответ **200** с текстом `pong: webhook настроен верно.`

Готово. Результат каждого обновления виден в **Recent Deliveries** (ответ сервера с выводом `git pull`) и в файле `instance/deploy.log` на сервере.

- Без `DEPLOY_WEBHOOK_SECRET` адрес `/deploy/github` отвечает 404 — автообновление выключено.
- Запросы без верной подписи отклоняются (403), обрабатывается только push в `main` (другая ветка — `DEPLOY_BRANCH`).
- Если на сервере кто-то правил файлы вручную и `git pull` не проходит, сайт не трогается, а GitHub покажет ответ 500 с текстом ошибки — тогда обновите вручную по разделу 4.
- WSGI-файл по умолчанию `/var/www/<домен с _ вместо точек>_wsgi.py`; другой путь задаётся `DEPLOY_WSGI_FILE`.
- Секрет не публикуйте и не коммитьте; при утечке сгенерируйте новый и замените в обоих местах.

## 5. Резервные копии

Перед обновлениями и изменением данных сохраняйте из каталога `/home/USERNAME/sql-trainer/instance/`:

- `app.db` — рабочая SQLite-база с данными приложения;
- `secret_key` — резервный файл ключа, если он используется; также отдельно храните заданный в WSGI `SECRET_KEY`.

Файлы можно скачать через вкладку **Files**. Храните копии вне репозитория и вне общедоступных каталогов. Не коммитьте `instance/*`, базы с пользовательскими данными и секретные ключи. Каталог `data/chinook.db` — исходная учебная база проекта, он не заменяет резервную копию `instance/app.db`.

## 6. Ограничения бесплатного Beginner

Учитывайте лимиты бесплатного аккаунта: одно web app, один worker, 512 MiB дискового пространства и 100 CPU-секунд в сутки. Бесплатное web app имеет ежемесячный срок действия: его нужно продлевать через PythonAnywhere, иначе публикация будет отключена.

SQLite подходит для этого учебного проекта при низкой нагрузке и небольшом числе одновременных пользователей. Один worker и ограничения бесплатного тарифа не позволяют рассматривать это развёртывание как массовый публичный SQL-сервис. Для роста нагрузки потребуются отдельная оценка конкурентных записей SQLite, резервного копирования и перехода на серверную СУБД.

## 7. Проверка после Reload

Проверяйте сайт по `https://USERNAME.pythonanywhere.com/`:

1. Главная страница открывается без ошибки, статические файлы загружаются.
2. Список заданий и страница отдельного задания открываются.
3. **Run** выполняет безопасный тестовый SQL-запрос и возвращает результат.
4. **Check** проверяет решение и показывает ожидаемый отклик.
5. История содержит выполненную попытку; после повторного **Reload** и обновления страницы данные истории сохраняются.
6. HTTP-запрос перенаправляется на HTTPS, браузер не показывает ошибку сертификата или небезопасного соединения.

Если главная страница не открывается, сначала посмотрите **Error log** на вкладке **Web**, затем проверьте пути Virtualenv и Static files, `TRUSTED_HOSTS` и наличие всех переменных окружения до импорта `application`.


## Обновление до версии с учётными записями

```bash
cd /home/USERNAME/sql-trainer
git pull
```

Затем **Reload** на вкладке **Web**. Служебная база обновится автоматически, история попыток сохранится.

Сразу после этого зарегистрируйтесь на сайте: первый зарегистрированный пользователь получает права администратора. Дополнительных администраторов можно указать в WSGI-файле до строки `from app import create_app`:

```python
os.environ["ADMIN_EMAILS"] = "first@mail.ru,second@mail.ru"
```
