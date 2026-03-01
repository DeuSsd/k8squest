# Разбор уровня 32: Настройка пути монтирования volume

**Поздравляем!** Ты успешно исправил неверно настроенный путь монтирования volume. Это одна из самых распространённых ошибок, связанных с хранилищем в Kubernetes!

---

## Что ты починил

**Проблема:**
```yaml
volumeMounts:
- name: config-volume
  mountPath: /data  # Неверный путь
```

**Что ожидало приложение:**
```
/app/config/app.conf
```

**Результат:** Pod падал с ошибкой "Config file not found"

**Решение:**
```yaml
volumeMounts:
- name: config-volume
  mountPath: /app/config  # Верный путь
```

---

## Как работает монтирование volume

### Двухэтапный процесс

Kubernetes разделяет определение volume и его монтирование:

**Шаг 1: Определи volume (ЧТО)**
```yaml
spec:
  volumes:
  - name: my-volume          # Логическое имя
    persistentVolumeClaim:
      claimName: my-pvc      # Ссылка на хранилище
```

**Шаг 2: Смонтируй volume (КУДА)**
```yaml
spec:
  containers:
  - name: app
    volumeMounts:
    - name: my-volume        # Должно совпадать с именем volume
      mountPath: /app/data   # Путь в файловой системе контейнера
```

### Зачем нужно такое разделение?

1. **Гибкость:** один и тот же volume можно монтировать по разным путям
2. **Переиспользуемость:** несколько контейнеров могут монтировать один volume
3. **Ясность:** разделяет "какое хранилище" и "куда монтировать"

---

## Распространённые паттерны монтирования volume

### 1. Конфигурация приложения

```yaml
volumes:
- name: config
  configMap:
    name: app-config

containers:
- name: app
  volumeMounts:
  - name: config
    mountPath: /etc/app/config  # Стандартное расположение конфига
    readOnly: true              # Запрет изменений
```

**Сценарий использования:** монтирование конфигурационных файлов только для чтения

### 2. Общие данные между контейнерами

```yaml
volumes:
- name: shared-data
  emptyDir: {}

containers:
- name: producer
  volumeMounts:
  - name: shared-data
    mountPath: /output

- name: consumer
  volumeMounts:
  - name: shared-data
    mountPath: /input
```

**Сценарий использования:** конвейер обработки данных

### 3. Persistent-данные приложения

```yaml
volumes:
- name: database
  persistentVolumeClaim:
    claimName: postgres-pvc

containers:
- name: postgres
  volumeMounts:
  - name: database
    mountPath: /var/lib/postgresql/data  # БД ожидает данные здесь
```

**Сценарий использования:** хранилище для базы данных

### 4. Secrets как файлы

```yaml
volumes:
- name: tls-certs
  secret:
    secretName: app-tls

containers:
- name: app
  volumeMounts:
  - name: tls-certs
    mountPath: /etc/tls
    readOnly: true
```

**Сценарий использования:** TLS-сертификаты

### 5. Несколько путей монтирования

```yaml
volumes:
- name: data
  persistentVolumeClaim:
    claimName: app-data

containers:
- name: app
  volumeMounts:
  - name: data
    mountPath: /app/data
    subPath: app-files        # Монтируем подкаталог

- name: logger
  volumeMounts:
  - name: data
    mountPath: /logs
    subPath: logs             # Монтируем другой подкаталог
```

**Сценарий использования:** организация данных по подкаталогам

---

## Типичные ошибки при монтировании

### Ошибка 1: Несовпадение пути

```yaml
# Код приложения
config_file = "/etc/app/config.yaml"

# Спецификация pod
volumeMounts:
- mountPath: /config  # Неверно! Приложение ищет в /etc/app/
```

**Исправление:** привяжи mountPath к ожиданиям приложения

### Ошибка 2: Забытые init-контейнеры

```yaml
initContainers:
- name: setup
  volumeMounts:
  - name: data
    mountPath: /data  # Отличается от основного контейнера

containers:
- name: app
  volumeMounts:
  - name: data
    mountPath: /app/data  # Файлы, записанные в /data, здесь не найти
```

**Исправление:** используй согласованные пути во всех контейнерах

### Ошибка 3: Конфликт вложенных монтирований

```yaml
volumeMounts:
- name: app-data
  mountPath: /app
- name: app-logs
  mountPath: /app/logs  # Нельзя монтировать внутрь другого mount
```

**Исправление:** монтируй по непересекающимся путям или используй subPath

### Ошибка 4: readOnly там, где нужна запись

```yaml
volumeMounts:
- name: database
  mountPath: /var/lib/postgres
  readOnly: true  # БД не сможет писать!
```

**Исправление:** убери readOnly или установи в false

### Ошибка 5: Неверные права доступа

```yaml
volumeMounts:
- name: data
  mountPath: /app/data
# Volume принадлежит root, приложение запускается как user 1000
```

**Исправление:** используй securityContext с fsGroup или runAsUser

---

## Расширенные опции монтирования

### Использование subPath

Монтирование конкретного файла или каталога из volume:

```yaml
volumes:
- name: config
  configMap:
    name: app-config

volumeMounts:
- name: config
  mountPath: /etc/app/config.yaml
  subPath: config.yaml  # Монтируем только этот файл
```

**Преимущества:**
- Монтирование одного файла без замены всего каталога
- Предотвращение конфликтов с существующими файлами

### Использование subPathExpr

Переменные окружения в subPath:

```yaml
env:
- name: POD_NAME
  valueFrom:
    fieldRef:
      fieldPath: metadata.name

volumeMounts:
- name: logs
  mountPath: /var/log/app
  subPathExpr: $(POD_NAME)  # Каждый pod получает свой подкаталог
```

**Сценарий использования:** много-pod приложения с общим хранилищем

### Mount Propagation

Управление передачей монтирований хосту:

```yaml
volumeMounts:
- name: host-mount
  mountPath: /mnt/data
  mountPropagation: HostToContainer
  # Варианты: None, HostToContainer, Bidirectional
```

**Сценарий использования:** расширенный доступ к файловой системе хоста

---

## Реальные архитектурные паттерны

### Паттерн 1: Sidecar-логирование

```yaml
volumes:
- name: logs
  emptyDir: {}

containers:
- name: app
  volumeMounts:
  - name: logs
    mountPath: /var/log/app

- name: log-shipper
  image: fluent-bit
  volumeMounts:
  - name: logs
    mountPath: /logs
    readOnly: true
```

**Зачем:** приложение пишет логи, sidecar отправляет их в централизованную систему

### Паттерн 2: Перезагрузка конфига

```yaml
volumes:
- name: config
  configMap:
    name: app-config

containers:
- name: app
  volumeMounts:
  - name: config
    mountPath: /etc/app
    readOnly: true

- name: config-reloader
  volumeMounts:
  - name: config
    mountPath: /watch/config
    readOnly: true
  # Следит за изменениями, сигнализирует приложению перезагрузиться
```

**Зачем:** обновление конфига без перезапуска pod

### Паттерн 3: Миграция данных

```yaml
initContainers:
- name: migrate
  volumeMounts:
  - name: data
    mountPath: /data
  command: ["./migrate.sh"]

containers:
- name: app
  volumeMounts:
  - name: data
    mountPath: /app/data
```

**Зачем:** запустить миграции до старта приложения

---

## Реальная история: Простой торговой платформы за $850К

### Инцидент: Криптовалютная биржа

**Компания:** Крупная криптовалютная биржа
**Дата:** Март 2021
**Ущерб:** 6,5 часов простоя, $850К потерянных комиссий, расследование регулятора

### Что произошло

После планового деплоя:
```yaml
# СТАРАЯ (рабочая) конфигурация
volumeMounts:
- name: trade-data
  mountPath: /opt/exchange/data

# НОВАЯ (сломанная) конфигурация
volumeMounts:
- name: trade-data
  mountPath: /data  # Разработчик сократил путь
```

**Код приложения:**
```python
DATA_DIR = "/opt/exchange/data"
order_db = f"{DATA_DIR}/orders.db"
# После деплоя: FileNotFoundError
```

### Хронология

**14:00** — Деплой начат (rolling update)
**14:05** — Первый pod упал с ошибкой "Database not found"
**14:07** — Все trading-pod непрерывно перезапускаются
**14:10** — Торги приостановлены, начат аварийный откат
**14:45** — Откат не удался (несовпадение версий kubectl)
**15:30** — Ручное пересоздание pod начато
**17:00** — Обнаружено повреждение базы данных
**20:30** — Сервис восстановлен из резервных копий

### Первопричины

1. **Нет интеграционных тестов:** тесты не проверяли реальные пути файлов
2. **Дрейф конфигурации:** mountPath не управлялся централизованно
3. **Недостаточный мониторинг:** нет алертов на ошибки доступа к файлам
4. **Неотработанный откат:** процедуры не тестировались

### Исправление

```yaml
# Добавлена валидация
livenessProbe:
  exec:
    command:
    - sh
    - -c
    - test -f /opt/exchange/data/orders.db
  initialDelaySeconds: 5
  periodSeconds: 10

# Добавлена проверка при запуске
initContainers:
- name: verify-paths
  command:
  - sh
  - -c
  - |
    if [ ! -d "/opt/exchange/data" ]; then
      echo "ERROR: Data directory not mounted at expected path"
      exit 1
    fi
```

### Уроки

1. **Пути монтирования критичны:** относись к ним как к API-контракту
2. **Тестируй полный путь:** не только то, что volume смонтирован, но и КУДА
3. **Используй константы:** определяй пути в одном месте (env-переменные или конфиг)
4. **Валидируй рано:** проверяй пути в init-контейнерах или startup probes
5. **Мониторь доступ к файлам:** алерт на ошибки "file not found"

---

## Лучшие практики

### 1. Используй стандартные пути

Следуй соглашениям файловой иерархии:

```yaml
# Хорошо — стандартные расположения
/etc/app/          # Конфигурация
/var/lib/app/      # Данные приложения
/var/log/app/      # Логи
/tmp/              # Временные файлы

# Избегать — нестандартные
/data/             # Слишком общее
/app-stuff/        # Неясное назначение
/my-mount/         # Нет соглашения
```

### 2. Документируй ожидаемые пути

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
  annotations:
    volumes.kubernetes.io/expected-paths: |
      config-volume: /etc/app/config
      data-volume: /var/lib/app/data
      log-volume: /var/log/app
```

### 3. Используй переменные окружения

```yaml
env:
- name: CONFIG_DIR
  value: /etc/app/config
- name: DATA_DIR
  value: /var/lib/app/data

volumeMounts:
- name: config
  mountPath: /etc/app/config
- name: data
  mountPath: /var/lib/app/data
```

**Приложение читает из env-переменных, пути совпадают с mount paths**

### 4. Валидируй монтирования при запуске

```yaml
initContainers:
- name: validate-mounts
  image: busybox
  command:
  - sh
  - -c
  - |
    echo "Validating volume mounts..."
    test -d /etc/app/config || exit 1
    test -w /var/lib/app/data || exit 1
    echo "All mounts validated successfully"
  volumeMounts:
  - name: config
    mountPath: /etc/app/config
  - name: data
    mountPath: /var/lib/app/data
```

### 5. Используй Helm values для согласованности

```yaml
# values.yaml
volumes:
  config:
    mountPath: /etc/app/config
  data:
    mountPath: /var/lib/app/data

# шаблон
volumeMounts:
- name: config
  mountPath: {{ .Values.volumes.config.mountPath }}
- name: data
  mountPath: {{ .Values.volumes.data.mountPath }}
```

---

## Главное

1. **Mount Path критичен** — он определяет, где файлы появятся в контейнере
2. **Соответствуй ожиданиям приложения** — mountPath должен совпадать с кодом
3. **Будь последовательным** — используй одинаковые пути в init- и основных контейнерах
4. **Валидируй рано** — проверяй пути в init-контейнерах или probe
5. **Следуй соглашениям** — используй стандартную иерархию файловой системы
6. **Документируй пути** — делай требования к монтированию явными
7. **Тестируй интеграцию** — проверяй реальный доступ к файлам, а не только монтирование
8. **Мониторь доступ** — алерт на ошибки "file not found"

---

## Следующие шаги

Теперь, когда ты понимаешь пути монтирования volume, тебя ждут:

- **Уровень 33:** Несоответствия access mode (ReadWriteOnce vs ReadWriteMany)
- **Уровень 34:** volumeClaimTemplates в StatefulSet
- **Уровень 35:** Конфигурация StorageClass

---

## Дополнительные материалы

**Документация Kubernetes:**
- [Volumes](https://kubernetes.io/docs/concepts/storage/volumes/)
- [Volume Mounts](https://kubernetes.io/docs/concepts/storage/volumes/#using-volumes)

**Распространённые приложения и их ожидаемые пути:**
- PostgreSQL: `/var/lib/postgresql/data`
- MySQL: `/var/lib/mysql`
- MongoDB: `/data/db`
- Redis: `/data`
- Nginx: `/usr/share/nginx/html` (web root), `/etc/nginx` (конфиг)
- Apache: `/var/www/html` (web root), `/etc/apache2` (конфиг)

---

**Отличная работа!** Ты освоил настройку путей монтирования volume. Помни: путь — часть контракта твоего приложения!
