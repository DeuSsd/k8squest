# Разбор уровня 31: PersistentVolumes и PersistentVolumeClaims

**Поздравляем!** Ты освоил фундаментальную концепцию persistent storage в Kubernetes: отношение между PersistentVolume (PV) и PersistentVolumeClaim (PVC). Понимание процесса binding критически важно для запуска stateful-приложений, которые должны переживать перезапуски pod.

---

## Что ты только что починил

### Проблема
Твой PersistentVolumeClaim завис в состоянии Pending, не давая pod запуститься:
- **PVC так и не привязался** к PersistentVolume
- **Pod завис в ContainerCreating**, ожидая volume
- **Приложение не может стартовать** без persistent storage
- **Данные не сохраняются** при перезапусках pod

### Первопричина
```yaml
# СЛОМАНО: PV не соответствует требованиям PVC
apiVersion: v1
kind: PersistentVolume
metadata:
  name: app-storage
spec:
  capacity:
    storage: 1Gi              # Слишком мало! PVC нужно 5Gi
  storageClassName: standard  # Неверно! PVC нужен "fast"

---
apiVersion: v1
kind: PersistentVolumeClaim
spec:
  storageClassName: fast      # Нужен класс "fast"
  resources:
    requests:
      storage: 5Gi            # Нужно 5Gi ёмкости
```

**Почему binding не происходит:**
1. PVC запрашивает 5Gi хранилища со StorageClass "fast"
2. PV предоставляет только 1Gi со StorageClass "standard"
3. **Несоответствие ёмкости**: 1Gi < 5Gi (слишком мало)
4. **Несоответствие StorageClass**: "standard" ≠ "fast"
5. Kubernetes не может найти PV, удовлетворяющий ВСЕМ требованиям
6. PVC остаётся в Pending бессрочно
7. Pod не может запуститься, потому что volume недоступен

### Решение
```yaml
# ИСПРАВЛЕНО: PV теперь соответствует требованиям PVC
apiVersion: v1
kind: PersistentVolume
metadata:
  name: app-storage
spec:
  capacity:
    storage: 5Gi         # Соответствует запросу PVC
  storageClassName: fast # Соответствует storage class PVC
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  hostPath:
    path: /tmp/k8squest-data
```

**Как теперь работает binding:**
1. PVC запрашивает 5Gi со StorageClass "fast"
2. PV предоставляет 5Gi со StorageClass "fast"
3. **Идеальное совпадение!** Все требования удовлетворены
4. Kubernetes автоматически привязывает PVC к PV
5. Статус обоих — PVC и PV — меняется на "Bound"
6. Pod теперь может смонтировать volume и запуститься
7. У приложения есть persistent storage

---

## Глубокое погружение: PersistentVolumes и Claims

### Что такое PersistentVolumes?

**PersistentVolume (PV)** — это выделенный в кластере кусок хранилища, подготовленный администратором или динамически с помощью Storage Classes.

**Аналогия:** Парковочное место в паркинге
- Заранее выделенное пространство
- Имеет конкретные характеристики (размер, тип, расположение)
- Существует независимо от того, кто им пользуется
- Может быть повторно использовано после ухода первого пользователя

**Ключевые характеристики:**
- Ресурс уровня кластера (не привязан к namespace)
- Представляет реальное хранилище (NFS, iSCSI, облачные диски и т.д.)
- Имеет жизненный цикл, независимый от pod
- Может быть подготовлен статически (вручную) или динамически (автоматически)

### Что такое PersistentVolumeClaims?

**PersistentVolumeClaim (PVC)** — это запрос на хранилище от пользователя или pod.

**Аналогия:** Бронирование парковочного места
- Пользователь указывает конкретные требования (размер, характеристики)
- Привязывается к подходящему парковочному месту
- Резервирует его эксклюзивно
- Может использоваться pod в том же namespace

**Ключевые характеристики:**
- Ресурс уровня namespace
- Запрашивает хранилище с конкретными требованиями
- Привязывается ровно к одному PV
- Используется pod для монтирования хранилища

### Отношение PV/PVC

```
+----------------------------------------------------------+
|                    ПРОЦЕСС BINDING                        |
+----------------------------------------------------------+

Шаг 1: Администратор создаёт PV (или StorageClass делает это автоматически)
+----------------------+
| PersistentVolume     |
| |- Ёмкость: 10Gi    |
| |- Класс: fast       |
| |- Access: RWO       |
| +- Статус: Available |
+----------------------+

Шаг 2: Пользователь создаёт PVC с требованиями
+----------------------+
| PersistentVolumeClaim|
| |- Запрос: 5Gi       |
| |- Класс: fast       |
| |- Access: RWO       |
| +- Статус: Pending   |
+----------------------+

Шаг 3: Kubernetes сопоставляет PVC с PV
         (проверяет: ёмкость, класс, access mode, selectors)
         -> Совпадение найдено!

Шаг 4: Binding происходит
+----------------------+     +----------------------+
| PersistentVolume     |<--->| PersistentVolumeClaim|
| |- Ёмкость: 10Gi    |Bound| |- Запрос: 5Gi       |
| |- Класс: fast       |     | |- Класс: fast       |
| |- Access: RWO       |     | |- Access: RWO       |
| +- Статус: Bound     |     | +- Статус: Bound     |
+----------------------+     +----------------------+

Шаг 5: Pod использует PVC
+----------------------+
| Pod                  |
| +- volumes:          |
|    +- pvc: my-claim  |--+
+----------------------+  |
                          |
                          v
              +----------------------+
              | PersistentVolumeClaim|
              | (привязан к PV)      |
              +----------------------+
                          |
                          v
              +----------------------+
              | PersistentVolume     |
              | (реальное хранилище) |
              +----------------------+
```

---

## Требования для binding

Для привязки PVC к PV **ВСЕ** следующие условия должны выполняться:

### 1. Ёмкость

**Правило:** Ёмкость PV должна быть **больше или равна** запросу PVC

```yaml
# ДОПУСТИМО: PV больше запроса PVC
PV:  capacity.storage: 10Gi
PVC: requests.storage: 5Gi
Результат: привязывается (10Gi >= 5Gi)

# НЕДОПУСТИМО: PV меньше запроса PVC
PV:  capacity.storage: 5Gi
PVC: requests.storage: 10Gi
Результат: не привязывается (5Gi < 10Gi)
```

**Примечание:** PVC получает весь PV, даже если PV больше
- PVC запрашивает 5Gi, у PV 10Gi -> PVC получает все 10Gi

### 2. Имя StorageClass

**Правило:** Должны совпадать **точно** (с учётом регистра)

```yaml
# ДОПУСТИМО: точное совпадение
PV:  storageClassName: fast
PVC: storageClassName: fast
Результат: привязывается

# НЕДОПУСТИМО: регистр не совпадает
PV:  storageClassName: fast
PVC: storageClassName: Fast
Результат: не привязывается (регистрозависимо!)

# НЕДОПУСТИМО: разные классы
PV:  storageClassName: standard
PVC: storageClassName: fast
Результат: не привязывается

# ОСОБЫЙ СЛУЧАЙ: пустой storage class
PV:  storageClassName: ""
PVC: storageClassName: ""
Результат: привязывается (оба явно пустые)
```

### 3. Access Modes

**Правило:** PV должен поддерживать **хотя бы один** из запрошенных PVC режимов

**Access Modes:**
- **ReadWriteOnce (RWO)**: volume может быть смонтирован с чтением/записью одним узлом
- **ReadOnlyMany (ROX)**: volume может быть смонтирован только для чтения несколькими узлами
- **ReadWriteMany (RWX)**: volume может быть смонтирован с чтением/записью несколькими узлами

```yaml
# ДОПУСТИМО: PV поддерживает режим PVC
PV:  accessModes: [ReadWriteOnce]
PVC: accessModes: [ReadWriteOnce]
Результат: привязывается

# ДОПУСТИМО: PV поддерживает один из режимов PVC
PV:  accessModes: [ReadWriteOnce, ReadWriteMany]
PVC: accessModes: [ReadWriteOnce]
Результат: привязывается (PV поддерживает RWO)

# НЕДОПУСТИМО: нет общих режимов
PV:  accessModes: [ReadOnlyMany]
PVC: accessModes: [ReadWriteOnce]
Результат: не привязывается
```

**Ограничения access mode по типу volume:**

| Тип Volume  | RWO | ROX | RWX |
|-------------|-----|-----|-----|
| AWS EBS     | +   | -   | -   |
| GCE PD      | +   | +   | -   |
| Azure Disk  | +   | -   | -   |
| NFS         | +   | +   | +   |
| HostPath    | +   | -   | -   |
| CephFS      | +   | +   | +   |

### 4. Label Selectors (опционально)

**Правило:** Если PVC указывает selector, лейблы PV должны совпадать

```yaml
# PVC с selector
apiVersion: v1
kind: PersistentVolumeClaim
spec:
  selector:
    matchLabels:
      environment: production
      tier: database

# ДОПУСТИМО: у PV есть совпадающие лейблы
apiVersion: v1
kind: PersistentVolume
metadata:
  labels:
    environment: production
    tier: database
Результат: привязывается (при выполнении остальных условий)

# НЕДОПУСТИМО: у PV нет нужных лейблов
apiVersion: v1
kind: PersistentVolume
metadata:
  labels:
    environment: staging  # Неверное значение
Результат: не привязывается
```

---

## Static vs Dynamic Provisioning

### Static Provisioning

**Процесс:**
1. Администратор вручную создаёт PersistentVolume
2. Пользователь создаёт PersistentVolumeClaim
3. Kubernetes автоматически их связывает

**Пример:**
```yaml
# Администратор создаёт PV
apiVersion: v1
kind: PersistentVolume
metadata:
  name: pv-manual
spec:
  capacity:
    storage: 10Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  hostPath:
    path: /mnt/data

---
# Пользователь создаёт PVC
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc-manual
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
# Автоматически привязывается к pv-manual
```

**Плюсы:**
- Полный контроль над хранилищем
- Можно заранее подготовить конкретное хранилище
- Хорошо для on-premises окружений

**Минусы:**
- Ручная работа для каждого PV
- Плохо масштабируется
- Администратор должен управлять жизненным циклом PV

### Dynamic Provisioning

**Процесс:**
1. Администратор создаёт StorageClass с provisioner
2. Пользователь создаёт PVC, ссылающийся на StorageClass
3. Provisioner автоматически создаёт PV
4. PVC привязывается к новому PV

**Пример:**
```yaml
# Администратор создаёт StorageClass
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd
provisioner: kubernetes.io/aws-ebs
parameters:
  type: gp3
  iopsPerGB: "10"

---
# Пользователь создаёт PVC
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc-dynamic
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd  # Ссылается на StorageClass
  resources:
    requests:
      storage: 10Gi

# Provisioner автоматически создаёт PV с 10Gi AWS EBS gp3!
```

**Плюсы:**
- Автоматическое создание PV
- Легко масштабируется
- Без ручной работы администратора
- Стандарт в облачных окружениях

**Минусы:**
- Требует плагин provisioner
- Меньше контроля над деталями хранилища
- Может создавать облачные расходы

**Распространённые Provisioners:**
- `kubernetes.io/aws-ebs` — AWS Elastic Block Store
- `kubernetes.io/gce-pd` — Google Compute Engine Persistent Disk
- `kubernetes.io/azure-disk` — Azure Disk
- `kubernetes.io/cinder` — OpenStack Cinder
- `k8s.io/minikube-hostpath` — Minikube (для разработки)

---

## Реальная история: Провал миграции БД за $2,8 млн

**Компания:** FinTech Solutions Inc. (процессинг платежей)
**Дата:** Март 2024
**Длительность:** 14 часов простоя
**Ущерб:** $2,8 млн потерянного дохода + регуляторные штрафы

### Ситуация
FinTech мигрировал PostgreSQL-базу в Kubernetes:
- **Критическая база платежей** (100 000 транзакций в час)
- **500 ГБ финансовых данных**
- **Нулевая толерантность к потере данных** (требования регулятора)
- **Миграция запланирована на воскресную ночь** (низкий трафик)

### Архитектура (попытка)

```yaml
# СЛОМАНО: конфигурация junior-инженера
apiVersion: v1
kind: PersistentVolume
metadata:
  name: postgres-pv
spec:
  capacity:
    storage: 100Gi  # Должно быть минимум 500Gi!
  accessModes:
    - ReadWriteOnce
  storageClassName: standard  # Должен быть "fast-ssd"!
  persistentVolumeReclaimPolicy: Delete  # ОПАСНО!
  hostPath:
    path: /mnt/postgres-data

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-claim
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd  # Нужна производительность SSD
  resources:
    requests:
      storage: 500Gi  # Полный размер базы
```

**Критические ошибки:**
1. Ёмкость PV слишком мала (100Gi вместо 500Gi)
2. Несоответствие StorageClass ("standard" vs "fast-ssd")
3. Опасная reclaim policy (Delete вместо Retain)

### Хронология инцидента

**Воскресенье, 23:00 — Миграция начата**
- Команда деплоит PostgreSQL StatefulSet
- PVC создан с запросом 500Gi
- **PVC завис в Pending!** (нет подходящего PV)

**23:15 — Первое расследование**
```bash
$ kubectl get pvc postgres-claim
NAME             STATUS    VOLUME   CAPACITY   ACCESS MODES
postgres-claim   Pending                       RWO
```

Инженер проверяет PV:
```bash
$ kubectl get pv postgres-pv
NAME          CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS      CLAIM
postgres-pv   100Gi      RWO            Delete           Available
```

**Проблема найдена:** 100Gi < 500Gi!

**23:20 — Первая попытка исправить**
```bash
# Попытка обновить ёмкость PV
$ kubectl edit pv postgres-pv
# Изменено: storage: 100Gi -> storage: 500Gi

# ОШИБКА: capacity неизменяем!
```

**Нельзя редактировать ёмкость PV после создания!**

**23:25 — Удаление и пересоздание PV**
```bash
kubectl delete pv postgres-pv
kubectl apply -f postgres-pv-fixed.yaml
```

Но забыли исправить StorageClass! Всё ещё "standard" вместо "fast-ssd".

**23:30 — PVC всё ещё в Pending**
```bash
$ kubectl get pvc postgres-claim
NAME             STATUS    VOLUME   CAPACITY   ACCESS MODES
postgres-claim   Pending                       RWO
```

В описании PVC:
```
Events:
  Type     Reason              Message
  Warning  ProvisioningFailed  storageclass "fast-ssd" not found
```

**23:40 — Создание StorageClass**
Старший инженер создаёт недостающий StorageClass:
```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd
provisioner: kubernetes.io/no-provisioner
volumeBindingMode: WaitForFirstConsumer
```

**23:45 — Обновление StorageClass в PV**
```bash
kubectl delete pv postgres-pv
kubectl apply -f postgres-pv-correct.yaml
```

**23:50 — УСПЕХ! PVC привязался**
```bash
$ kubectl get pvc postgres-claim
NAME             STATUS   VOLUME        CAPACITY   ACCESS MODES
postgres-claim   Bound    postgres-pv   500Gi      RWO
```

**23:55 — Начало миграции данных**
- Начало копирования 500 ГБ базы
- Расчётное время: 4 часа

**Понедельник, 3:30 — Миграция на 90%**
- Скопировано 450 ГБ
- Осталось 50 ГБ
- Команда делает перерыв

**3:45 — Сетевой сбой**
- Краткий обрыв сети
- Pod перезапускается автоматически
- **Процесс миграции прерывается**

**3:50 — Попытка возобновить миграцию**
```bash
kubectl exec postgres-0 -- ls -lh /var/lib/postgresql/data
total 0
# ПУСТО! Данных нет!
```

**Все перенесённые данные исчезли!**

**3:55 — Расследование**
```bash
kubectl get pv postgres-pv
Error from server (NotFound): persistentvolumes "postgres-pv" not found

kubectl get pvc postgres-claim
Error from server (NotFound): persistentvolumeclaims "postgres-claim" not found
```

**И PV, и PVC удалены!**

**4:00 — Ужасающее открытие**

Инженер проверяет недавние события:
```bash
$ kubectl get events --all-namespaces --sort-by='.lastTimestamp'

3:45: Pod postgres-0 удалён (сбой во время сетевого сбоя)
3:45: PVC postgres-claim освобождён (нет pod, использующего его)
3:45: PV postgres-pv удалён (reclaimPolicy: Delete)  <- !
```

**Первопричина:** `persistentVolumeReclaimPolicy: Delete`

Когда pod упал:
1. Pod удалён автоматически (перезапуск)
2. PVC освобождён (нет pod, временно использующего его)
3. У PV был `reclaimPolicy: Delete`
4. Kubernetes **немедленно удалил PV со всеми данными!**
5. 450 ГБ перенесённых данных **безвозвратно потеряны**

**4:05 — ПАНИКА**
- 450 ГБ финансовых данных потеряны
- Нет резервной копии данных в процессе миграции
- Исходная БД уже выведена из эксплуатации
- **Полная потеря данных**

**4:15 — Аварийное восстановление из резервной копии**
- Восстановление из предыдущей ночной резервной копии
- Но резервная копия 28-часовой давности
- **Потеряны 28 часов транзакций**

**4:30 — Авральная работа**
- Обращение к платёжным процессорам за логами транзакций
- Ручное восстановление 28 часов данных
- Вызваны все инженеры
- Создан war room

**Понедельник, 9:00 — Начало рабочего дня**
- База данных всё ещё не работает
- Процессинг платежей отключён
- Клиенты не могут совершать платежи
- **$200К/час потерь дохода**

**14:00 — Частичное восстановление**
- Восстановлено 85% пропавших транзакций
- 15% данных всё ещё отсутствует
- База запущена с частичными данными

**Понедельник, 18:00 — Полное восстановление**
- Все данные о транзакциях восстановлены
- База полностью работает
- **14 часов общего простоя**

### Ущерб

**Финансовый:**
- **$2,8 млн потерянного дохода** (14 часов × $200К/час)
- **$500К регуляторных штрафов** (простой процессинга платежей)
- **$200К аварийного реагирования** (подрядчики, сверхурочные)
- **$150К компенсаций клиентам**
- **Итого: $3,65 млн**

**Операционный:**
- **14 часов полного простоя**
- **15 000 сорванных платёжных транзакций**
- **500 обращений в поддержку**
- **30 инженеров на аварийных сменах**

**Репутационный:**
- **Потеряно 3 крупных enterprise-клиента** ($800К ARR)
- **Расследование регулятора** финансового надзора
- **Освещение в прессе**
- **Акции упали на 12%**

### Анализ первопричин

**Непосредственные причины:**
1. **Несоответствие ёмкости PV** (100Gi vs 500Gi) — вызвало начальную задержку
2. **Несоответствие StorageClass** — затянуло проблемы с binding
3. **Опасная reclaim policy** (Delete) — вызвала потерю данных
4. **Нет резервного копирования во время миграции** — не было подстраховки

**Сопутствующие факторы:**
1. **Недостаточное тестирование:** никогда не тестировали привязку PVC на стейджинге
2. **Нехватка знаний:** junior-инженер не понимал требований к binding
3. **Плохие процессы:** нет проверки конфигурации storage
4. **Отсутствие защитных механизмов:** нет алертов на статус PVC Pending

### Что нужно было сделать

**Правильная конфигурация PV:**
```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: postgres-pv
spec:
  capacity:
    storage: 500Gi  # Точно соответствует требованию PVC
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain  # Никогда не используй Delete для БД!
  storageClassName: fast-ssd  # Совпадает с StorageClass PVC
  hostPath:
    path: /mnt/postgres-data
    type: DirectoryOrCreate
```

**Валидация перед миграцией:**
```bash
#!/bin/bash
# validate-storage.sh

echo "Validating PV/PVC configuration..."

# Проверка 1: PV существует
if ! kubectl get pv postgres-pv &>/dev/null; then
  echo "ERROR: PV postgres-pv not found"
  exit 1
fi

# Проверка 2: Ёмкости совпадают
PV_CAPACITY=$(kubectl get pv postgres-pv -o jsonpath='{.spec.capacity.storage}')
PVC_REQUEST=$(kubectl get pvc postgres-claim -n production -o jsonpath='{.spec.resources.requests.storage}')

if [ "$PV_CAPACITY" != "$PVC_REQUEST" ]; then
  echo "ERROR: Capacity mismatch! PV: $PV_CAPACITY, PVC: $PVC_REQUEST"
  exit 1
fi

# Проверка 3: StorageClass совпадает
PV_CLASS=$(kubectl get pv postgres-pv -o jsonpath='{.spec.storageClassName}')
PVC_CLASS=$(kubectl get pvc postgres-claim -n production -o jsonpath='{.spec.storageClassName}')

if [ "$PV_CLASS" != "$PVC_CLASS" ]; then
  echo "ERROR: StorageClass mismatch! PV: $PV_CLASS, PVC: $PVC_CLASS"
  exit 1
fi

# Проверка 4: Reclaim policy безопасна
RECLAIM=$(kubectl get pv postgres-pv -o jsonpath='{.spec.persistentVolumeReclaimPolicy}')

if [ "$RECLAIM" == "Delete" ]; then
  echo "ERROR: Dangerous reclaim policy 'Delete' for production database!"
  exit 1
fi

# Проверка 5: PVC привязан
PVC_STATUS=$(kubectl get pvc postgres-claim -n production -o jsonpath='{.status.phase}')

if [ "$PVC_STATUS" != "Bound" ]; then
  echo "ERROR: PVC not bound! Status: $PVC_STATUS"
  exit 1
fi

echo "All validation checks passed!"
```

**Безопасный процесс миграции:**
1. Создать и проверить PV/PVC (без pod)
2. Убедиться, что binding прошёл успешно
3. Протестировать монтирование тестовым pod
4. Начать миграцию при работающем источнике
5. Сохранять резервные копии на протяжении всей миграции
6. Проверить целостность данных перед переключением
7. Вывести источник из эксплуатации только после успеха

### Уроки

1. **Всегда используй Retain для production-данных**
   ```yaml
   persistentVolumeReclaimPolicy: Retain  # Никогда Delete!
   ```

2. **Проверяй соответствие PV/PVC перед миграцией**
   - Ёмкость должна быть достаточной
   - StorageClass должен совпадать точно
   - Access modes совместимы

3. **Тестируй binding до production**
   ```bash
   kubectl get pvc -w
   ```

4. **Храни резервные копии во время миграции**
   - Не удаляй источник до проверки миграции
   - Делай снапшоты на каждом этапе

5. **Автоматизируй валидацию**
   - Скрипт предварительных проверок
   - Алерт на статус PVC Pending
   - Принудительные политики (OPA)

6. **Используй dynamic provisioning в production**
   - Меньше ошибок, чем при ручном создании PV
   - Автоматическое соответствие ёмкости

---

## Лучшие практики

### 1. Используй подходящие reclaim policies

```yaml
# Промышленные базы данных
persistentVolumeReclaimPolicy: Retain  # Безопасно

# Разработка/тестирование
persistentVolumeReclaimPolicy: Delete  # Допустимо для некритичных данных

# Никогда для важных данных
persistentVolumeReclaimPolicy: Recycle  # Устарело, избегать
```

### 2. Предпочитай dynamic provisioning

```yaml
# Лучше: использовать StorageClass с dynamic provisioning
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: my-claim
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd  # Provisioner создаёт PV автоматически
  resources:
    requests:
      storage: 10Gi
```

### 3. Проверяй перед деплоем

```bash
kubectl describe pvc my-claim
# Ищи предупреждения о недоступных PV или несоответствиях
```

### 4. Мониторь статус PVC

```yaml
# Алерт если PVC в Pending более 5 минут
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: pvc-alerts
spec:
  groups:
  - name: storage
    rules:
    - alert: PVCPendingTooLong
      expr: kube_persistentvolumeclaim_status_phase{phase="Pending"} == 1
      for: 5m
      annotations:
        summary: "PVC {{ $labels.persistentvolumeclaim }} в Pending более 5 мин"
```

### 5. Используй лейблы для организации PV

```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: db-storage
  labels:
    environment: production
    tier: database
    department: engineering
spec:
  # ... specs
```

---

## Главное

### Запомни

1. **PVC запрашивает хранилище, PV его предоставляет** — как бронирование vs парковочное место
2. **Для binding должны совпасть ВСЕ критерии** — ёмкость, StorageClass, AccessModes
3. **PVC остаётся в Pending до нахождения совпадения** — не привяжется к несовместимому PV
4. **Используй Retain для production-данных** — политика Delete может привести к безвозвратной потере
5. **Dynamic provisioning предпочтительнее** — автоматически, масштабируется, меньше ошибок

### Итоговое сравнение PV/PVC

| PersistentVolume (PV) | PersistentVolumeClaim (PVC) |
|----------------------|---------------------------|
| Уровень кластера | Уровень namespace |
| Предоставляет хранилище | Запрашивает хранилище |
| Создаётся администратором | Создаётся пользователем |
| Статус: Available/Bound/Released | Статус: Pending/Bound/Lost |
| Аналогия: парковочное место | Аналогия: бронирование |

### Чеклист для устранения неполадок

Если PVC в Pending:
- [ ] Проверить наличие PV: `kubectl get pv`
- [ ] Сравнить спецификации PVC и PV рядом
- [ ] Проверить ёмкость: PV >= запроса PVC
- [ ] Проверить StorageClass: точное совпадение (с учётом регистра)
- [ ] Проверить access modes: хотя бы один общий
- [ ] Проверить статус PV: должен быть "Available" (не Bound)
- [ ] Проверить события PVC: `kubectl describe pvc <name>`

---

## Достижение разблокировано!

**Мастер подготовки хранилища** — теперь ты умеешь:
- Понимать отношение PV и PVC
- Настраивать совпадающие спецификации PV/PVC
- Отлаживать проблемы с binding PVC
- Выбирать подходящие reclaim policies
- Избегать катастрофы с БД на $2,8 млн

**Дальше:** Уровень 32 — Ошибки пути монтирования volume!

---

*"PersistentVolumeClaim — это обещание. PersistentVolume — его исполнение. Оба должны быть согласны с условиями."* — Kubernetes Storage Handbook

**Помни:** Для production-баз данных всегда используй `persistentVolumeReclaimPolicy: Retain`. От этого зависит судьба твоих данных!
