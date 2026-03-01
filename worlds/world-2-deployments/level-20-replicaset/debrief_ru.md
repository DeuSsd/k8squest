# Разбор миссии: ReplicaSet без Deployment

## Что произошло

У вас был отдельный ReplicaSet — низкоуровневый ресурс Kubernetes, который не предоставляет возможностей управления обновлениями.

Хотя ReplicaSet гарантирует работу нужного количества Pod, он не обрабатывает:
- Rolling update
- Rollback
- Декларативные изменения версий
- Историю rollout

Deployment — это рекомендованная абстракция, которая управляет ReplicaSet за вас и предоставляет все эти возможности!

## Как вёл себя Kubernetes

**Отдельный ReplicaSet** (проблема):

```
Вы создаёте: ReplicaSet (web-app-rs)
    ↓
ReplicaSet создаёт: 3 Pod
    ↓
Pod упал? ReplicaSet пересоздаёт его ✅
    ↓
Хотите обновить image?
    ↓
Вариант 1: Изменить спецификацию ReplicaSet (Pod не обновляются!) ❌
Вариант 2: Удалить все Pod вручную (простой!) ❌
Вариант 3: Создать новый ReplicaSet, удалить старый (ручная работа!) ❌
    ↓
Нет автоматических rollout, нет rollback, ручное управление
```

**Deployment** (решение):

```
Вы создаёте: Deployment (web-app)
    ↓
Deployment создаёт: ReplicaSet-v1
    ↓
ReplicaSet-v1 создаёт: 3 Pod (v1)
    ↓
Вы обновляете: меняете image в спецификации Deployment
    ↓
Deployment создаёт: ReplicaSet-v2
Deployment оркестрирует:
  - Запускает новые Pod из ReplicaSet-v2
  - Постепенно завершает Pod из ReplicaSet-v1
  - Rolling update без простоя ✅
    ↓
Хотите rollback?
    ↓
kubectl rollout undo deployment/web-app
    ↓
Deployment переключается обратно на ReplicaSet-v1 ✅
```

## Правильная ментальная модель

### Иерархия ресурсов Kubernetes

```
┌─────────────────────────────────────┐
│         Deployment                   │  ← ВЫ управляете этим
│  (Высокоуровневый, декларативный)   │
│  - Rolling update                    │
│  - Rollback                          │
│  - История версий                    │
└───────────────┬─────────────────────┘
                │ Создаёт и управляет
                ↓
┌─────────────────────────────────────┐
│         ReplicaSet                   │  ← Deployment управляет этим
│  (Средний уровень)                  │     (вы не трогаете)
│  - Обеспечивает N Pod запущенными   │
│  - Заменяет упавшие Pod             │
└───────────────┬─────────────────────┘
                │ Создаёт и управляет
                ↓
┌─────────────────────────────────────┐
│         Pod                          │  ← ReplicaSet управляет этим
│  (Низкоуровневый, эфемерный)        │     (вы не трогаете)
│  - Запускает container               │
└─────────────────────────────────────┘
```

**Уровни абстракции**:

| Ресурс | Управляется | Вы взаимодействуете? | Назначение |
|--------|-------------|----------------------|------------|
| **Deployment** | Вами | ✅ ДА | Декларативные обновления, rollout |
| **ReplicaSet** | Deployment | ❌ НЕТ | Поддержание количества реплик |
| **Pod** | ReplicaSet | ❌ НЕТ | Запуск container |

### Что происходит во время обновления

**С отдельным ReplicaSet**:

```
1. Вы создаёте ReplicaSet (v1)
   Pod: pod-abc, pod-xyz, pod-mno (все v1)

2. Хотите v2. Ваши варианты:

   Вариант A: Изменить спецификацию ReplicaSet
     kubectl set image replicaset/web-app-rs web=v2
     Результат: спецификация ReplicaSet обновлена, но POD ОСТАЮТСЯ v1! ❌
     (ReplicaSet не пересоздаёт Pod при изменении спецификации)

   Вариант B: Удалить Pod вручную
     kubectl delete pod pod-abc pod-xyz pod-mno
     Результат: ReplicaSet пересоздаёт с v2 ✅
     Проблема: полный простой во время пересоздания! ❌

   Вариант C: Создать новый ReplicaSet вручную
     kubectl apply -f replicaset-v2.yaml
     Теперь у вас ДВА ReplicaSet (v1 и v2) запущены!
     Нужно вручную удалить старый
     Нужно вручную оркестрировать rolling update
     Много ручной работы! ❌
```

**С Deployment** (автоматически!):

```
1. Вы создаёте Deployment (v1)
   Deployment создаёт: ReplicaSet-abc123 (v1)
   Pod: pod-abc, pod-xyz, pod-mno (все v1)

2. Хотите v2:
   kubectl set image deployment/web-app web=v2

   Deployment автоматически:
   - Создаёт ReplicaSet-xyz789 (v2)
   - Запускает 1 Pod из RS-xyz789
   - Ждёт готовности
   - Завершает 1 Pod из RS-abc123
   - Повторяет, пока все Pod не станут v2
   - Сохраняет RS-abc123 для rollback (масштабирован до 0)

   Результат: Rolling update без простоя! ✅

3. Хотите rollback?
   kubectl rollout undo deployment/web-app

   Deployment автоматически:
   - Масштабирует RS-abc123 (v1) обратно вверх
   - Масштабирует RS-xyz789 (v2) вниз

   Результат: мгновенный rollback! ✅
```

### Deployment управляет версиями ReplicaSet

```
После 3 деплоев:

kubectl get replicasets
NAME                DESIRED   CURRENT   READY
web-app-7d8f9c      0         0         0      # v1 (старый, сохранён для истории)
web-app-6c5b8d      0         0         0      # v2 (старый, сохранён для истории)
web-app-5a4e7f      3         3         3      # v3 (текущий, активный)
                    ↑ Текущая версия имеет реплики
                    ↑ Старые версии сохраняются при 0 для быстрого rollback
```

## Реальный пример инцидента

**Компания**: E-commerce стартап (серия A, 50 тыс. ежедневных пользователей)
**Последствия**: 2-часовой простой во время критического запуска продукта
**Стоимость**: $200 тыс. потерянных продаж + неудавшееся мероприятие по запуску

**Что произошло**:

Младший DevOps-инженер был назначен для деплоя нового сервиса каталога продуктов. Он нашёл пример ReplicaSet в туториале и использовал его.

**Инцидент** (день запуска продукта):

```
10:00 - Начало мероприятия по запуску (пресса, клиенты, инвесторы)
10:00 - Маркетинг генерирует массивный трафик на сайт
10:15 - Обнаружен критический баг в сервисе каталога (неправильные цены!)
10:15 - Разработано экстренное исправление (catalog:1.0.1)
10:20 - DevOps пытается обновить:
        kubectl set image replicaset/catalog-v1 catalog=catalog:1.0.1
10:20 - Команда выполнена успешно ✅
10:21 - DevOps проверяет: kubectl get pods
        Pod всё ещё запускают catalog:1.0 ❌
10:21 - "Почему не обновилось??"
10:25 - Осознание: ReplicaSet не обновляет существующие Pod!
10:25 - Решение: удалить все Pod, пусть ReplicaSet пересоздаст
10:26 - kubectl delete pods -l app=catalog
10:26 - ВСЕ 10 Pod каталога удалены
10:26 - Сайт показывает "Catalog Unavailable" для ВСЕХ пользователей
10:27 - ReplicaSet начинает создавать новые Pod
10:28 - Pod запускаются (30-секундная инициализация)
10:29 - Первые Pod готовы
10:31 - Все 10 Pod готовы
10:31 - Сервис восстановлен
        Но 5 минут полного простоя во время мероприятия по запуску! ❌
```

**Почему это было катастрофично**:
- **Мероприятие по запуску продукта** — пресса, инвесторы, клиенты наблюдали
- **Несколько обновлений требовалось** — баги найдены во время высококрупного события
- **Простой при каждом обновлении** — по 5 минут каждый раз
- **Нет rollback** — пришлось «чинить вперёд» (нельзя откатиться к v1.0)
- **Репутационный ущерб** — восприятие «ненадёжной платформы»

**Что пользователи испытывали**:

```
10:00 - Воодушевление от запуска
10:26 - Ошибка "Catalog Unavailable"
10:27 - Начинаются жалобы в социальных сетях
10:31 - Сайт снова работает
11:15 - "Catalog Unavailable" СНОВА
11:20 - "Эта компания вообще готова к продакшену?"
```

**Исправление**:

```yaml
# Преобразовать в Deployment
apiVersion: apps/v1
kind: Deployment  # ✅ ПРАВИЛЬНО
metadata:
  name: catalog
spec:
  replicas: 10
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1  # Держать 9 Pod запущенными во время обновления
      maxSurge: 2        # Можно создать 2 дополнительных Pod
  selector:
    matchLabels:
      app: catalog
  template:
    metadata:
      labels:
        app: catalog
    spec:
      containers:
      - name: catalog
        image: catalog:1.0.2
        readinessProbe:  # ✅ Добавлено
          httpGet:
            path: /healthz
            port: 8080
```

**Извлечённые уроки**:
1. **Всегда используйте Deployment** — никогда не создавайте ReplicaSet напрямую
2. **Тестируйте процесс деплоя** — практикуйте деплои в staging перед продакшеном
3. **Используйте rolling update** — деплои без простоя
4. **Имейте план rollback** — `kubectl rollout undo`
5. **Обучение имеет значение** — убедитесь, что команда знает лучшие практики

## Команды, которые вы освоили

```bash
# Создать Deployment (рекомендуется)
kubectl create deployment web-app --image=myapp:v1 --replicas=3

# Обновить image Deployment (запускает rolling update)
kubectl set image deployment/web-app myapp=myapp:v2

# Проверить статус rollout
kubectl rollout status deployment/web-app

# Просмотреть историю rollout
kubectl rollout history deployment/web-app

# Откатиться к предыдущей версии
kubectl rollout undo deployment/web-app

# Откатиться к конкретной ревизии
kubectl rollout undo deployment/web-app --to-revision=2

# Приостановить rollout (для тестирования canary)
kubectl rollout pause deployment/web-app

# Возобновить rollout
kubectl rollout resume deployment/web-app

# Проверить ReplicaSet Deployment
kubectl get replicasets -l app=webapp

# Редактировать Deployment (декларативное обновление)
kubectl edit deployment web-app

# Масштабировать Deployment
kubectl scale deployment web-app --replicas=5

# НЕ делайте этого (создание отдельного ReplicaSet)
kubectl create -f replicaset.yaml  # ❌ Используйте Deployment вместо этого!
```

## Лучшие практики

### Делайте:

1. **Всегда используйте Deployment** (не ReplicaSet):
   ```yaml
   kind: Deployment  # ✅
   ```

2. **Пусть Deployment управляет ReplicaSet**:
   ```bash
   # Вы управляете Deployment
   kubectl create deployment ...

   # Deployment управляет ReplicaSet (вы их не трогаете)
   ```

3. **Используйте декларативные обновления**:
   ```bash
   # Обновите deployment.yaml
   kubectl apply -f deployment.yaml
   ```

4. **Настройте стратегию rolling update**:
   ```yaml
   strategy:
     type: RollingUpdate
     rollingUpdate:
       maxUnavailable: 1
       maxSurge: 1
   ```

5. **Используйте команды rollout**:
   ```bash
   kubectl rollout status/history/undo deployment/<name>
   ```

### Не делайте:

1. **Не создавайте отдельные ReplicaSet**:
   ```yaml
   kind: ReplicaSet  # ❌ Используйте Deployment вместо этого
   ```

2. **Не редактируйте ReplicaSet вручную**:
   ```bash
   # ❌ Не делайте так
   kubectl edit replicaset web-app-abc123

   # ✅ Делайте так
   kubectl edit deployment web-app
   ```

3. **Не удаляйте ReplicaSet Deployment**:
   ```bash
   # ❌ Не удаляйте вручную
   kubectl delete replicaset web-app-abc123

   # ✅ Позвольте Deployment управлять ими
   ```

## Когда вы могли бы использовать ReplicaSet напрямую?

**Почти никогда!**

Редкие случаи:
- **Кастомные контроллеры** — создание оператора, которому нужно управлять ReplicaSet
- **Обучение/отладка** — понимание того, как Kubernetes работает внутри
- **Legacy-системы** — поддержка очень старых конфигураций (мигрируйте на Deployment!)

**Для 99.9% случаев использования**: используйте Deployment!

## Сравнение ресурсов

| Возможность | ReplicaSet | Deployment |
|-------------|-----------|------------|
| Поддержание количества реплик | ✅ | ✅ |
| Замена упавших Pod | ✅ | ✅ |
| Rolling update | ❌ | ✅ |
| Возможность rollback | ❌ | ✅ |
| Настройка стратегии обновления | ❌ | ✅ |
| История rollout | ❌ | ✅ |
| Декларативные обновления | ❌ | ✅ |
| **Рекомендуется для продакшена** | ❌ | ✅ |

## Поздравления!

Вы завершили **WORLD 2: Deployments & Scaling**!

Вы освоили:
- Rollback Deployment
- Liveness и readiness probe
- HorizontalPodAutoscaler
- Стратегии rollout
- PodDisruptionBudget
- Blue-green deployment
- Canary deployment
- StatefulSet для stateful-нагрузок
- Почему использовать Deployment (а не ReplicaSet)

**Всего XP заработано в World 2**: 2 000 XP
**Всего XP за карьеру**: 3 450 XP
**Завершено уровней**: 20/50

**Дальше: World 3 — Networking & Services** (уровни 21-30)

Вы узнаете:
- Типы Service (ClusterIP, NodePort, LoadBalancer)
- Ingress контроллеры
- Network policy
- Проблемы DNS
- Основы service mesh

**Главный вывод**: Deployment — это абстракция, которую следует использовать. Они управляют ReplicaSet за вас и предоставляют rolling update, rollback и декларативное управление. Никогда не создавайте ReplicaSet напрямую!
