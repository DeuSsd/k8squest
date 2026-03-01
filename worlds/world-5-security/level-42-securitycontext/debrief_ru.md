# УРОВЕНЬ 42: SecurityContext контейнера и повышение привилегий

**Поздравляем!** Ты обеспечил безопасность контейнеров с помощью Kubernetes SecurityContext — критически важный навык для production-развёртываний!

---

## Что ты исправил

**Проблема:**
```yaml
securityContext:
  runAsNonRoot: true  # Требование есть, но...
  # Нет runAsUser — не указан пользователь!
  # Нет allowPrivilegeEscalation!
```

**Результат:** Pod отклонён с ошибкой "container has runAsNonRoot and image will run as root"

**Решение:**
```yaml
securityContext:
  runAsNonRoot: true  # Валидация
  runAsUser: 1000  # Указать ненулевой UID
  allowPrivilegeEscalation: false  # Запретить повышение
  capabilities:
    drop:
    - ALL  # Минимальные права
```

**Результат:** Контейнер безопасно работает от пользователя без root с минимальными привилегиями

---

## Понимание SecurityContext

### Что такое SecurityContext?

SecurityContext определяет **настройки привилегий и управления доступом** для Pod'ов и контейнеров.

**Можно думать об этом как:**
- **КТО** — от какого пользователя работает контейнер (User ID)
- **ЧТО** — какие привилегии он имеет (capabilities)
- **КАК** — как он может взаимодействовать с хостом (повышение привилегий)

### Два уровня SecurityContext

#### 1. SecurityContext на уровне Pod'а

```yaml
apiVersion: v1
kind: Pod
spec:
  securityContext:  # Pod-уровень (влияет на все контейнеры)
    runAsUser: 1000
    runAsGroup: 3000
    fsGroup: 2000
  containers:
  - name: app
```

**Применяется к:**
- Всем контейнерам в Pod'е
- Правам на тома (fsGroup)
- Общему пространству процессов

#### 2. SecurityContext на уровне контейнера

```yaml
apiVersion: v1
kind: Pod
spec:
  containers:
  - name: app
    securityContext:  # Уровень контейнера (переопределяет Pod-уровень)
      runAsUser: 2000
      allowPrivilegeEscalation: false
```

**Применяется к:**
- Только этому контейнеру
- Переопределяет настройки Pod-уровня
- Более тонкий контроль

---

## Справочник по полям SecurityContext

### Пользователь и группа

#### runAsUser

```yaml
securityContext:
  runAsUser: 1000  # Запустить от UID 1000
```

**Назначение:** Указывает, от какого User ID работает контейнер

**Значения:**
- `0` = root (не используй в production!)
- `1000+` = пользователи без root (рекомендуется)
- `65534` = nobody (минимальные права)

**Сценарии использования:**
- Переопределить пользователя по умолчанию из образа
- Принудительно запустить без root
- Совместить с правами на файлы

#### runAsGroup

```yaml
securityContext:
  runAsGroup: 3000  # Основная группа GID 3000
```

**Назначение:** Устанавливает основной Group ID

**Использование:** Доступ к файлам, общие тома

#### runAsNonRoot

```yaml
securityContext:
  runAsNonRoot: true  # Запуск только без root
```

**Назначение:** Проверяет, что контейнер не запущен от UID 0

**Поведение:**
- `true`: Kubernetes отклоняет, если пользователь — root
- `false` или не задано: Разрешает root

**Важно:** Это **проверочное условие**, а не настройка. Необходимо также задать `runAsUser` с ненулевым значением.

#### fsGroup (только на уровне Pod'а)

```yaml
spec:
  securityContext:
    fsGroup: 2000
```

**Назначение:** Устанавливает владельца подключённых томов

**Эффект:**
- Файлы на томе принадлежат группе `fsGroup`
- Основная группа контейнера устанавливается в `fsGroup`

**Сценарий:** Несколько контейнеров обращаются к одному тому

### Настройки привилегий

#### allowPrivilegeEscalation

```yaml
securityContext:
  allowPrivilegeEscalation: false
```

**Назначение:** Управляет возможностью процесса получить больше привилегий

**Что блокирует:**
- setuid-бинарники
- File capabilities
- Другие методы повышения привилегий

**Лучшая практика:** Всегда устанавливать в `false`

#### privileged

```yaml
securityContext:
  privileged: true  # Опасно!
```

**Назначение:** Даёт контейнеру почти все возможности хоста

**Когда использовать:** Почти никогда! Только для:
- Системных демонов
- Доступа к устройствам (GPU, оборудование)

**Риск:** Контейнер может "вырваться" на хост

#### capabilities

```yaml
securityContext:
  capabilities:
    drop:
    - ALL  # Убрать все capabilities
    add:
    - NET_BIND_SERVICE  # Добавить только нужное
```

**Назначение:** Тонкое управление Linux capabilities

**Распространённые capabilities:**
- `NET_BIND_SERVICE`: Привязка к портам < 1024
- `SYS_TIME`: Изменение системного времени
- `NET_ADMIN`: Сетевая конфигурация

**Лучшая практика:**
1. Убрать ALL capabilities
2. Добавить обратно только необходимые

### Прочие настройки безопасности

#### readOnlyRootFilesystem

```yaml
securityContext:
  readOnlyRootFilesystem: true
```

**Назначение:** Делает корневую файловую систему доступной только для чтения

**Эффект:**
- Контейнер не может писать в `/`
- Предотвращает закрепление вредоносного ПО
- Повышает безопасность

**Сценарий:** Stateless-приложения

#### seLinuxOptions

```yaml
securityContext:
  seLinuxOptions:
    level: "s0:c123,c456"
```

**Назначение:** Контекст SELinux (Linux security module)

**Использование:** Расширенные политики безопасности

---

## Типичные ошибки SecurityContext

### Ошибка 1: runAsNonRoot без runAsUser

```yaml
# Неправильно
securityContext:
  runAsNonRoot: true  # Требует не-root...
  # Но образ по умолчанию использует root!
# Результат: Pod отклонён
```

**Исправление:**
```yaml
# Правильно
securityContext:
  runAsNonRoot: true
  runAsUser: 1000  # Указать пользователя
```

### Ошибка 2: Забытый allowPrivilegeEscalation

```yaml
# Неполная безопасность
securityContext:
  runAsUser: 1000
  # Отсутствует: allowPrivilegeEscalation: false
# Контейнер всё равно может повысить привилегии до root!
```

**Исправление:**
```yaml
# Полная безопасность
securityContext:
  runAsUser: 1000
  allowPrivilegeEscalation: false
```

### Ошибка 3: Использование privileged mode

```yaml
# Крайне опасно
securityContext:
  privileged: true  # Полный доступ к хосту!
```

**Исправление:** Не используй privileged mode без крайней необходимости. Используй capabilities:
```yaml
# Конкретные разрешения
securityContext:
  capabilities:
    add:
    - NET_ADMIN  # Только сетевое администрирование
```

### Ошибка 4: Запуск от root

```yaml
# Риск безопасности
securityContext:
  runAsUser: 0  # Root-пользователь
```

**Исправление:**
```yaml
# Без root
securityContext:
  runAsUser: 1000
  runAsNonRoot: true
```

### Ошибка 5: Порт < 1024 без root

```yaml
# Не сработает
spec:
  securityContext:
    runAsUser: 1000
  containers:
  - ports:
    - containerPort: 80  # Привилегированный порт!
```

**Исправление:**
```yaml
# Используй непривилегированный порт
spec:
  securityContext:
    runAsUser: 1000
  containers:
  - ports:
    - containerPort: 8080  # Не привилегированный
```

Или добавь capability:
```yaml
securityContext:
  runAsUser: 1000
  capabilities:
    add:
    - NET_BIND_SERVICE  # Разрешить привязку к порту 80
```

---

## Реальная история: Побег контейнера и криптомайнинг

### Инцидент: $400 тыс. затрат на вычисления + утечка данных

**Компания:** SaaS-платформа
**Дата:** Сентябрь 2023
**Последствия:** Побег из контейнера, криптомайнинг, доступ к данным клиентов, счёт AWS на $400 тыс.

### Что произошло

Команда разработки развернула веб-приложение:

```yaml
# Production-развёртывание — БЕЗ SecurityContext!
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: web-app
        image: company/web-app:latest
        # Нет securityContext!
        # Контейнер по умолчанию работает от root
```

**Уязвимости:**
1. Контейнер работает от **root** (UID 0)
2. **privileged: true** (осталось с отладки!)
3. Нет **allowPrivilegeEscalation: false**
4. Полные capabilities (ни одна не убрана)

**Цепочка атаки:**

1. **День 1, 10:00** — Уязимая зависимость в веб-приложении использована
2. **10:05** — Злоумышленник получает shell в контейнере
3. **10:10** — Контейнер от root → полный контроль над контейнером
4. **10:15** — privileged: true → злоумышленник вырывается на хост-узел
5. **10:20** — Получен доступ к учётным данным kubelet
6. **10:30** — Получен доступ ко всему кластеру
7. **11:00** — Криптомайнинговое ПО развёрнуто на ВСЕХ узлах
8. **12:00** — Получен доступ к Pod'ам с базой данных клиентов
9. **День 3** — Финансовый отдел замечает счёт AWS в $130 тыс. (за 2 дня)
10. **День 4** — Команда безопасности обнаруживает аномальное использование CPU
11. **День 5** — Утечка подтверждена, запущено экстренное реагирование

### Ущерб

**Финансовый:**
- $400 тыс. на вычисления (криптомайнинг)
- $1.2 млн на реагирование на инцидент
- $800 тыс. на компенсации клиентам
- $3 млн потерь от простоя сервиса
- **Итого: $5.4 млн**

**Безопасность:**
- Получен доступ к базе данных клиентов
- Потенциально раскрыто 50 000 записей клиентов
- Ожидаются регуляторные штрафы

**Репутация:**
- Подорвано доверие клиентов
- Крупный клиент ушёл
- Требуется публичное раскрытие информации

### Первопричины

1. **Нет SecurityContext** — Контейнеры работали от root
2. **privileged: true** — Осталось с отладки, не удалено
3. **Нет проверки безопасности** — Манифесты не проверялись
4. **Нет Pod Security Standards** — Нет принудительной политики
5. **Нет мониторинга runtime** — Криптомайнинг обнаружен поздно

### Что могло предотвратить инцидент

```yaml
# Безопасная конфигурация
spec:
  template:
    spec:
      containers:
      - name: web-app
        image: company/web-app:latest
        securityContext:
          runAsNonRoot: true  # Предотвращает запуск от root
          runAsUser: 1000  # Конкретный пользователь без root
          allowPrivilegeEscalation: false  # Блокирует повышение
          readOnlyRootFilesystem: true  # Предотвращает закрепление
          capabilities:
            drop:
            - ALL  # Минимальные права
```

**С таким SecurityContext:**
1. Контейнер не работал бы от root → сложнее эксплуатировать
2. privileged: false (по умолчанию) → нельзя вырваться на хост
3. allowPrivilegeEscalation: false → нельзя получить root
4. Нет capabilities → ограниченный ущерб
5. Атака остановлена на границе контейнера

**Дополнительные меры:**
- Принудительное применение Pod Security Standards
- Мониторинг безопасности runtime
- NetworkPolicy ограничивает исходящий трафик
- Регулярное сканирование безопасности

### Уроки

1. **Всегда используй SecurityContext** — Никогда не запускай от root
2. **Проверяй манифесты** — Требуется код-ревью по безопасности
3. **Применяй Pod Security Standards** — Политики на уровне кластера
4. **Удаляй отладочные настройки** — privileged: true опасно
5. **Следи за поведением runtime** — Обнаруживай аномалии
6. **Эшелонированная защита** — Несколько уровней безопасности

---

## Лучшие практики SecurityContext

### 1. Всегда запускай без root

```yaml
# Безопасный дефолт для всех контейнеров
securityContext:
  runAsNonRoot: true
  runAsUser: 1000
```

### 2. Отключи повышение привилегий

```yaml
securityContext:
  allowPrivilegeEscalation: false
```

### 3. Убери все capabilities

```yaml
securityContext:
  capabilities:
    drop:
    - ALL
    add: []  # Добавь только если крайне необходимо
```

### 4. Используй файловую систему только для чтения

```yaml
securityContext:
  readOnlyRootFilesystem: true
volumes:
- name: tmp
  emptyDir: {}  # Для записи в /tmp
```

### 5. Устанавливай fsGroup для общих томов

```yaml
spec:
  securityContext:
    fsGroup: 2000
  containers:
  - volumeMounts:
    - name: data
      mountPath: /data
```

### 6. Никогда не используй privileged: true

```yaml
# НИКОГДА в production
securityContext:
  privileged: true

# Используй конкретные capabilities
securityContext:
  capabilities:
    add:
    - NET_ADMIN  # Только необходимое
```

### 7. Полный безопасный шаблон

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: secure-app
spec:
  securityContext:  # Pod-уровень
    runAsUser: 1000
    runAsGroup: 3000
    fsGroup: 2000
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: myapp:latest
    securityContext:  # Уровень контейнера
      runAsNonRoot: true
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop:
        - ALL
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
```

---

## Pod Security Standards

Kubernetes определяет три профиля безопасности:

### 1. Privileged (наименее ограниченный)

- Без ограничений
- Для доверенных системных нагрузок

### 2. Baseline (минимальные ограничения)

```yaml
# Обязательно:
- Нет привилегированных контейнеров
- Нет hostPath-томов
- Нет host-сети
```

### 3. Restricted (наиболее безопасный)

```yaml
# Обязательно всё из Baseline плюс:
securityContext:
  runAsNonRoot: true
  allowPrivilegeEscalation: false
  capabilities:
    drop:
    - ALL
  seccompProfile:
    type: RuntimeDefault
```

**Лучшая практика:** Используй **Restricted** для всех прикладных нагрузок.

---

## Диагностика проблем SecurityContext

### Проверь события Pod'а

```bash
kubectl describe pod <имя-пода>
```

Ищи:
- "container has runAsNonRoot and image will run as root"
- "containers must run as non-root"

### Проверь текущие настройки

```bash
# Pod-уровень
kubectl get pod <имя-пода> -o jsonpath='{.spec.securityContext}' | jq

# Уровень контейнера
kubectl get pod <имя-пода> -o jsonpath='{.spec.containers[0].securityContext}' | jq
```

### Проверь реального пользователя runtime

```bash
kubectl exec <имя-пода> -- id
# Должно показать: uid=1000 (не uid=0)
```

### Проверь capabilities

```bash
kubectl exec <имя-пода> -- grep Cap /proc/1/status
```

---

## Краткая справка

| Настройка | Назначение | Рекомендуемое значение |
|-----------|-----------|----------------------|
| `runAsUser` | User ID для запуска | `1000` (не root) |
| `runAsNonRoot` | Проверка не-root | `true` |
| `allowPrivilegeEscalation` | Блокировка повышения привилегий | `false` |
| `readOnlyRootFilesystem` | Только чтение root | `true` |
| `capabilities.drop` | Убрать capabilities | `["ALL"]` |
| `fsGroup` | Группа-владелец тома | `2000` |
| `privileged` | Полный доступ к хосту | `false` (никогда не используй) |

---

## Ключевые выводы

1. **Всегда используй SecurityContext** — Никогда не развёртывай без него
2. **Запускай без root** — runAsUser + runAsNonRoot
3. **Отключи повышение привилегий** — allowPrivilegeEscalation: false
4. **Убери все capabilities** — Минимальные права
5. **Применяй Pod Security Standards** — Принудительно на уровне кластера
6. **Файловая система только для чтения** — Предотвращает закрепление вредоносного ПО
7. **Никогда не используй privileged mode** — Экстремальный риск безопасности
8. **Эшелонированная защита** — SecurityContext — лишь один из слоёв

---

## Что дальше

Теперь, когда ты понимаешь SecurityContext, ты готов к:

- **Уровень 43:** ResourceQuota — управление потреблением ресурсов
- **Уровень 44:** NetworkPolicy — управление сетевым трафиком
- **Уровень 45:** Node Affinity — продвинутое планирование

---

**Превосходная работа!** Ты освоил безопасность контейнеров — критически важную основу production Kubernetes!
