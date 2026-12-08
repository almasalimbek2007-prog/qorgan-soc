FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home --uid 10001 qorgan && chown -R qorgan /app
USER qorgan

EXPOSE 8000
# Apply migrations, then start the API
# Trust X-Forwarded-For only from the Docker network (nginx); see FORWARDED_ALLOW_IPS in .env.example
ENV FORWARDED_ALLOW_IPS=172.16.0.0/12
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
