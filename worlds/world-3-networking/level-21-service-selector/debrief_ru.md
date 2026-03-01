# Разбор уровня 21: Несовпадение selector у Service

## Что произошло?

Вы только что исправили **несовпадение selector у Service** — одну из самых распространённых проблем с сетью в Kubernetes!

Service существовал и выглядел здоровым, но не мог направлять трафик к backend Pod'ам, потому что его **selector не совпадал с метками Pod'ов**.

Это похоже на попытку доставить письмо на адрес «ул. Главная, 123» вместо «улица Главная, 123» — почти совпадает, но не точное совпадение!

---

## Ментальная модель: как Service находит Pod'ы

### Процесс выбора Pod'ов Service:

```
1. Service создан
   ↓
2. Controller следит за Pod'ами с совпадающими метками
   ↓
3. Совпадающие Pod'ы → добавляются в Endpoints
   ↓
4. Трафик направляется на IP-адреса из Endpoints
```

**Ключевое:** Selector Service использует **точное совпадение меток**. Каждая метка в selector должна точно совпадать с меткой Pod'а.

### Что произошло в этом уровне:

```yaml
# Метки Pod'а:
labels:
  app: backend      # ← Реальная метка
  tier: api

# Selector Service:
selector:
  app: backend-app  # ← Ищет неправильное значение!
  tier: api         # ← Это совпадает, но должны совпадать ВСЕ
```

**Результат:** Нет совпадений → пустой список endpoint'ов → нет маршрутизации трафика

---

## Процесс отладки

### Шаг 1: Проверьте статус Service
```bash
kubectl get svc backend-service -n k8squest
# Показывает: Name, Type, ClusterIP, Port
# Но не показывает, есть ли endpoint'ы!
```

### Шаг 2: Проверьте Endpoints (критично!)
```bash
kubectl get endpoints backend-service -n k8squest
# Пусто = ни один Pod не совпадает с selector
```

### Шаг 3: Опишите Service
```bash
kubectl describe svc backend-service -n k8squest
# Показывает:
# - Метки selector
# - Endpoints (IP-адреса backing Pod'ов)
# - Если endpoint'ы отсутствуют — selector неверен
```

### Шаг 4: Сравните с метками Pod'ов
```bash
kubectl get pods -n k8squest --show-labels
# Посмотрите реальные метки Pod'ов
```

### Шаг 5: Исправьте несовпадение
Измените либо selector Service, либо метки Pod'ов.

---

## Реальный инцидент: опечатка ценой $50 000

### Компания: платформа e-commerce (2023)
**Последствия:** $50 000 потерянной выручки за 2 часа

**Что произошло:**
- Разработчик задеплоил новую версию payment service
- Обновил метки Pod'ов с `app: payment` на `app: payment-v2`
- Забыл обновить selector Service
- Service по-прежнему искал `app: payment`
- **Нулевые endpoint'ы → весь приём платежей остановлен**

**Хронология:**
- 14:00 — деплой
- 14:15 — первые жалобы (оформление заказа не работает)
- 14:30 — оповещение дежурного инженера
- 15:00 — инженер проверяет логи Pod'ов (всё в порядке!)
- 15:30 — инженер проверяет endpoint'ы Service (пусто!)
- 15:45 — обнаружено несовпадение selector
- 16:00 — исправлено и задеплоено
- **Общее время простоя: 2 часа**

**Исправление:**
```bash
# Одна команда показала бы проблему:
kubectl get endpoints payment-service -n production
# Output: <none>

# Быстрое исправление:
kubectl patch svc payment-service -n production -p '{"spec":{"selector":{"app":"payment-v2"}}}'
```

**Урок:** Всегда проверяйте endpoint'ы после деплоя Service!

---

## Как работают Service'ы изнутри

### За кулисами:

1. **Слежение за label selector:**
   - Controller Service следит за API server
   - Фильтрует Pod'ы по namespace + меткам selector
   - Динамически обновляет список endpoint'ов

2. **Объект Endpoints:**
   - Отдельный ресурс: `kubectl get endpoints`
   - Содержит IP-адреса совпадающих Pod'ов
   - Обновляется автоматически по мере появления/исчезновения Pod'ов

3. **kube-proxy:**
   - Работает на каждом узле
   - Следит за объектами Endpoints
   - Программирует правила iptables/IPVS
   - Маршрутизирует трафик ClusterIP к IP Pod'ов

### Полный путь:

```
Запрос на ClusterIP:80
  ↓
kube-proxy (правила iptables)
  ↓
Балансировка по Endpoints
  ↓
Напрямую на Pod IP:containerPort
```

Если список endpoint'ов пуст → правила не созданы → трафик «уходит в никуда»!

---

## Типичные ошибки в selector

### Ошибка 1: Опечатка в selector
```yaml
# Pod:
labels:
  app: backend

# Service:
selector:
  app: backnd  # Пропущена буква 'e'
```

### Ошибка 2: Неправильный ключ метки
```yaml
# Pod:
labels:
  application: backend

# Service:
selector:
  app: backend  # Другой ключ!
```

### Ошибка 3: Регистр символов
```yaml
# Pod:
labels:
  app: Backend  # Заглавная B

# Service:
selector:
  app: backend  # Строчная b
```

### Ошибка 4: Лишние метки в selector
```yaml
# Pod имеет 1 метку:
labels:
  app: backend

# Service требует 2 метки:
selector:
  app: backend
  tier: api  # Pod не имеет этой метки!
```

**Правило:** Pod должен иметь ВСЕ метки из selector (но может иметь и дополнительные).

---

## Стратегии предотвращения

### 1. Используйте согласованные имена меток
```yaml
# Стандартный шаблон:
labels:
  app: my-app
  version: v1
  tier: backend
```

### 2. Всегда проверяйте Endpoints после изменений
```bash
# Сделайте привычкой:
kubectl apply -f service.yaml
kubectl get endpoints <service-name> -n <namespace>
```

### 3. Используйте selector Deployment
```yaml
# Deployment управляет метками Pod'ов
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
spec:
  selector:
    matchLabels:
      app: backend  # Deployment гарантирует, что Pod'ы имеют эту метку
  template:
    metadata:
      labels:
        app: backend  # Автоматически применяется к Pod'ам
```

Затем Service использует тот же selector:
```yaml
apiVersion: v1
kind: Service
spec:
  selector:
    app: backend  # Совпадает с selector Deployment
```

### 4. Валидация в CI/CD
```bash
# Тестовый скрипт:
kubectl apply -f manifests/
sleep 5
ENDPOINTS=$(kubectl get endpoints my-service -o jsonpath='{.subsets[*].addresses}')
if [ -z "$ENDPOINTS" ]; then
  echo "ОШИБКА: Service не имеет endpoint'ов!"
  exit 1
fi
```

---

## Чеклист отладки

Когда Service не маршрутизирует трафик:

- [ ] `kubectl get endpoints <svc> -n <ns>` — есть ли IP-адреса?
- [ ] `kubectl describe svc <svc> -n <ns>` — какой selector?
- [ ] `kubectl get pods -n <ns> --show-labels` — какие метки у Pod'ов?
- [ ] Сравните метки selector с метками Pod'ов — точное совпадение?
- [ ] Проверьте, что Pod запущен и готов (readiness probe проходит)
- [ ] Проверьте, что Pod находится в том же namespace, что и Service
- [ ] Убедитесь, что containerPort совпадает с targetPort Service

---

## Вопросы для собеседования

**В: «Service показывает ClusterIP, но трафик не доходит до Pod'ов. Как отлаживать?»**

**О:** «Сначала проверю, есть ли у Service endpoint'ы командой `kubectl get endpoints`. Если пусто — selector не совпадает ни с одним Pod'ом. Сравню selector Service с реальными метками Pod'ов через `kubectl get pods --show-labels` и исправлю несовпадение.»

**В: «В чём разница между Service и Endpoint?»**

**О:** «Service — это абстракция с ClusterIP и selector. Endpoint — динамический список IP Pod'ов, совпадающих с selector. kube-proxy использует Endpoints для маршрутизации трафика. Service без Endpoints = нет маршрутизации.»

**В: «Может ли Pod совпадать с несколькими Service'ами?»**

**О:** «Да! Если метки Pod'а совпадают с selector нескольких Service'ов, он будет в endpoint'ах всех этих Service'ов. Метки — это просто метаданные, Pod'ы не «знают», какие Service'ы их используют.»

---

## Чему вы научились

- Как Service выбирает Pod'ы — через точное совпадение меток
- Роль Endpoints — динамический список IP Pod'ов
- Как отлаживать несовпадения selector — сначала проверяйте endpoint'ы
- Типичные ошибки в метках — опечатки, регистр, лишние метки
- Лучшие практики — согласованные имена, валидация, проверка endpoint'ов

---

## Связанные концепции

- **Deployments:** Согласованное управление метками Pod'ов
- **Readiness Probes:** Pod'ы добавляются в endpoint'ы только когда готовы
- **NetworkPolicy:** Может блокировать трафик даже при правильных selector'ах
- **DNS:** DNS Service работает только если существуют endpoint'ы

---

## Следующие шаги

- Проверьте, что произойдёт, если ни один Pod не совпадает с selector
- Попробуйте Service с несколькими репликами Pod'ов
- Поэкспериментируйте с разными комбинациями меток
- Узнайте про headless service (clusterIP: None)

---

## Дополнительные материалы

- [Документация Kubernetes по Service](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Label Selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/)
- [Руководство по отладке Service](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/)

---

**Помните:** Service — это просто selector. Endpoints — это истина. Всегда проверяйте endpoint'ы при отладке проблем с сетью!

Поздравляем с освоением selector'ов Service!
