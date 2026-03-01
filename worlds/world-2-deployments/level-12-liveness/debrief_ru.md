# Разбор миссии: Цикл перезапусков

## Что произошло

Ваши Pod застряли в цикле перезапусков, потому что liveness probe проверяла endpoint `/nonexistent-healthz`, который возвращал 404 (не найден). Kubernetes интерпретировал это как «Pod нездоров» и продолжал его перезапускать — что, конечно, снова приводило к немедленной неудаче проверки.

Это классическая ошибка конфигурации, которая может вызывать каскадные сбои в продакшене.

## Как вёл себя Kubernetes

**Поток работы liveness probe**:

```
1. Pod запускается
2. Ожидание initialDelaySeconds (5 секунд)
3. Проверка liveness probe (HTTP GET /nonexistent-healthz:8080)
4. Получаем ответ 404 ❌
5. Увеличиваем счётчик ошибок (1/2)
6. Ожидание periodSeconds (5 секунд)
7. Проверка снова → 404 ❌
8. Увеличиваем счётчик ошибок (2/2)
9. failureThreshold достигнут! → Завершить Pod
10. Перезапустить Pod
11. Повторить с шага 1 → Бесконечный цикл!
```

**Почему Kubernetes продолжал перезапускать**:
- Liveness probe определяет, **жив ли container и работоспособен ли он**
- Неудавшаяся liveness probe = «Container мёртв или завис, перезапустить его»
- Kubernetes пытается «вылечить», перезапуская
- Но если конфигурация probe неверна, перезапуски не помогают!

## Правильная ментальная модель

**Liveness vs Readiness Probe**:

| Тип probe | Назначение | Действие при сбое | Случай использования |
|-----------|-----------|-------------------|----------------------|
| **Liveness** | Container жив? | Перезапустить container | Обнаружение дедлоков, бесконечных циклов |
| **Readiness** | Container готов к трафику? | Удалить из Service | Медленный запуск, зависимости не готовы |

**Типы liveness probe**:

```yaml
# HTTP probe (наиболее распространённый)
livenessProbe:
  httpGet:
    path: /healthz
    port: 8080
    httpHeaders:
    - name: Custom-Header
      value: Awesome
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

# TCP probe (просто проверяет, открыт ли порт)
livenessProbe:
  tcpSocket:
    port: 8080
  initialDelaySeconds: 15
  periodSeconds: 20

# Exec probe (запустить команду в container)
livenessProbe:
  exec:
    command:
    - cat
    - /tmp/healthy
  initialDelaySeconds: 5
  periodSeconds: 5
```

**Параметры probe**:

- `initialDelaySeconds`: ожидание перед первой проверкой (время запуска приложения)
- `periodSeconds`: как часто проверять
- `timeoutSeconds`: сколько ждать ответа
- `failureThreshold`: сколько ошибок до действия (перезапуск для liveness)
- `successThreshold`: сколько успехов нужно для признания здоровым (обычно 1)

## Реальный пример инцидента

**Компания**: SaaS-платформа (500 тыс. ежедневных пользователей)
**Последствия**: 45-минутный полный простой, затронуты 100% пользователей
**Стоимость**: $750 тыс. потерянного дохода + $1.2 млн возвратов по SLA = $1.95 млн

**Что произошло**:
Разработчик добавил liveness probe к критическому сервису аутентификации:

```yaml
livenessProbe:
  httpGet:
    path: /v2/health  # Новый endpoint из ветки v2
    port: 8080
  failureThreshold: 2
  periodSeconds: 5
```

Проблема: PR был смёржен, но endpoint `/v2/health` ещё не был в задеплоенном коде — он находился в другой ветке! Реальный health endpoint был `/health` (v1).

**Каскад**:

```
14:00 - Deployment запускается
14:01 - Первый Pod стартует, liveness probe не проходит (404)
14:01 - Pod перезапускается (failureThreshold: 2, 10 секунд до завершения)
14:01 - Старый Pod завершается (RollingUpdate)
14:01 - Новый Pod стартует, снова не проходит
14:02 - Все 50 Pod в цикле перезапусков
14:03 - У Service 0 работоспособных endpoints
14:03 - 100% пользователей видят "Service Unavailable"
14:03 - On-call разбужен, команда в панике
14:20 - Команда выявляет проблему с liveness probe
14:25 - Быстрое исправление: kubectl edit deployment, изменить /v2/health → /health
14:30 - Pod стабилизируются
14:45 - Service полностью восстановлен
```

**Почему это было катастрофично**:
1. **Нет постепенного rollout** — все Pod обновились сразу
2. **Нет тестирования перед продакшеном** — liveness probe не тестировалась в staging
3. **Быстрый сбой** — failureThreshold: 2 с periodSeconds: 5 = 10 секунд до завершения
4. **Сервис аутентификации** — когда он недоступен, вся платформа недоступна

**Исправление**:
```bash
kubectl edit deployment auth-service
# Изменён path с /v2/health на /health
# Pod немедленно восстановились
```

**Извлечённые уроки**:
1. Всегда тестируйте health endpoints перед деплоем
2. Используйте длинные initial delays для приложений с медленным запуском
3. Устанавливайте более высокие failureThreshold (3-5) для устойчивости к временным сбоям
4. Используйте прогрессивные rollout (не все сразу)
5. Следите за счётчиком перезапусков — оповещайте, если Pod перезапускаются многократно

## Команды, которые вы освоили

```bash
# Проверить счётчик перезапусков
kubectl get pods -n <namespace>
# Смотрите столбец RESTARTS

# Описать Pod, чтобы увидеть ошибки liveness probe
kubectl describe pod <name> -n <namespace>
# Смотрите Events: "Liveness probe failed"

# Проверить конфигурацию probe в Deployment
kubectl get deployment <name> -n <namespace> -o yaml | grep -A 20 livenessProbe

# Редактировать Deployment (исправить конфигурацию probe)
kubectl edit deployment <name> -n <namespace>

# Проверять результаты probe в реальном времени
kubectl get events -n <namespace> --watch

# Просмотреть логи container (могут содержать запросы probe)
kubectl logs <pod> -n <namespace>
```

## Лучшие практики для liveness probe

### Делайте:

1. **Используйте подходящий initialDelaySeconds**:
   ```yaml
   initialDelaySeconds: 30  # Дайте приложению время на запуск
   ```

2. **Устанавливайте разумный failureThreshold**:
   ```yaml
   failureThreshold: 3  # Допускайте некоторые временные сбои
   ```

3. **Держите проверки работоспособности лёгкими**:
   ```go
   // Плохо: health check делает запрос к базе данных
   // Хорошо: health check просто возвращает 200 OK
   ```

4. **Используйте отдельные liveness и readiness probe**:
   ```yaml
   livenessProbe:
     httpGet:
       path: /healthz  # Процесс жив?
   readinessProbe:
     httpGet:
       path: /ready    # Сервис готов к трафику?
   ```

5. **Сначала тестируйте в staging**:
   - Задеплойте в staging с новой probe
   - Убедитесь, что Pod остаются работоспособными
   - Затем деплойте в продакшен

### Не делайте:

1. **Не используйте одну probe для liveness и readiness**:
   - Liveness = «перезапусти меня, если сломан»
   - Readiness = «пока не отправляй трафик»

2. **Не делайте health checks дорогостоящими**:
   ```yaml
   # Плохо: проверяет базу данных, делает очистку, запускает миграции
   # Хорошо: возвращает 200, если процесс запущен
   ```

3. **Не используйте очень короткие periodSeconds**:
   ```yaml
   periodSeconds: 1  # Слишком агрессивно! Создаёт нагрузку
   periodSeconds: 10 # Лучше
   ```

4. **Не забывайте initialDelaySeconds**:
   ```yaml
   # Плохо: приложение запускается 20 секунд, а initialDelay = 5 секунд
   # Результат: немедленный цикл перезапусков!
   ```

## Отладка циклов перезапусков

**Пошаговый подход**:

```bash
# 1. Проверить, перезапускаются ли Pod
kubectl get pods -n <namespace>

# 2. Если RESTARTS растёт, описать Pod
kubectl describe pod <name> -n <namespace>

# 3. Ищите:
#    - "Liveness probe failed" в Events
#    - "Back-off restarting failed container"

# 4. Проверить конфигурацию probe
kubectl get deployment <name> -n <namespace> -o yaml | grep -A 20 livenessProbe

# 5. Протестировать health endpoint вручную
kubectl port-forward pod/<name> 8080:8080 -n <namespace>
curl http://localhost:8080/healthz  # Должно вернуть 200

# 6. Если endpoint неверный, исправить
kubectl edit deployment <name> -n <namespace>
```

## Что дальше?

Вы научились правильно настраивать liveness probe.

Следующий уровень: readiness probe! Вы узнаете, как предотвратить отправку трафика на Pod до того, как они будут готовы обрабатывать запросы.

**Главный вывод**: liveness probe должны быть простыми и надёжными. Если сомневаетесь, используйте TCP socket probe или самый простой HTTP endpoint, который просто возвращает 200.
