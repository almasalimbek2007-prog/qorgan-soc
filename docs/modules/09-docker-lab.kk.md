# Модуль 9: Docker Compose және оқшауланған шабуыл зертханасы

## 1. Не жасалды?
Толық стек (PostgreSQL, backend, nginx+frontend), `lab` профилі (осал SSH нысана + шабуыл симуляторы),
`wazuh` профилі және GitHub Actions CI.

## 2. Код қалай жұмыс істейді?
- **Желілер:** `soc` (қосымша, DB сыртқа ашылмайды), `ingest` (лог жіберу), `lab_net` (`internal: true` —
  интернетсіз, SOC-қа жолсыз). Порттар тек `127.0.0.1`-ге байланған.
- Backend контейнері root емес пайдаланушымен іске қосылады, іске қосылғанда `alembic upgrade head` орындайды.
- nginx `X-Forwarded-For`-ды өзі қояды (клиент жіберген жалған мәнді қайта жазады), uvicorn оған тек Docker
  желісінен сенеді — шабуылдаушы өз IP-ін жасыра алмайды.
- **Симулятор қорғаныстары:** мақсат тек `lab-target`, IP тек `172.31.250.0/24` ішінде, әрекеттер саны мен
  жылдамдығы шектелген. Басқа хостқа шабуыл жасау мүмкін емес.
- `lab-target` sshd логын коллектор арқылы QORǴAN-ға жібереді → нақты уақытта алерт.

## 3. Файлдар
`docker-compose.yml`, `backend/Dockerfile`, `frontend/{Dockerfile,nginx.conf}`, `lab/target/*`, `lab/attacker/*`,
`lab/wazuh/*`, `.github/workflows/ci.yml`, `.env.example`

## 4. Іске қосу және тексеру
```bash
cp .env.example .env    # барлық құпияны өзгерту
docker compose up --build -d
docker compose --profile lab up --build -d
docker compose --profile lab run --rm lab-attacker compromise
```
*Тексеру күйі:* db/backend/frontend Docker-де құрастырылып, іске қосылып, браузерде тексерілді.
`lab-target` образы әзірлеу ортасында құрастырылмады (Alpine пакет репозиторийі желі саясатымен бұғатталған) —
өз компьютеріңізде бірінші рет іске қосып тексеріңіз.

## 5. Не үйрену керек?
Контейнер оқшаулауы, желілерді сегменттеу, least privilege (non-root), құпияларды `.env`-те сақтау,
reverse proxy және сенімді header-лер, этикалық шабуыл симуляциясы (тек өз зертханаңызда).
