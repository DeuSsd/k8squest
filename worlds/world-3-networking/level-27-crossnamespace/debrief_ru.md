# Уровень 27: Коммуникация Service'ов между namespace'ами — Разбор задания

## Обзор задания

**Цель:** Исправить frontend-приложение, не способное подключиться к backend Service в другом namespace, используя правильный формат DNS FQDN.

**XP:** 250
**Сложность:** Средняя
**Концепции:** Кросс-неймспейсная коммуникация, Kubernetes DNS, FQDN, service discovery

---

## Что вы обнаружили

Вы задеплоили frontend-приложение в namespace `k8squest`, которому нужно было вызывать backend API в namespace `backend-ns`. Оба сервиса работали корректно, endpoint'ы существовали, сетевая связность была в порядке. Тем не менее каждый API-вызов от frontend завершался ошибкой DNS-разрешения.

Виновник? Frontend использовал короткое имя Service'а (`api-service`), которое работает только внутри того же namespace.

**Сломанная конфигурация:**
```yaml
# Pod frontend в namespace k8squest
command: ['sh', '-c', 'wget -q -O- http://api-service']
```

**Проблема:**
- Frontend пытается разрешить: `api-service`
- Kubernetes DNS ищет: `api-service.k8squest.svc.cluster.local`
- Но Service реально находится в: namespace `backend-ns`
- Результат: DNS-разрешение провалилось — «could not resolve host»

---

## Первопричина: пространственная привязка DNS

### Понимание DNS в Kubernetes

Kubernetes запускает внутренний DNS-сервер (CoreDNS), обеспечивающий service discovery. Каждый Service получает DNS-запись, но формат DNS-имени зависит от того, обращаетесь ли вы к Service в том же namespace или в другом.

**Архитектура DNS:**

```
┌─────────────────────────────────────────────────┐
│  CoreDNS (namespace kube-system)                │
│  DNS-сервер: 10.96.0.10                         │
│                                                  │
│  DNS-записи:                                     │
│  • api-service.backend-ns.svc.cluster.local     │
│    → 10.96.15.23                                │
│  • frontend-service.k8squest.svc.cluster.local  │
│    → 10.96.20.45                                │
└─────────────────────────────────────────────────┘
                      ▲
                      │ DNS-запрос
                      │
┌─────────────────────┴─────────────────────┐
│  Pod (в namespace k8squest)               │
│  /etc/resolv.conf:                        │
│    nameserver 10.96.0.10                  │
│    search k8squest.svc.cluster.local      │
│           svc.cluster.local               │
│           cluster.local                   │
└───────────────────────────────────────────┘
```

### DNS search-домены

Когда Pod пытается разрешить короткое имя вроде `api-service`, Kubernetes использует **DNS search-домены** для построения кандидатов FQDN:

**Файл /etc/resolv.conf Pod'а:**
```
nameserver 10.96.0.10
search k8squest.svc.cluster.local svc.cluster.local cluster.local
options ndots:5
```

**Процесс DNS-разрешения для «api-service»:**

1. **Первая попытка:** `api-service.k8squest.svc.cluster.local`
   - Ищет Service в namespace k8squest
   - Service там не существует → NXDOMAIN

2. **Вторая попытка:** `api-service.svc.cluster.local`
   - Неоднозначно (какой namespace?)
   - Не является корректным запросом → NXDOMAIN

3. **Третья попытка:** `api-service.cluster.local`
   - Не является записью Service
   - → NXDOMAIN

4. **Финальная попытка:** `api-service` как есть
   - Не является корректным DNS-именем
   - → Разрешение ПРОВАЛИЛОСЬ

**Результат:** «wget: bad address 'api-service'»

### Почему для разных namespace'ов нужен FQDN

**Тот же namespace (работает с коротким именем):**
```
Frontend в k8squest → api-service → Разрешается в: api-service.k8squest.svc.cluster.local ✅
```

**Другой namespace (нужен FQDN):**
```
Frontend в k8squest → api-service → Разрешается в: api-service.k8squest.svc.cluster.local ❌
                                    (Service реально в backend-ns!)

Frontend в k8squest → api-service.backend-ns → Разрешается корректно ✅
```

---

## Объяснение исправления

**Что вы изменили:**

```yaml
# ДО (сломано)
command: ['sh', '-c', 'wget -q -O- http://api-service']

# ПОСЛЕ (решение)
command: ['sh', '-c', 'wget -q -O- http://api-service.backend-ns.svc.cluster.local']
```

**Формат DNS FQDN:**

```
<service-name>.<namespace>.svc.<cluster-domain>
     |              |        |         |
     |              |        |         +-- DNS-суффикс кластера (по умолчанию: cluster.local)
     |              |        +------------ Поддомен Service
     |              +--------------------- Namespace, в котором находится Service
     +------------------------------------ Имя Service'а
```

**Почему исправление работает:**

1. Frontend запрашивает: `http://api-service.backend-ns.svc.cluster.local`
2. DNS-запрос идёт в CoreDNS
3. CoreDNS ищет: Service «api-service» в namespace «backend-ns»
4. Возвращает ClusterIP: 10.96.15.23
5. Frontend подключается к ClusterIP
6. kube-proxy маршрутизирует к Pod'у backend
7. Успех! ✅

---

## Реальный инцидент: катастрофа миграции на микросервисы

**Компания:** SaaS-платформа (программное обеспечение для управления проектами)
**Дата:** март 2023
**Последствия:** 8 часов простоя, 15 000 затронутых пользователей, $890 тыс. штрафов по SLA

### Что произошло

Компания мигрировала с монолита на микросервисы. Они решили использовать изоляцию по namespace'ам:

- Namespace `frontend`: веб-интерфейс, мобильный API
- Namespace `backend`: сервисы бизнес-логики
- Namespace `data`: сервисы баз данных, кэширование

**Фаза 1 (1-я неделя):** Команда задеплоила первый микросервис `user-service` в namespace `backend`.

```yaml
apiVersion: v1
kind: Service
metadata:
  name: user-service
  namespace: backend
spec:
  selector:
    app: user-service
  ports:
  - port: 8080
```

**Фаза 2 (2-я неделя):** Команда frontend обновила код для вызова нового микросервиса:

```javascript
// Код frontend (работает в namespace 'frontend')
const API_URL = 'http://user-service:8080/api/users';  // ❌ КОРОТКОЕ ИМЯ!
```

```yaml
# ConfigMap frontend
apiVersion: v1
kind: ConfigMap
metadata:
  name: frontend-config
  namespace: frontend
data:
  API_URL: "http://user-service:8080"    # ❌ КОРОТКОЕ ИМЯ!
```

### Проблема

Команды тестировали независимо:

**Команда backend (тест):**
```bash
kubectl run test -n backend --image=curlimages/curl -- curl http://user-service:8080/health
# Работало отлично! ✅
```

**Команда frontend (тест):**
```bash
kubectl port-forward -n frontend service/web-frontend 3000:80
# Frontend загружался нормально ✅
# Но они НЕ тестировали реальные API-вызовы!
```

**Деплой в продакшен (суббота, 2:00):**

- 2:00 — задеплоен обновлённый frontend
- 2:05 — все страницы, связанные с пользователями, начали выдавать ошибки
- 2:10 — страница входа сломана
- 2:20 — панель управления пользователями недоступна

**Пользовательский опыт:**
```
Пользователь пытается войти → Frontend вызывает http://user-service:8080/auth
                             → DNS: «could not resolve host: user-service»
                             → Ошибка: «Service temporarily unavailable»
```

### Хронология

**2:00** — задеплоен Frontend v2.0
**2:05** — сбои входа пользователей (5/минуту)
**2:10** — скачок сбоев (500+/минуту)
**2:15** — дежурный инженер вызван по тревоге (95% сбоев входа)
**2:30** — команда проверяет сервис аутентификации (выглядит здоровым)
**3:00** — сетевая команда проверяет связность (всё зелёное)
**3:30** — кто-то проверяет логи Pod'а frontend:
```
Error: getaddrinfo ENOTFOUND user-service
Error: getaddrinfo ENOTFOUND user-service
```
**3:45** — подозрение на DNS-проблему
**4:00** — проверено DNS-разрешение из Pod'а frontend:
```bash
kubectl exec web-frontend-xxx -n frontend -- nslookup user-service
# Возвращает: NXDOMAIN (не найдено)
```
**4:15** — осознали, что user-service в другом namespace!
**4:30** — задеплоено горячее исправление с FQDN
**5:00** — сервисы восстановлены

### Ущерб

- **8 часов простоя**
- **15 000 пользователей** не могли войти в свои аккаунты
- **$890 тыс. штрафов по SLA** (нарушена гарантия uptime 99,9%)
- **Репутационный ущерб**

### Горячее исправление

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: frontend-config
  namespace: frontend
data:
  API_URL: "http://user-service.backend.svc.cluster.local:8080"  # ✅ FQDN
```

### Долгосрочные улучшения

1. **Соглашения по именованию Service'ов:**
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: service-directory
  namespace: kube-public
data:
  user-service: "user-service.backend.svc.cluster.local"
  auth-service: "auth-service.backend.svc.cluster.local"
  database: "postgres-service.data.svc.cluster.local"
```

2. **Стандарт переменных окружения:**
```yaml
env:
- name: USER_SERVICE_URL
  value: "http://user-service.backend.svc.cluster.local:8080"
- name: AUTH_SERVICE_URL
  value: "http://auth-service.backend.svc.cluster.local:8080"
```

3. **Интеграционное тестирование кросс-неймспейсной связности перед продакшеном**

4. **Валидация DNS в CI/CD:**
```yaml
# Helm-валидация
{{- if not (contains "." .Values.userServiceUrl) }}
  {{- fail "userServiceUrl must be FQDN (include namespace)" }}
{{- end }}
```

### Извлечённые уроки

1. **Тестируйте кросс-неймспейсную коммуникацию:** не только внутри каждого namespace
2. **Всегда используйте FQDN для разных namespace'ов:** короткие имена работают только в одном namespace
3. **Документируйте топологию namespace'ов:** какие Service'ы в каких namespace'ах
4. **Мониторьте DNS-ошибки:** оповещайте на NXDOMAIN-ответы

---

## Подробное погружение в Kubernetes DNS

### Типы DNS-записей

Kubernetes создаёт несколько типов DNS-записей:

#### 1. DNS-записи Service (A-записи)

```bash
# Service: api-service в namespace backend-ns
# Получает A-запись:
api-service.backend-ns.svc.cluster.local → 10.96.15.23 (ClusterIP)
```

#### 2. DNS-записи Pod (A-записи)

```bash
# Pod с IP 10.244.1.5 в namespace backend-ns
# Получает A-запись:
10-244-1-5.backend-ns.pod.cluster.local → 10.244.1.5
```

#### 3. Записи headless Service (A-запись на каждый Pod)

```bash
# Headless service (clusterIP: None)
api-service.backend-ns.svc.cluster.local → 10.244.1.5
                                         → 10.244.1.6
                                         → 10.244.1.7
```

### Компоненты FQDN

```
api-service.backend-ns.svc.cluster.local
    |          |        |       |
    |          |        |       +-- Домен кластера (настраиваемый)
    |          |        +---------- Поддомен Service/Pod
    |          +------------------- Namespace
    +------------------------------- Имя ресурса (Service/Pod)
```

**Домен кластера:**
- По умолчанию: `cluster.local`
- Настраивается в kubelet: `--cluster-domain=example.com`

### DNS-разрешение в разных сценариях

**Внутри одного namespace (k8squest):**

```bash
# Все варианты работают:
curl http://api-service
curl http://api-service.k8squest
curl http://api-service.k8squest.svc
curl http://api-service.k8squest.svc.cluster.local
```

**Между namespace'ами (k8squest → backend-ns):**

```bash
# Работают:
curl http://api-service.backend-ns
curl http://api-service.backend-ns.svc
curl http://api-service.backend-ns.svc.cluster.local

# НЕ работает:
curl http://api-service
# DNS ищет: api-service.k8squest.svc.cluster.local (не тот namespace!)
```

### DNS-конфигурация Pod'а

Каждый Pod получает DNS, настроенный через `/etc/resolv.conf`:

```bash
kubectl exec frontend-app -n k8squest -- cat /etc/resolv.conf
```

Результат:
```
nameserver 10.96.0.10
search k8squest.svc.cluster.local svc.cluster.local cluster.local
options ndots:5
```

**Объяснение:**
- `nameserver`: IP-адрес CoreDNS Service
- `search`: DNS search-домены (добавляются к коротким именам)
- `ndots:5`: если имя содержит менее 5 точек — сначала пробуют search-домены

---

## Паттерны кросс-неймспейсной коммуникации

### Паттерн 1: Frontend → Backend → Database

```yaml
# Деплоймент frontend
env:
- name: API_URL
  value: "http://api-service.backend.svc.cluster.local:8080"

# Деплоймент backend
env:
- name: DATABASE_URL
  value: "postgres://db-service.data.svc.cluster.local:5432/mydb"
```

### Паттерн 2: Мультитенантная изоляция

```yaml
# Tenant A
env:
- name: AUTH_SERVICE
  value: "http://auth-service.shared-services.svc.cluster.local"

# Tenant B (то же)
env:
- name: AUTH_SERVICE
  value: "http://auth-service.shared-services.svc.cluster.local"
```

### Паттерн 3: Изоляция окружений

```yaml
# Dev-приложение
env:
- name: DATABASE_URL
  value: "postgres://dev-db.databases.svc.cluster.local:5432"

# Prod-приложение
env:
- name: DATABASE_URL
  value: "postgres://prod-db.databases.svc.cluster.local:5432"
```

---

## Соображения безопасности

### NetworkPolicy для кросс-неймспейсного доступа

По умолчанию Pod'ы могут обращаться к Service'ам в любом namespace. Используйте NetworkPolicy для ограничения:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-access-policy
  namespace: backend
spec:
  podSelector:
    matchLabels:
      tier: api
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: frontend    # Только namespace frontend
    ports:
    - protocol: TCP
      port: 8080
```

---

## Отладка кросс-неймспейсных DNS-проблем

### 1. Проверьте DNS-разрешение

```bash
# Из Pod'а frontend
kubectl exec frontend-app -n k8squest -- nslookup api-service
# Должно завершиться неудачей: NXDOMAIN

kubectl exec frontend-app -n k8squest -- nslookup api-service.backend-ns.svc.cluster.local
# Должно успешно вернуть ClusterIP
```

### 2. Проверьте DNS-конфигурацию

```bash
kubectl exec frontend-app -n k8squest -- cat /etc/resolv.conf
kubectl get pods -n kube-system -l k8s-app=kube-dns
```

### 3. Убедитесь, что Service существует

```bash
kubectl get service api-service -n backend-ns
kubectl get endpoints api-service -n backend-ns
```

### 4. Проверьте логи CoreDNS

```bash
kubectl logs -n kube-system -l k8s-app=kube-dns | grep NXDOMAIN
```

---

## Лучшие практики

### 1. Всегда используйте FQDN для разных namespace'ов

```yaml
# ❌ ПЛОХО: зависит от одного namespace
env:
- name: API_URL
  value: "http://api-service:8080"

# ✅ ХОРОШО: явный namespace
env:
- name: API_URL
  value: "http://api-service.backend.svc.cluster.local:8080"
```

### 2. Документируйте расположение Service'ов

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: service-directory
  namespace: kube-public
data:
  services.yaml: |
    frontend:
      - web-ui
      - mobile-api
    backend:
      - user-service
      - auth-service
    data:
      - postgres-service
      - redis-service
```

### 3. Используйте переменные окружения

```yaml
# Не захардкоживайте URL в коде приложения
env:
- name: USER_SERVICE_URL
  value: "http://user-service.backend.svc.cluster.local:8080"
- name: AUTH_SERVICE_URL
  value: "http://auth-service.backend.svc.cluster.local:8080"
```

### 4. Валидируйте в CI/CD

```bash
#!/bin/bash
# Проверяем, что все URL Service'ов используют FQDN для кросс-неймспейсного

SERVICE_URLS=$(grep -r "http://" k8s/ | grep -o "http://[^:]*")

for url in $SERVICE_URLS; do
  service=$(echo $url | sed 's|http://||')
  if [[ ! "$service" =~ \. ]]; then
    echo "ERROR: $service использует короткое имя (добавьте namespace!)"
    exit 1
  fi
done

echo "✅ Все URL Service'ов используют FQDN"
```

---

## Ключевые выводы

1. **Правила DNS-именования:**
   - Тот же namespace: `service-name` (короткое имя работает)
   - Другой namespace: `service-name.namespace.svc.cluster.local` (FQDN обязателен)
   - Полный формат: `<service>.<namespace>.svc.<cluster-domain>`

2. **DNS search-домены:**
   - Pod'ы получают search-домены: `namespace.svc.cluster.local`, `svc.cluster.local`, `cluster.local`
   - Короткие имена расширяются с помощью search-доменов
   - По умолчанию ищет только текущий namespace

3. **Почему важен FQDN:**
   - Явный namespace предотвращает ошибки разрешения
   - Работает независимо от namespace Pod'а
   - Чёткий и самодокументирующийся
   - Исключает неоднозначность

4. **Типичные ошибки:**
   - Короткие имена для кросс-неймспейсных вызовов (DNS провалится)
   - Неверный namespace в FQDN (Service не найден)
   - Опечатки в именах Service'ов (DNS провалится)
   - Тестирование в одном namespace, деплой в другом

5. **Реальные уроки:**
   - Всегда тестируйте кросс-неймспейсную коммуникацию до продакшена
   - Используйте FQDN во всех конфигурационных файлах
   - Документируйте топологию namespace'ов
   - Мониторьте DNS-ошибки

---

## Что дальше?

Вы освоили кросс-неймспейсную коммуникацию Service'ов! Теперь вы знаете:
- Соглашения по DNS-именованию Kubernetes
- Когда использовать короткие имена, а когда FQDN
- Как работают DNS search-домены
- Как отлаживать DNS-проблемы между namespace'ами

## Дополнительные материалы

- [Документация Kubernetes по DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)
- [CoreDNS](https://coredns.io/)
- [Руководство по отладке DNS](https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/)
- [Service Discovery](https://kubernetes.io/docs/concepts/services-networking/service/#discovering-services)

---

**Задание выполнено!**
Вы заработали 250 XP и освоили кросс-неймспейсное service discovery!
