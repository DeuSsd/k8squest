# Разбор уровня 36: Управление ключами ConfigMap

**Поздравляем!** Ты освоил ссылки на ключи ConfigMap — основу конфигурации приложений в Kubernetes!

---

## Что ты починил

**Проблема:**
```yaml
data:
  app_name: "MyApp"
  app_version: "1.0.0"
  # Отсутствует: database_host

env:
- name: DATABASE_HOST
  valueFrom:
    configMapKeyRef:
      key: database_host  # Ключ не существует!
```

**Решение:**
```yaml
data:
  app_name: "MyApp"
  app_version: "1.0.0"
  database_host: "postgres.k8squest.svc.cluster.local"  # Добавлено!
```

---

## Основы ConfigMap

ConfigMaps хранят неконфиденциальные конфигурационные данные в виде пар ключ-значение.

### Три способа использования ConfigMaps

**1. Переменные окружения:**
```yaml
env:
- name: APP_NAME
  valueFrom:
    configMapKeyRef:
      name: app-config
      key: app_name
```

**2. Все ключи как переменные окружения:**
```yaml
envFrom:
- configMapRef:
    name: app-config
# Создаёт переменные окружения для ВСЕХ ключей
```

**3. Как файлы (монтирование volume):**
```yaml
volumes:
- name: config
  configMap:
    name: app-config
volumeMounts:
- name: config
  mountPath: /etc/config
# Каждый ключ становится файлом
```

---

## Типичные ошибки

### Ошибка 1: Опечатка в ключе
```yaml
data:
  database_host: "..."  # Определён как database_host

env:
- valueFrom:
    configMapKeyRef:
      key: databaseHost  # Неверный регистр!
```

### Ошибка 2: Отсутствующий обязательный ключ
```yaml
# В ConfigMap есть: app_name, app_version
# Pod нужны: app_name, app_version, database_host
# Результат: Pod не может запуститься
```

### Ошибка 3: configMapKeyRef без флага optional
```yaml
env:
- name: OPTIONAL_CONFIG
  valueFrom:
    configMapKeyRef:
      name: config
      key: optional_key  # Если отсутствует, pod не запустится
      # Нужно добавить: optional: true
```

---

## Лучшие практики

1. **Валидируй наличие всех обязательных ключей:**
   ```bash
   kubectl get configmap app-config -o jsonpath='{.data}'
   ```

2. **Используй optional для некритичных конфигов:**
   ```yaml
   configMapKeyRef:
     key: feature_flag
     optional: true
   ```

3. **Документируй ожидаемые ключи:**
   ```yaml
   metadata:
     annotations:
       required-keys: "app_name,database_host,api_key"
   ```

4. **Используй envFrom для всех ключей:**
   ```yaml
   envFrom:
   - configMapRef:
       name: app-config
   ```

---

## Главное

1. **Все ссылаемые ключи должны существовать** — иначе pod не запустится
2. **Ключи чувствительны к регистру** — database_host ≠ databaseHost
3. **Три паттерна использования** — env vars, envFrom, монтирование volumes
4. **Используй optional: true для некритичных** — позволяет pod запуститься
5. **Валидируй перед деплоем** — проверяй, что ConfigMap содержит все нужные ключи

---

**Отличная работа!** Ты понимаешь управление ключами ConfigMap!
