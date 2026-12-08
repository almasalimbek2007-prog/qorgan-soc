# Модуль 7: Қауіпсіздік есептері

## 1. Не жасалды?
Кезең бойынша есеп: JSON (UI үшін), CSV (Excel), басып шығаруға арналған HTML (браузерде «Save as PDF»),
автоматты ұсыныстармен.

## 2. Код қалай жұмыс істейді?
- `build_report()` кезеңдегі оқиғаларды, алерттерді (деңгей, ереже, статус бойынша), инциденттерді,
  шабуылдаушы IP-лерді және нысана аккаунттарды есептейді.
- Ұсыныстар іске қосылған ережелерге байланысты: brute-force → IP бұғаттау, MFA; BRUTE_FORCE_SUCCESS →
  пароль ауыстыру; LOG_CLEARED → хост бұзылған деп есептеу т.б.
- CSV: **formula injection** қорғанысы — `=`, `+`, `-`, `@` басталатын ұяшықтар `'` таңбасымен басталады.
- HTML: барлық мән `html.escape()` арқылы → XSS жоқ; қатаң `Content-Security-Policy: default-src 'none'`.
- Кезең ≤366 күн, `from < to` тексеріледі.

## 3. Файлдар
`backend/app/services/analytics_service.py::build_report`, `api/routes/analytics.py`, `frontend/src/pages/ReportsPage.tsx`

## 4. Іске қосу және тексеру
UI: «Есептер» → кезең → «Басып шығару (PDF)» немесе «CSV». Тест: `test_reports`, `test_html_report_escapes`.

## 5. Не үйрену керек?
Басшылыққа арналған есеп құрылымы, KPI, CSV/Formula injection, XSS және output encoding, CSP.
