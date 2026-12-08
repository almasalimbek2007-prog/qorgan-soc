# Модуль 4: Анықтау қозғалтқышы (brute-force, күдікті кіру, деңгейлер)

## 1. Не жасалды?
Ережеге негізделген detection engine — 12 ереже (толық кесте: `docs/ARCHITECTURE.md` §8) және оқиға деңгейін
жіктеу (`services/severity.py`).

## 2. Код қалай жұмыс істейді?
- Әр жаңа оқиға үшін `evaluate()` PostgreSQL-дан **уақыт терезесі** бойынша санайды. Мысалы BRUTE_FORCE:
  «соңғы 5 минутта осы IP-ден неше `login_failure` бар?» ≥10 болса — High алерт.
- Терезе оқиғаның өз уақытына қатысты (`now()` емес) — сондықтан ескі логтар да дұрыс талданады.
- **Дедупликация**: ашық алерт (сол ереже + сол кілт) бар болса, жаңа алерт жасалмайды — бар алерттің
  `event_count`, `last_seen` жаңарады. 500 әрекет = 1 алерт, 500 емес.
- **Эскалация**: watchlist IP-ден алдымен сәтсіз (Medium), кейін сәтті кіру болса — сол алерт High болып,
  атауы өзгереді.
- Күдікті кіру: `BRUTE_FORCE_SUCCESS` (Critical — ықтимал бұзылу), `OFF_HOURS_LOGIN` (Asia/Almaty бойынша
  00:00–06:00), `NEW_SOURCE_LOGIN` (пайдаланушы бұрын кірмеген *сыртқы* IP; ішкі RFC1918 IP-лер шу тудырмас үшін еленбейді).
- Әр алертке MITRE ATT&CK техникасы берілген (T1110.001 Password Guessing т.б.).
- Платформаның өз логиндері де оқиға ретінде жазылады — QORǴAN-ға brute-force жасалса, ол да анықталады.

## 3. Файлдар
`backend/app/services/detection/engine.py`, `services/severity.py`, `core/config.py` (шектер), `tests/test_detection.py`

## 4. Іске қосу және тексеру
Шектерді `.env`-те өзгертуге болады (`BRUTE_FORCE_THRESHOLD=10` т.б.). Тест: `pytest tests/test_detection.py` —
шекке жетпеген/терезеден тыс жағдайлар алерт бермейтіні де тексеріледі (false positive бақылау).

## 5. Не үйрену керек?
Correlation rules, уақыт терезесі, шектер (threshold) таңдау: true/false positive балансы, алерт шаршауы
(alert fatigue) және дедупликация, MITRE ATT&CK, brute force мен password spraying айырмасы.
