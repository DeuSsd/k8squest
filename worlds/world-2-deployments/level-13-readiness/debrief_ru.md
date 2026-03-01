# Разбор миссии: Трафик на неготовые Pod

## Что произошло

Ваши Pod получали трафик **до того, как были готовы его обрабатывать**, что вызывало у пользователей ошибки 502 Bad Gateway.

Первопричина: **readiness probe не настроена**.

Без readiness probe Kubernetes считает, что как только статус Pod стал «Running», он готов получать трафик. Но «Running» означает лишь то, что процесс container запустился — это не значит, что приложение инициализировалось и готово!

Ваше приложение имело 20-секундную задержку запуска (имитируется с помощью `sleep 20` в postStart hook). В течение этих 20 секунд Pod добавлялись в endpoints Service и получали реальный пользовательский трафик, но не могли его обработать.

## Как вёл себя Kubernetes

**Без readiness probe** (сломано):

```
Жизненный цикл Pod:
1. Pod создан
2. Container запускается → Статус: Running
3. ✅ Немедленно добавляется в endpoints Service (плохо!)
4. Получает трафик от Service
5. Приложение ещё запускается (sleep 20 выполняется)
6. Возвращает пользователям 502 Bad Gateway ❌
7. Через 20 секунд приложение действительно готово
8. Слишком поздно — пользователи уже получили ошибки!
```

**С readiness probe** (исправлено):

```
Жизненный цикл Pod:
1. Pod создан
2. Container запускается → Статус: Running
3. ⏳ Ещё НЕ добавлен в Service (readiness probe не пройдена)
4. Ожидание initialDelaySeconds (22 секунды)
5. Проверка readiness probe (HTTP GET /:8080)
6. Получаем ответ 200 OK ✅
7. Pod помечается как Ready
8. ✅ ТЕПЕРЬ добавляется в endpoints Service
9. Получает трафик, приложение готово, пользователи довольны!
```

## Правильная ментальная модель

### Liveness vs Readiness: ключевое отличие

| Аспект | Liveness Probe | Readiness Probe |
|--------|----------------|-----------------|
| **Вопрос** | «Container жив?» | «Container готов к трафику?» |
| **Действие при сбое** | **Перезапуск** container | **Удаление** из endpoints Service |
| **Случай использования** | Обнаружение дедлоков, бесконечных циклов | Предотвращение трафика при запуске/перегрузке |
| **Сбой** | Критичный (нужен перезапуск) | Временный (восстановится) |
| **Пример** | Процесс упал | Соединение с базой данных не готово |

### Когда использовать каждую probe

**Liveness probe** — когда:
- Нужно обнаруживать дедлоки приложения
- Процесс застрял в бесконечном цикле
- Утечка памяти заморозила приложение
- **Метод восстановления**: перезапуск

**Readiness probe** — когда:
- Приложению нужно время для загрузки данных в кэш
- Ожидается подключение к базе данных
- Загружаются конфигурационные файлы
- Временная перегрузка (слишком много запросов)
- **Метод восстановления**: ожидание, трафик не отправлять

### Конфигурация readiness probe

```yaml
readinessProbe:
  # HTTP probe (наиболее распространённый)
  httpGet:
    path: /ready        # Endpoint для проверки готовности
    port: 8080
    httpHeaders:
    - name: X-Custom-Header
      value: health-check

  initialDelaySeconds: 10   # Сколько ждать до первой проверки
  periodSeconds: 5          # Как часто проверять
  timeoutSeconds: 3         # Макс. время ожидания ответа
  successThreshold: 1       # Сколько успехов нужно (обычно 1)
  failureThreshold: 3       # Сколько ошибок до пометки неготовым
```

**Альтернативные типы probe**:

```yaml
# TCP socket probe (просто проверяет, слушает ли порт)
readinessProbe:
  tcpSocket:
    port: 8080
  initialDelaySeconds: 5
  periodSeconds: 10

# Exec probe (запустить команду)
readinessProbe:
  exec:
    command:
    - cat
    - /tmp/ready
  initialDelaySeconds: 5
  periodSeconds: 5
```

## Реальный пример инцидента

**Компания**: Платформа электронной коммерции (Чёрная пятница)
**Последствия**: 15 минут 30%-й частоты ошибок, 500 тыс. неудачных запросов
**Стоимость**: $2.8 млн потерянных продаж + репутационный ущерб

**Что произошло**:

Команда задеплоила новую версию сервиса продуктов с включённым кэшированием. Прогрев кэша занимал 45 секунд (загрузка 10 ГБ данных из базы данных).

Конфигурация Deployment:

```yaml
# СЛОМАННАЯ конфигурация
spec:
  replicas: 50
  template:
    spec:
      containers:
      - name: product-service
        livenessProbe:
          httpGet:
            path: /healthz
            port: 8080
          initialDelaySeconds: 10
        # ❌ НЕТ readiness probe!
```

**Каскад** (Чёрная пятница, пиковый трафик в 14:00):

```
14:00:00 - Deployment запускается (RollingUpdate, maxSurge: 25%)
14:00:05 - Первые 12 новых Pod стартуют (статус Running)
14:00:05 - Pod немедленно добавляются в endpoints Service ❌
14:00:06 - Балансировщик нагрузки отправляет трафик на новые Pod
14:00:06 - Кэш не готов → запросы идут напрямую в базу данных
14:00:07 - База данных перегружена (50x нормальная нагрузка)
14:00:10 - Пул соединений с базой данных исчерпан
14:00:11 - Новые Pod возвращают 503 Service Unavailable
14:00:12 - Старые Pod тоже страдают (общая база данных)
14:00:15 - 30% всех запросов завершаются ошибкой (50K req/s × 30% = 15K ошибок/с)
14:00:15 - Оповещения срабатывают, команда на звонке
14:03:00 - Команда выявляет проблему
14:05:00 - Инициирован экстренный rollback
14:08:00 - Старая версия полностью восстановлена
14:12:00 - База данных восстанавливается
14:15:00 - Сервис полностью работоспособен
```

**Урок**: readiness probe защищают пользователей от неготовых Pod. Всегда настраивайте их для продакшен-деплоев!

## Команды, которые вы освоили

```bash
# Проверить готовность Pod
kubectl get pods -n <namespace>
# Смотрите столбец READY: "0/1" = не готов, "1/1" = готов

# Проверить, какие Pod получают трафик
kubectl get endpoints <service-name> -n <namespace>
# Показывает IP-адреса ГОТОВЫХ Pod

# Описать Pod для просмотра статуса readiness probe
kubectl describe pod <name> -n <namespace>
# Смотрите "Readiness" в разделе Conditions

# Проверить конфигурацию readiness в Deployment
kubectl get deployment <name> -n <namespace> -o yaml | grep -A 10 readinessProbe

# Следить в реальном времени за тем, как Pod становятся готовыми
kubectl get pods -n <namespace> -l app=<label> -w

# Редактировать Deployment для добавления readiness probe
kubectl edit deployment <name> -n <namespace>

# Проверить статус rollout Deployment
kubectl rollout status deployment/<name> -n <namespace>
```

## Лучшие практики для readiness probe

### Делайте:

1. **Всегда настраивайте readiness probe**:
   ```yaml
   # Каждый Deployment должен иметь это!
   readinessProbe:
     httpGet:
       path: /ready
       port: 8080
   ```

2. **Делайте readiness checks осмысленными**:
   ```go
   // Хорошая проверка готовности
   func ready() bool {
       return database.IsConnected() &&
              cache.IsWarmed() &&
              configLoaded
   }

   // Плохая проверка готовности
   func ready() bool {
       return true  // Бесполезно!
   }
   ```

3. **Используйте подходящий initialDelaySeconds**:
   ```yaml
   initialDelaySeconds: 30  # Дайте приложению время на запуск
   ```

4. **Используйте разные endpoints для liveness и readiness**:
   ```yaml
   livenessProbe:
     httpGet:
       path: /healthz  # Процесс жив?
   readinessProbe:
     httpGet:
       path: /ready    # Приложение готово к трафику?
   ```

### Не делайте:

1. **Не пропускайте readiness probe**:
   ```yaml
   # Плохо: только liveness, нет readiness
   livenessProbe: ...
   # Хорошо: обе probe
   livenessProbe: ...
   readinessProbe: ...
   ```

2. **Не делайте readiness checks слишком строгими**:
   ```go
   // Плохо: неготов при любой незначительной проблеме с зависимостью
   func ready() bool {
       return db.Ping() == nil &&
              redis.Ping() == nil &&
              elasticsearch.Ping() == nil &&
              kafka.IsHealthy() &&
              apiGateway.IsReachable()
       // Любой сбой = Pod удалён из Service!
   }

   // Хорошо: проверять только критические зависимости
   func ready() bool {
       return db.IsConnected()  // Только критическая зависимость
   }
   ```

## Что дальше?

Вы освоили критическое различие между liveness и readiness probe и научились предотвращать попадание трафика на неготовые Pod.

Следующий уровень: HorizontalPodAutoscaler! Вы узнаете, как автоматически масштабировать Pod на основе метрик CPU/памяти.

**Главный вывод**: readiness probe защищают пользователей от неготовых Pod. Всегда настраивайте их для продакшен-деплоев!
