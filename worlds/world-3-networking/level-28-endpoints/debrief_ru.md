# Уровень 28: Endpoint'ы Service и readiness probe — Разбор задания

## Обзор задания

**Цель:** Исправить ситуацию, когда Service направлял трафик к Pod'ам до того, как они были готовы, добавив readiness probe.

**XP:** 200
**Сложность:** Средняя
**Концепции:** Readiness probe, endpoint'ы Service, проверки здоровья Pod'ов, маршрутизация трафика

---

## Что вы обнаружили

Ваш Service существовал, Pod'ы работали, но вы наблюдали прерывистые ошибки при перезапуске Pod'ов. Некоторые запросы работали, некоторые завершались ошибками подключения. Это был классический симптом отсутствующего readiness probe.

**Сломанная конфигурация:**
```yaml
# ❌ СЛОМАНО: Нет readiness probe
apiVersion: v1
kind: Pod
metadata:
  name: web-app-1
spec:
  containers:
  - name: web
    image: nginx:1.21
    # Отсутствует readinessProbe!
    # Pod добавляется в endpoint'ы НЕМЕДЛЕННО
```

**Почему это не работает:**
1. Pod стартует и получает IP-адрес
2. Kubernetes немедленно добавляет Pod в endpoint'ы Service
3. Service начинает отправлять трафик к Pod'у
4. Pod ещё инициализируется (загружает конфиг, прогревает кэш и т.д.)
5. Запросы падают с ошибками 500 или таймаутами

**Решение:**
```yaml
# ✅ ИСПРАВЛЕНО: Readiness probe настроен
apiVersion: v1
kind: Pod
metadata:
  name: web-app-1
spec:
  containers:
  - name: web
    image: nginx:1.21
    readinessProbe:
      httpGet:
        path: /
        port: 8080
      initialDelaySeconds: 5
      periodSeconds: 5
      failureThreshold: 1
```

**Как это работает:**
1. Pod стартует, но помечается «Not Ready»
2. После 5 секунд (initialDelaySeconds) Kubernetes проверяет эндпоинт `/`
3. Каждые 5 секунд (periodSeconds) probe запускается снова
4. Если probe успешен — Pod помечается «Ready»
5. Только тогда Pod добавляется в endpoint'ы Service
6. Трафик идёт только к готовым Pod'ам

---

## Три типа проверок здоровья в Kubernetes

### 1. Readiness Probe (что вы только что использовали)

**Назначение:** Определить, готов ли Pod принимать трафик

**При провале:**
- Pod **убирается из endpoint'ов Service**
- Pod продолжает работать
- Трафик не отправляется к Pod'у
- Kubernetes продолжает проверять, пока Pod не восстановится

**Случаи использования:**
- Инициализация приложения (загрузка конфига, прогрев кэша)
- Проверки внешних зависимостей (подключение к БД, доступность API)
- Временная перегрузка (слишком много соединений, высокий CPU)

```yaml
readinessProbe:
  httpGet:
    path: /healthz/ready
    port: 8080
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 1
  failureThreshold: 3
```

### 2. Liveness Probe

**Назначение:** Определить, жив ли Pod и здоров ли он

**При провале:**
- Pod **перезапускается** (убивается и пересоздаётся)
- Радикальное действие для зависших или застопорившихся процессов
- Трафик может прерываться во время перезапуска

**Случаи использования:**
- Обнаружение дедлоков (приложение работает, но не отвечает)
- Утечки памяти (приложение деградировало за пределы восстановления)
- Фатальные ошибки (приложение в невосстановимом состоянии)

```yaml
livenessProbe:
  httpGet:
    path: /healthz/live
    port: 8080
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 1
  failureThreshold: 3
```

**Осторожно:** Слишком агрессивные настройки вызывают циклы перезапусков.

### 3. Startup Probe (Kubernetes 1.18+)

**Назначение:** Обработка медленно стартующих приложений

**При провале:**
- Pod перезапускается (как liveness probe)
- Отключает liveness probe до успешного старта
- Предотвращает преждевременные перезапуски при долгой инициализации

```yaml
startupProbe:
  httpGet:
    path: /healthz/startup
    port: 8080
  initialDelaySeconds: 0
  periodSeconds: 10
  failureThreshold: 30  # 30 * 10 = 300 секунд максимального времени старта
```

### Таблица сравнения

| Особенность | Readiness Probe | Liveness Probe | Startup Probe |
|-------------|-----------------|----------------|---------------|
| **Действие при провале** | Убрать из endpoint'ов | Перезапустить Pod | Перезапустить Pod |
| **Влияние на трафик** | Трафик не отправляется | Трафик прерывается | Трафик прерывается |
| **Случай использования** | Временные проблемы | Фатальные ошибки | Медленный старт |
| **Восстановление** | Автоматическое | Требует перезапуска | Требует перезапуска |

---

## Реальный инцидент: $1,2 млн инцидент с endpoint'ами

**Компания:** StreamVideo Inc. (видеостриминговая платформа)
**Дата:** ноябрь 2022
**Длительность:** 45 минут
**Последствия:** $1,2 млн потерянной выручки + 250 000 разгневанных пользователей

### Предыстория

StreamVideo запускал масштабный сервис транскодирования видео:
- 500 Pod'ов обрабатывали загрузки и транскодирование
- Каждый Pod загружал 2 ГБ ML-модели при старте
- Среднее время старта: 60–90 секунд
- Акция в Чёрную пятницу давала трафик в 10 раз больше обычного

### Ошибка

Деплоймент выглядел идеально:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: transcoder
spec:
  replicas: 500
  template:
    spec:
      containers:
      - name: transcoder
        image: streamvideo/transcoder:v2.3
        # ❌ НЕТ READINESS PROBE!
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 120
          periodSeconds: 30
```

**Чего не хватало:** readiness probe! Был настроен только liveness probe.

### Хронология инцидента

**11:47** — Начинается деплой: 125 Pod'ов завершаются, новые стартуют.

**11:48** — Новые Pod'ы получают IP и сразу добавляются в endpoint'ы. Балансировщик отправляет 25% трафика к ним. Pod'ы ещё загружают ML-модели. Пользователи получают ошибки 500.

**11:49** — Каскад: 25% загрузок падают. Пользователи повторяют попытки, удваивая нагрузку. Здоровые Pod'ы перегружаются.

**11:51** — Вторая волна: ещё 125 Pod'ов заменены. 50% Pod'ов не готовы, но получают трафик. Частота отказов 50%.

**11:55** — Дежурный инженер видит высокий CPU и масштабирует с 500 до 700 Pod'ов. 200 новых Pod'ов сразу получают трафик. Частота отказов вырастает до 65%.

**12:03** — Старший инженер присоединяется, проверяет endpoint'ы Service: видит неготовые Pod'ы, получающие трафик. Осознаёт: **нет readiness probe!**

**12:05** — Аварийное исправление:
```bash
kubectl patch deployment transcoder -p '{
  "spec": {
    "template": {
      "spec": {
        "containers": [{
          "name": "transcoder",
          "readinessProbe": {
            "httpGet": {
              "path": "/ready",
              "port": 8080
            },
            "initialDelaySeconds": 100,
            "periodSeconds": 10
          }
        }]
      }
    }
  }
}'
```

**12:32** — Все Pod'ы здоровы. Трафик нормализован. Инцидент закрыт.

### Ущерб

- **$1,2 млн** потерянной выручки (45 минут в пик Чёрной пятницы)
- **250 000 пользователей** затронуты
- **12 000 тикетов поддержки**
- **15% оттока клиентов** за следующую неделю

### Правильная конфигурация

```yaml
apiVersion: apps/v1
kind: Deployment
spec:
  strategy:
    rollingUpdate:
      maxUnavailable: 10%  # ✅ Медленный деплой
      maxSurge: 10%
  template:
    spec:
      containers:
      - name: transcoder
        # ✅ Startup probe для медленной инициализации
        startupProbe:
          httpGet:
            path: /healthz/startup
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
          failureThreshold: 12  # 30 + (10 * 12) = 150с максимума

        # ✅ Readiness probe для управления трафиком
        readinessProbe:
          httpGet:
            path: /healthz/ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
          failureThreshold: 3

        # ✅ Liveness probe для обнаружения дедлоков
        livenessProbe:
          httpGet:
            path: /healthz/live
            port: 8080
          initialDelaySeconds: 150
          periodSeconds: 30
          failureThreshold: 3
```

### Извлечённые уроки

1. **Всегда используйте readiness probe** — никогда не считайте Pod'ы готовыми сразу
2. **Измеряйте время старта** — знайте, сколько времени ваше приложение инициализируется
3. **Тестируйте деплои** — симулируйте деплои на staging с реальной нагрузкой
4. **Мониторьте endpoint'ы** — оповещайте о неготовых Pod'ах, получающих трафик
5. **Медленные деплои** — используйте консервативные maxUnavailable/maxSurge

---

## Управление endpoint'ами Service

### Как работают endpoint'ы

Когда вы создаёте Service, Kubernetes автоматически создаёт объект **Endpoints**:

```yaml
# Объект Endpoints (создаётся автоматически)
apiVersion: v1
kind: Endpoints
metadata:
  name: web-backend  # Совпадает с именем Service
subsets:
- addresses:
  - ip: 10.244.1.5    # Pod web-app-1 (READY)
  - ip: 10.244.2.8    # Pod web-app-2 (READY)
  ports:
  - port: 8080
```

### Цикл Endpoint Controller'а

Kubernetes запускает непрерывный цикл управления:

```
┌────────────────────────────────────────────┐
│  1. Смотрит все Pod'ы, совпадающие        │
│     с selector Service (app=web)           │
└────────────────────────────────────────────┘
                    │
                    ▼
┌────────────────────────────────────────────┐
│  2. Для каждого Pod'а проверяет условие    │
│     Ready (status.conditions[])            │
└────────────────────────────────────────────┘
                    │
                    ▼
┌────────────────────────────────────────────┐
│  3. Обновляет объект Endpoints             │
│     - Готовые Pod'ы → addresses[]          │
│     - Неготовые Pod'ы → notReadyAddresses[]│
└────────────────────────────────────────────┘
                    │
                    ▼
┌────────────────────────────────────────────┐
│  4. kube-proxy следит за Endpoints         │
│     - Обновляет правила iptables/ipvs      │
│     - Трафик только к addresses[]          │
└────────────────────────────────────────────┘
```

### Просмотр состояния endpoint'ов

```bash
# Видим, какие Pod'ы в endpoint'ах
kubectl get endpoints web-backend -o yaml

# Следим за изменениями endpoint'ов в реальном времени
kubectl get endpoints web-backend -w

# Детальный статус готовности Pod'ов
kubectl get pods -o custom-columns=\
NAME:.metadata.name,\
READY:.status.conditions[?(@.type==\"Ready\")].status,\
IP:.status.podIP
```

---

## Лучшие практики настройки probe

### 1. Выбирайте правильный тип probe

**HTTP GET probe (самый распространённый):**
```yaml
readinessProbe:
  httpGet:
    path: /healthz/ready
    port: 8080
  initialDelaySeconds: 5
  periodSeconds: 10
```
- ✅ Лучший для веб-приложений
- ✅ Легко реализовать кастомную логику
- ✅ Можно проверять зависимости (БД, кэш, API)

**TCP Socket probe:**
```yaml
readinessProbe:
  tcpSocket:
    port: 5432
  initialDelaySeconds: 5
  periodSeconds: 10
```
- ✅ Хорошо для баз данных, TCP-сервисов
- ✅ Простой, низкие накладные расходы

**Exec probe:**
```yaml
readinessProbe:
  exec:
    command:
    - /bin/sh
    - -c
    - "pg_isready -U postgres"
  initialDelaySeconds: 5
  periodSeconds: 10
```
- ✅ Максимальная гибкость
- ❌ Более высокие накладные расходы

### 2. Настройте параметры времени

```yaml
readinessProbe:
  httpGet:
    path: /ready
    port: 8080
  initialDelaySeconds: 10  # Ждать перед первой probe
  periodSeconds: 5         # Как часто проверять
  timeoutSeconds: 1        # Таймаут probe
  successThreshold: 1      # Успехов для Ready
  failureThreshold: 3      # Провалов для Not Ready
```

**Рекомендации:**
- `initialDelaySeconds`: 80% от типичного времени старта
- `periodSeconds`: 5–10 секунд для readiness, 10–30 для liveness
- `failureThreshold`: 3 для readiness (быстрое удаление из endpoint'ов)

### 3. Реализуйте умные эндпоинты проверки здоровья

**Плохой эндпоинт:**
```python
@app.route('/health')
def health():
    return "OK"  # ❌ Всегда возвращает OK!
```

**Хороший readiness-эндпоинт:**
```python
@app.route('/healthz/ready')
def ready():
    # Проверяем базу данных
    try:
        db.execute("SELECT 1")
    except:
        return "Database not ready", 503

    # Проверяем кэш
    if not cache.ping():
        return "Cache not ready", 503

    # Проверяем критические зависимости
    if not critical_service_available():
        return "Dependencies not ready", 503

    return "OK", 200  # ✅ Комплексная проверка
```

---

## Отладка проблем с endpoint'ами

### Симптом 1: «Service возвращает ошибки 500 прерывисто»

```bash
# Проверяем готовность Pod'ов
kubectl get pods -l app=web

# Проверяем статус endpoint'ов
kubectl get endpoints web-backend

# Проверяем конфигурацию probe
kubectl get pod web-app-1 -o yaml | grep -A 10 readinessProbe

# Тестируем эндпоинт probe вручную
kubectl exec web-app-1 -- curl localhost:8080/healthz/ready
```

### Симптом 2: «Pod никогда не становится Ready»

```bash
# Проверяем события Pod'а
kubectl describe pod web-app-1

# Тестируем probe вручную
kubectl exec web-app-1 -- wget -O- http://localhost:8080/healthz/ready
```

**Распространённые причины:**
- Неверный путь или порт probe
- Приложение не слушает на ожидаемом порту
- Слишком короткий таймаут probe
- Probe стартует до готовности приложения (маленький initialDelaySeconds)

### Симптом 3: «Endpoint'ы постоянно меняются»

```bash
# Следим за endpoint'ами в реальном времени
kubectl get endpoints web-backend -w

# Проверяем перезапуски Pod'ов
kubectl get pods -l app=web -o custom-columns=\
NAME:.metadata.name,\
RESTARTS:.status.containerStatuses[0].restartCount

# Ищем провальные probe
kubectl describe pods -l app=web | grep -i "readiness probe failed"
```

---

## Производственный чеклист

Перед деплоем в продакшен:

- [ ] **Readiness probe настроен** на всех Pod'ах
- [ ] **Liveness probe настроен** (при необходимости)
- [ ] **Startup probe настроен** (для медленно стартующих приложений)
- [ ] **Тайминги probe протестированы** под нагрузкой
- [ ] **Эндпоинты проверки здоровья реализованы** с реальными проверками
- [ ] **Мониторинг настроен** для провалов probe
- [ ] **Оповещения настроены** для изменений endpoint'ов
- [ ] **Стратегия деплоя** консервативная (медленный maxUnavailable)
- [ ] **Нагрузочное тестирование** с конфигурациями probe

### Типичные ошибки

❌ **Нет readiness probe** — Pod'ы получают трафик немедленно
❌ **Liveness = Readiness** — использование одного эндпоинта для обоих (перезапуск при временных проблемах)
❌ **Агрессивные таймауты** — слишком короткие периоды вызывают мерцание
❌ **Фейковые проверки** — всегда возвращают 200 OK
❌ **Игнорирование времени старта** — слишком маленький initialDelaySeconds
❌ **Нет проверок зависимостей** — не верифицируется база данных, кэш и т.д.

---

## Ключевые выводы

1. **Readiness probe управляет трафиком:** Pod'ы без readiness probe получают трафик немедленно.

2. **Liveness probe перезапускает Pod'ы:** используйте консервативно, чтобы избежать циклов перезапусков.

3. **Startup probe для медленных приложений:** обработка длительных времён инициализации.

4. **Endpoint'ы = готовые Pod'ы:** только готовые Pod'ы получают трафик.

5. **Реальные уроки:** простой readiness probe может предотвратить многомиллионные инциденты ($1,2 млн!). Никогда не деплойте Pod без него.

---

## Что дальше?

Вы освоили readiness probe и управление endpoint'ами! Теперь вы умеете:
- Настраивать readiness probe для управления потоком трафика
- Понимать разницу между readiness, liveness и startup probe
- Реализовывать умные эндпоинты проверки здоровья
- Отлаживать проблемы с endpoint'ами Service
- Предотвращать инциденты в продакшене из-за неготовых Pod'ов

## Дополнительные материалы

- [Документация Kubernetes: настройка проверок живости, готовности и старта](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Жизненный цикл Pod'а](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-probes)
- [Endpoint Slices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)

---

**Задание выполнено!**
Вы заработали 200 XP и освоили управление endpoint'ами!
