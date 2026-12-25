# Аудит репозитория `arena-agent`

**Дата:** 2026-12-25 · **Ветка:** `arena/47451114-arena-agent` (от `master` @ `6ac86ae`)
**Объём:** 1737 Python-файлов (~302k LOC), 30 shell-скриптов, JS/TS-расширения, 778 тест-файлов.

**Инструменты:** ruff 0.17.8 (линт), bandit 1.9.4 (security), pip-audit 2.10.1 (deps),
кастомные скрипты (поиск секретов, опасных паттернов, `bash -n`), npm audit.

---

## Итоговая оценка: **HIGH — зрелая и безопасная кодовая база**

Код продемонстрировал сильную security-гигиену: TLS strict-by-default, продуманный
gitleaks-конфиг, ratchet-гейты в CI, архитектурные контракты import-linter, отсутствие
реальных утечек секретов, отсутствие `shell=True`-инъекций и небезопасной десериализации.
Все замечания — низкого приоритета, плюс задокументированные риск-принятия.

---

## 1. Зависимости (pip-audit)

| Лок-файл | Статус | Находки |
|---|---|---|
| `requirements.txt` (продакшен) | ✅ чисто | `mcp==2.3.0` — **уже исправленная** версия (CVE закрыты в 2.2.0) |
| `requirements-security.lock` (тулинг сканирования) | ⚠️ 9 CVE | `mcp 1.29.0` (5), `opentelemetry-api 1.37.0` (2), `wcmatch 8.5.2` (2) |
| `requirements-packaging.lock` | ⚠️ 2 CVE | `docutils 0.23` → 0.23.1 |
| `requirements-ci.txt` | ⚠️ 2 CVE | `docutils 0.23` → 0.23.1 |

**Важно:** уязвимый `mcp 1.29.0` живёт **только в `requirements-security.lock`** —
это инструменты *сканирования безопасности* CI, они **не поставляются** пользователям.
Продакшен-зависимости (`mcp==2.3.0`) и CI-рантайм (`mcp==2.3.0`, `opentelemetry-api==1.46.1`)
уязвимостей **не содержат**.

**Парадокс:** сам security-тулинг уязвим (mcp 1.29.0). Рекомендуется relock.

## 2. Секреты и утечки credentials

- **Кастомный скан (19 совпадений):** все — в `tests/` (тестовые фикстуры) или docstring.
  В продакшен-коде **реальных секретов нет**.
- ⚠️ `scripts/build_android_apk.sh:86-87` — дефолтный пароль keystore `"arenabridge"`
  как fallback. Закомментировано как debug-only (release обязан предоставить keystore),
  но дефолт лучше убрать/сделать невалидным для release-сборки.
- ✅ `.gitleaks.toml` — **отличный дизайн**: сознательно **НЕ** использует path-allowlist
  (чтобы не пропустить внедрённый секрет в allowlisted-пути), фильтрует по *содержимому*
  секрета. См. обоснование в #177.
- ✅ pre-commit `detect-private-key` включён.

## 3. Безопасность кода (bandit — 538 находок, **все LOW**)

| ID | Кол-во | Оценка |
|---|---|---|
| B110 try/except/pass | 228 | глушат ошибки; в основном безопасны, но маскируют баги |
| B603/B607 subprocess через PATH | 131 | вызов бинарников по имени; низкий риск, можно на абс. пути |
| B404/B405 blacklist imports | 78 | `os`/`subprocess`/`xml` — ожидаемо для агента |
| B101 assert_used | 63 | ⚠️ при `-O` assert удаляются — проверить критичные security-проверки |
| B112 try/except/continue | 29 | безобидно |
| B105 hardcoded_password | 8 | **все ложноположительные** (`token=""`, `YOLO_ACK_TOKEN`, `_TOKEN_PREFIX`) |
| B311 random | 1 | сэмплирование телеметрии — ок |

- ℹ️ `arena/tasks/process_worker.py:219` — `#nosec B602` **нужен**: проверка показала, что без него bandit выдаёт HIGH B602 на этой строке. Предупреждение «nosec encountered, but no failed test» относилось к другой, тестовой строке; мой вывод «мёртвое подавление» был ошибочным. Оставлено как есть.

## 4. Критические паттерны — **НЕ подтверждены** ✅

- ❌ `shell=True` с пользовательским вводом: реальных вызовов **нет** (только в комментариях).
  `os.system` сознательно удалён в v4.42.0.
- ❌ `yaml.load` без SafeLoader: отсутствует.
- ❌ `pickle.loads` / `marshal.loads` в прод-коде: отсутствует.
- ❌ `verify=False` / отключение TLS: отсутствует. `ctx.check_hostname = False` в
  `tls.py:148` — **только** под opt-in `ARENA_INSECURE_TLS` с громким stderr-предупреждением;
  по умолчанию строгая проверка (`create_default_context`). Исправлено в v4.41.0 (раньше было MITM-open).
- ❌ мягкие `chmod`: все `0o600`/`0o700` (только владелец).

## 5. Инъекции команд / exec

- ✅ `arena/mcp/tool_net.py` имеет `BLOCK_PATTERNS` против опасных команд (rm/mkfs/dd).
- ⚠️ `security_dismissals.json`: `py/command-line-injection` (**CRITICAL**) — 7 подавлений,
  из них 6 "won't fix". Для AGENT-рантайма (исполняет команды по дизайну) приемлемо,
  но стоит периодически пересматривать. Всего в файле задокументировано ~250 подавлений с причинами.

## 6. Качество кода и линт

- ✅ ruff (конфиг репозитория): **All checks passed!**
- ✅ **0** `TODO/FIXME/HACK/XXX` в коде — нет техдолга-маркеров.
- ✅ `bash -n`: все 30 `.sh` синтаксически корректны.
- ⚠️ `skills/dev/auto-fix/run.sh:16` — `eval "$@"` (dev-скрипт; рискован при недоверенном вводе).
- ℹ️ `install.sh` / `bootstrap_android.sh` — паттерн `curl | bash` (стандартно, но supply-chain
  consideration; рассмотреть checksum/подпись релиза).

## 7. CI / Supply chain

- ✅ Богатые гейты безопасности: `codeql-required`, `dependency-review`, `guarddog`
  (supply-chain), `poutine` (pipeline exploitation), `scorecard`, `security-scan`,
  `zizmor` (безопасность GitHub Actions), `sign-release`.
- ✅ pre-commit: `detect-private-key`, `ruff-check`, `lint-ratchet`, `quality-ratchet`, `js-lint-ratchet`.
- ✅ `import-linter` архитектурные контракты — **BLOCKING в CI**.
- ✅ 778 тест-файлов — обширное покрытие.

---

## Рекомендации по приоритету

**P1 — низкий риск, исправить:**
1. ⏸️ `requirements-security.lock` (`mcp`, `opentelemetry-api`, `wcmatch`) — **не исправлено**. `semgrep==1.186.0` жёстко пинит `mcp==1.29.0`, поэтому обновление mcp требует обновления semgrep (отдельное решение мейнтейнеров; uv подтверждает конфликт). Нужен bump semgrep или отказ от него.
2. ✅ `requirements-ci.txt` и `requirements-packaging.lock`: `docutils 0.23 → 0.23.2` (точечный upgrade; diff — 1 пин; все 3 lock-гейта проходят; pip-audit чисто).
3. ✅ `build_android_apk.sh`: убран дефолт `arenabridge`; при заданном keystore без пароля — отказ; для debug-keystore — случайный пароль.
4. ❌ Пункт «убрать `#nosec B602`» **отозван**: suppression необходим (см. раздел 3).

**P2 — качество:**
5. Пересмотреть 228 bare `try/except/pass` (выборочно).
6. Заменить частичные пути в `subprocess` на абсолютные (`B607`).
7. Проверить, что критичные security-проверки не зависят от `assert` (`B101`).
8. Ограничить ввод в `eval` в `skills/dev/auto-fix/run.sh`.

**P3 — наблюдение:**
9. Периодически пересматривать "won't fix" dismissals (особ. `command-line-injection` CRITICAL).
10. `curl | bash` в install-скриптах — добавить проверку подписи/checksum релиза.

---

## Позитивные выводы
Mature security posture; strict-TLS-by-default (исправлено в v4.41.0); продуманный
content-based gitleaks-дизайн; vulture dead-code ratchet; import-linter контракты;
комплексные CI security-гейты; 778 тестов; **нулевой** техдолг-маркеров; нет реальных
утечек секретов; нет `shell=True`-инъекций; нет небезопасной десериализации;
строгие file permissions (0o600/0o700).
