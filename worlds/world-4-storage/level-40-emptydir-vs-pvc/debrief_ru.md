# Разбор уровня 40: emptyDir vs PersistentVolumeClaim

**Поздравляем!** Ты завершил World 4 и освоил разницу между эфемерным и persistent-хранилищем!

---

## Что ты починил

**Проблема:**
```yaml
volumes:
- name: data
  emptyDir: {}  # Эфемерный! Данные теряются при перезапуске
```
Результат: все данные исчезают при перезапуске pod

**Решение:**
```yaml
volumes:
- name: data
  persistentVolumeClaim:
    claimName: app-data  # Постоянный!
```
Результат: данные переживают перезапуски, удаления и пересоздания pod

---

## emptyDir vs PersistentVolumeClaim

### emptyDir (Эфемерное хранилище)

**Характеристики:**
- Создаётся при назначении pod узлу
- Изначально пустой
- **Удаляется при удалении pod**
- Быстрый (локальное хранилище узла)
- PVC/PV не нужны

**Сценарии использования:**
```yaml
# Временное рабочее пространство
emptyDir: {}

# Кэш
emptyDir:
  sizeLimit: "1Gi"

# Временные общие данные между контейнерами
emptyDir: {}
```

Хорошо для:
- Артефактов сборки в CI/CD
- Временных кэшей
- Рабочего пространства
- Обмена данными между контейнерами

**НЕ для:**
- Баз данных
- Пользовательских загрузок
- Состояния приложения
- Всего, что должно пережить перезапуск pod

### PersistentVolumeClaim (Постоянное хранилище)

**Характеристики:**
- Поддерживается PersistentVolume
- **Переживает жизненный цикл pod**
- Данные независимы от pod
- Может быть повторно присоединён
- Может быть медленнее (сетевое хранилище)

**Сценарии использования:**
```yaml
persistentVolumeClaim:
  claimName: database-storage  # Данные базы данных

persistentVolumeClaim:
  claimName: user-uploads  # Файлы пользователей

persistentVolumeClaim:
  claimName: app-state  # Состояние приложения
```

Хорошо для:
- Баз данных (PostgreSQL, MySQL, MongoDB)
- Пользовательского контента
- Логов приложений (если нужно хранить)
- Конфигурации, которая должна сохраняться

---

## Типичные ошибки

### Ошибка 1: emptyDir для базы данных
```yaml
# НЕВЕРНО — данные теряются при перезапуске!
kind: Pod
spec:
  volumes:
  - name: db-data
    emptyDir: {}  # Данные базы данных будут потеряны!
```

Исправление:
```yaml
# Верно
volumes:
- name: db-data
  persistentVolumeClaim:
    claimName: db-pvc
```

### Ошибка 2: PVC для временных файлов
```yaml
# Нецелесообразно — PVC не нужен
volumes:
- name: build-cache
  persistentVolumeClaim:
    claimName: cache-pvc  # Излишне для временного кэша
```

Исправление:
```yaml
# Более эффективно
volumes:
- name: build-cache
  emptyDir:
    sizeLimit: "5Gi"
```

### Ошибка 3: Нет ограничения размера
```yaml
emptyDir: {}  # Может заполнить диск узла!
```

Исправление:
```yaml
emptyDir:
  sizeLimit: "1Gi"  # Предотвращает переполнение диска
```

---

## Матрица решений

| Требование | Используй emptyDir | Используй PVC |
|------------|-------------------|---------------|
| Должно пережить перезапуск pod | Нет | Да |
| Общее между pod | Нет | Да |
| Быстрое локальное хранилище | Да | Нет |
| Временные данные | Да | Нет |
| Хранилище базы данных | Нет | Да |
| Артефакты сборки | Да | Нет |
| Пользовательские загрузки | Нет | Да |
| Кэш (можно пересоздать) | Да | Нет |
| Логи (нужно хранить) | Нет | Да |

---

## Лучшие практики

1. **Используй emptyDir для временного:**
   ```yaml
   emptyDir:
     sizeLimit: "1Gi"  # Всегда устанавливай ограничение!
   ```

2. **Используй PVC для постоянного:**
   ```yaml
   persistentVolumeClaim:
     claimName: my-data
   ```

3. **emptyDir с medium: Memory:**
   ```yaml
   emptyDir:
     medium: Memory  # tmpfs, очень быстро
     sizeLimit: "128Mi"
   ```

4. **Документируй тип хранилища:**
   ```yaml
   metadata:
     annotations:
       storage-type: "ephemeral-emptydir"
       reason: "build cache, can be lost"
   ```

---

## Главное

1. **emptyDir = временный** — данные привязаны к жизненному циклу pod
2. **PVC = постоянный** — данные независимы от pod
3. **Выбирай исходя из требований** — могут ли данные быть потеряны?
4. **Устанавливай ограничения размера на emptyDir** — предотвращай заполнение диска узла
5. **Используй правильный инструмент** — не расходуй ресурсы зря

---

## World 4 завершён!

Ты освоил все концепции хранилища:
- PV/PVC — binding и конфигурация
- Пути монтирования volume
- Access modes (RWO, RWX, ROX)
- volumeClaimTemplates в StatefulSet
- StorageClass и dynamic provisioning
- ConfigMaps и Secrets
- Права доступа к volume и fsGroup
- Reclaim policies
- emptyDir vs persistent storage

**Заработано XP: 2600**

---

**Поздравляем!** Ты теперь эксперт по хранилищу в Kubernetes!
