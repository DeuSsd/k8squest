# Уровень 25: Слишком ограничительная NetworkPolicy — Разбор задания

## Обзор задания

**Цель:** Исправить чрезмерно ограничительную NetworkPolicy, блокировавшую легитимный трафик между Pod'ами frontend и backend.

**XP:** 250
**Сложность:** Средняя
**Концепции:** Kubernetes NetworkPolicy, коммуникация Pod-Pod, label selectors, Ingress-правила

---

## Что вы обнаружили

Вы задеплоили frontend-приложение, которое должно обращаться к backend API. Оба Pod'а работали, Service настроен корректно, endpoint'ы существовали. Тем не менее, frontend не мог достучаться до backend — все попытки подключения завершались таймаутом.

Виновник — NetworkPolicy с неверным label selector, блокировавшая весь трафик от frontend.

**Сломанная конфигурация:**
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-network-policy
spec:
  podSelector:
    matchLabels:
      app: backend        # Применяется к Pod'ам backend
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: admin-tool  # Неверно! Разрешает только Pod'ы "admin-tool"
    ports:
    - protocol: TCP
      port: 8080
```

**Проблема:**
- Pod frontend имеет метку: `app: frontend`
- NetworkPolicy разрешает трафик от: `app: admin-tool`
- Совпадение? НЕТ! → весь трафик frontend заблокирован
- Результат: таймауты соединений

---

## Первопричина: несовпадение label selector

### Понимание NetworkPolicy

NetworkPolicy — это файрволл Kubernetes для трафика между Pod'ами. Он использует label selector'ы для управления, какие Pod'ы могут общаться между собой.

**Три ключевых компонента:**

1. **podSelector** — К КАКИМ Pod'ам применяется политика (целевые Pod'ы)
2. **policyTypes** — Типы трафика для управления (Ingress, Egress или оба)
3. **ingress/egress правила** — КТО может отправлять трафик и НА КАКИЕ порты

```yaml
spec:
  podSelector:           # ЦЕЛЬ: применить к этим Pod'ам
    matchLabels:
      app: backend

  policyTypes:          # НАПРАВЛЕНИЕ: управлять входящим трафиком
  - Ingress

  ingress:              # ПРАВИЛА: разрешить трафик от этих источников
  - from:
    - podSelector:
        matchLabels:
          app: frontend  # ИСТОЧНИК: Pod'ы, которые могут отправлять трафик
    ports:
    - protocol: TCP
      port: 8080        # ПОРТ: только этот порт разрешён
```

**Как это работает:**

```
┌─────────────────────┐
│ Pod frontend        │
│ Labels:             │
│   app: frontend ────┼────┐
│   tier: web         │    │
└─────────────────────┘    │
                           │
                           ▼
                    ┌──────────────────────────┐
                    │ Проверка NetworkPolicy   │
                    │ Совпадает ли метка       │
                    │ "app: frontend" с ingress│
                    │ podSelector?             │
                    └──────────────────────────┘
                           │
                ┌──────────┴──────────┐
                │                     │
               ДА                    НЕТ
                │                     │
                ▼                     ▼
         ┌──────────────┐      ┌──────────────┐
         │ РАЗРЕШИТЬ    │      │ ЗАПРЕТИТЬ    │
         │ Трафик       │      │ Таймаут      │
         │ проходит ✅  │      │ соединения ❌│
         └──────────────┘      └──────────────┘
```

### Поведение «запрет по умолчанию»

**ВАЖНО:** Как только NetworkPolicy создана для Pod'а, этот Pod становится «защищённым» и ВЕСЬ трафик запрещается по умолчанию, кроме того, что явно разрешено.

```yaml
# Без NetworkPolicy
# Результат: весь трафик разрешён

# NetworkPolicy с пустым ingress
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
  - Ingress
  ingress: []  # Пусто = запрет всего входящего трафика

# Результат: ВЕСЬ входящий трафик заблокирован!
```

Вот почему неверный label selector так опасен — вы случайно запрещаете легитимный трафик!

---

## Объяснение исправления

**Что вы изменили:**

```yaml
# ДО (сломано)
ingress:
- from:
  - podSelector:
      matchLabels:
        app: admin-tool    # Неверная метка

# ПОСЛЕ (решение)
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend      # Верная метка
```

**Почему это работает:**

1. Pod frontend имеет метку `app: frontend`
2. NetworkPolicy теперь разрешает трафик от Pod'ов с `app: frontend`
3. Совпадение: ДА ✅
4. Результат: frontend может подключиться к backend

---

## Реальный инцидент: ночная блокировка

**Компания:** платформа финансовых услуг (обработка платежей)
**Дата:** ноябрь 2021
**Последствия:** 4 часа простоя, 50 000 неудачных транзакций, $2,3 млн потерянной выручки

### Что произошло

Команда безопасности решила внедрить NetworkPolicy во все продакшн-неймспейсы. Они создали политики для ограничения доступа к базам данных.

**Сломанная NetworkPolicy:**
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: postgres-access-policy
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: postgres
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          tier: backend       # Использовали "tier" вместо "app"
    ports:
    - protocol: TCP
      port: 5432
```

**Метки приложений:**
```yaml
# Сервис платежей (нужен доступ к БД)
metadata:
  labels:
    app: payment-service
    team: payments

# Сервис пользователей (нужен доступ к БД)
metadata:
  labels:
    app: user-service
    team: identity
```

### Проблема

NetworkPolicy использовала selector `tier: backend`, но НИ ОДИН Pod приложения не имел такой метки! Они использовали `app: payment-service`, `app: user-service` и т.д.

**Результат:**
- ВСЕМ Pod'ам приложений был запрещён доступ к базе данных
- Все запросы завершались таймаутом
- Обработка платежей полностью остановилась

### Хронология

**23:00** — команда безопасности задеплоила NetworkPolicy в продакшн
**23:05** — Payment API начал возвращать 500 ошибки
**23:10** — все сервисы, зависящие от БД, упали
**23:15** — дежурный инженер вызван по тревоге
**00:15** — команда обнаружила несовпадение меток
**00:30** — горячее исправление задеплоено
**01:00** — сервисы восстановлены

### Горячее исправление

**Вариант 2: использовать общую метку** (лучший подход)
```yaml
# Добавить согласованные метки ко всем backend-сервисам
metadata:
  labels:
    app: payment-service
    tier: backend          # Добавьте ко всем backend Pod'ам

# NetworkPolicy теперь работает
ingress:
- from:
  - podSelector:
      matchLabels:
        tier: backend      # Совпадает!
```

### Извлечённые уроки

1. **Тестируйте NetworkPolicy на staging:** никогда не деплойте напрямую в продакшн
2. **Используйте согласованные метки:** установите соглашения по меткам в организации
3. **Мониторьте запрещённые соединения:** логируйте отказы NetworkPolicy
4. **Постепенный ввод:** деплойте политики неймспейс за неймспейсом

---

## Подробное погружение в NetworkPolicy

### 1. Ingress vs Egress

**Ingress:** ВХОДЯЩИЙ трафик к защищённому Pod'у
```yaml
policyTypes:
- Ingress        # Управляет трафиком, приходящим В Pod

ingress:
- from:          # КТО может отправлять трафик КО МНЕ
  - podSelector:
      matchLabels:
        app: frontend
```

**Egress:** ИСХОДЯЩИЙ трафик из защищённого Pod'а
```yaml
policyTypes:
- Egress         # Управляет трафиком, уходящим ИЗ Pod'а

egress:
- to:            # КУДА я могу отправлять трафик
  - podSelector:
      matchLabels:
        app: database
```

### 2. Несколько selector'ов (логика ИЛИ)

```yaml
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend
  - podSelector:
      matchLabels:
        app: admin
```

**Значение:** разрешить трафик от Pod'ов с `app: frontend` ИЛИ `app: admin`

### 3. Комбинированные selector'ы (логика И)

```yaml
ingress:
- from:
  - podSelector:
      matchLabels:
        app: frontend
    namespaceSelector:
      matchLabels:
        env: production
```

**Значение:** разрешить трафик от Pod'ов с `app: frontend` И в namespace с меткой `env: production`

### 4. Namespace selector'ы

```yaml
ingress:
- from:
  - namespaceSelector:
      matchLabels:
        team: backend
```

**Значение:** разрешить трафик от ЛЮБОГО Pod'а в namespace'ах с меткой `team: backend`

### 5. IP block selector'ы

```yaml
ingress:
- from:
  - ipBlock:
      cidr: 10.0.0.0/24
      except:
      - 10.0.0.1/32  # Кроме этого IP
```

### 6. Запрет всего по умолчанию

```yaml
# Запрет всего входящего трафика
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: deny-all-ingress
spec:
  podSelector: {}    # Применяется ко ВСЕМ Pod'ам
  policyTypes:
  - Ingress
  # Нет ingress-правил = запрет всего
```

---

## Типичные паттерны NetworkPolicy

### Паттерн 1: Frontend → Backend → Database

```yaml
# Разрешить frontend обращаться к backend
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-policy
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
    - protocol: TCP
      port: 8080
---
# Разрешить backend обращаться к database
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: database-policy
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
    - protocol: TCP
      port: 5432
```

### Паттерн 2: Разрешить Ingress Controller

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-ingress-controller
spec:
  podSelector:
    matchLabels:
      exposed: "true"
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
      podSelector:
        matchLabels:
          app: ingress-nginx
```

### Паттерн 3: Разрешить DNS

```yaml
# Разрешить всем Pod'ам отправлять DNS-запросы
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
          name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
```

---

## Отладка проблем NetworkPolicy

### 1. Проверьте существование NetworkPolicy

```bash
kubectl get networkpolicy -n k8squest
kubectl describe networkpolicy backend-network-policy -n k8squest
```

### 2. Проверьте метки Pod'ов

```bash
kubectl get pod frontend -n k8squest --show-labels
kubectl get pod -n k8squest -l app=frontend
```

### 3. Тест связности

```bash
kubectl exec frontend -n k8squest -- wget -q -O- http://backend-service:8080 --timeout=5
```

### 4. Временное удаление NetworkPolicy

```bash
kubectl delete networkpolicy backend-network-policy -n k8squest
kubectl exec frontend -n k8squest -- wget -q -O- http://backend-service:8080
# Если теперь работает — NetworkPolicy была проблемой
```

---

## Лучшие практики

### 1. Начинайте разрешительно, затем ужесточайте

```
Фаза 1: Без NetworkPolicy (разрешить всё)
Фаза 2: Запрет по умолчанию с широким разрешением
Фаза 3: Ограничить до конкретных источников
```

### 2. Используйте согласованные метки

```yaml
metadata:
  labels:
    app: payment-service      # Имя приложения
    tier: backend             # Архитектурный уровень
    team: payments            # Команда-владелец
    env: production           # Среда
```

### 3. Держите политики простыми

```yaml
# Хорошо — понятно и поддерживаемо
ingress:
- from:
  - podSelector:
      matchLabels:
        tier: frontend
  ports:
  - protocol: TCP
    port: 8080
```

---

## Ключевые выводы

1. **NetworkPolicy использует метки:** podSelector определяет Pod'ы-цели, ingress.from.podSelector определяет Pod'ы-источники. Метки должны совпадать ТОЧНО.

2. **Запрет по умолчанию:** как только NetworkPolicy применена, ВЕСЬ трафик запрещён кроме явно разрешённого.

3. **Несколько NetworkPolicy суммируются:** если несколько политик совпадают с Pod'ом, их правила объединяются (логика ИЛИ).

4. **Тестирование критично:** всегда тестируйте NetworkPolicy на staging. Мониторьте отказанные соединения.

5. **Типичные ошибки:** несовпадение меток, забытый DNS (egress к kube-dns), неверный podSelector.

---

## Что дальше?

Вы освоили основы NetworkPolicy! Теперь вы понимаете:
- Как NetworkPolicy управляет трафиком между Pod'ами
- Совпадение label selector'ов для ingress/egress правил
- Поведение «запрет по умолчанию»
- Отладку проблем связности, вызванных NetworkPolicy

В следующих уровнях вы изучите session affinity для stateful приложений, межнеймспейсную коммуникацию Service'ов и более продвинутые паттерны сети.

## Дополнительные материалы

- [Документация Kubernetes по NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- [Рецепты NetworkPolicy](https://github.com/ahmetb/kubernetes-network-policy-recipes)
- [Calico NetworkPolicy](https://docs.projectcalico.org/security/kubernetes-network-policy)

---

**Задание выполнено!**
Вы заработали 250 XP и освоили NetworkPolicy в Kubernetes!
