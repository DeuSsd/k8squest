# Разбор уровня 23: DNS-разрешение в Kubernetes

## Что произошло?

Вы исправили **ошибку DNS-разрешения**, при которой Pod не мог подключиться к Service, потому что использовал неверное имя хоста!

Это одна из самых распространённых проблем в Kubernetes — предполагать, что имена Service'ов совпадают с тем, что вы думаете, вместо того чтобы проверить реальные имена.

DNS в Kubernetes работает автоматически, но нужно использовать ПРАВИЛЬНОЕ имя Service!

---

## Ментальная модель: DNS в Kubernetes

### Как работает DNS в Kubernetes:

Каждый Service автоматически получает DNS-записи:

```
<service-name>.<namespace>.svc.cluster.local
```

**Примеры:**
```
database-service.k8squest.svc.cluster.local  # Полный FQDN
database-service.k8squest                    # Сокращённый
database-service                             # Только в том же namespace
```

### Процесс DNS-разрешения:

```
1. Pod делает запрос к "database-service"
   ↓
2. CoreDNS получает запрос
   ↓
3. Ищет: <name>.<current-namespace>.svc.cluster.local
   ↓
4. Возвращает ClusterIP Service
   ↓
5. Pod подключается к ClusterIP
   ↓
6. kube-proxy маршрутизирует к Pod'у
```

---

## Типичные DNS-паттерны

### Паттерн 1: Тот же namespace (короткое имя)
```yaml
# Service в namespace: k8squest
apiVersion: v1
kind: Service
metadata:
  name: database-service
  namespace: k8squest

# Pod в том же namespace может использовать:
- h database-service  # Работает!
```

### Паттерн 2: Разные namespace (FQDN)
```yaml
# Service в namespace: production
apiVersion: v1
kind: Service
metadata:
  name: api-service
  namespace: production

# Pod в namespace: staging нуждается в:
- h api-service.production  # Работает!
- h api-service.production.svc.cluster.local  # Тоже работает!
- h api-service  # Не работает! (ищет в namespace staging)
```

### Паттерн 3: Внешние сервисы
```yaml
# Для внешних баз данных/API:
- h database.example.com  # Обычное DNS-разрешение
```

---

## Реальный инцидент: чувствительная к регистру катастрофа

### Компания: платформа финансовых услуг (2021)
**Последствия:** 6 часов простоя, потери $200 000

**Что произошло:**
- Команда задеплоила микросервисы с соглашением по именованию
- Service: "PaymentProcessor" (camelCase)
- Клиентский код использовал: "paymentprocessor" (строчные буквы)
- Имена Service'ов в Kubernetes чувствительны к регистру!
- **DNS-запросы тихо проваливались**
- Обработка платежей прекратилась

**Хронология:**
- 09:00 — деплой завершён успешно
- 09:15 — первые ошибки платежей
- 10:00 — жалобы клиентов нарастают
- 11:00 — инженеры проверяют логи Pod'ов (таймауты соединений)
- 12:00 — проверяют Service (существует и здоров!)
- 13:00 — наконец проверяют DNS: `nslookup paymentprocessor` → не найден
- 14:00 — обнаруживают несовпадение регистра
- 15:00 — исправлено и передеплоено

**Исправление:**
```yaml
# Неправильный подход:
metadata:
  name: PaymentProcessor  # CamelCase

# Правильный подход:
metadata:
  name: payment-processor  # kebab-case (соглашение Kubernetes)
```

**Урок:** Используйте строчные буквы с дефисами для всех имён ресурсов Kubernetes!

---

## Методы отладки DNS

### Тест 1: Проверьте существование Service
```bash
kubectl get svc -n k8squest
# Убедитесь в точном имени Service
```

### Тест 2: DNS-разрешение из Pod'а
```bash
kubectl exec -it app-client -n k8squest -- nslookup database-service

# Ожидаемый вывод:
# Server: 10.96.0.10
# Address: 10.96.0.10:53
#
# Name: database-service.k8squest.svc.cluster.local
# Address: 10.100.200.50
```

### Тест 3: Полный FQDN
```bash
kubectl exec -it app-client -n k8squest -- \
  nslookup database-service.k8squest.svc.cluster.local
```

### Тест 4: Проверьте CoreDNS
```bash
kubectl get pods -n kube-system | grep coredns
# Должны быть запущены Pod'ы CoreDNS
```

### Тест 5: Тест связности
```bash
kubectl exec -it app-client -n k8squest -- \
  curl http://database-service:5432
```

---

## Лучшие практики Kubernetes DNS

### 1. Используйте строчные буквы с дефисами
```yaml
# Хорошо:
name: my-service
name: api-gateway
name: database-primary

# Плохо:
name: MyService
name: API_Gateway
name: databasePrimary
```

### 2. Описательные имена Service'ов
```yaml
# Хорошо:
name: user-authentication-service
name: payment-processor-api
name: database-postgresql

# Плохо:
name: svc1
name: api
name: db
```

### 3. Документируйте DNS-имена
```yaml
metadata:
  name: payment-api
  annotations:
    dns-name: "payment-api.production.svc.cluster.local"
    short-name: "payment-api (только в том же namespace)"
```

### 4. Используйте переменные окружения
```yaml
# Вместо хардкода:
command: ["curl", "http://api-service:8080"]

# Используйте env-переменные:
env:
- name: API_SERVICE_HOST
  value: api-service
- name: API_SERVICE_PORT
  value: "8080"
command: ["curl", "http://$(API_SERVICE_HOST):$(API_SERVICE_PORT)"]
```

### 5. Тестируйте DNS в процессе разработки
```yaml
# Добавьте отладочный контейнер:
- name: debug
  image: busybox
  command: ["sleep", "3600"]

# Затем тестируйте DNS:
kubectl exec debug -- nslookup my-service
```

---

## Типы DNS-записей в Kubernetes

### Запись ClusterIP Service:
```
database-service.k8squest.svc.cluster.local → 10.100.200.50 (ClusterIP)
```

### Записи headless Service (clusterIP: None):
```
database-service.k8squest.svc.cluster.local → 10.244.1.5 (Pod 1)
                                            → 10.244.2.8 (Pod 2)
                                            → 10.244.3.2 (Pod 3)
```

### Записи Pod (StatefulSet):
```
pod-0.database-service.k8squest.svc.cluster.local → 10.244.1.5
pod-1.database-service.k8squest.svc.cluster.local → 10.244.2.8
```

---

## Вопросы для собеседования

**В: «Как работает DNS в Kubernetes?»**

**О:** «CoreDNS работает в namespace kube-system и предоставляет DNS для кластера. Service'ы получают автоматические A-записи в формате `<service>.<namespace>.svc.cluster.local`. Pod'ы могут использовать короткие имена в одном namespace или FQDN для межнеймспейсного взаимодействия.»

**В: «Pod не может подключиться к Service. Как отлаживать?»**

**О:** «Сначала проверяю имя Service через `kubectl get svc`. Затем тестирую DNS-разрешение из Pod'а через `nslookup <service-name>`. Проверяю, запущен ли CoreDNS в kube-system. Убеждаюсь, что Pod использует правильное имя Service — оно чувствительно к регистру!»

**В: «В чём разница между короткими именами и FQDN?»**

**О:** «Короткие имена (например, `my-service`) работают только в том же namespace. FQDN (например, `my-service.production.svc.cluster.local`) работают между namespace'ами. Короткие имена удобны, а FQDN — явны и понятнее.»

---

## Чему вы научились

- Формат Kubernetes DNS — `<service>.<namespace>.svc.cluster.local`
- Короткие имена vs FQDN — когда что использовать
- Отладка DNS — nslookup, проверка Service'а
- Типичные ошибки — чувствительность к регистру, неверные имена
- Роль CoreDNS — автоматический DNS для Service'ов

---

## Следующие шаги

- Исследуйте headless service (следующий уровень)
- Изучите DNS-записи StatefulSet
- Разберитесь с межнеймспейсным обнаружением Service'ов
- Попрактикуйтесь с ExternalName Service

---

**Помните:** Имена Service'ов чувствительны к регистру и должны совпадать точно. Когда сомневаетесь, `kubectl get svc` — ваш лучший друг!

Поздравляем с освоением DNS в Kubernetes!
