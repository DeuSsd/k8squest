# Уровень 24: Несовпадение пути в Ingress — Разбор задания

## Обзор задания

**Цель:** Исправить конфигурацию Ingress, где неверно настроенная маршрутизация пути вызывала ошибки 404 для всех запросов к приложению.

**XP:** 250
**Сложность:** Средняя
**Концепции:** Kubernetes Ingress, маршрутизация по пути, HTTP-маршрутизация, PathType

---

## Что вы обнаружили

Вы задеплоили простое веб-приложение (nginx), доступное на `http://myapp.local`. Всё выглядело правильно — Pod работал, у Service были endpoint'ы, ресурс Ingress существовал. Но при попытке зайти на приложение вы получали **404 Not Found**.

Виновник — тонкая, но критичная ошибка в пути Ingress.

**Сломанная конфигурация:**
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web-ingress
spec:
  rules:
  - host: myapp.local
    http:
      paths:
      - path: /api        # Неверно!
        pathType: Prefix
        backend:
          service:
            name: web-service
            port:
              number: 80
```

**Проблема:**
- Приложение отдаёт контент по **корневому пути** (`/`)
- Ingress был настроен на маршрутизацию трафика для **`/api`**
- При обращении на `http://myapp.local/` запрос не совпадал ни с одним правилом Ingress
- Результат: 404 Not Found

---

## Первопричина: несовпадение пути

### Понимание совпадения путей в Ingress

Kubernetes Ingress использует **маршрутизацию по пути** для направления HTTP/HTTPS-трафика к разным backend Service'ам. Поле `path` в спецификации Ingress определяет, какие запросы куда идут.

**Как работает совпадение путей:**

1. **Клиент делает запрос:** `http://myapp.local/index.html`
2. **Ingress controller извлекает путь:** `/index.html`
3. **Ingress controller проверяет правила:**
   - Совпадает ли `/index.html` с настроенным путём?
   - Логика зависит от `pathType`
4. **Маршрутизирует к backend или возвращает 404**

### Варианты PathType

Kubernetes поддерживает три значения `pathType`:

#### 1. **Prefix** (наиболее распространённый)
Совпадение по префиксу пути. Путь должен НАЧИНАТЬСЯ с настроенного значения.

```yaml
path: /api
pathType: Prefix
```

**Совпадает с:**
- `/api` ✅
- `/api/` ✅
- `/api/users` ✅
- `/api/v1/posts` ✅

**НЕ совпадает:**
- `/` ❌
- `/app` ❌
- `/application/api` ❌

#### 2. **Exact**
Совпадение только с точным путём, символ в символ.

```yaml
path: /api
pathType: Exact
```

**Совпадает с:**
- `/api` ✅

**НЕ совпадает:**
- `/api/` ❌ (завершающий слэш!)
- `/api/users` ❌
- `/API` ❌ (чувствительно к регистру)

#### 3. **ImplementationSpecific**
Зависит от реализации Ingress controller'а. Избегайте, если нет специфических требований.

### Типичные паттерны путей

```yaml
# Корень и всё остальное
path: /
pathType: Prefix
# Совпадает с: /, /index.html, /css/app.css, /api/users и т.д.

# Только API endpoint'ы
path: /api
pathType: Prefix
# Совпадает с: /api, /api/users, /api/v1/posts
# НЕ совпадает с: /, /app, /home

# Точная страница входа
path: /login
pathType: Exact
# Совпадает только с: /login
```

---

## Объяснение исправления

**Что вы изменили:**

```yaml
# ДО (broken.yaml)
paths:
- path: /api        # Неверный путь
  pathType: Prefix

# ПОСЛЕ (solution.yaml)
paths:
- path: /           # Верный путь
  pathType: Prefix
```

**Почему это работает:**

1. **Запросы на `http://myapp.local/`:**
   - Извлечённый путь: `/`
   - Правило Ingress: `path: /`, `pathType: Prefix`
   - Совпадение: `/` начинается с `/` ✅
   - Маршрут: запрос идёт на `web-service:80`

2. **Запросы на `http://myapp.local/index.html`:**
   - Извлечённый путь: `/index.html`
   - Правило Ingress: `path: /`, `pathType: Prefix`
   - Совпадение: `/index.html` начинается с `/` ✅
   - Маршрут: запрос идёт на `web-service:80`

3. **При сломанной конфигурации (`path: /api`):**
   - Запрос: `http://myapp.local/`
   - Извлечённый путь: `/`
   - Правило Ingress: `path: /api`, `pathType: Prefix`
   - Совпадение: `/` НЕ начинается с `/api` ❌
   - Результат: 404 Not Found

---

## Реальный инцидент: кошмар с API Gateway

**Компания:** платформа e-commerce с 2 млн ежемесячных пользователей
**Дата:** март 2022
**Последствия:** 6 часов простоя, $180 000 потерянной выручки

### Что произошло

Платформа мигрировала с монолита на микросервисы. Команда инфраструктуры настроила Ingress для маршрутизации:

```yaml
# Предполагаемая маршрутизация:
# / → frontend-service (основной сайт)
# /api → backend-service (API)
```

**Сломанная конфигурация:**
```yaml
spec:
  rules:
  - host: shop.example.com
    http:
      paths:
      - path: /api/v1           # Слишком конкретный!
        pathType: Prefix
        backend:
          service:
            name: backend-service
            port:
              number: 8080
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend-service
            port:
              number: 80
```

### Проблема

API имел две версии:
- `/api/v1/*` (старая, выводимая из эксплуатации)
- `/api/v2/*` (новая, активно используется)

**Что пошло не так:**

1. **День 1:** задеплоена новая конфигурация Ingress
   - `/api/v1/products` → маршрутизировано на `backend-service` ✅
   - `/api/v2/products` → маршрутизировано на `frontend-service` ❌

2. **Frontend service получал API-запросы:**
   - Фронтенд (React) не обрабатывает API-пути
   - Возвращал: 404 для всех v2 API-запросов

3. **Мобильное приложение полностью сломалось:**
   - Мобильное приложение использовало ТОЛЬКО `/api/v2/*` endpoint'ы
   - Все API-вызовы провалились: аутентификация, каталог, оформление заказа
   - 500 000 активных пользователей не могли просматривать и покупать

### Хронология

**10:00** — задеплоена новая конфигурация Ingress
**10:15** — пользователи мобильного приложения начали жаловаться
**10:30** — поддержка захлёстнута тикетами (500+ за 15 минут)
**10:45** — инженеры выявили 95% отказов API-вызовов
**11:00** — найдена причина: несовпадение путей Ingress
**11:15** — горячее исправление задеплоено: изменён `path: /api/v1` на `path: /api`
**11:30** — валидация завершена, трафик восстановлен

### Исправление

```yaml
# Исправлено:
paths:
- path: /api              # Совпадает со ВСЕМИ версиями API
  pathType: Prefix
  backend:
    service:
      name: backend-service
      port:
        number: 8080
- path: /
  pathType: Prefix
  backend:
    service:
      name: frontend-service
      port:
        number: 80
```

### Извлечённые уроки

1. **Тестируйте все пути:** не только одну версию API
2. **Порядок важен:** более специфичные пути должны идти ПЕРВЫМИ
3. **Мониторьте 404:** отслеживайте неожиданные всплески 404
4. **Используйте интеграционные тесты:** проверяйте полный путь от DNS до Pod'а

---

## Продвинутые концепции Ingress

### 1. Перезапись пути

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-ingress
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /$2
spec:
  rules:
  - host: api.example.com
    http:
      paths:
      - path: /api(/|$)(.*)
        pathType: ImplementationSpecific
        backend:
          service:
            name: api-service
            port:
              number: 8080
```

**Как работает:**
- Запрос: `http://api.example.com/api/users`
- Regex захватывает: `$2 = "users"`
- Перезаписывается на: `http://api-service:8080/users`
- Backend получает: `/users` (не `/api/users`)

### 2. Несколько путей к одному Service

```yaml
paths:
- path: /app
  pathType: Prefix
  backend:
    service:
      name: web-service
      port:
        number: 80
- path: /application
  pathType: Prefix
  backend:
    service:
      name: web-service
      port:
        number: 80
```

### 3. Несколько Service на одном хосте

```yaml
spec:
  rules:
  - host: example.com
    http:
      paths:
      - path: /api
        pathType: Prefix
        backend:
          service:
            name: backend-service
            port:
              number: 8080
      - path: /images
        pathType: Prefix
        backend:
          service:
            name: cdn-service
            port:
              number: 80
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend-service
            port:
              number: 80
```

**Порядок оценки путей (от наиболее специфичного):**
1. `/api/*` → `backend-service`
2. `/images/*` → `cdn-service`
3. `/*` (всё остальное) → `frontend-service`

### 4. Wildcard-хосты

```yaml
spec:
  rules:
  - host: "*.example.com"
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: wildcard-service
            port:
              number: 80
```

Совпадает с:
- `app.example.com` ✅
- `api.example.com` ✅
- `staging.example.com` ✅

НЕ совпадает:
- `example.com` ❌ (нет субдомена)
- `app.staging.example.com` ❌ (слишком много уровней)

---

## Отладка проблем с путями Ingress

### 1. Проверьте конфигурацию Ingress

```bash
kubectl describe ingress web-ingress -n k8squest
kubectl get ingress web-ingress -n k8squest -o yaml
```

### 2. Тестируйте совпадение путей локально

```bash
# Добавьте хост в /etc/hosts
echo "127.0.0.1 myapp.local" | sudo tee -a /etc/hosts

# Тестируйте разные пути
curl -v http://myapp.local/
curl -v http://myapp.local/api
```

### 3. Проверьте логи Ingress controller'а

```bash
kubectl get pods -n ingress-nginx
kubectl logs -n ingress-nginx ingress-nginx-controller-xxxxx
```

### 4. Проверьте backend Service

```bash
kubectl get service web-service -n k8squest
kubectl get endpoints web-service -n k8squest
```

### 5. Тестируйте Service напрямую

```bash
kubectl port-forward -n k8squest service/web-service 8080:80
curl http://localhost:8080/
```

---

## Лучшие практики для путей Ingress

### 1. Специфичные пути сначала, общие последними

```yaml
# Правильно: наиболее специфичные первыми
paths:
- path: /api/v2
  pathType: Prefix
  backend:
    service:
      name: api-v2-service
- path: /api
  pathType: Prefix
  backend:
    service:
      name: api-v1-service
- path: /
  pathType: Prefix
  backend:
    service:
      name: frontend-service
```

### 2. Осторожно с завершающими слэшами

```yaml
# С pathType: Exact
path: /login
pathType: Exact

# Совпадает: /login
# НЕ совпадает: /login/ (завершающий слэш!)
```

### 3. Мониторьте частоту 404

```yaml
# Пример алерта Prometheus
groups:
- name: ingress_alerts
  rules:
  - alert: HighIngress404Rate
    expr: |
      sum(rate(nginx_ingress_controller_requests{status="404"}[5m]))
      /
      sum(rate(nginx_ingress_controller_requests[5m])) > 0.05
    for: 5m
    annotations:
      summary: "Высокая частота 404 в Ingress (>5% запросов)"
```

---

## Ключевые выводы

1. **Совпадение путей буквально:**
   - `/api` НЕ совпадает с `/`
   - `/` СОВПАДАЕТ со всем (при Prefix pathType)
   - Порядок важен при нескольких путях

2. **Выбирайте правильный PathType:**
   - **Prefix:** наиболее распространённый, совпадает по префиксу
   - **Exact:** совпадает только с точным путём
   - **ImplementationSpecific:** избегайте без особой необходимости

3. **Тестируйте свои пути:** используйте curl, проверяйте логи controller'а

4. **Порядок путей важен:** наиболее специфичные первыми, общий `/` последним

5. **Типичные ошибки:**
   - Использование `/api` когда приложение работает на `/`
   - Постановка общего пути `/` первым (он перехватит всё!)
   - Забытые завершающие слэши при Exact pathType

---

## Что дальше?

Вы освоили маршрутизацию по пути в Ingress! Теперь вы понимаете:
- Как Kubernetes Ingress маршрутизирует HTTP-трафик
- Разницу между Prefix, Exact и ImplementationSpecific
- Как отлаживать несовпадения путей
- Лучшие практики настройки путей Ingress

В следующих уровнях вы изучите NetworkPolicy для контроля трафика между Pod'ами, session affinity для stateful приложений и межнеймспейсное взаимодействие.

## Дополнительные материалы

- [Документация Kubernetes по Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/)
- [Совпадение путей Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/#path-types)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)

---

**Задание выполнено!**
Вы заработали 250 XP и прокачали навыки сетевого взаимодействия Kubernetes!
