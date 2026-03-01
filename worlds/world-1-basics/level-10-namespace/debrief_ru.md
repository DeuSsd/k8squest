# Разбор миссии: Путаница с Namespace

## Что произошло

Твои ресурсы были задеплоены в namespace "default" вместо "k8squest". Namespace обеспечивают изоляцию — ресурсы в разных namespace не могут легко найти друг друга.

## Как вёл себя Kubernetes

**Namespace** — это виртуальные кластеры внутри физического кластера:

- Предоставляют область видимости для имён (можно иметь Pod с именем "web" в нескольких namespace)
- Позволяют задавать resource quotas и limits для каждого namespace
- Обеспечивают границы управления доступом (RBAC для каждого namespace)
- Service могут легко взаимодействовать внутри namespace
- Взаимодействие между namespace требует полного доменного имени DNS

## Правильная модель мышления

**Изоляция Namespace**:
```
Кластер
├── namespace default
│   ├── pod: app-1
│   └── service: api
├── namespace k8squest
│   ├── pod: client-app
│   └── service: backend-service
└── namespace production
    ├── pod: payment-processor
    └── service: payment-api
```

**DNS-разрешение**:
- Тот же namespace: `service-name`
- Между namespace: `service-name.namespace-name.svc.cluster.local`

## Команды, которые ты освоил

```bash
# Список всех namespace
kubectl get namespaces

# Посмотреть ресурсы в конкретном namespace
kubectl get all -n <namespace>

# Посмотреть ресурсы во всех namespace
kubectl get pods --all-namespaces
kubectl get pods -A

# Создать namespace
kubectl create namespace <name>

# Установить namespace по умолчанию для контекста
kubectl config set-context --current --namespace=<namespace>

# Удалить namespace (осторожно!)
kubectl delete namespace <namespace>
```

## Поздравляем!

Ты завершил **World 1: Основы Kubernetes**!

Ты освоил:
- Отладку CrashLoopBackOff
- Устранение ImagePullBackOff
- Планирование ресурсов (Pending Pod)
- Labels и selectors
- Конфигурацию портов
- Multi-container Pod
- Отладку по логам
- Init container
- Изоляцию namespace

**Итого заработано XP**: 1 450 XP

**Далее**: World 2 — Deployment и масштабирование ждут тебя!
