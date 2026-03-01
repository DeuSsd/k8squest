# УРОВЕНЬ 41: Kubernetes RBAC (Role-Based Access Control)

**Поздравляем!** Ты освоил Kubernetes RBAC — основу безопасности и управления доступом в production-кластерах!

---

## Что ты исправил

**Проблема:**
```yaml
# ServiceAccount существует
apiVersion: v1
kind: ServiceAccount
metadata:
  name: pod-reader

# Нет Role — права не определены
# Нет RoleBinding — ServiceAccount ничего не выдано
```

**Результат:** Pod падает с ошибкой "Forbidden: pods is forbidden"

**Решение:**
```yaml
# 1. Определить права
kind: Role
rules:
- resources: ["pods"]
  verbs: ["get", "list", "watch"]

# 2. Выдать права
kind: RoleBinding
roleRef:
  name: pod-reader-role
subjects:
- kind: ServiceAccount
  name: pod-reader
```

**Результат:** Pod успешно получает список Pod'ов с надлежащими правами RBAC

---

## Понимание RBAC

### Четыре компонента RBAC

**1. ServiceAccount** (КТО — Идентичность)
```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-app
  namespace: default
```
- Идентичность для Pod'ов
- Аналог "учётной записи пользователя" для приложений
- Каждый Pod использует ServiceAccount (по умолчанию: "default")

**2. Role** (ЧТО — Права, в рамках namespace)
```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: default
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
```
- Определяет, какие действия разрешены
- Действует в конкретном namespace
- Сама по себе ничего не выдаёт

**3. RoleBinding** (КТО получает ЧТО — Выдача прав)
```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: read-pods
  namespace: default
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
subjects:
- kind: ServiceAccount
  name: my-app
  namespace: default
```
- Связывает Role с ServiceAccount
- Выдаёт права
- Действует в конкретном namespace

**4. ClusterRole и ClusterRoleBinding** (на уровне всего кластера)
```yaml
kind: ClusterRole  # Права на уровне кластера
kind: ClusterRoleBinding  # Выдача прав на уровне кластера
```
- Не привязаны к конкретному namespace
- Для ресурсов уровня кластера (узлы, namespace'ы и т. д.)

---

## RBAC в действии

### Пример 1: Доступ к Pod'ам только на чтение

```yaml
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: pod-viewer
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: production
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: view-pods
  namespace: production
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
subjects:
- kind: ServiceAccount
  name: pod-viewer
  namespace: production
```

**Сценарий использования:** Система мониторинга, которой нужно читать статус Pod'ов

### Пример 2: Управление Deployment'ами

```yaml
kind: Role
metadata:
  name: deployment-manager
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]  # Pod'ы — только чтение
```

**Сценарий использования:** CI/CD система для развёртывания приложений

### Пример 3: Чтение Secret'ов

```yaml
kind: Role
metadata:
  name: secret-reader
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]
  resourceNames: ["database-password"]  # Только конкретный Secret
```

**Сценарий использования:** Приложению нужен доступ только к определённому Secret'у

### Пример 4: Несколько наборов прав

```yaml
kind: Role
metadata:
  name: app-manager
rules:
- apiGroups: [""]
  resources: ["pods", "services", "configmaps"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "update", "patch"]
```

**Сценарий использования:** Платформа управления приложениями

---

## Глаголы (действия) RBAC

| Глагол | Описание | HTTP-метод |
|--------|----------|-----------|
| **get** | Прочитать один ресурс | GET |
| **list** | Список ресурсов | GET |
| **watch** | Следить за изменениями | GET (stream) |
| **create** | Создать ресурс | POST |
| **update** | Заменить ресурс | PUT |
| **patch** | Изменить ресурс | PATCH |
| **delete** | Удалить ресурс | DELETE |
| **deletecollection** | Удалить несколько | DELETE |

**Распространённые комбинации:**
- **Только чтение:** get, list, watch
- **Полный доступ:** get, list, watch, create, update, patch, delete
- **Только создание:** create
- **Только обновление:** update, patch

---

## API-группы и ресурсы

### Основная API-группа ("")

```yaml
rules:
- apiGroups: [""]  # Основная группа
  resources:
  - pods
  - services
  - configmaps
  - secrets
  - persistentvolumeclaims
  - namespaces
```

### API-группа Apps

```yaml
rules:
- apiGroups: ["apps"]
  resources:
  - deployments
  - statefulsets
  - daemonsets
  - replicasets
```

### API-группа Batch

```yaml
rules:
- apiGroups: ["batch"]
  resources:
  - jobs
  - cronjobs
```

### API-группа RBAC

```yaml
rules:
- apiGroups: ["rbac.authorization.k8s.io"]
  resources:
  - roles
  - rolebindings
  - clusterroles
  - clusterrolebindings
```

---

## Типичные ошибки RBAC

### Ошибка 1: Нет RoleBinding

```yaml
# ServiceAccount есть
# Role есть
# RoleBinding отсутствует

# Результат: Доступ запрещён!
```

**Исправление:** Создай RoleBinding для их связи

### Ошибка 2: Неверный namespace

```yaml
# ServiceAccount в namespace: production
kind: ServiceAccount
metadata:
  namespace: production

# RoleBinding в namespace: default — НЕПРАВИЛЬНО!
kind: RoleBinding
metadata:
  namespace: default
```

**Исправление:** Согласуй namespace'ы

### Ошибка 3: Неверная API-группа

```yaml
rules:
- apiGroups: [""]  # Неправильно! Deployment'ы не в основной группе
  resources: ["deployments"]
```

**Исправление:**
```yaml
rules:
- apiGroups: ["apps"]  # Deployment'ы — в группе apps
  resources: ["deployments"]
```

### Ошибка 4: Отсутствующие глаголы

```yaml
rules:
- resources: ["pods"]
  verbs: ["get"]  # Можно читать один, но не список!
```

Pod пытается выполнить `kubectl get pods` (list) → Доступ запрещён

**Исправление:** Добавь глагол list

### Ошибка 5: Избыточные права

```yaml
rules:
- apiGroups: ["*"]  # Все API-группы!
  resources: ["*"]  # Все ресурсы!
  verbs: ["*"]  # Все действия!
# Это эквивалент cluster-admin — слишком опасно!
```

**Исправление:** Выдавай только необходимые права (принцип минимальных привилегий)

---

## Реальная история: Неправильная настройка RBAC

### Инцидент: Утечка данных на $2.1 млн

**Компания:** Финансовая платформа
**Дата:** Август 2022
**Последствия:** Данные клиентов раскрыты, $2.1 млн штрафов и восстановительных работ

### Что произошло

Команда DevOps создала ServiceAccount для мониторинга:

```yaml
# Задумано: доступ на чтение Pod'ов
kind: Role
metadata:
  name: monitor-role
rules:
- apiGroups: ["*"]  # Опечатка: хотели [""]
  resources: ["pods"]
  verbs: ["get", "list"]  # Но с apiGroups: ["*"]...
```

**Опечатка:**
- `apiGroups: [""]` = только основная API-группа
- `apiGroups: ["*"]` = **ВСЕ API-группы!**

**Результат:**
- ServiceAccount мониторинга получил доступ ко **всем ресурсам**
- Включая Secret'ы и ConfigMap'ы с учётными данными
- Злоумышленник взломал Pod мониторинга
- Извлёк учётные данные базы данных из Secret'ов
- Получил доступ к базе персональных данных клиентов

### Хронология

**10:00** — Pod мониторинга развёрнут с избыточными правами
**14:30** — Злоумышленник получает доступ к Pod'у (уязимая зависимость)
**14:35** — Злоумышленник обнаруживает возможность просмотра Secret'ов
**14:40** — Извлечены учётные данные базы данных
**15:00** — Получен доступ к базе данных клиентов
**15:30** — Экспортировано 250 000 записей клиентов
**18:00** — Обнаружена аномалия в журналах доступа к БД
**20:00** — Подтверждена утечка, запущено экстренное реагирование
**Следующие 6 месяцев** — Расследование, штрафы, уведомление клиентов, судебные иски

### Первопричины

1. **Опечатка в конфигурации RBAC:** `["*"]` вместо `[""]`
2. **Нет процесса проверки:** Прямое применение без код-ревью
3. **Нет аудита RBAC:** Избыточные права не были обнаружены
4. **Недостаточное тестирование:** Никогда не проверяли, какие права фактически выданы
5. **Нет принципа минимальных привилегий:** Следовало использовать конкретные resourceNames

### Исправление

```yaml
# Правильная конфигурация
kind: Role
metadata:
  name: monitor-role
rules:
- apiGroups: [""]  # Только основная API-группа
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
  # Нет доступа к Secret'ам!
```

**Дополнительные меры:**
1. Процесс проверки изменений RBAC
2. Автоматизированный аудит RBAC
3. Оповещения при избыточных правах
4. Регулярные проверки прав
5. Использование kubectl auth can-i для тестирования

### Уроки

1. **Проверяй все изменения RBAC** — Требуется код-ревью
2. **Тестируй права** — kubectl auth can-i перед развёртыванием
3. **Регулярно проводи аудит** — Ищи избыточные права
4. **Принцип минимальных привилегий** — Выдавай только необходимое
5. **Отслеживай изменения RBAC** — Оповещения при повышении прав

---

## Лучшие практики RBAC

### 1. Принцип минимальных привилегий

```yaml
# Слишком широко
rules:
- apiGroups: ["*"]
  resources: ["*"]
  verbs: ["*"]

# Конкретно
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
  resourceNames: ["my-specific-pod"]  # Ещё конкретнее
```

### 2. Используй конкретные API-группы

```yaml
rules:
- apiGroups: [""]  # Основная
  resources: ["pods"]
- apiGroups: ["apps"]  # Apps
  resources: ["deployments"]
```

### 3. Ограничивай по именам ресурсов

```yaml
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]
  resourceNames: ["app-secret"]  # Только этот Secret
```

### 4. Разделяй чтение и запись

```yaml
# Role только на чтение
kind: Role
metadata:
  name: viewer
rules:
- verbs: ["get", "list", "watch"]

# Role на запись (при необходимости)
kind: Role
metadata:
  name: editor
rules:
- verbs: ["get", "list", "watch", "create", "update", "patch"]
```

### 5. Тестируй перед применением

```bash
# Тест прав
kubectl auth can-i list pods \
  --as=system:serviceaccount:default:my-app

# Тест конкретного ресурса
kubectl auth can-i get secret database-password \
  --as=system:serviceaccount:default:my-app
```

### 6. Регулярный аудит

```bash
# Список всех RoleBinding'ов
kubectl get rolebindings --all-namespaces

# Проверить, что может делать пользователь
kubectl auth can-i --list \
  --as=system:serviceaccount:default:my-app
```

### 7. Используй встроенные Role при возможности

```yaml
roleRef:
  kind: ClusterRole
  name: view  # Встроенная: только чтение
  # Другие встроенные: edit, admin, cluster-admin
```

---

## Ключевые выводы

1. **RBAC = Role + RoleBinding** — Оба обязательны для выдачи прав
2. **ServiceAccount = Идентичность** — От имени кого работают Pod'ы
3. **Тестируй через kubectl auth can-i** — Проверяй работу прав
4. **Принцип минимальных привилегий** — Выдавай только необходимое
5. **Согласовывай namespace'ы** — ServiceAccount, Role и RoleBinding в одном namespace'е
6. **Проверяй изменения RBAC** — Критически важно для безопасности
7. **Проводи регулярный аудит** — Ищи избыточные права
8. **Используй конкретные API-группы** — Избегай подстановочных знаков

---

## Что дальше

Теперь, когда ты понимаешь RBAC, ты готов к:

- **Уровень 42:** SecurityContext и повышение привилегий
- **Уровень 43:** ResourceQuota и лимиты
- **Уровень 44:** NetworkPolicy для управления трафиком

---

**Отличная работа!** Ты освоил Kubernetes RBAC — основу безопасности кластера!
