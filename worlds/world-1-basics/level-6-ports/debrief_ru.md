# Разбор миссии: Хаос из-за несовпадения портов

## Что произошло

Твой Service перенаправлял трафик на порт 8080 container, но NGINX на самом деле слушает порт 80. Результат: каждый запрос попадал на закрытый порт и завершался ошибкой "connection refused".

## Как вёл себя Kubernetes

Когда запрос приходит на Service:
1. Клиент подключается к Service IP:port (например, 10.96.0.1:80)
2. Service перенаправляет на один из своих endpoints
3. Трафик отправляется на Pod IP:targetPort (например, 10.244.0.5:8080)
4. Container должен слушать на этом порту

Твой Service перенаправлял на порт 8080, а NGINX слушал порт 80. Шаг 4 провалился — **на порту 8080 нет процесса**.

## Правильная модель мышления

**Три концепции порта**:

```yaml
apiVersion: v1
kind: Service
spec:
  ports:
  - port: 80          # Внешний: к чему подключаются клиенты
    targetPort: 8080  # Внутренний: на какой порт Pod перенаправлять
    nodePort: 30080   # (Опционально) порт на ноде для NodePort Service
```

**Согласование портов**:
```yaml
# Container слушает порт 8080
containerPort: 8080

# Service должен перенаправлять на тот же порт
targetPort: 8080
```

**Распространённые паттерны**:

| Паттерн | Container | Service Port | Service TargetPort |
|---------|-----------|--------------|-------------------|
| Простое совпадение | 80 | 80 | 80 |
| Port mapping | 8080 | 80 | 8080 |
| Именованный порт | 8080 (с именем "http") | 80 | "http" |

## Пример реального инцидента

**Компания**: E-commerce сайт в Чёрную пятницу
**Последствия**: 30 минут сбоев при оформлении заказов
**Стоимость**: 2,1 млн $ потерянных продаж

**Что произошло**:
Разработчик изменил порт приложения с 8080 на 9000, чтобы избежать конфликтов в локальной среде. Он обновил Dockerfile и containerPort, но **забыл обновить targetPort у Service**.

При деплое Pod запустились нормально. Service существовал. Endpoints выглядели здоровыми. Но каждый запрос при оформлении заказа получал "connection refused".

**Почему это было сложно отладить**:
- Service отображался "здоровым" (существовал с endpoints)
- Pod отображались как "Ready" (readiness probe была на другом endpoint)
- Health-проверки балансировщика нагрузки проходили (они были нацелены на health-endpoint на правильном порту)
- Только реальный трафик на оформление заказа завершался ошибкой

**Обнаружение**:
```bash
# Попробовали протестировать напрямую
kubectl port-forward pod/checkout-xyz 8080:9000 -n production
# Работает! ← Это выявило несовпадение портов

kubectl describe service checkout -n production
# Показал targetPort: 8080 (старое значение)

kubectl get pod checkout-xyz -n production -o yaml | grep containerPort
# Показал containerPort: 9000 (новое значение)
```

**Исправление**: Обновили targetPort у Service до 9000. Мгновенное восстановление.

**Урок**: При изменении портов приложения обновляй ВЕЗДЕ:
- Dockerfile
- containerPort в спецификации Pod
- targetPort в спецификации Service
- Конфигурации health-проверок
- Конфигурации мониторинга

## Команды, которые ты освоил

```bash
# Проверить порты container
kubectl get pod <name> -n <namespace> -o yaml | grep -A 2 ports:
kubectl describe pod <name> -n <namespace> | grep Port

# Проверить порты Service
kubectl get service <name> -n <namespace>
kubectl describe service <name> -n <namespace>
kubectl get service <name> -n <namespace> -o yaml | grep -A 3 ports:

# Протестировать соединение напрямую
kubectl port-forward pod/<name> 8080:80 -n <namespace>
kubectl port-forward service/<name> 8080:80 -n <namespace>

# Выполнить команды в container для тестирования
kubectl exec -it <pod-name> -n <namespace> -- curl localhost:80
kubectl exec -it <pod-name> -n <namespace> -- netstat -tlnp
```

## Понимание типов портов

**containerPort**: Только информационный! Реально не открывает порт.
```yaml
# Это просто документирует, какой порт использует container
ports:
- containerPort: 8080
```

**Service port**: Что клиенты используют для доступа к Service
```yaml
# Клиенты подключаются к service-ip:80
ports:
- port: 80
```

**targetPort**: Куда Service перенаправляет трафик
```yaml
# Service перенаправляет на pod-ip:8080
ports:
- targetPort: 8080
```

**Именованные порты** (лучшая практика):
```yaml
# В Pod
ports:
- name: http
  containerPort: 8080

# В Service
ports:
- port: 80
  targetPort: http  # Ссылается на имя, а не на номер!
```

Преимущество: изменяешь номер порта только один раз (в Pod), Service автоматически использует новое значение.

## Отладка проблем с портами

Пошаговая отладка:

```bash
# 1. Запущен ли Pod?
kubectl get pod <name> -n <namespace>

# 2. На каком порту слушает container?
kubectl exec <pod> -n <namespace> -- netstat -tlnp
# Или проверь манифест
kubectl get pod <pod> -n <namespace> -o yaml | grep containerPort

# 3. Есть ли у Service endpoints?
kubectl get endpoints <service> -n <namespace>

# 4. На какой порт нацелен Service?
kubectl get service <service> -n <namespace> -o yaml | grep targetPort

# 5. Протестируй прямое соединение с Pod
kubectl port-forward pod/<name> 9999:<containerPort> -n <namespace>
curl localhost:9999

# 6. Протестируй соединение через Service
kubectl port-forward service/<name> 9999:<port> -n <namespace>
curl localhost:9999
```

## Что дальше?

Ты изучил основы Pod с одним container. Следующий вызов знакомит с multi-container Pod, где падающий sidecar container влияет на весь Pod!
