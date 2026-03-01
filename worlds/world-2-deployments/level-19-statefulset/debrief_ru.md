# Разбор миссии: Потеря данных в stateful-приложении

## Что произошло

Вы использовали **Deployment** для базы данных, хотя он предназначен для stateless-приложений.

Базы данных — это stateful-нагрузки, которым нужны:
- Стабильные, предсказуемые имена Pod
- Постоянное хранилище, которое следует за Pod
- Упорядоченный запуск и завершение
- Стабильные сетевые идентификаторы

Deployment не предоставляет ни одной из этих гарантий, что может привести к потере данных, их повреждению и сценариям split-brain в базах данных!

## Как вёл себя Kubernetes

**Поведение Deployment** (неправильно для баз данных):

```
Deployment создаёт Pod со случайными именами:
- database-7d8f9c-abc12
- database-7d8f9c-xyz78
- database-7d8f9c-mno34

Pod удалён → Новый Pod создаётся с ДРУГИМ именем:
- database-7d8f9c-pqr56  # Другое имя!

Результат:
❌ Нет способа идентифицировать "primary" vs "replica"
❌ Конфигурация, привязанная к имени Pod, не работает
❌ Persistent volume не может следовать за идентификатором Pod
❌ Невозможны упорядоченные операции (запускать primary первым)
```

**Поведение StatefulSet** (правильно для баз данных):

```
StatefulSet создаёт Pod со стабильными порядковыми именами:
- database-0  (primary)
- database-1  (replica)
- database-2  (replica)

Pod удалён → Новый Pod создаётся с ТЕМ ЖЕ именем:
- database-0  # То же имя! Может переподключить хранилище

Результат:
✅ database-0 всегда является primary
✅ Persistent volume для database-0 остаётся с ним
✅ Упорядоченный запуск: 0 → 1 → 2
✅ Стабильный сетевой ID: database-0.database-service
```

## Правильная ментальная модель

### Stateless vs Stateful нагрузки

**Stateless** (используйте Deployment):

```
Пример веб-сервера:
┌─────────┐  ┌─────────┐  ┌─────────┐
│ web-abc │  │ web-xyz │  │ web-mno │
└─────────┘  └─────────┘  └─────────┘
     ↓            ↓            ↓
  [Нет локального состояния — все идентичны]

Любой Pod может обработать любой запрос
Pod взаимозаменяемы
Стабильная идентичность не нужна
Можно мгновенно масштабировать вверх/вниз
```

**Stateful** (используйте StatefulSet):

```
Пример базы данных:
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ database-0   │  │ database-1   │  │ database-2   │
│ (PRIMARY)    │  │ (REPLICA)    │  │ (REPLICA)    │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                  │                  │
       ↓                  ↓                  ↓
    [PV-0]            [PV-1]            [PV-2]

database-0 ВСЕГДА является primary
У каждого Pod своё постоянное хранилище
Pod НЕ взаимозаменяемы
Требуются упорядоченные операции
```

### Гарантии StatefulSet

**1. Стабильные имена Pod**:

```
Deployment:    myapp-7d8f9c-abc12  (случайный хэш)
StatefulSet:   myapp-0             (стабильный порядковый номер)
```

**2. Стабильная сетевая идентичность**:

```
DNS для Pod StatefulSet:
- database-0.database-service.k8squest.svc.cluster.local
- database-1.database-service.k8squest.svc.cluster.local
- database-2.database-service.k8squest.svc.cluster.local

Даже если Pod удалён и пересоздан, DNS-имя остаётся тем же!
```

**3. Упорядоченный запуск**:

```
StatefulSet запускает Pod по порядку:
1. Создать database-0, ждать Ready
2. Создать database-1, ждать Ready
3. Создать database-2, ждать Ready

Это критично для баз данных (primary должен запускаться первым)!
```

**4. Упорядоченное завершение**:

```
StatefulSet удаляет Pod в обратном порядке:
1. Удалить database-2, ждать Terminated
2. Удалить database-1, ждать Terminated
3. Удалить database-0, ждать Terminated

Это предотвращает потерю данных (реплики останавливаются до primary)!
```

**5. Persistent Volume для каждого Pod**:

```yaml
# StatefulSet с volumeClaimTemplates
apiVersion: apps/v1
kind: StatefulSet
spec:
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 10Gi

Создаёт:
- PVC: data-database-0 → Pod: database-0
- PVC: data-database-1 → Pod: database-1
- PVC: data-database-2 → Pod: database-2

Если Pod database-0 удалён, новый Pod database-0 получает тот же PVC!
```

### Когда использовать каждый

**Используйте Deployment**:
- Веб-серверы
- API backends (stateless)
- Batch jobs (stateless)
- Микросервисы (без локального состояния)
- Кэш-слои (могут потерять данные)

**Используйте StatefulSet**:
- Базы данных (PostgreSQL, MySQL, MongoDB)
- Очереди сообщений (Kafka, RabbitMQ)
- Распределённые кэши (Redis cluster)
- Системы консенсуса (etcd, ZooKeeper)
- Любое приложение, требующее стабильной идентичности

## Реальный пример инцидента

**Компания**: Финансовый SaaS (10 тыс. бизнес-клиентов)
**Последствия**: 3-часовой простой базы данных, повреждение данных, ущерб $5 млн+
**Стоимость**: $5 млн штрафов по SLA + расходы на экстренное восстановление + отток клиентов

**Что произошло**:

Разработчик настраивал PostgreSQL в Kubernetes. Он нашёл пример конфигурации Deployment и использовал его, не осознав, что он был для простого демо.

**Сломанная конфигурация**:

```yaml
apiVersion: apps/v1
kind: Deployment  # ❌ НЕПРАВИЛЬНО для базы данных!
metadata:
  name: postgres
spec:
  replicas: 3  # Primary + 2 реплики
  template:
    spec:
      containers:
      - name: postgres
        image: postgres:14
        volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
      volumes:
      - name: data
        emptyDir: {}  # ❌ ТЕРЯЕТ ДАННЫЕ ПРИ ПЕРЕЗАПУСКЕ POD!
```

**Каскад** (пятница, 15:00 — закрытие месяца):

```
15:00 - Нода Kubernetes испытывает memory pressure
15:00 - Kubelet вытесняет Pod postgres (postgres-abc123) с ноды
15:00 - Deployment создаёт новый Pod (postgres-xyz789) на другой ноде
15:00 - Новый Pod запускается с ПУСТЫМ emptyDir volume
15:00 - PostgreSQL инициализирует НОВУЮ пустую базу данных ❌
15:01 - Приложение подключается к новому Pod
15:01 - Приложение думает, что база данных пустая
15:01 - Приложение начинает с чистого листа (создаёт схему)
15:02 - СТАРЫЙ Pod (postgres-abc123) всё ещё работает на исходной ноде
15:02 - ДВА экземпляра postgres, РАЗНЫЕ данные ❌
15:05 - Service балансирует между обоими Pod
15:05 - Половина запросов видит старые данные, половина — новые (пустые)
15:05 - Приложение в полном хаосе
15:05 - Пользователи сообщают: "Мои данные пропали!"
15:10 - Тикеты поддержки затапливают систему (500 за 5 минут)
15:15 - Экстренная эскалация
15:20 - Команда выявляет два Pod postgres с разными данными
15:25 - Осознание: использование Deployment с emptyDir = катастрофа
15:30 - Экстренное решение: завершить все Pod postgres
15:30 - Приложение полностью недоступно ❌
15:45 - Начало процесса восстановления из резервных копий
16:00 - Определение канонических данных (сложно!)
16:30 - Восстановление из резервной копии (1 час назад)
17:00 - Ручное слияние данных из двух конфликтующих Pod
18:00 - База данных снова онлайн
18:00 - Но 1 час транзакций потерян + несоответствия данных
```

**Правильная конфигурация**:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres
spec:
  clusterIP: None  # Headless service
  selector:
    app: postgres
---
apiVersion: apps/v1
kind: StatefulSet  # ✅ ПРАВИЛЬНО для базы данных
metadata:
  name: postgres
spec:
  serviceName: postgres
  replicas: 1  # Начать с одного экземпляра
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:14
        volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
          subPath: postgres
  volumeClaimTemplates:  # ✅ Постоянное хранилище
  - metadata:
      name: data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: ssd
      resources:
        requests:
          storage: 100Gi
```

**Извлечённые уроки**:
1. **Никогда не используйте Deployment для баз данных** — всегда используйте StatefulSet
2. **Никогда не используйте emptyDir для stateful-данных** — всегда используйте PersistentVolume
3. **Тестируйте сценарии сбоев** — вытеснение Pod, сбой ноды и т.д.
4. **Следите за идентификатором базы данных** — оповещайте, если Pod postgres имеют случайные имена
5. **Имейте план восстановления** — знайте, как восстановиться после повреждения данных

## Команды, которые вы освоили

```bash
# Создать StatefulSet
kubectl apply -f statefulset.yaml

# Проверить статус StatefulSet
kubectl get statefulset -n <namespace>

# Получить имена Pod (должны быть стабильными: app-0, app-1, app-2)
kubectl get pods -n <namespace> -l app=<label>

# Описать StatefulSet
kubectl describe statefulset <name> -n <namespace>

# Проверить DNS-имена Pod
kubectl run -it --rm debug --image=busybox --restart=Never -n <namespace> -- nslookup database-0.database-service

# Масштабировать StatefulSet (масштабируется по порядку)
kubectl scale statefulset <name> --replicas=5 -n <namespace>

# Удалить StatefulSet (PVC сохраняются по умолчанию)
kubectl delete statefulset <name> -n <namespace>

# Проверить PVC, созданные StatefulSet
kubectl get pvc -n <namespace>

# Перезапустить Pod (StatefulSet пересоздаёт с тем же именем)
kubectl delete pod <name>-0 -n <namespace>
# Следите за пересозданием с тем же именем!
```

## Лучшие практики для StatefulSet

### Делайте:

1. **Используйте StatefulSet для stateful-нагрузок**:
   ```yaml
   kind: StatefulSet  # Для баз данных, очередей сообщений
   ```

2. **Всегда используйте PersistentVolume**:
   ```yaml
   volumeClaimTemplates:
   - metadata:
       name: data
     spec:
       resources:
         requests:
           storage: 10Gi
   ```

3. **Используйте headless Service**:
   ```yaml
   apiVersion: v1
   kind: Service
   spec:
     clusterIP: None  # Обязателен для DNS StatefulSet
   ```

4. **Используйте readiness probe**:
   ```yaml
   readinessProbe:
     exec:
       command: ["pg_isready", "-U", "postgres"]
   ```

### Не делайте:

1. **Не используйте Deployment для баз данных**:
   ```yaml
   # ❌ НЕПРАВИЛЬНО
   kind: Deployment
   # ✅ ПРАВИЛЬНО
   kind: StatefulSet
   ```

2. **Не используйте emptyDir для stateful-данных**:
   ```yaml
   # ❌ НЕПРАВИЛЬНО — теряет данные при перезапуске Pod
   volumes:
   - name: data
     emptyDir: {}

   # ✅ ПРАВИЛЬНО — постоянное хранилище
   volumeClaimTemplates:
   - metadata:
       name: data
   ```

3. **Не забывайте serviceName**:
   ```yaml
   # Обязательно для StatefulSet!
   spec:
     serviceName: "my-service"
   ```

## Что дальше?

Вы освоили критическое различие между Deployment (stateless) и StatefulSet (stateful), и почему базы данных нуждаются в стабильных идентификаторах.

Следующий уровень (ФИНАЛЬНЫЙ УРОВЕНЬ WORLD 2!): хаос ReplicaSet! Вы узнаете, почему ручное создание ReplicaSet без Deployment превращается в кошмар управления.

**Главный вывод**: никогда не используйте Deployment для stateful-нагрузок, таких как базы данных. Всегда используйте StatefulSet с PersistentVolume для сохранности данных и стабильных идентификаторов Pod!
