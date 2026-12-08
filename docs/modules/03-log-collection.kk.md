# Модуль 3: Windows/Linux логтарын жинау және Wazuh интеграциясы

## 1. Не жасалды?
Үш парсер (Windows, Linux, Wazuh), Linux коллекторы, Windows PowerShell скрипті және Wazuh custom integration.

## 2. Код қалай жұмыс істейді?
- **Windows** (`parsers/windows.py`): EventID кестесі — 4624 (сәтті кіру), 4625 (сәтсіз), 4672, 4688 (процесс),
  4720 (аккаунт құру), 4728/4732/4756 (топқа қосу), 4740 (бұғатталу), 1102 (журнал тазаланды), 7045 (сервис).
  Екі пішінді де түсінеді: «жалпақ» JSON және `System/EventData`. LogonType 10 = RDP деп жазылады.
- **Linux** (`parsers/linux.py`): regex үлгілері — `Failed password`, `Invalid user`, `Accepted …`, PAM failure,
  `sudo … COMMAND=`, `useradd`, `usermod … group 'sudo'`, `su`. Syslog (`Dec  8 10:00:00`), ISO8601 және
  уақытсыз жолдарды да оқиды. Шулы жолдар (`Connection closed`) еленбейді.
- **Wazuh** (`parsers/wazuh.py`): `rule.level` 0–15 → 4 деңгей (≥12 critical, ≥8 high, ≥4 medium).
  `rule.groups` арқылы оқиға түрі анықталады (`authentication_failed` → login_failure).
- **Коллектор** (`collector/qorgan_collector.py`, тек stdlib): файлды «tail» етеді, offset-ті сақтайды,
  log rotation-ды inode арқылы анықтайды, қате болса exponential backoff жасайды. Кілт тек env арқылы.
- **Wazuh integration** (`lab/wazuh/custom-qorgan.py`): Wazuh әр алертті скриптке береді → скрипт QORǴAN-ға POST.

## 3. Файлдар
`backend/app/parsers/{common,windows,linux,wazuh}.py`, `collector/qorgan_collector.py`,
`collector/windows/Send-QorganEvents.ps1`, `lab/wazuh/*`, `tests/test_parsers.py`

## 4. Іске қосу және тексеру
```bash
QORGAN_URL=http://127.0.0.1:8000 QORGAN_API_KEY=... python3 collector/qorgan_collector.py \
   --mode linux --file sample-data/linux_auth.log --once
```
Windows: PowerShell (Administrator) → `.\Send-QorganEvents.ps1 -Minutes 60`. Тест: `pytest tests/test_parsers.py`.
*Ескерту:* PowerShell скрипті мен Wazuh manager контейнері әзірлеу ортасында іске қосылып тексерілмеді;
Wazuh integration скрипті мен коллектор API-ге қарсы тексерілді.

## 5. Не үйрену керек?
Windows Security EventID-лері, Linux auth.log құрылымы, regex арқылы парсинг, SIEM агенттері (Wazuh)
қалай жұмыс істейді, log rotation, at-least-once жеткізу және дедупликация.
