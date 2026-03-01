# Разбор миссии: HPA не может масштабироваться

## Что произошло

Ваш HorizontalPodAutoscaler (HPA) был настроен правильно, но не мог масштабироваться, потому что **metrics-server не был установлен**.

Без metrics-server Kubernetes не имеет способа узнать потребление CPU/памяти Pod, поэтому HPA не может принимать решения о масштабировании.

Это одна из самых распространённых проблем с HPA в новых кластерах!

## Как вёл себя Kubernetes

**Цепочка зависимостей HPA**:

```
HPA хочет масштабироваться
    ↓
Нужны текущие метрики CPU/памяти
    ↓
Запрашивает Metrics API
    ↓
Metrics API обслуживается metrics-server
    ↓
❌ metrics-server не установлен
    ↓
HPA показывает "<unknown>/50%"
    ↓
Не может принимать решения о масштабировании
```

**Что делает metrics-server**:

```
metrics-server работает как Deployment в namespace kube-system
    ↓
Собирает метрики ресурсов из kubelet на каждой ноде
    ↓
Агрегирует метрики (потребление CPU, памяти)
    ↓
Предоставляет их через Kubernetes Metrics API
    ↓
HPA, kubectl top и другие инструменты используют эти метрики
```

## Правильная ментальная модель

### Архитектура метрик Kubernetes

```
┌─────────────────────────────────────────────────┐
│                  kubectl top                     │
│                      HPA                         │
│            Dashboard / Monitoring                │
└────────────────────┬────────────────────────────┘
                     │ Запрос метрик
                     ↓
         ┌───────────────────────┐
         │    Metrics API        │
         │ (metrics.k8s.io/v1)   │
         └──────────┬────────────┘
                    │ Реализован с помощью
                    ↓
         ┌───────────────────────┐
         │   metrics-server      │
         │  (namespace kube-system)│
         └──────────┬────────────┘
                    │ Собирает метрики
                    ↓
    ┌───────────────────────────────────┐
    │  kubelet на каждой ноде           │
    │  (cAdvisor предоставляет          │
    │   статистику CPU/памяти container) │
    └───────────────────────────────────┘
```

### Логика масштабирования HPA

```yaml
# Конфигурация HPA
spec:
  minReplicas: 1
  maxReplicas: 5
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 50  # Цель: 50% CPU
```

**Как HPA решает масштабироваться**:

```
Текущее состояние:
- Deployment имеет 2 Pod
- Pod 1: 80% CPU
- Pod 2: 70% CPU
- Среднее: 75% CPU

Цель: 50% CPU

Вычисление HPA:
  desiredReplicas = ceil(currentReplicas × (currentMetric / targetMetric))
  desiredReplicas = ceil(2 × (75 / 50))
  desiredReplicas = ceil(2 × 1.5)
  desiredReplicas = ceil(3)
  desiredReplicas = 3

Действие: Масштабировать вверх с 2 до 3 реплик
```

**Поведение масштабирования**:

- **Масштабирование вверх**: немедленное (когда CPU > цель)
- **Масштабирование вниз**: 5-минутное окно стабилизации (предотвращение флапинга)
- **Cooldown**: 3 минуты между событиями масштабирования вверх, 5 минут для вниз

## Реальный пример инцидента

**Компания**: Мобильная игровая компания (10 млн ежедневных активных пользователей)
**Последствия**: 2-часовой простой во время запуска продукта, 100% потеря трафика
**Стоимость**: $3.5 млн потерянного дохода + $2 млн возвратов

**Что произошло**:

Команда готовилась к большому запуску игры с 10-кратным ожидаемым трафиком. Они настроили HPA для обработки нагрузки.

Они тестировали в staging (где metrics-server был установлен). Всё работало отлично!

**Сбой** (день запуска):

```
10:00 - Игра запускается
10:00 - Трафик начинает расти (50К → 100К → 200К пользователей/мин)
10:05 - CPU на 10 Pod достигает 90%
10:05 - HPA должен масштабироваться до 13 Pod... но не делает этого
10:08 - CPU достигает 100%, Pod начинают падать
10:10 - Все 10 Pod перезапускаются в цикле
10:10 - Игра полностью недоступна
10:10 - Команда срочно уведомлена
10:15 - Проверяем HPA: "unable to get metrics for resource cpu"
10:20 - Проверяем metrics-server: НЕ НАЙДЕН
10:20 - Осознание: в продакшен-кластере нет metrics-server!
10:25 - Начало установки metrics-server
10:30 - metrics-server работает
10:35 - HPA начинает работать
10:40 - Масштабируется до 180 Pod
10:50 - Сервис стабилизируется
12:00 - Полное восстановление (2 часа простоя)
```

**Первопричина**:
- **Infrastructure as Code не применялся** — staging имел metrics-server, prod нет
- **Нет чеклиста перед деплоем** — никто не проверил наличие metrics-server
- **Тестирование в неправильном окружении** — staging ≠ продакшен
- **Нет мониторинга** — нет оповещения «HPA не может масштабироваться»

**Извлечённые уроки**:
1. **Проверяйте зависимости** перед деплоем функций, которые их требуют
2. **Staging должен соответствовать продакшену** по инфраструктуре
3. **Следите за состоянием HPA** — оповещайте при сбоях масштабирования
4. **Нагрузочное тестирование с реальным масштабированием** — не только с фиксированным количеством Pod

## Команды, которые вы освоили

```bash
# Проверить статус HPA
kubectl get hpa -n <namespace>
# Смотрите TARGETS — должно показывать "X%/50%", не "<unknown>/50%"

# Описать HPA (подробный статус)
kubectl describe hpa <name> -n <namespace>

# Проверить, установлен ли metrics-server
kubectl get deployment metrics-server -n kube-system

# Установить metrics-server
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Для локальных кластеров добавить флаг insecure TLS
kubectl patch deployment metrics-server -n kube-system --type='json' \
  -p='[{"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--kubelet-insecure-tls"}]'

# Дождаться готовности metrics-server
kubectl wait --for=condition=available --timeout=60s deployment/metrics-server -n kube-system

# Проверить, работают ли метрики
kubectl top nodes           # CPU/память нод
kubectl top pods -n <ns>    # CPU/память Pod

# Следить за масштабированием HPA в реальном времени
kubectl get hpa -n <namespace> -w

# Генерировать нагрузку для запуска масштабирования (тестирование)
kubectl run -it --rm load-generator --image=busybox --restart=Never -- /bin/sh -c "while true; do wget -q -O- http://service-name; done"
```

## Лучшие практики для HPA

### Делайте:

1. **Всегда устанавливайте metrics-server**:
   ```bash
   # Включите в автоматизацию настройки кластера
   kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
   ```

2. **Устанавливайте resource requests** (HPA требует их):
   ```yaml
   resources:
     requests:
       cpu: 200m      # HPA использует это как базовый показатель
       memory: 256Mi
     limits:
       cpu: 500m
       memory: 512Mi
   ```

3. **Используйте разумный целевой уровень утилизации**:
   ```yaml
   # Хорошо: 50-70% цели (запас для всплесков)
   averageUtilization: 60

   # Плохо: 90% цели (нет запаса для пиков)
   averageUtilization: 90
   ```

4. **Устанавливайте подходящие min/max реплики**:
   ```yaml
   minReplicas: 2   # Всегда некоторая избыточность
   maxReplicas: 10  # Разумный потолок
   ```

### Не делайте:

1. **Не забывайте resource requests**:
   ```yaml
   # Плохо: нет requests = HPA не может вычислить процент
   spec:
     containers:
     - name: app
       image: myapp

   # Хорошо: requests определены
   spec:
     containers:
     - name: app
       image: myapp
       resources:
         requests:
           cpu: 100m
   ```

2. **Не устанавливайте minReplicas: 1 для критических сервисов**:
   ```yaml
   # Плохо: единая точка отказа
   minReplicas: 1

   # Хорошо: всегда имейте избыточность
   minReplicas: 2
   ```

## Что дальше?

Вы научились настраивать HPA и устанавливать необходимую зависимость — metrics-server.

Следующий уровень: стратегии rollout! Вы узнаете, как неправильная конфигурация параметров rolling update может вызывать простои.

**Главный вывод**: HPA требует metrics-server. Всегда проверяйте его установку и работу перед деплоем HPA в продакшен!
