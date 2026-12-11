# ToDo и Short URL

Два отдельных сервиса FastAPI с хранением данных в SQLite.
Документация API: http://localhost:8000/docs и http://localhost:8001/docs.

## Локальный запуск

Python 3.13+. Команды из корня проекта:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r todo_app/requirements.txt -r shorturl_app/requirements.txt
python -m uvicorn main:app --app-dir todo_app --port 8000
```

Во втором терминале активируйте то же окружение и запустите второй сервис:

```bash
source .venv/bin/activate
python -m uvicorn main:app --app-dir shorturl_app --port 8001
```

## Docker

```bash
docker volume create todo_data
docker volume create shorturl_data
docker run -d --name todo-service -p 8000:80 -v todo_data:/app/data nikikikijki/todo-service:latest
docker run -d --name shorturl-service -p 8001:80 -v shorturl_data:/app/data nikikikijki/shorturl-service:latest
```

Для сборки образов из исходников:

```bash
docker build -t nikikikijki/todo-service:latest todo_app/
docker build -t nikikikijki/shorturl-service:latest shorturl_app/
```

Проверить API можно через `/docs`. Для проверки сохранения данных создайте
задачу и ссылку, выполните `docker restart todo-service shorturl-service`
и запросите их повторно.

## Базы данных

Базы и таблицы создаются автоматически при запуске. Локально это файлы
`data/todo.db` и `data/shorturl.db`, в контейнерах - `/app/data/todo.db`
и `/app/data/shorturl.db`. Именованные тома сохраняют их после перезапуска.
Файлы БД не входят в Git: они содержат данные, создаваемые при работе сервисов.

## Образы

- [ToDo](https://hub.docker.com/r/nikikikijki/todo-service)
- [Short URL](https://hub.docker.com/r/nikikikijki/shorturl-service)
