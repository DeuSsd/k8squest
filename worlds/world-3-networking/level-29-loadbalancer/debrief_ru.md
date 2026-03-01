# Уровень 29: LoadBalancer завис в Pending — Разбор задания

## Обзор задания

**Цель:** Исправить Service типа LoadBalancer, застрявший в Pending в локальном кластере, выбрав правильный тип Service.

**XP:** 250
**Сложность:** Средняя
**Концепции:** Типы Kubernetes Service (ClusterIP, NodePort, LoadBalancer), интеграция с облачным провайдером, ограничения локальных кластеров

---

## Что вы обнаружили

Ваш Service был настроен как тип `LoadBalancer` в локальном кластере разработки. Это вызывало:
- **Service застрял в статусе «Pending»** бессрочно
- **Внешний IP никогда не назначался**
- **Приложение полностью недоступно** снаружи кластера

**Сломанная конфигурация:**
```yaml
# ❌ СЛОМАНО: LoadBalancer в локальном кластере
apiVersion: v1
kind: Service
metadata:
  name: web-service
spec:
  type: LoadBalancer  # ❌ Требует облачного провайдера!
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 80
```

**Почему это не работает в локальных кластерах:**
1. Тип LoadBalancer запрашивает создание внешнего балансировщика
2. Kubernetes ожидает, что облачный контроллер создаст AWS ELB, GCP Load Balancer или Azure Load Balancer
3. Локальные кластеры (kind, minikube, k3d, Docker Desktop) не имеют облачного контроллера
4. Service вечно ждёт внешний IP, который никогда не придёт

**Решение:**
```yaml
# ✅ ИСПРАВЛЕНО: NodePort работает везде
apiVersion: v1
kind: Service
metadata:
  name: web-service
spec:
  type: NodePort  # ✅ Работает во всех кластерах!
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 80
    nodePort: 30080  # Необязательно: указать порт
```

---

## Четыре типа Kubernetes Service

### 1. ClusterIP (по умолчанию)

**Назначение:** Исключительно внутренняя коммуникация в кластере

**Характеристики:**
- Получает кластерный виртуальный IP-адрес
- Доступен только изнутри кластера
- Тип по умолчанию
- Дешевле всего (нет внешних ресурсов)

**Случаи использования:**
- Внутренние микросервисы (backend API)
- Базы данных и кэши
- Внутренние очереди сообщений
- Service'ы, которые никогда не должны быть открыты наружу

```yaml
apiVersion: v1
kind: Service
metadata:
  name: database
spec:
  type: ClusterIP  # Можно опустить (по умолчанию)
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
```

**Доступ:**
```bash
# Только изнутри кластера
curl http://database.default.svc.cluster.local:5432

# С вашей машины (через port-forward)
kubectl port-forward service/database 5432:5432
curl http://localhost:5432
```

### 2. NodePort

**Назначение:** Выставить Service на каждом узле по статическому порту

**Характеристики:**
- Выделяет порт из диапазона 30000–32767
- Один и тот же порт на каждом узле кластера
- Автоматически создаёт ClusterIP Service
- Работает в ЛЮБОМ Kubernetes-кластере (облачном или локальном)

**Случаи использования:**
- Локальная разработка и тестирование
- Прямой доступ без балансировщика
- On-premises деплои
- Бюджетные деплои (нет платы за LB)

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-app
spec:
  type: NodePort
  selector:
    app: web
  ports:
  - port: 80          # Порт Service (кластерный)
    targetPort: 8080  # Порт контейнера
    nodePort: 30080   # Необязательно: указать порт (30000–32767)
```

**Доступ:**
```bash
# Через port-forward (проще для локальной разработки)
kubectl port-forward service/web-app 8080:80
curl http://localhost:8080

# Через NodePort (если доступен IP узла)
curl http://<node-ip>:30080
```

### 3. LoadBalancer

**Назначение:** Создать внешний балансировщик через облачного провайдера

**Характеристики:**
- Автоматически создаёт NodePort и ClusterIP
- Запускает создание нативного балансировщика (AWS ELB, GCP LB, Azure LB)
- Получает внешний IP автоматически
- **Требует контроллера облачного провайдера**

**Случаи использования:**
- Продакшен-деплои в облаке
- Service'ы, требующие доступа из интернета
- Авто-масштабируемые приложения

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-app
  annotations:
    # Аннотации для конкретных облаков
    service.beta.kubernetes.io/aws-load-balancer-type: "nlb"
spec:
  type: LoadBalancer
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
```

**Стоимость по провайдерам:**

| Провайдер | Тип балансировщика | Стоимость |
|-----------|-------------------|-----------|
| AWS | ELB/NLB/ALB | ~$16/мес за LB |
| GCP | Cloud Load Balancer | ~$18/мес за LB |
| Azure | Azure Load Balancer | ~$15/мес за LB |
| Локально | Нет (pending) | N/A |

### 4. ExternalName

**Назначение:** Сопоставить Service с внешним DNS-именем (CNAME)

**Характеристики:**
- Нет проксирования или балансировки
- Возвращает CNAME-запись для внешнего Service'а
- Полезен для интеграции внешних Service'ов

```yaml
apiVersion: v1
kind: Service
metadata:
  name: external-db
spec:
  type: ExternalName
  externalName: database.example.com
```

---

## Реальный инцидент: счёт за LoadBalancer на $45 000

**Компания:** StartupCo (SaaS-платформа)
**Дата:** март 2023
**Длительность:** 3 месяца (незамеченных!)
**Последствия:** $45 000 неожиданных облачных расходов

### Предыстория

StartupCo мигрировала монолит на микросервисы в Kubernetes:
- 150 микросервисов задеплоены
- Каждому Service'у нужен внешний доступ для тестирования
- Команда была новичком в Kubernetes
- Работала на AWS EKS

### Ошибка

Молодой инженер создал шаблон Helm Chart для всех Service'ов:
```yaml
# templates/service.yaml (ДОРОГОЙ ШАБЛОН!)
apiVersion: v1
kind: Service
metadata:
  name: {{ .Values.serviceName }}
spec:
  type: LoadBalancer  # ❌ КАЖДЫЙ SERVICE ПОЛУЧАЕТ БАЛАНСИРОВЩИК!
  selector:
    app: {{ .Values.serviceName }}
  ports:
  - port: 80
    targetPort: 8080
```

**Что произошло:**
- Каждый из 150 микросервисов получил свой AWS ELB
- AWS берёт ~$16/мес за балансировщик
- 150 балансировщиков × $16 = **$2 400/мес**
- Команда не замечала **3 месяца**
- Итого: **$7 200** + расходы на трафик

### Масштабирование сделало хуже

**Месяц 2:** авто-масштабирование в бой. Команда деплоила в несколько окружений (dev, staging, prod):
- 150 Service'ов × 3 окружения = **450 балансировщиков**
- Стоимость: **$7 200/мес**

**Месяц 3: обнаружение**
- Счёт AWS за месяц: **$21 600**
- Плюс: **$15 000** на трафик (LB → backend)
- Плюс: **$8 400** на передачу данных (cross-AZ трафик через LB)
- **Итого: $45 000** в предотвратимых расходах

### Анализ

```bash
# Инженер проверяет
aws elb describe-load-balancers --region us-east-1 | jq '.LoadBalancerDescriptions | length'
# Результат: 450

# Kubernetes Service'ы
kubectl get services --all-namespaces -o wide | grep LoadBalancer | wc -l
# Результат: 450
```

**Первопричина:**
- Шаблон Helm Chart использовал `type: LoadBalancer` по умолчанию
- Никто не проверял шаблон на стоимостные последствия
- Нет мониторинга расходов

### Решение

**Немедленное исправление:**
```yaml
# Исправленный шаблон Helm Chart
apiVersion: v1
kind: Service
metadata:
  name: {{ .Values.serviceName }}
spec:
  # ✅ ClusterIP по умолчанию (только внутреннее)
  type: {{ .Values.serviceType | default "ClusterIP" }}
  selector:
    app: {{ .Values.serviceName }}
  ports:
  - port: 80
    targetPort: 8080
```

**Правильная архитектура:**
```yaml
# 1. Большинство Service'ов: ClusterIP (только внутренние)
spec:
  type: ClusterIP
---
# 2. Единственный Ingress controller для внешнего доступа
apiVersion: v1
kind: Service
metadata:
  name: nginx-ingress
spec:
  type: LoadBalancer  # ✅ Только ОДИН балансировщик!
  selector:
    app: nginx-ingress
---
# 3. Ingress-правила для всех Service'ов
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
spec:
  rules:
  - host: api.startup.com
    http:
      paths:
      - path: /service1
        backend:
          service:
            name: service1  # ClusterIP Service
            port:
              number: 80
```

**Снижение расходов:**
- **До:** 450 балансировщиков = $7 200/мес
- **После:** 3 балансировщика (по 1 на окружение) = $48/мес
- **Экономия:** $7 152/мес = **$85 824/год**

### Извлечённые уроки

1. **Использовать ClusterIP по умолчанию**
2. **Использовать Ingress для внешнего доступа** (один LB, много Service'ов)
3. **Настроить мониторинг расходов**
4. **Проверять шаблоны до массового деплоя**
5. **Использовать политики enforcement** (OPA запрещает LoadBalancer в dev/staging)

---

## Дерево решений для типа Service

```
Нужен ли Service внешний доступ?
│
├─ НЕТ → Используйте ClusterIP
│         • Внутренние микросервисы
│         • Базы данных
│         • Кэши
│         • Очереди сообщений
│
└─ ДА → Это локальная разработка?
          │
          ├─ ДА → Используйте NodePort
          │         • Локальный кластер (kind, minikube)
          │         • Тестирование и демо
          │
          └─ НЕТ → Вы в облачном окружении?
                    │
                    ├─ НЕТ → Используйте NodePort
                    │         • On-premises
                    │         • Нет облачного контроллера
                    │
                    └─ ДА → Много Service'ов?
                              │
                              ├─ ДА → Ingress + 1 LoadBalancer
                              │        • Ingress controller как LB
                              │        • Все Service'ы как ClusterIP
                              │        • Экономично
                              │
                              └─ НЕТ → LoadBalancer
                                        • Один Service
                                        • Простая архитектура
```

---

## Лучшие практики

### 1. ClusterIP по умолчанию

```yaml
spec:
  type: ClusterIP
```

Открывайте наружу только при необходимости.

### 2. Использовать Ingress для внешнего доступа

```yaml
# Один LoadBalancer для Ingress
apiVersion: v1
kind: Service
metadata:
  name: ingress-nginx
spec:
  type: LoadBalancer
  selector:
    app: ingress-nginx

---
# Все приложения используют ClusterIP + Ingress
apiVersion: v1
kind: Service
metadata:
  name: my-app
spec:
  type: ClusterIP  # Не LoadBalancer!
  selector:
    app: my-app

---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app-ingress
spec:
  rules:
  - host: myapp.example.com
    http:
      paths:
      - path: /
        backend:
          service:
            name: my-app
            port:
              number: 80
```

### 3. Локальная разработка: NodePort + port-forward

```bash
kubectl apply -f service.yaml
kubectl port-forward service/my-app 8080:80
curl http://localhost:8080
```

### 4. MetalLB для локального LoadBalancer

```bash
# Установить MetalLB в локальный кластер
kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/v0.13.0/config/manifests/metallb-native.yaml

# После установки LoadBalancer-сервисы работают локально!
```

### 5. Мониторинг расходов

```bash
# Подсчёт LoadBalancer-сервисов
kubectl get services --all-namespaces -o json | \
  jq '[.items[] | select(.spec.type=="LoadBalancer")] | length'

# Список всех LoadBalancer-сервисов
kubectl get services --all-namespaces -o wide | grep LoadBalancer
```

### 6. Безопасность

```yaml
# Ограничить исходящие диапазоны для LoadBalancer
apiVersion: v1
kind: Service
metadata:
  name: web-app
spec:
  type: LoadBalancer
  loadBalancerSourceRanges:
  - 1.2.3.4/32  # Разрешить только определённые IP
  - 10.0.0.0/8  # Или определённые сети
  selector:
    app: web
```

---

## Ключевые выводы

1. **ClusterIP = только внутренний** (по умолчанию, самый распространённый)
2. **NodePort = работает везде** (локальная разработка, тестирование)
3. **LoadBalancer = только облако** (AWS, GCP, Azure)
4. **Ingress = лучшая практика** (1 LB, много Service'ов)
5. **Локальные кластеры не могут создавать LoadBalancer'ы** (вечно зависает в Pending)

### Сравнение типов Service

| Тип | Внешний доступ | Нужно облако | Стоимость | Случай использования |
|-----|---------------|--------------|-----------|---------------------|
| ClusterIP | ❌ | ❌ | Бесплатно | Внутренние Service'ы |
| NodePort | ✅ | ❌ | Бесплатно | Локальная разработка, on-prem |
| LoadBalancer | ✅ | ✅ | $$$ | Облачный продакшен |
| Ingress | ✅ | ✅ | $ | Маршрутизация множества Service'ов |

---

## Что дальше?

Вы освоили типы Kubernetes Service и интеграцию с облачными провайдерами! Теперь вы умеете:
- Выбирать правильный тип Service для любого сценария
- Понимать, почему LoadBalancer требует облачного провайдера
- Использовать NodePort для локальной разработки
- Проектировать экономически эффективные архитектуры с Ingress

## Дополнительные материалы

- [Документация Kubernetes: типы Service'ов](https://kubernetes.io/docs/concepts/services-networking/service/#publishing-services-service-types)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [MetalLB: балансировщик для bare-metal](https://metallb.universe.tf/)
- [Лучшие практики AWS EKS — сеть](https://aws.github.io/aws-eks-best-practices/networking/index.html)

---

**Задание выполнено!**
Вы заработали 250 XP и стали экспертом по типам Service'ов!
