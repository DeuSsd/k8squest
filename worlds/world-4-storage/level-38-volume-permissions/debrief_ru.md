# Разбор уровня 38: Права доступа к volume и fsGroup

**Поздравляем!** Ты освоил права доступа к volume — это критически важно для безопасного доступа контейнеров к файлам!

---

## Что ты починил

**Проблема:**
```yaml
spec:
  containers:
  - securityContext:
      runAsUser: 1000  # Запускается от пользователя 1000
  # Нет fsGroup! Volume принадлежит root
```
Результат: отказ в доступе при записи в volume

**Решение:**
```yaml
spec:
  securityContext:  # Уровень pod
    fsGroup: 1000
  containers:
  - securityContext:
      runAsUser: 1000
      runAsGroup: 1000
```
Результат: группа-владелец volume изменена на 1000, доступ для записи предоставлен

---

## Понимание прав доступа к volume

### Проблема с правами

**Поведение по умолчанию:**
- Volume создаётся с владельцем root (0:0)
- Контейнер запускается от непривилегированного пользователя (например, 1000)
- Пользователь 1000 не может писать в каталог, принадлежащий root

**Без fsGroup:**
```bash
drwxr-xr-x  2 root root  /data  # Только root может писать
# Пользователь 1000 получает: Permission denied
```

**С fsGroup: 1000:**
```bash
drwxrwsr-x  2 root 1000  /data  # Группа 1000 может писать!
# Пользователь 1000 (в группе 1000) может писать
```

### Уровни security context

**Уровень контейнера (для каждого контейнера):**
```yaml
containers:
- securityContext:
    runAsUser: 1000      # Запускать от этого пользователя
    runAsGroup: 1000     # Запускать от этой группы
    readOnlyRootFilesystem: true
```

**Уровень pod (влияет на все контейнеры + volumes):**
```yaml
spec:
  securityContext:
    fsGroup: 1000        # Изменить группу-владельца volume
    runAsNonRoot: true   # Принудительный запуск не от root
    fsGroupChangePolicy: "OnRootMismatch"
```

---

## Типичные ошибки

### Ошибка 1: fsGroup в неправильном месте
```yaml
containers:
- securityContext:
    fsGroup: 1000  # Неверно! Должно быть на уровне pod
```

Исправление:
```yaml
spec:
  securityContext:  # Уровень pod
    fsGroup: 1000
```

### Ошибка 2: Несоответствие пользователя и группы
```yaml
spec:
  securityContext:
    fsGroup: 2000
  containers:
  - securityContext:
      runAsUser: 1000
      runAsGroup: 1000  # Не совпадает с fsGroup!
```

### Ошибка 3: Пользователь root с fsGroup
```yaml
spec:
  securityContext:
    fsGroup: 1000  # Игнорируется! Root и так имеет полный доступ
  containers:
  - securityContext:
      runAsUser: 0  # Запуск от root
```

---

## Лучшие практики

1. **Всегда устанавливай fsGroup для контейнеров не от root:**
   ```yaml
   securityContext:
     fsGroup: 1000
     runAsNonRoot: true
   ```

2. **Согласовывай fsGroup с runAsGroup:**
   ```yaml
   spec:
     securityContext:
       fsGroup: 1000
     containers:
     - securityContext:
         runAsUser: 1000
         runAsGroup: 1000
   ```

3. **Используй fsGroupChangePolicy:**
   ```yaml
   securityContext:
     fsGroup: 1000
     fsGroupChangePolicy: "OnRootMismatch"
     # Меняет владельца только при необходимости (быстрее)
   ```

4. **Документируй требуемые права:**
   ```yaml
   metadata:
     annotations:
       securityContext: "runAsUser=1000, fsGroup=1000"
   ```

---

## Главное

1. **fsGroup изменяет группу-владельца volume** — открывает доступ для записи
2. **Устанавливать на уровне pod** — не на уровне контейнера
3. **Согласовывать с runAsGroup** — для согласованности
4. **Обязательно для контейнеров не от root** — которым нужна запись в volumes
5. **Проверять через ls -la** — убеждаться в правах доступа в pod

---

**Отличная работа!** Ты понимаешь права доступа к volume!
