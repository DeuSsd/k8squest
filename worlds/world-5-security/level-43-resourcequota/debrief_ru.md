# УРОВЕНЬ 43: Kubernetes ResourceQuota и управление ресурсами

**Поздравляем!** Ты освоил ResourceQuota — незаменимый инструмент для мультиарендных кластеров и контроля расходов!

---

## Что ты исправил

**Проблема:**
```yaml
# Квота разрешает всего 2 CPU суммарно
spec:
  hard:
    requests.cpu: "2"

# Pod запрашивает 2.5 CPU
resources:
  requests:
    cpu: "2500m"  # 2.5 CPU > 2 квота = ОТКЛОНЕНО!
```

**Результат:** Pod застрял в Pending, ошибка "exceeded quota"

**Решение:**
```yaml
# Уменьшено до уровня квоты
resources:
  requests:
    cpu: "500m"  # 0.5 CPU < 2 квота = ПРИНЯТО
    memory: "512Mi"
  limits:
    cpu: "1"
    memory: "1Gi"
```

**Результат:** Pod успешно запланирован, квота соблюдается

---

## Понимание ResourceQuota

### Что такое ResourceQuota?

**Определение:** Жёсткие лимиты на суммарное потребление ресурсов в рамках namespace

**Назначение:**
1. **Мультиарендность:** Справедливое разделение ресурсов между командами
2. **Контроль расходов:** Предотвращение неуправляемых облачных счетов
3. **Стабильность:** Защита кластера от исчерпания ресурсов
4. **Планирование мощностей:** Соблюдение организационных политик

### Область действия

- **На namespace:** Каждый namespace имеет свою квоту
- **Суммарно:** Для всех объектов в namespace
- **Проверка при создании:** Kubernetes отклоняет объекты, превышающие квоту

---

## Типы ResourceQuota

### 1. Квоты на вычислительные ресурсы

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: compute-quota
  namespace: production
spec:
  hard:
    # Квоты CPU
    requests.cpu: "10"  # Суммарный запрос CPU ≤ 10 ядер
    limits.cpu: "20"  # Суммарный лимит CPU ≤ 20 ядер

    # Квоты памяти
    requests.memory: "20Gi"  # Суммарный запрос памяти ≤ 20Gi
    limits.memory: "40Gi"  # Суммарный лимит памяти ≤ 40Gi
```

**Что это принудительно ограничивает:**
- Все Pod'ы суммарно могут запросить не более 10 CPU
- Все Pod'ы суммарно могут иметь лимит не более 20 CPU
- Аналогично для памяти

### 2. Квоты на хранилище

```yaml
spec:
  hard:
    requests.storage: "500Gi"  # Суммарный запрос в PVC
    persistentvolumeclaims: "10"  # Не более 10 PVC
```

### 3. Квоты на количество объектов

```yaml
spec:
  hard:
    pods: "50"  # Не более 50 Pod'ов
    services: "10"  # Не более 10 Service'ов
    configmaps: "20"  # Не более 20 ConfigMap'ов
    secrets: "20"  # Не более 20 Secret'ов
    replicationcontrollers: "10"
    deployments.apps: "10"
    statefulsets.apps: "5"
```

### 4. Области применения квот

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: best-effort-quota
spec:
  hard:
    pods: "10"
  scopes:
  - BestEffort  # Только Pod'ы без requests/limits
```

**Области:**
- `Terminating`: Pod'ы с activeDeadlineSeconds
- `NotTerminating`: Pod'ы без activeDeadlineSeconds
- `BestEffort`: Pod'ы без requests/limits
- `NotBestEffort`: Pod'ы с requests или limits

---

## Requests vs Limits

### Requests (гарантированные ресурсы)

```yaml
resources:
  requests:
    cpu: "500m"
    memory: "512Mi"
```

**Что означает:**
- **Планировщик:** На узле должно быть доступно это количество
- **Гарантия:** Kubernetes резервирует эти ресурсы
- **QoS:** Определяет класс Quality of Service
- **Квота:** Учитывается в квоте namespace

**При планировании Pod'а:**
- Kubernetes ищет узел с ≥500m CPU доступных
- Резервирует 500m CPU и 512Mi памяти
- Другие Pod'ы не могут использовать зарезервированные ресурсы

### Limits (максимум ресурсов)

```yaml
resources:
  limits:
    cpu: "1"
    memory: "1Gi"
```

**Что означает:**
- **Максимум:** Контейнер не может превысить это значение
- **CPU:** Throttling при превышении (cgroups)
- **Memory:** Pod убивается при превышении (OOMKilled)
- **Квота:** Также учитывается в квоте

**Применение:**
- **CPU:** Контейнер throttling, но продолжает работать
- **Memory:** Контейнер убивается и перезапускается

### Request = Limit (QoS Guaranteed)

```yaml
resources:
  requests:
    memory: "1Gi"
  limits:
    memory: "1Gi"  # Одинаковое значение
```

**Преимущества:**
- **Класс QoS Guaranteed** — наивысший приоритет
- **Последний для вытеснения** при нехватке ресурсов на узле
- **Предсказуемая** производительность

---

## Единицы ресурсов

### Единицы CPU

| Запись | Значение | Ядер |
|--------|---------|------|
| `1` | 1 CPU-ядро | 1.0 |
| `500m` | 500 millicores | 0.5 |
| `100m` | 100 millicores | 0.1 |
| `2500m` | 2500 millicores | 2.5 |
| `0.5` | Полядра | 0.5 |

**1 CPU = 1000 millicores (m)**

### Единицы памяти

| Запись | Бинарные (рекомендуется) | Десятичные |
|--------|------------------------|-----------|
| 1 Кибибайт | `1Ki` = 1024 байт | `1K` = 1000 байт |
| 1 Мебибайт | `1Mi` = 1024² байт | `1M` = 1000² байт |
| 1 Гибибайт | `1Gi` = 1024³ байт | `1G` = 1000³ байт |
| 1 Тебибайт | `1Ti` = 1024⁴ байт | `1T` = 1000⁴ байт |

**Предпочтительно:** Ki, Mi, Gi, Ti (бинарные, стандарт IEC)

---

## Реальная история: Счёт облака на $200 тыс.

### Инцидент: Неконтролируемое потребление ресурсов

**Компания:** Быстро растущий стартап
**Дата:** Март 2023
**Последствия:** Неожиданный счёт на $200 тыс., коллапс кластера

### Что произошло

**Настройка:**
- Общий Kubernetes-кластер для разработки
- **ResourceQuotas не настроены**
- Все разработчики могут деплоить в любой namespace

**Хронология:**

**Пн 09:00** — Разработчик тестирует функцию автомасштабирования
**Пн 09:15** — Баг в autoscaler: масштабирует до 1000 Pod'ов вместо 10
**Пн 09:20** — Каждый Pod запрашивает 2 CPU + 4Gi памяти
**Пн 09:25** — Cluster autoscaler видит нехватку ресурсов
**Пн 09:30** — Autoscaler добавляет 50 новых узлов (r5.4xlarge, $1.34/ч каждый)
**Пн 09:35** — Всё равно недостаточно, добавляет ещё 50
**Пн 10:00** — Работают 150 узлов ($201/ч суммарно)
**Пн 11:00** — Pod'ы других команд вытеснены (нехватка ресурсов)
**Пн 12:00** — Production-сервисы затронуты
**Пн 13:00** — Наконец замечены алерты
**Пн 13:30** — Экстренное реагирование, Pod'ы удалены
**Недельный счёт** — $28 944 за тестовую нагрузку (должно было быть ~$500)
**Итоговый ущерб** — $200 тыс. до установки лимитов

### Первопричины

1. **Нет ResourceQuota** — Неограниченные запросы ресурсов
2. **Нет процесса проверки** — Прямые деплои в кластер
3. **Нет алертов на расходы** — Неконтролируемые затраты не обнаружены
4. **Общий кластер** — Production и dev смешаны
5. **Нет LimitRange** — Нет лимитов ресурсов по умолчанию

### Исправление, которое предотвратило бы инцидент

```yaml
# Квота для namespace разработки
apiVersion: v1
kind: ResourceQuota
metadata:
  name: dev-quota
  namespace: development
spec:
  hard:
    requests.cpu: "20"  # Не более 20 CPU суммарно
    requests.memory: "40Gi"  # Не более 40Gi памяти
    pods: "100"  # Не более 100 Pod'ов

---
# Также добавить LimitRange для дефолтов
apiVersion: v1
kind: LimitRange
metadata:
  name: dev-limits
  namespace: development
spec:
  limits:
  - max:
      cpu: "2"  # Ни один Pod не может получить > 2 CPU
      memory: "4Gi"
    default:
      cpu: "100m"  # По умолчанию, если не указано
      memory: "128Mi"
    type: Container
```

**С такими квотами:**
- 1000 Pod'ов разработчика были бы заблокированы на уровне ~100 Pod'ов
- Максимальный ущерб: 100 Pod'ов × 2 CPU = 200 CPU (vs 2000 CPU)
- Стоимость: ~$2000 (vs $200 000) — в 100 раз дешевле!
- Другие команды не пострадали бы

### Уроки

1. **Всегда используй ResourceQuota** — Для каждого namespace
2. **Разделяй dev и prod** — Разные кластеры или строгие квоты
3. **Устанавливай дефолтные лимиты** — LimitRange для значений по умолчанию
4. **Мониторинг расходов** — Алерты на аномальные траты
5. **Процессы проверки** — Не разрешай прямые деплои
6. **Лимиты на Pod'ы** — Ограничивай общее количество Pod'ов

---

## Лучшие практики ResourceQuota

### 1. Устанавливай квоты для всех namespace'ов

```yaml
# Production — консервативно
apiVersion: v1
kind: ResourceQuota
metadata:
  name: prod-quota
  namespace: production
spec:
  hard:
    requests.cpu: "50"
    requests.memory: "100Gi"
    pods: "200"

---
# Development — щедрее
apiVersion: v1
kind: ResourceQuota
metadata:
  name: dev-quota
  namespace: development
spec:
  hard:
    requests.cpu: "20"
    requests.memory: "40Gi"
    pods: "100"
```

### 2. Используй LimitRange для дефолтов

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: default-limits
spec:
  limits:
  - max:  # Максимум на контейнер
      cpu: "2"
      memory: "4Gi"
    min:  # Минимум на контейнер
      cpu: "10m"
      memory: "16Mi"
    default:  # Если лимит не задан
      cpu: "500m"
      memory: "512Mi"
    defaultRequest:  # Если запрос не задан
      cpu: "100m"
      memory: "128Mi"
    type: Container
```

### 3. Мониторинг использования квоты

```bash
# Проверить все квоты
kubectl get resourcequota --all-namespaces

# Детальный статус квоты
kubectl describe resourcequota -n production

# Следить за использованием квоты
watch kubectl get resourcequota -n production
```

### 4. Устанавливай и requests, и limits

```yaml
resources:
  requests:  # Для планирования
    cpu: "500m"
    memory: "512Mi"
  limits:  # Для принудительного ограничения
    cpu: "1"
    memory: "1Gi"
```

### 5. Подбирай оптимальный размер ресурсов

Не завышай запросы:
```yaml
# Слишком высоко (расточительно)
requests:
  cpu: "4"
  memory: "8Gi"

# Оптимальный размер
requests:
  cpu: "100m"  # Начни с малого
  memory: "128Mi"
```

### 6. Используй Vertical Pod Autoscaler (VPA)

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: my-app-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: my-app
  updatePolicy:
    updateMode: "Auto"  # Автоматически подбирает размер
```

---

## Диагностика проблем с квотой

### Проверь статус квоты

```bash
kubectl describe resourcequota compute-quota -n k8squest
```

Вывод:
```
Name:            compute-quota
Namespace:       k8squest
Resource         Used  Hard
--------         ----  ----
limits.cpu       1     4
limits.memory    1Gi   4Gi
pods             1     10
requests.cpu     500m  2       — Использование vs лимит
requests.memory  512Mi 2Gi
```

### Проверь события Pod'а

```bash
kubectl describe pod my-pod -n k8squest
```

Ищи:
```
Warning  FailedScheduling  ... exceeded quota: compute-quota, requested: requests.cpu=2500m
```

### Список всех Pod'ов в namespace

```bash
# Посмотреть, что потребляет квоту
kubectl get pods -n k8squest -o custom-columns=\
NAME:.metadata.name,\
CPU_REQ:.spec.containers[*].resources.requests.cpu,\
MEM_REQ:.spec.containers[*].resources.requests.memory
```

---

## Краткая справка

### Типичные конфигурации квот

| Среда | CPU-запросы | Запросы памяти | Pod'ы |
|-------|------------|----------------|-------|
| **Development** | 10-20 | 20-40Gi | 50-100 |
| **Staging** | 20-50 | 40-100Gi | 100-200 |
| **Production** | 50-200 | 100-500Gi | 200-1000 |

### Ориентировочные размеры ресурсов

| Нагрузка | CPU-запрос | Запрос памяти |
|---------|-----------|--------------|
| **Минимальные** (sidecar) | 10m | 32Mi |
| **Небольшие** (простое веб) | 100m | 128Mi |
| **Средние** (типичное приложение) | 500m | 512Mi |
| **Большие** (база данных) | 2 | 4Gi |

---

## Ключевые выводы

1. **Используй ResourceQuota везде** — Защита от неконтролируемого потребления
2. **Устанавливай реалистичные квоты** — На основе реальных потребностей
3. **Requests для планирования** — Гарантии, учитываются в квоте
4. **Limits для безопасности** — Максимальное потребление, предотвращает монополизацию
5. **Следи за использованием квоты** — Отслеживай объём потребления
6. **Используй LimitRange** — Устанавливай дефолты для контейнеров без requests/limits
7. **Подбирай оптимальный размер нагрузок** — Отслеживай реальное потребление, корректируй
8. **Разделяй среды** — Разные квоты для dev/staging/prod

---

## Что дальше

Теперь, когда ты понимаешь ResourceQuota, ты готов к:

- **Уровень 44:** NetworkPolicy — управление сетевым трафиком
- **Уровень 45:** Node Affinity — продвинутое планирование Pod'ов
- **Уровень 46:** Taints и Tolerations — ограничения планирования на узлах

---

**Отличная работа!** Ты освоил управление ресурсами — критически важный навык для production Kubernetes!
