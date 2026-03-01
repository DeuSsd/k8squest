# Уровень 30: Headless Service и DNS StatefulSet — Разбор задания

## Обзор задания

**Цель:** Настроить headless Service для StatefulSet, чтобы Pod'ы могли общаться между собой по стабильным DNS-именам.

**XP:** 250
**Сложность:** Средняя
**Концепции:** Headless Service (clusterIP: None), DNS StatefulSet, стабильная сетевая идентичность

---

## Что вы обнаружили

Pod'ы вашего StatefulSet не могли общаться между собой по предсказуемым DNS-именам. Приложение ожидало достичь каждый Pod по имени вида `pod-0.service-name`, но DNS-разрешение не работало.

**Сломанная конфигурация:**
```yaml
# ❌ СЛОМАНО: Обычный ClusterIP Service
apiVersion: v1
kind: Service
metadata:
  name: web-cluster
spec:
  clusterIP: 10.96.100.50  # ❌ Имеет виртуальный IP (не headless)
  selector:
    app: web-cluster
  ports:
  - port: 80
```

**Почему это не работает для StatefulSet:**
1. Обычный ClusterIP Service получает виртуальный IP (10.96.100.50)
2. DNS разрешает имя Service в этот виртуальный IP
3. Трафик балансируется к случайным Pod'ам
4. **Per-pod DNS-имена не работают** (web-0.web-cluster возвращает NXDOMAIN)
5. Pod'ы StatefulSet не могут находить друг друга по имени

**Решение:**
```yaml
# ✅ ИСПРАВЛЕНО: Headless Service
apiVersion: v1
kind: Service
metadata:
  name: web-cluster
spec:
  clusterIP: None  # ✅ Нет виртуального IP (headless)
  selector:
    app: web-cluster
  ports:
  - port: 80
```

**Как это работает:**
1. Service имеет `clusterIP: None` (headless)
2. Виртуальный IP не назначается
3. DNS возвращает IP Pod'ов напрямую
4. **Per-pod DNS-имена работают!** (web-0.web-cluster → IP Pod'а web-0)
5. Каждый Pod имеет стабильную сетевую идентичность

**DNS-разрешение:**
```
# Headless service DNS:
web-0.web-cluster.k8squest.svc.cluster.local → 10.244.1.5 (Pod web-0)
web-1.web-cluster.k8squest.svc.cluster.local → 10.244.1.6 (Pod web-1)
web-2.web-cluster.k8squest.svc.cluster.local → 10.244.1.7 (Pod web-2)

# DNS Service'а (возвращает все IP Pod'ов):
web-cluster.k8squest.svc.cluster.local → [10.244.1.5, 10.244.1.6, 10.244.1.7]
```

---

## Подробное погружение в headless Service

### Что такое headless Service?

Headless Service — это Kubernetes Service без ClusterIP (виртуального IP-адреса). Вместо балансировки трафика к Pod'ам он предоставляет прямые DNS-записи для каждого Pod'а.

**Определение:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: my-service
spec:
  clusterIP: None  # ← Это делает Service "headless"
  selector:
    app: my-app
  ports:
  - port: 80
```

**Ключевая характеристика:** `clusterIP: None`

### Обычный Service vs Headless Service

#### Обычный ClusterIP Service

```
┌────────────────────────────────────────────────┐
│ Клиент запрашивает:                            │
│   web-service.default.svc.cluster.local        │
│           ↓                                     │
│   DNS возвращает: 10.96.50.100 (ClusterIP)    │
│           ↓                                     │
│   kube-proxy балансирует к Pod'ам:             │
│   ┌──────────┬──────────┬──────────┐          │
│   │  Pod A   │  Pod B   │  Pod C   │          │
│   └──────────┴──────────┴──────────┘          │
│                                                 │
│ ✅ Один виртуальный IP                        │
│ ✅ Балансировка нагрузки                      │
│ ❌ Нет per-pod DNS                            │
│ ❌ Нельзя нацелить на конкретный Pod          │
└────────────────────────────────────────────────┘
```

#### Headless Service

```
┌────────────────────────────────────────────────┐
│ Клиент запрашивает:                            │
│   web-service.default.svc.cluster.local        │
│           ↓                                     │
│   DNS возвращает ВСЕ IP Pod'ов (A-записи):    │
│   [10.1.1.5, 10.1.1.6, 10.1.1.7]              │
│   (без балансировки, клиент выбирает сам)      │
│                                                 │
│ Per-pod DNS тоже работает:                     │
│   pod-0.web-service → 10.1.1.5                │
│   pod-1.web-service → 10.1.1.6                │
│   pod-2.web-service → 10.1.1.7                │
│           ↓                                     │
│   ┌──────────┬──────────┬──────────┐          │
│   │  Pod 0   │  Pod 1   │  Pod 2   │          │
│   └──────────┴──────────┴──────────┘          │
│                                                 │
│ ❌ Нет виртуального IP                        │
│ ❌ Нет балансировки нагрузки                  │
│ ✅ Service discovery                           │
│ ✅ Per-pod DNS-имена                          │
│ ✅ Прямое нацеливание на конкретный Pod       │
└────────────────────────────────────────────────┘
```

### Таблица сравнения

| Функция | Обычный Service | Headless Service |
|---------|----------------|------------------|
| **Значение ClusterIP** | IP-адрес (например, 10.96.50.100) | None |
| **Виртуальный IP** | ✅ Да | ❌ Нет |
| **Балансировка нагрузки** | ✅ Да (kube-proxy) | ❌ Нет |
| **DNS Service'а** | Возвращает ClusterIP | Возвращает все IP Pod'ов |
| **Per-pod DNS** | ❌ Нет | ✅ Да |
| **Правила kube-proxy** | ✅ Создаются | ❌ Не создаются |
| **Лучший для** | Deployment'ы (stateless) | StatefulSet'ы (stateful) |
| **Случай использования** | Веб-серверы, API | Базы данных, кластеры |

---

## DNS-соглашение StatefulSet

### Формат DNS-имён

Для StatefulSet с headless service:

```
<pod-name>.<service-name>.<namespace>.svc.<cluster-domain>
```

**Пример:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: mysql-service
  namespace: production
spec:
  clusterIP: None

---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
  namespace: production
spec:
  serviceName: mysql-service
  replicas: 3
```

**DNS-имена:**
```
# Полные DNS-имена:
mysql-0.mysql-service.production.svc.cluster.local
mysql-1.mysql-service.production.svc.cluster.local
mysql-2.mysql-service.production.svc.cluster.local

# Короткие имена (внутри того же namespace):
mysql-0.mysql-service
mysql-1.mysql-service
mysql-2.mysql-service

# DNS Service'а (возвращает все IP Pod'ов):
mysql-service.production.svc.cluster.local
```

---

## Реальный инцидент: катастрофа миграции MongoDB на $3,2 млн

**Компания:** DataFlow Inc. (аналитическая платформа)
**Дата:** август 2023
**Последствия:** $3,2 млн потерянной выручки + массовый отток клиентов

### Предыстория

DataFlow мигрировала кластер MongoDB в Kubernetes:
- **3-узловой MongoDB replica set** (1 primary, 2 secondary)
- **500 ГБ аналитических данных клиентов**
- **$40 млн годовой выручки** зависело от этой базы

### Попытка архитектуры

```yaml
# ❌ СЛОМАНО: Обычный ClusterIP Service (не headless!)
apiVersion: v1
kind: Service
metadata:
  name: mongodb
spec:
  # ❌ ОТСУТСТВУЕТ: clusterIP: None
  selector:
    app: mongodb
  ports:
  - port: 27017
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mongodb
spec:
  serviceName: mongodb
  replicas: 3
```

**Фатальная ошибка:** отсутствие `clusterIP: None`!

### Хронология инцидента

**Пятница, 2:00** — Деплой MongoDB StatefulSet. Pod'ы стартовали: mongodb-0, mongodb-1, mongodb-2.

**2:15** — Инициализация replica set:
```javascript
rs.initiate({
  _id: "rs0",
  members: [
    { _id: 0, host: "mongodb-0.mongodb:27017" },
    { _id: 1, host: "mongodb-1.mongodb:27017" },
    { _id: 2, host: "mongodb-2.mongodb:27017" }
  ]
})
// Результат: "errmsg": "Couldn't resolve host mongodb-0.mongodb"
```

❌ **Per-pod DNS не работает! Service не headless!**

**2:20** — Попытка обойти: использование IP Pod'ов:
```javascript
rs.initiate({
  _id: "rs0",
  members: [
    { _id: 0, host: "10.244.1.5:27017" },  // IP mongodb-0
    { _id: 1, host: "10.244.1.6:27017" },  // IP mongodb-1
    { _id: 2, host: "10.244.1.7:27017" }   // IP mongodb-2
  ]
})
// Успех: { "ok": 1 }
```

**2:30** — Начинается миграция данных. 500 ГБ. Ожидаемое время: 4 часа.

**6:45** — Миграция завершена на 95%. 25 ГБ осталось.

**6:52** — Kubernetes переносит Pod: узел с mongodb-1 освобождается для обслуживания. Pod mongodb-1 завершается. Новый mongodb-1 стартует на другом узле. **Новый IP: 10.244.2.8** (был 10.244.1.6).

**6:53** — Replica set сломан:
```
mongodb-0 не может подключиться к 10.244.1.6:27017 (старый IP mongodb-1)
Replica set теряет кворум!
```

**6:55** — Ошибки записи начались:
```
MongoError: not master and slaveOk=false
```
Все записи завершаются ошибкой!

**7:15** — Осознание:
```bash
kubectl get service mongodb
# CLUSTER-IP = 10.96.100.50 (а не None!)
# Service не headless!
```

**7:20** — Попытка аварийного исправления:
```bash
kubectl patch service mongodb -p '{"spec":{"clusterIP":"None"}}'
# ОШИБКА: поле clusterIP неизменяемо!
```

**7:25** — Рискованное исправление:
```bash
kubectl delete service mongodb
kubectl apply -f headless-service.yaml  # clusterIP: None
```

**7:30** — Реконфигурация replica set с DNS-именами:
```javascript
cfg = rs.conf()
cfg.members[0].host = "mongodb-0.mongodb:27017"  // DNS-имя
cfg.members[1].host = "mongodb-1.mongodb:27017"
cfg.members[2].host = "mongodb-2.mongodb:27017"
rs.reconfig(cfg)
```

**7:40** — Обнаружена несогласованность данных:
```bash
db.analytics.count()  # mongodb-0: 12,450,382
db.analytics.count()  # mongodb-1: 12,449,201  (на 1181 запись меньше)
db.analytics.count()  # mongodb-2: 12,448,905  (на 1477 записей меньше)
```

**8:00** — Решение восстановить из бэкапа. Потеря 6 часов данных.

### Ущерб

- **$3,2 млн потерянной выручки** (8 часов простоя)
- **$400 тыс. возврата клиентам** (потеряны данные)
- **8 часов полного простоя**
- **6 часов потерянных данных** (аналитика для 15 000 клиентов)
- **3 крупных клиента** расторгли контракты (итого $2 млн ARR)

### Правильная конфигурация

```yaml
# ✅ ПРАВИЛЬНО: Headless Service
apiVersion: v1
kind: Service
metadata:
  name: mongodb
spec:
  clusterIP: None  # ← КРИТИЧНО для StatefulSet'ов!
  selector:
    app: mongodb
  ports:
  - port: 27017

---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mongodb
spec:
  serviceName: mongodb  # Должно совпадать с именем headless service
  replicas: 3
```

**Скрипт инициализации:**
```javascript
// ✅ Используйте DNS-имена (переживают перенос Pod'а)
rs.initiate({
  _id: "rs0",
  members: [
    { _id: 0, host: "mongodb-0.mongodb:27017" },  // ✅ DNS-имя
    { _id: 1, host: "mongodb-1.mongodb:27017" },  // ✅ DNS-имя
    { _id: 2, host: "mongodb-2.mongodb:27017" }   // ✅ DNS-имя
  ]
})

// ❌ НИКОГДА не используйте IP Pod'ов!
// Они меняются при переносе!
```

### Извлечённые уроки

1. **Всегда используйте headless service для StatefulSet'ов:** `clusterIP: None` обязателен
2. **Никогда не используйте IP Pod'ов в конфигурации:** IP меняются при переносе Pod'а, всегда используйте DNS-имена
3. **Тестируйте перенос Pod'ов до продакшена:** удалите Pod, убедитесь, что приложение всё ещё работает
4. **Автоматизируйте валидацию:**
```bash
if [[ $(kubectl get svc mongodb -o jsonpath='{.spec.clusterIP}') != "None" ]]; then
  echo "ОШИБКА: Service должен быть headless!"
  exit 1
fi
```
5. **Документируйте требования StatefulSet'а:** чеклист для headless service'ов

---

## Типичные случаи использования headless Service'ов

### 1. Кластеры баз данных

**MongoDB Replica Set:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: mongo
spec:
  clusterIP: None
  selector:
    app: mongo
  ports:
  - port: 27017
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mongo
spec:
  serviceName: mongo
  replicas: 3
  template:
    spec:
      containers:
      - name: mongo
        image: mongo:5.0
        command:
        - mongod
        - --replSet=rs0
```

**Инициализация:**
```javascript
rs.initiate({
  _id: "rs0",
  members: [
    { _id: 0, host: "mongo-0.mongo:27017" },
    { _id: 1, host: "mongo-1.mongo:27017" },
    { _id: 2, host: "mongo-2.mongo:27017" }
  ]
})
```

### 2. Очереди сообщений

**Кластер Kafka:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: kafka
spec:
  clusterIP: None
  selector:
    app: kafka
  ports:
  - port: 9092
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: kafka
spec:
  serviceName: kafka
  replicas: 3
  template:
    spec:
      containers:
      - name: kafka
        image: confluentinc/cp-kafka:latest
        env:
        - name: POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
        - name: KAFKA_ADVERTISED_LISTENERS
          value: PLAINTEXT://$(POD_NAME).kafka:9092
```

### 3. Распределённые системы

**Кластер etcd:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: etcd
spec:
  clusterIP: None
  selector:
    app: etcd
  ports:
  - name: client
    port: 2379
  - name: peer
    port: 2380
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: etcd
spec:
  serviceName: etcd
  replicas: 3
  template:
    spec:
      containers:
      - name: etcd
        image: quay.io/coreos/etcd:v3.5
        command:
        - etcd
        - --name=$(POD_NAME)
        - --initial-advertise-peer-urls=http://$(POD_NAME).etcd:2380
        - --advertise-client-urls=http://$(POD_NAME).etcd:2379
        - --initial-cluster=etcd-0=http://etcd-0.etcd:2380,etcd-1=http://etcd-1.etcd:2380,etcd-2=http://etcd-2.etcd:2380
        env:
        - name: POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
```

---

## Лучшие практики

### 1. Всегда используйте headless Service для StatefulSet'ов

```yaml
# ✅ ТАК:
apiVersion: v1
kind: Service
metadata:
  name: my-statefulset-svc
spec:
  clusterIP: None  # Всегда для StatefulSet'ов!
  selector:
    app: my-app

# ❌ НЕ ТАК:
spec:
  # clusterIP: 10.96.100.50  # Неверно для StatefulSet'ов!
```

### 2. Используйте DNS-имена, никогда не используйте IP Pod'ов

```javascript
// ✅ ТАК:
rs.initiate({
  members: [
    { host: "mongo-0.mongo:27017" },  // DNS-имя
    { host: "mongo-1.mongo:27017" },
    { host: "mongo-2.mongo:27017" }
  ]
})

// ❌ НЕ ТАК:
rs.initiate({
  members: [
    { host: "10.244.1.5:27017" },  // IP меняется при переносе!
  ]
})
```

### 3. Совпадение serviceName в StatefulSet

```yaml
apiVersion: v1
kind: Service
metadata:
  name: database  # ← Имя Service'а

---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: db
spec:
  serviceName: database  # ← Должно совпадать с именем Service'а!
```

### 4. Тестируйте per-pod DNS до продакшена

```bash
for i in 0 1 2; do
  kubectl run dns-test --rm -it --image=busybox:1.28 -- \
    nslookup my-app-$i.my-service
done
```

### 5. Комбинируйте headless и обычный Service'ы

```yaml
# Headless service для StatefulSet (per-pod DNS)
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None
  selector:
    app: mysql

---
# Обычный service для трафика на чтение (балансировка)
apiVersion: v1
kind: Service
metadata:
  name: mysql-read
spec:
  selector:
    app: mysql
  ports:
  - port: 3306

# Использование:
# Запись в мастер: mysql-0.mysql-headless:3306
# Чтение из любой реплики: mysql-read:3306 (балансировка)
```

### 6. Init-контейнеры для проверки DNS

```yaml
apiVersion: apps/v1
kind: StatefulSet
spec:
  template:
    spec:
      initContainers:
      - name: verify-dns
        image: busybox:1.28
        command:
        - sh
        - -c
        - |
          # Ждём готовности DNS
          until nslookup $(hostname).my-service; do
            echo "Ждём DNS..."
            sleep 2
          done
          echo "DNS готов!"
```

---

## Руководство по устранению неполадок

### Проблема 1: «Невозможно разрешить DNS-имя Pod'а»

**Диагностика:**
```bash
kubectl get service my-service -o yaml | grep clusterIP
```

**Решение:**
```bash
# Нужно пересоздать (изменить clusterIP нельзя!)
kubectl delete service my-service
kubectl apply -f headless-service.yaml  # с clusterIP: None
```

### Проблема 2: «Невозможно изменить Service на headless»

**Симптом:**
```bash
$ kubectl patch service my-service -p '{"spec":{"clusterIP":"None"}}'
The Service "my-service" is invalid: spec.clusterIP: Invalid value: "None": field is immutable
```

**Решение:**
```bash
# Удалить и пересоздать
kubectl delete service my-service
kubectl apply -f - <<EOF
apiVersion: v1
kind: Service
metadata:
  name: my-service
spec:
  clusterIP: None
  selector:
    app: my-app
EOF
```

### Проблема 3: «Pod'ы не находят друг друга после переноса»

**Диагностика:**
```bash
# Проверяем, использует ли replica set IP или DNS-имена
kubectl exec mongo-0 -- mongosh --eval "rs.conf()"
```

**Решение:**
```javascript
// Реконфигурируем с DNS-именами
cfg = rs.conf()
cfg.members[0].host = "mongo-0.mongo:27017"  // DNS-имя
cfg.members[1].host = "mongo-1.mongo:27017"
cfg.members[2].host = "mongo-2.mongo:27017"
rs.reconfig(cfg)
```

---

## Ключевые выводы

1. **Headless Service имеет `clusterIP: None`:** нет виртуального IP, DNS возвращает IP Pod'ов напрямую.

2. **StatefulSet'ы требуют headless Service'ов:** для стабильных per-pod DNS-имён.

3. **Формат DNS:** `pod-name.service-name.namespace.svc.cluster.local`

4. **Никогда не используйте IP Pod'ов в конфигурации:** IP меняются при переносе — используйте DNS-имена.

5. **Обычный Service возвращает случайный Pod:** headless Service позволяет нацелиться на конкретный Pod.

### Чеклист StatefulSet + Headless Service

Перед деплоем в продакшен:

- [ ] **Service имеет `clusterIP: None`**
- [ ] **`serviceName` StatefulSet совпадает с именем Service**
- [ ] **Приложение использует DNS-имена** (не IP Pod'ов)
- [ ] **Протестировано per-pod DNS-разрешение**
- [ ] **Протестирован перенос Pod'а** (удалите Pod, убедитесь, что приложение работает)
- [ ] **Init-контейнеры проверяют DNS** перед стартом приложения
- [ ] **Мониторинг DNS-разрешения настроен**

### Типичные ошибки

❌ **Забыть `clusterIP: None`** — Service не предоставит per-pod DNS
❌ **Использовать IP Pod'ов** — IP меняются при переносе, ломая приложения
❌ **Несовпадающие имена Service'ов** — `serviceName` StatefulSet должен совпадать с именем Service
❌ **Тестировать только один раз** — тестируйте перенос, удаление, сбои Pod'ов
❌ **Нет валидации** — автоматизируйте проверки headless Service'а

---

## Что дальше?

Вы завершили World 3: Networking & Services! Теперь вы знаете:
- Service selector и метки
- NodePort для внешнего доступа
- DNS-разрешение и именование
- Маршрутизация Ingress
- NetworkPolicy для управления трафиком
- Session affinity для stateful приложений
- Кросс-неймспейсная коммуникация
- Readiness probe и endpoint'ы
- LoadBalancer vs NodePort
- Headless Service для StatefulSet'ов

## Дополнительные материалы

- [Kubernetes: Headless Services](https://kubernetes.io/docs/concepts/services-networking/service/#headless-services)
- [StatefulSet Basics](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/)
- [DNS для Service'ов и Pod'ов](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)
- [MongoDB на Kubernetes](https://www.mongodb.com/kubernetes)

---

**World 3 завершён!**
Вы заработали 250 XP и освоили headless Service и DNS StatefulSet!

Вы получили **2 300 XP** за World 3: Networking & Services!
