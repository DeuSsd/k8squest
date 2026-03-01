# Разбор уровня 34: Volume Templates в StatefulSet

**Поздравляем!** Ты освоил volumeClaimTemplates в StatefulSet — ключевой инструмент для предоставления persistent, per-pod хранилища для stateful-приложений!

---

## Что ты починил

**Проблема:**
```yaml
# Все pod используют ОДИН PVC
volumes:
- name: database-storage
  persistentVolumeClaim:
    claimName: database-storage  # Все pod используют этот PVC!
```

**Результат:** Повреждение данных — все 3 postgres-pod пишут в одни и те же файлы!

**Решение:**
```yaml
# Каждый pod получает СОБСТВЕННЫЙ PVC
volumeClaimTemplates:
- metadata:
    name: database-storage
  spec:
    accessModes: [ReadWriteOnce]
    resources:
      requests:
        storage: 5Gi
```

**Результат:** Автоматически создаются 3 отдельных PVC:
- `database-storage-postgres-cluster-0`
- `database-storage-postgres-cluster-1`
- `database-storage-postgres-cluster-2`

---

## Понимание хранилища в StatefulSet

### Зачем StatefulSets нужно специальное хранилище

**Stateful-приложения:**
- Базы данных (PostgreSQL, MySQL, MongoDB)
- Message queues (Kafka, RabbitMQ)
- Распределённые системы (etcd, ZooKeeper)
- Каждому экземпляру нужна собственная persistent identity и данные

**Неверный подход (Deployment с одним PVC):**
```yaml
kind: Deployment  # Не для stateful-приложений
replicas: 3
volumes:
- persistentVolumeClaim:
    claimName: shared-data
```
Проблемы:
- Все pod пишут в одно хранилище
- Конфликты и повреждение данных
- Невозможно масштабировать независимо
- Нет стабильной идентичности pod

**Правильный подход (StatefulSet с volumeClaimTemplates):**
```yaml
kind: StatefulSet  # Для stateful-приложений
replicas: 3
volumeClaimTemplates:
- metadata:
    name: data
  spec:
    accessModes: [ReadWriteOnce]
    resources:
      requests:
        storage: 10Gi
```

Преимущества:
- Каждый pod получает выделенное хранилище
- Стабильные имена pod (pod-0, pod-1, pod-2)
- Упорядоченный деплой и масштабирование
- Persistent storage переживает перезапуски pod

---

## Глубокое погружение в volumeClaimTemplates

### Как это работает

1. **Создание StatefulSet:**
```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: web
spec:
  replicas: 3
  volumeClaimTemplates:
  - metadata:
      name: www
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests:
          storage: 1Gi
```

2. **Kubernetes автоматически создаёт PVCs:**
- `www-web-0` (для pod web-0)
- `www-web-1` (для pod web-1)
- `www-web-2` (для pod web-2)

3. **Каждый pod получает свой PVC:**
- Pod `web-0` → PVC `www-web-0`
- Pod `web-1` → PVC `www-web-1`
- Pod `web-2` → PVC `www-web-2`

### Паттерн именования PVC

```
<имя-volumeClaimTemplate>-<имя-statefulset>-<порядковый номер>
```

Примеры:
- `data-mysql-0`
- `data-mysql-1`
- `logs-app-0`
- `cache-redis-2`

### Управление жизненным циклом

**При удалении Pod:**
- Pod удаляется
- **PVC остаётся** (не удаляется!)
- Данные сохраняются

**При пересоздании Pod:**
- Новый pod получает ТОТ ЖЕ PVC
- Данные от предыдущего pod доступны
- Состояние сохраняется при перезапусках

**При масштабировании вниз:**
```bash
kubectl scale statefulset web --replicas=2
```
- Pod `web-2` удаляется
- PVC `www-web-2` **остаётся**
- Данные в безопасности для будущего масштабирования

**При масштабировании обратно:**
```bash
kubectl scale statefulset web --replicas=3
```
- Создаётся новый pod `web-2`
- Автоматически привязывается к существующему `www-web-2`
- Предыдущие данные нетронуты!

---

## Типичные ошибки

### Ошибка 1: Статический PVC в StatefulSet

```yaml
# Неверно
kind: StatefulSet
spec:
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: my-pvc  # Все pod используют это!
```

**Проблема:** Конфликты данных, повреждение или ошибки "volume already mounted"

**Исправление:** Используй volumeClaimTemplates

### Ошибка 2: Забытые volumeClaimTemplates

```yaml
# Неверно
kind: StatefulSet
spec:
  replicas: 3
  template:
    spec:
      containers:
      - volumeMounts:
        - name: data
          mountPath: /data
  # volumeClaimTemplates отсутствуют!
```

**Проблема:** У pod нет хранилища или используется emptyDir

**Исправление:** Добавь volumeClaimTemplates

### Ошибка 3: Неверный access mode

```yaml
# Неверно для StatefulSet
volumeClaimTemplates:
- spec:
    accessModes: [ReadWriteMany]  # Избыточно!
```

**Проблема:** Более дорогое хранилище, не нужно для per-pod PVC

**Исправление:** Используй ReadWriteOnce (каждый PVC монтируется одним pod)

### Ошибка 4: Ручное удаление PVCs

```bash
# Не делай этого!
kubectl delete pvc data-mysql-0
```

**Проблема:** Pod не может запуститься, данные потеряны

**Исправление:** Позволь StatefulSet управлять PVCs, при необходимости удали StatefulSet

### Ошибка 5: Отсутствие планирования роста хранилища

```yaml
# Маленький начальный размер
volumeClaimTemplates:
- spec:
    resources:
      requests:
        storage: 1Gi  # Слишком мало для базы данных!
```

**Проблема:** Закончится место, изменение размера PVC сложно

**Исправление:** Планируй ёмкость, выбирай подходящий начальный размер

---

## Реальные паттерны

### Паттерн 1: Кластер PostgreSQL

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
spec:
  serviceName: postgres
  replicas: 3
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
        env:
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        - name: PGDATA
          value: /var/lib/postgresql/data/pgdata
        ports:
        - containerPort: 5432
        volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: [ReadWriteOnce]
      storageClassName: fast-ssd
      resources:
        requests:
          storage: 100Gi
```

### Паттерн 2: Несколько volumes для одного pod

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: app
spec:
  volumeClaimTemplates:
  - metadata:
      name: data  # Данные приложения
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests:
          storage: 50Gi
  - metadata:
      name: logs  # Отдельный volume для логов
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests:
          storage: 20Gi
```

Результат:
- `data-app-0` + `logs-app-0`
- `data-app-1` + `logs-app-1`
- Каждый pod получает 2 PVC

### Паттерн 3: StatefulSet с общим ConfigMap

```yaml
apiVersion: apps/v1
kind: StatefulSet
spec:
  template:
    spec:
      containers:
      - volumeMounts:
        - name: data
          mountPath: /data  # Per-pod хранилище
        - name: config
          mountPath: /config  # Общий конфиг
      volumes:
      - name: config
        configMap:
          name: app-config  # Разделяется всеми pod
  volumeClaimTemplates:  # Per-pod хранилище
  - metadata:
      name: data
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests:
          storage: 10Gi
```

---

## Реальная история: Повреждение данных за $3,2 млн

### Инцидент: Healthcare SaaS платформа

**Компания:** Healthcare SaaS платформа
**Дата:** Сентябрь 2021
**Ущерб:** 11 часов простоя, 3200 пострадавших клиентов, $3,2 млн потерянного дохода, расследование HIPAA

### Что произошло

DevOps-команда развернула кластер PostgreSQL:

```yaml
# Deployment (должен был быть StatefulSet!)
kind: Deployment  # Неверно для базы данных!
metadata:
  name: postgres
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: postgres
        volumeMounts:
        - name: db-storage
          mountPath: /var/lib/postgresql/data
      volumes:
      - name: db-storage
        persistentVolumeClaim:
          claimName: postgres-data  # Все pod разделяют этот PVC!
```

### Хронология

**09:00** — Deployment обновлён до 3 реплик для "высокой доступности"
**09:05** — Все 3 pod запущены, все монтируют один PVC
**09:06** — Файлы базы данных повреждены (несколько процессов postgres пишут)
**09:10** — Клиенты сообщают: "Нет доступа к записям пациентов"
**09:15** — База данных полностью неработоспособна
**09:30** — Объявлено чрезвычайное положение, затронуто 3200 клиентов
**10:00** — Откат не удался (данные уже повреждены)
**12:00** — Начато восстановление из резервной копии
**14:00** — Восстановление из резервной копии не удалось (резервная копия тоже повреждена)
**16:00** — Переключились на более старую резервную копию (4 часа потери данных)
**20:00** — Сервис восстановлен, 4 часа данных пациентов безвозвратно потеряны

### Первопричины

1. **Неверный тип нагрузки:** использован Deployment вместо StatefulSet
2. **Общее хранилище:** один PVC, разделяемый всеми pod базы данных
3. **Нет валидации:** не тестировалось с несколькими репликами
4. **Плохой мониторинг:** нет алертов на конфликты файлов базы данных
5. **Проблемы с резервными копиями:** резервная копия сделана во время повреждения
6. **Недостаточное тестирование:** HA-настройка никогда не тестировалась на стейджинге

### Последствия

- $3,2 млн потерянного дохода и штрафы по SLA
- 4 часа данных пациентов безвозвратно потеряны
- Расследование HIPAA и штрафы
- Уход 15% клиентов
- Обязательный полный аудит инфраструктуры
- Реструктуризация DevOps-команды

### Правильное решение

```yaml
apiVersion: apps/v1
kind: StatefulSet  # Верно для базы данных
metadata:
  name: postgres
spec:
  serviceName: postgres
  replicas: 3
  template:
    spec:
      containers:
      - name: postgres
        volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:  # Каждый pod получает своё хранилище
  - metadata:
      name: data
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests:
          storage: 100Gi
```

### Уроки

1. **Используй StatefulSet для stateful-приложений:** никогда не используй Deployment для баз данных
2. **Каждому экземпляру нужно своё хранилище:** volumeClaimTemplates, а не общий PVC
3. **Тестируй HA-конфигурации:** проверяй работу реплик до production
4. **Мониторь блокировки файлов:** алерт на конфликты файлов базы данных
5. **Валидируй резервные копии:** регулярно тестируй восстановление
6. **Стейджинг = production:** тестируй точную production-конфигурацию

---

## Лучшие практики

### 1. Выбирай правильный тип нагрузки

```yaml
# Stateless-приложения -> Deployment
kind: Deployment
# Все pod одинаковы, постоянная идентичность не нужна

# Stateful-приложения -> StatefulSet
kind: StatefulSet
# Каждый pod уникален, нужно своё хранилище и идентичность
```

### 2. Используй подходящий StorageClass

```yaml
volumeClaimTemplates:
- spec:
    storageClassName: fast-ssd  # Для баз данных
    # fast-ssd: высокая производительность, дороже
    # standard: обычная производительность, дешевле
```

### 3. Планируй ёмкость хранилища

```yaml
resources:
  requests:
    storage: 100Gi  # Планируй с запасом!
# Лучше выделить больше, чем потом изменять размер
```

### 4. Устанавливай ограничения ресурсов

```yaml
containers:
- name: postgres
  resources:
    requests:
      memory: "4Gi"
      cpu: "2"
    limits:
      memory: "8Gi"
      cpu: "4"
```

### 5. Используй headless Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres
spec:
  clusterIP: None  # Headless service для StatefulSet
  selector:
    app: postgres
  ports:
  - port: 5432
```

### 6. Реализуй правильную стратегию резервного копирования

```yaml
# CronJob для резервных копий
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgres-backup
spec:
  schedule: "0 */6 * * *"  # Каждые 6 часов
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:14
            command: ["/backup.sh"]
            volumeMounts:
            - name: data
              mountPath: /data
              readOnly: true
```

---

## Главное

1. **StatefulSets для stateful-приложений** — базам данных и очередям нужна стабильная идентичность
2. **volumeClaimTemplates для per-pod хранилища** — каждый экземпляр получает свой PVC
3. **PVCs переживают перезапуски pod** — данные сохраняются вне жизненного цикла pod
4. **Никогда не разделяй один PVC для баз данных** — это вызывает повреждение и конфликты
5. **Планируй ёмкость хранилища заранее** — изменение размера сложно
6. **Используй headless services** — обеспечивают стабильную сетевую идентичность
7. **Тестируй HA до production** — проверяй корректную работу нескольких реплик
8. **Мониторь и делай резервные копии** — защищайся от потери данных

---

## Следующие шаги

Теперь, когда ты понимаешь хранилище в StatefulSet, тебя ждут:

- **Уровень 35:** Конфигурация StorageClass и dynamic provisioning
- **Уровень 36:** Volumes с ConfigMap и управление ключами
- **Уровень 37:** Secrets и base64-кодирование

---

**Отличная работа!** Ты освоил volumeClaimTemplates в StatefulSet. Помни: stateful-приложения требуют stateful хранилища!
