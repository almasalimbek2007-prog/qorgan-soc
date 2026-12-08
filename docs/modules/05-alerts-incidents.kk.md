# Модуль 5: Алерттер және инциденттерді басқару

## 1. Не жасалды?
Алертті өңдеу (статус, жауапты адам), бірнеше алерттен инцидент құру, инцидент жазбалары (хронология),
өмірлік цикл және аудит журналы.

## 2. Код қалай жұмыс істейді?
- Алерт статустары: `new → acknowledged → in_progress → resolved / false_positive`.
- Инцидент статустары: `open → investigating → contained → resolved → closed`. Инцидент жабылғанда оның
  алерттері автоматты түрде `resolved` болады, `closed_at` қойылады.
- Инцидент деңгейі берілмесе — байланысты алерттердің ең жоғары деңгейі алынады.
- Жауапты адам тек белсенді admin/analyst бола алады (viewer емес) — `case_service._check_assignee`.
- Viewer тек оқиды (`403`), analyst өзгерте алады, admin — бәрін.
- Әр өзгеріс `audit_log`-қа жазылады (кім, не, қашан) — **accountability**.

## 3. Файлдар
`backend/app/models/{alert,incident,audit}.py`, `schemas/alert.py`, `services/case_service.py`,
`services/audit_service.py`, `api/routes/{alerts,incidents,audit}.py`, `tests/test_cases.py`

## 4. Іске қосу және тексеру
UI: Алерттер → бірнеше алертті белгілеу → «Инцидент құру» → жазба қосу → статусты `contained`.
Тест: `pytest tests/test_cases.py`.

## 5. Не үйрену керек?
SOC triage процесі (L1/L2), incident response өмірлік циклі (NIST SP 800-61: дайындық → анықтау → оқшаулау →
жою → қалпына келтіру → сабақ), аудит журналының маңызы, ең аз артықшылық.
