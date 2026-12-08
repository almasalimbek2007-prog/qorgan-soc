# Модуль 6: Іздеу, сүзгілеу және IP мекенжайын тергеу

## 1. Не жасалды?
Оқиғалар мен алерттерді көп критерий бойынша іздеу, беттеу (pagination) және IP тергеу беті (тәуекел бағасы).

## 2. Код қалай жұмыс істейді?
- `search_service.py`: мәтін (ILIKE), хост, user, IP **немесе CIDR** (`src_ip <<= '203.0.113.0/24'` — PostgreSQL
  INET операторы), ОЖ, түр, деңгей, уақыт аралығы. Барлық мәндер SQL параметрі ретінде беріледі → **SQL injection жоқ**.
  `%` және `_` таңбалары escape етіледі (LIKE wildcard injection).
- Шектеулер: `limit ≤ 500`, мәтін ≤ 200 таңба — ауыр сұраулардан қорғаныс.
- `investigate_ip`: оқиғалар саны, бірінші/соңғы көрініс, сәтсіз/сәтті кіру, нысана аккаунттар, хосттар,
  сағаттық timeline, байланысты алерттер, watchlist күйі және **тәуекел бағасы 0–100**
  (сәтсіз кірулер + watchlist + «сәтсіздіктен кейін сәтті кіру» + ашық алерттер деңгейі).
- IP аймағы: private (RFC1918), loopback, documentation (TEST-NET), public.
- Сыртқы reputation сервистеріне (AbuseIPDB т.б.) сұрау **жіберілмейді** — деректер ұйым ішінде қалады.

## 3. Файлдар
`backend/app/services/{search_service,analytics_service}.py`, `models/watchlist.py`,
`api/routes/{events,alerts,analytics,watchlist}.py`, `tests/test_analytics.py`

## 4. Іске қосу және тексеру
UI: «IP тергеу» → `203.0.113.45`. API: `GET /api/v1/events?src_ip=203.0.113.0/24&event_type=login_failure`.

## 5. Не үйрену керек?
Threat hunting, pivoting (IP → user → host), CIDR нотациясы, параметрленген сұраулар, risk scoring,
threat intelligence (watchlist) және деректер құпиялылығы.
