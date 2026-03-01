# Разбор миссии: Потерянное соединение — Labels и Selectors

## Что произошло

У твоего Service был selector `app: frontend`, а у Pod — label `app: backend`. Поскольку labels не совпадали, Service не смог найти Pod и не имел endpoints. Без endpoints трафик, направляемый на Service, никуда не шёл.

## Как вёл себя Kubernetes

**Service** не управляет Pod напрямую. Вместо этого они используют **label selectors** для динамического обнаружения Pod, которые должны получать трафик.

Процесс:
1. Service создан с selector: `app: frontend, tier: api`
2. Service controller наблюдает за всеми Pod
3. Находит Pod, соответствующие ВСЕМ labels selector
4. Создаёт объект **Endpoints** с IP-адресами совпавших Pod
5. Направляет трафик на эти endpoints

Твой Service искал `app=frontend`, а Pod был помечен `app=backend`, поэтому шаг 3 провалился — **совпадений не найдено**.

## Правильная модель мышления

**Labels** — это пары ключ-значение, прикрепляемые к объектам Kubernetes:

```yaml
metadata:
  labels:
    app: backend
    tier: api
    environment: prod
    version: v2
```

**Selectors** — запросы, фильтрующие объекты по labels:

```yaml
selector:
  app: backend    # Совпадает с Pod, у которых app=backend
  tier: api       # И tier=api (оба должны совпадать)
```

**Как Service использует Selectors**:

```
Service selector: {app: backend, tier: api}
                        ↓
Ищет Pod с совпадающими labels
                        ↓
Pod 1: {app: backend, tier: api} ✅ Совпадение!
Pod 2: {app: frontend, tier: api} ❌ app не совпадает
Pod 3: {app: backend, tier: db} ❌ tier не совпадает
Pod 4: {app: backend, tier: api, env: prod} ✅ Совпадение! (дополнительные labels — ок)
                        ↓
Создаёт Endpoints с IP-адресами Pod 1 и Pod 4
```

**Важно**: Все labels в selector должны совпадать, но Pod могут иметь дополнительные labels.

## Пример реального инцидента

**Компания**: Финтех-стартап, обрабатывающий 10 млн $ в день
**Последствия**: 3 часа простоя обработки платежей
**Стоимость**: 125 000 $ штрафов по SLA + 400 тикетов в поддержку

**Что произошло**:
Во время планового деплоя DevOps-инженер обновил Deployment платёжного сервиса и случайно изменил label у Pod с `app: payment-processor` на `app: payment-service`.

У Service по-прежнему был selector `app: payment-processor`. Результат: **мгновенный разрыв соединения**. Все Pod платёжного сервиса стали недоступны. Балансировщик нагрузки держал Service живым, но без backends.

**Почему это продолжалось 3 часа**:
- Service оставался "живым" (алерты не срабатывали)
- Health-проверки были нацелены на Service, который существовал (но без backends)
- Логи показывали "connection refused", но команда думала, что это сетевые проблемы
- Обнаружили через: `kubectl get endpoints payment-service` — оказалось пусто
- Проверили: `kubectl get pods --selector=app=payment-processor` — 0 Pod

**Исправление**: Изменили selector Service, чтобы он совпадал с новым label. Endpoints появились мгновенно.

**Урок**:
1. Никогда не меняй labels у Pod без обновления соответствующих Service
2. Мониторь количество endpoints (алерт, если endpoints = 0)
3. Используй labels Horizontal Pod Autoscaler для единообразия
4. Придерживайся единых соглашений об именовании

## Команды, которые ты освоил

```bash
# Проверить Service и его selector
kubectl get service <name> -n <namespace>
kubectl describe service <name> -n <namespace>
kubectl get service <name> -n <namespace> -o yaml | grep -A 5 selector

# Проверить endpoints (IP-адреса, на которые роутит Service)
kubectl get endpoints <name> -n <namespace>
kubectl describe endpoints <name> -n <namespace>

# Посмотреть labels у Pod
kubectl get pods --show-labels -n <namespace>
kubectl get pod <name> -n <namespace> --show-labels

# Найти Pod по selector
kubectl get pods --selector=app=backend -n <namespace>
kubectl get pods -l app=backend,tier=api -n <namespace>

# Добавить/изменить labels на запущенных Pod
kubectl label pod <name> app=frontend -n <namespace>
kubectl label pod <name> app=backend --overwrite -n <namespace>

# Удалить ресурсы
kubectl delete -f <file>.yaml
```

## Лучшие практики работы с Labels

1. **Используй рекомендуемые labels** (из документации Kubernetes):
   ```yaml
   app.kubernetes.io/name: myapp
   app.kubernetes.io/instance: myapp-prod
   app.kubernetes.io/version: 1.2.3
   app.kubernetes.io/component: backend
   app.kubernetes.io/part-of: payment-system
   ```

2. **Держи selectors простыми**: максимум 1-3 labels
3. **Не меняй labels** у запущенных Pod, если на них зависят Service
4. **Используй единообразные значения**: `backend`, а не `Backend` или `back-end`
5. **Документируй labels**: Веди глоссарий labels для организации

## Понимание Endpoints

Endpoints — это мост между Service и Pod:

```
kubectl get endpoints <service-name>

NAME              ENDPOINTS
backend-service   10.244.0.5:5678,10.244.0.6:5678

                  ↑ Это IP-адреса Pod, совпадающих с selector
```

Если `ENDPOINTS` пусто = у Service нет backends = трафик не проходит.

Распространённые причины пустых endpoints:
- Label mismatch (то, что ты только что исправил!)
- Pod не существуют
- Pod существуют, но не в состоянии Ready
- Несовпадение портов в Service
- Pod находятся в другом namespace

## Что дальше?

Labels используются повсюду в Kubernetes:
- Service выбирают Pod (ты только что это изучил!)
- Deployment управляют ReplicaSet
- NetworkPolicies фильтруют трафик
- Node selectors для планирования
- Volume claims выбирают хранилище

Следующий вызов: отладка несовпадения портов у container!
