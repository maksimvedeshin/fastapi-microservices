# FastAPI Microservices

Проект содержит два независимых сервиса на FastAPI:

- `todo_app` - CRUD-сервис для управления задачами.
- `shorturl_app` - сервис создания коротких ссылок и перенаправления.

## Локальный запуск

Установите зависимости для каждого сервиса:

```powershell
cd todo_app
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Для запуска второго сервиса откройте отдельный терминал:

```powershell
cd shorturl_app
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

Документация API:

- ToDo: http://localhost:8000/docs
- Short URL: http://localhost:8001/docs

## Запуск через Docker

Из корневой директории проекта создайте именованные тома:

```powershell
docker volume create todo_data
docker volume create shorturl_data
```

Соберите образы:

```powershell
docker build -t todo-service:latest ./todo_app
docker build -t shorturl-service:latest ./shorturl_app
```

Запустите контейнеры:

```powershell
docker run -d --name todo -p 8000:80 -v todo_data:/app/data todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data shorturl-service:latest
```

Документация API доступна по адресам:

- ToDo: http://localhost:8000/docs
- Short URL: http://localhost:8001/docs
