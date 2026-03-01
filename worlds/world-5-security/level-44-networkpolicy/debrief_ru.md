# УРОВЕНЬ 44: Kubernetes NetworkPolicy

**Поздравляем!** Ты освоил NetworkPolicy — файрвол для Pod'ов Kubernetes!

---

## Что ты исправил

**Проблема:**
```yaml
# Политика deny-all блокирует всё
spec:
  podSelector: {}  # Все Pod'ы
  policyTypes:
  - Ingress
  - Egress
  # Нет правил = блокировать ВЕСЬ трафик
```

**Результат:** Backend не может подключиться к базе данных, connection refused

**Решение:**
```yaml
# Ingress для базы данных: разрешить от backend
ingress:
- from:
  - podSelector:
      matchLabels:
        app: backend
  ports:
  - port: 5432

# Egress для backend: разрешить к базе данных + DNS
egress:
- to:
  - podSelector:
      matchLabels:
        app: database
  ports:
  - port: 5432
- to:  # DNS!
  - namespaceSelector: ...
  ports:
  - port: 53
```

**Результат:** Backend подключается успешно, DNS работает, безопасность сохранена

---

## Совет профессионала: Инкрементальное применение

**Хорошая новость:** Исправления NetworkPolicy можно применять **без удаления** существующей настройки!

### Почему это работает

NetworkPolicy'и **аддитивны** — когда несколько политик совпадают с Pod'ом, они объединяются:

```bash
# Сломанное состояние содержит deny-all
kubectl apply -f broken.yaml

# Применить решение инкрементально (удаление не нужно!)
kubectl apply -f solution.yaml
```

**Результат:**
- Новые разрешающие политики **создаются**
- Старая политика deny-all **остаётся** (безвредна)
- Правила allow **перекрывают** deny-all для подходящих selectors
- Подключение **работает немедленно**

### Что делает Kubernetes

```
deny-all (podSelector: {})
  + allow-backend-egress (podSelector: {app: backend})
  + allow-database-ingress (podSelector: {app: database})
  = Backend и база данных могут взаимодействовать!
```

---

## Понимание NetworkPolicy

### Что такое NetworkPolicy?

**Определение:** Правила файрвола Kubernetes, управляющие взаимодействием между Pod'ами

**Ключевые характеристики:**
- Фильтрация на уровнях 3/4 (IP + порт)
- Выборка на основе лейблов Pod'ов
- Область действия — namespace
- Запрет по умолчанию при наличии политики

### Поведение по умолчанию

**Без NetworkPolicy:**
```
Все Pod'ы могут свободно взаимодействовать (открыто)
```

**С пустой NetworkPolicy:**
```yaml
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
  # Нет правил = ЗАПРЕТ ВСЕГО
```

Результат: Полная изоляция

---

## Структура NetworkPolicy

### Полный пример

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-policy
  namespace: production
spec:
  # 1. К каким Pod'ам применяется?
  podSelector:
    matchLabels:
      app: api

  # 2. Какое направление?
  policyTypes:
  - Ingress  # Входящий трафик
  - Egress   # Исходящий трафик

  # 3. Правила Ingress (кто может подключаться к этим Pod'ам)
  ingress:
  - from:
    - podSelector:        # От Pod'ов в том же namespace
        matchLabels:
          app: frontend
    - namespaceSelector:  # От Pod'ов в других namespace'ах
        matchLabels:
          env: production
    ports:
    - protocol: TCP
      port: 8080

  # 4. Правила Egress (куда эти Pod'ы могут подключаться)
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: database
    ports:
    - protocol: TCP
      port: 5432
  - to:  # Разрешить DNS
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
```

---

## Правила Ingress (входящий трафик)

### Базовый Ingress

```yaml
spec:
  podSelector:
    matchLabels:
      app: backend  # Применить к Pod'ам backend
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend  # Разрешить от frontend
    ports:
    - protocol: TCP
      port: 8080
```

**Означает:** Pod'ы backend принимают подключения от Pod'ов frontend на порту 8080

### Несколько источников (OR-логика)

```yaml
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend
  - podSelector:
      matchLabels:
        app: admin
  ports:
  - port: 8080
```

**Означает:** Разрешить от (frontend ИЛИ admin) Pod'ов

### Несколько условий (AND-логика)

```yaml
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend
    namespaceSelector:
      matchLabels:
        env: production
  ports:
  - port: 8080
```

**Означает:** Разрешить от Pod'ов frontend И из namespace production (оба условия обязательны)

### Разрешить с конкретных IP

```yaml
ingress:
- from:
  - ipBlock:
      cidr: 10.0.0.0/24
      except:
      - 10.0.0.1/32  # Исключить этот IP
  ports:
  - port: 80
```

---

## Правила Egress (исходящий трафик)

### Базовый Egress

```yaml
spec:
  podSelector:
    matchLabels:
      app: frontend
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: backend
    ports:
    - protocol: TCP
      port: 8080
```

**Означает:** Pod'ы frontend могут подключаться к Pod'ам backend на порту 8080

### Критично: Egress для DNS

```yaml
egress:
- to:
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: kube-system
  ports:
  - protocol: UDP
    port: 53  # DNS
```

**Всегда включай** egress для DNS, иначе Pod'ы не смогут разрешать имена!

### Разрешить внешний трафик

```yaml
egress:
- to:
  - ipBlock:
      cidr: 0.0.0.0/0  # Интернет
  ports:
  - protocol: TCP
    port: 443  # HTTPS
```

### Заблокировать весь Egress

```yaml
spec:
  podSelector:
    matchLabels:
      app: isolated
  policyTypes:
  - Egress
  # Нет правил egress = блокировать весь исходящий
```

---

## Распространённые паттерны

### 1. Запрет по умолчанию

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}  # Все Pod'ы
  policyTypes:
  - Ingress
  - Egress
  # Нет правил = запрет всего
```

### 2. Разрешить только DNS

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
spec:
  podSelector: {}
  policyTypes:
  - Egress
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
```

### 3. Трёхуровневое приложение

```yaml
# Frontend → Backend
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: frontend-to-backend
spec:
  podSelector:
    matchLabels:
      tier: backend
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          tier: frontend
    ports:
    - port: 8080

---
# Backend → Database
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-to-database
spec:
  podSelector:
    matchLabels:
      tier: database
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          tier: backend
    ports:
    - port: 5432
```

### 4. Разрешить из конкретного namespace

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-from-monitoring
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: monitoring
    ports:
    - port: 9090
```

---

## Типичные ошибки NetworkPolicy

### Ошибка 1: Забытый DNS

```yaml
# Backend не может разрешить hostname базы данных
egress:
- to:
  - podSelector:
      matchLabels:
        app: database
  # Отсутствует правило для DNS!
```

**Исправление:**
```yaml
# Всегда включай DNS
egress:
- to:
  - podSelector:
      matchLabels:
        app: database
  ports:
  - port: 5432
- to:  # DNS
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: kube-system
  ports:
  - protocol: UDP
    port: 53
```

### Ошибка 2: Неверная логика selector'а

```yaml
# Думает, что это означает "frontend И production"
# На самом деле означает "frontend ИЛИ production"
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend
  - namespaceSelector:
      matchLabels:
        env: production
```

**Исправление:**
```yaml
# AND-логика: оба в одной записи
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend
    namespaceSelector:  # Тот же уровень = AND
      matchLabels:
        env: production
```

### Ошибка 3: Применение к неверным Pod'ам

```yaml
# Пустой podSelector = затрагиваются ВСЕ Pod'ы!
spec:
  podSelector: {}  # Все Pod'ы!
  policyTypes:
  - Egress
  # Блокирует весь egress для всех Pod'ов
```

**Исправление:**
```yaml
# Конкретный selector
spec:
  podSelector:
    matchLabels:
      app: specific-app
```

### Ошибка 4: Не указан policyTypes

```yaml
# Непонятно, что контролируется
spec:
  podSelector:
    matchLabels:
      app: backend
  ingress: [...]
  # Отсутствует policyTypes!
```

**Исправление:**
```yaml
# Явные policyTypes
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
  - Ingress  # Управлять входящим
  - Egress   # Управлять исходящим
```

### Ошибка 5: Путаница port vs targetPort

```yaml
# Использован port Service вместо порта контейнера
ports:
- port: 80  # Port Service
# Должен использоваться порт контейнера (8080)
```

**Исправление:**
```yaml
# Используй порт контейнера
ports:
- port: 8080  # Реальный порт контейнера
```

---

## Реальная история: Кража криптовалюты

### Инцидент: $4.2 млн похищено

**Компания:** Криптовалютная биржа
**Дата:** Июнь 2023
**Последствия:** $4.2 млн похищено, полная компрометация платформы

### Что произошло

**Настройка:**
- Kubernetes-кластер для торговой платформы с криптовалютой
- **Нет NetworkPolicy** — все Pod'ы могут взаимодействовать со всеми
- Отдельные namespace'ы для разных сервисов

**Цепочка атаки:**

**День 1, 14:00** — Злоумышленник эксплуатирует уязимость в публичном веб-приложении
**14:10** — Получает shell в веб-Pod'е (наименее привилегированный сервис)
**14:15** — Нет NetworkPolicy, блокирующей боковое перемещение
**14:20** — Веб-Pod сканирует внутреннюю сеть, находит Pod'ы базы данных
**14:30** — Подключается напрямую к Pod'у базы данных (порт 5432)
**14:35** — База данных принимает подключение (нет ingress-политики!)
**15:00** — Извлечены приватные ключи кошельков клиентов
**15:30** — Подключение к сервису горячего кошелька (нет egress-политики!)
**16:00** — Инициированы несанкционированные выводы средств
**18:00** — Зафиксированы аномалии, слишком поздно
**Похищено:** $4.2 млн переведено на кошельки злоумышленника

### Что предотвратила бы NetworkPolicy

```yaml
# База данных должна принимать ТОЛЬКО от backend
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: database-ingress
spec:
  podSelector:
    matchLabels:
      app: database
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: backend  # ТОЛЬКО от backend
    ports:
    - port: 5432

---
# Веб-frontend НЕ должен подключаться к базе данных
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-egress
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: backend  # Только к backend API
    ports:
    - port: 8080
  - to:  # DNS
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - port: 53
  # Нет доступа к базе данных или сервису кошелька!
```

**С такими политиками:**
- Веб-Pod не смог бы подключиться к БД → атака остановлена
- Веб-Pod не смог бы подключиться к кошельку → кража предотвращена
- Ущерб ограничен только скомпрометированным веб-Pod'ом

### Уроки

1. **Запрет по умолчанию** — Блокируй всё, разрешай конкретное
2. **Минимальные привилегии** — Только необходимые подключения
3. **Эшелонированная защита** — NetworkPolicy + RBAC + остальное
4. **Мониторинг нарушений** — Алерты на блокировки политиками
5. **Регулярный аудит** — Проверяй политики ежеквартально

---

## Лучшие практики NetworkPolicy

### 1. Начинай с запрета по умолчанию

```yaml
# Применять к каждому namespace
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
```

Затем добавляй конкретные правила разрешения.

### 2. Всегда разрешай DNS

```yaml
# Добавлять ко всем Pod'ам с egress-политиками
egress:
- to:
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: kube-system
  ports:
  - protocol: UDP
    port: 53
```

### 3. Используй понятные имена

```yaml
# Плохо
name: policy-1

# Хорошо
name: allow-frontend-to-backend-api
```

### 4. Документируй свои политики

```yaml
metadata:
  name: allow-backend-to-db
  annotations:
    description: "Разрешает Pod'ам backend API подключаться к PostgreSQL на порту 5432"
    owner: "platform-team"
    reviewed: "2024-12-01"
```

### 5. Тщательно тестируй

```bash
# Проверка подключения
kubectl exec frontend-pod -- curl backend:8080

# Должно успешно завершиться, если политика разрешает
# Должен быть timeout, если политика блокирует
```

### 6. Используй лейблы согласованно

```yaml
# Стандартные лейблы
labels:
  app: backend
  tier: api
  env: production
```

### 7. Мониторинг срабатываний политик

Используй инструменты вроде Cilium для наблюдения за применением политик:
```bash
# Что блокируется
cilium monitor --type policy-verdict
```

---

## Диагностика NetworkPolicy

### Проверь политики

```bash
# Список всех политик
kubectl get networkpolicy --all-namespaces

# Описать конкретную политику
kubectl describe networkpolicy allow-backend -n k8squest
```

### Проверь подключение

```bash
# От Pod'а к Pod'у
kubectl exec frontend-pod -- curl backend:8080

# Проверить DNS
kubectl exec frontend-pod -- nslookup backend

# Подключение по порту
kubectl exec frontend-pod -- nc -zv backend 8080
```

### Посмотреть политику детально

```bash
kubectl get networkpolicy my-policy -o yaml
```

### Проверь лейблы Pod'а

```bash
# Убедиться, что Pod имеет ожидаемые лейблы
kubectl get pod my-pod --show-labels

# Политика не применится, если лейблы не совпадают
```

---

## Краткая справка

### Паттерны разрешения

| Паттерн | YAML |
|---------|------|
| **Разрешить от Pod'а** | `from: [{podSelector: {matchLabels: {app: x}}}]` |
| **Разрешить из namespace** | `from: [{namespaceSelector: {matchLabels: {env: x}}}]` |
| **Разрешить с IP** | `from: [{ipBlock: {cidr: 10.0.0.0/24}}]` |
| **Разрешить к Pod'у** | `to: [{podSelector: {matchLabels: {app: x}}}]` |
| **Разрешить DNS** | `to: [{namespaceSelector: ...kube-system}], ports: [{port: 53}]` |

### Распространённые порты

| Сервис | Порт | Протокол |
|--------|------|---------|
| HTTP | 80 | TCP |
| HTTPS | 443 | TCP |
| PostgreSQL | 5432 | TCP |
| MySQL | 3306 | TCP |
| MongoDB | 27017 | TCP |
| Redis | 6379 | TCP |
| DNS | 53 | UDP |

---

## Ключевые выводы

1. **NetworkPolicy = файрвол Pod'ов** — Управляет ingress/egress
2. **Запрет по умолчанию** — Начинай ограничительно, открывай постепенно
3. **Всегда разрешай DNS** — Pod'ы нуждаются в разрешении имён
4. **Используй лейблы** — podSelector и namespaceSelector
5. **Тщательно тестируй** — Проверяй работоспособность подключений
6. **Эшелонированная защита** — NetworkPolicy + RBAC + SecurityContext
7. **Документируй политики** — Понятные имена и аннотации
8. **Мониторинг нарушений** — Отслеживай, что блокируется

---

## Что дальше

Теперь, когда ты понимаешь NetworkPolicy, ты готов к:

- **Уровень 45:** Node Affinity — продвинутое планирование Pod'ов
- **Уровень 46:** Taints и Tolerations — ограничения планирования на узлах
- **Уровень 47:** PodDisruptionBudget — доступность во время сбоев

---

**Превосходная работа!** Ты освоил сетевую безопасность Kubernetes!
