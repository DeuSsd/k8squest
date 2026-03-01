# Разбор уровня 33: Access Modes в PV/PVC

**Поздравляем!** Ты успешно исправил конфигурацию access mode! Понимание access modes критически важно для сценариев с общим хранилищем.

---

## Что ты починил

**Проблема:**
```yaml
# PersistentVolume & PersistentVolumeClaim
accessModes:
  - ReadWriteOnce  # Только один узел может монтировать за раз!
```

**Решение:**
```yaml
# PersistentVolume & PersistentVolumeClaim
accessModes:
  - ReadWriteMany  # Несколько узлов могут монтировать одновременно
```

### Об этом уровне

**Важный контекст:** Этот уровень работает на Kind (однонодовый кластер), поэтому даже с ReadWriteOnce все 3 pod успешно запускаются, так как они все на одном узле.

**В реальном multi-node production кластере:**
- ReadWriteOnce с 3 репликами вызвал бы ошибки монтирования у pod на разных узлах
- Только pod на первом узле запустились бы; остальные были бы в Pending с ошибками attach

**Этот уровень учит ДВУМ важным концепциям:**
1. **Выбор access mode** — когда использовать RWO vs RWX
2. **Иммутабельность PVC** — изменение accessModes требует удаления и пересоздания PVC!

---

## Access Modes: понимание

### Три access mode

| Режим | Короткая запись | Описание | Сценарий использования |
|-------|-----------------|----------|------------------------|
| **ReadWriteOnce** | RWO | Один узел, чтение/запись | Один pod или pod на одном узле |
| **ReadOnlyMany** | ROX | Много узлов, только чтение | Распределение статического контента |
| **ReadWriteMany** | RWX | Много узлов, чтение/запись | Общее хранилище между pod |

### Критично: узел vs pod

**ReadWriteOnce** = один УЗЕЛ, а не один pod!

```
Распространённое заблуждение:
"ReadWriteOnce означает, что только один pod может его использовать"

Реальность:
"ReadWriteOnce позволяет read-write доступ с одного узла за раз,
 но несколько pod на этом узле могут его разделять"
```

**Примеры сценариев:**

```yaml
# Сценарий 1: Несколько pod на ОДНОМ узле (ReadWriteOnce работает)
Node1: [Pod-A] [Pod-B] [Pod-C]  # Все могут монтировать RWO volume
Node2: [Pod-D]                   # НЕ может монтировать тот же RWO volume

# Сценарий 2: Pod на РАЗНЫХ узлах (нужен ReadWriteMany)
Node1: [Pod-A]  # Может монтировать RWX volume
Node2: [Pod-B]  # Может монтировать тот же RWX volume
Node3: [Pod-C]  # Может монтировать тот же RWX volume
```

---

## Когда использовать каждый режим

### Используй ReadWriteOnce (RWO) когда:

1. **Single-instance приложения**
   ```yaml
   # Базы данных, приложения с одной репликой
   replicas: 1
   accessModes:
     - ReadWriteOnce
   ```

2. **StatefulSets** (каждый pod получает собственный PVC)
   ```yaml
   # Каждый pod имеет выделенное хранилище
   volumeClaimTemplates:
   - metadata:
       name: data
     spec:
       accessModes: [ReadWriteOnce]
   ```

3. **Гарантированная node affinity**
   ```yaml
   # Все pod назначены на один узел
   affinity:
     podAffinity:
       requiredDuringSchedulingIgnoredDuringExecution:
       - labelSelector: ...
         topologyKey: kubernetes.io/hostname
   ```

### Используй ReadWriteMany (RWX) когда:

1. **Общий веб-контент**
   ```yaml
   # Несколько веб-серверов отдают одинаковый контент
   kind: Deployment
   replicas: 5
   volumeMounts:
   - name: web-content
     mountPath: /usr/share/nginx/html
   ```

2. **Распределённая обработка**
   ```yaml
   # Несколько workers читают одни данные
   kind: Job
   parallelism: 10
   volumeMounts:
   - name: input-data
     mountPath: /data
     readOnly: true
   ```

3. **Общая конфигурация**
   ```yaml
   # Несколько приложений читают общий конфиг
   kind: Deployment
   replicas: 3
   volumeMounts:
   - name: shared-config
     mountPath: /etc/config
   ```

### Используй ReadOnlyMany (ROX) когда:

1. **Распределение статических ресурсов**
   ```yaml
   # Распространение изображений, CSS, JS файлов
   accessModes:
     - ReadOnlyMany
   # Предотвращает случайные изменения
   ```

2. **Общие справочные данные**
   ```yaml
   # ML-модели, справочные таблицы
   volumeMounts:
   - name: ml-models
     mountPath: /models
     readOnly: true
   ```

---

## Поддержка storage-провайдерами

Не все типы хранилищ поддерживают все access modes!

### Важное примечание об этом уровне

**В этой симуляции:**
- Мы используем `hostPath` с `ReadWriteMany` для учебных целей
- Это работает в Kind (однонодовый кластер), где все pod попадают на один узел
- `hostPath` *представляет* сетевое хранилище (например, NFS/EFS)

**В production:**
- `hostPath` — **локальное хранилище узла** и **не** поддерживает настоящий ReadWriteMany
- Для реального RWX нужно сетевое хранилище (NFS, EFS, CephFS и т.д.)
- Этот уровень учит *концепции* access modes в сценарии с несколькими pod

**Почему это важно:**
```yaml
# В multi-node production кластере с hostPath:
accessModes: [ReadWriteMany]  # Kubernetes принимает это...
hostPath:                      # Но hostPath — локальный!
  path: /data
# Результат: pod на разных узлах не могут получить доступ к одним данным

# В production для настоящего RWX:
accessModes: [ReadWriteMany]
nfs:                          # Используй сетевое хранилище
  server: nfs.example.com
  path: /shared
# Результат: все pod действительно разделяют данные
```

### Облачные провайдеры:

**AWS EBS**
- ReadWriteOnce: да
- ReadWriteMany: нет
- ReadOnlyMany: да

**AWS EFS**
- ReadWriteOnce: да
- ReadWriteMany: да
- ReadOnlyMany: да

**Google Persistent Disk**
- ReadWriteOnce: да
- ReadWriteMany: нет (кроме ROX)
- ReadOnlyMany: да

**Google Filestore**
- ReadWriteOnce: да
- ReadWriteMany: да
- ReadOnlyMany: да

**Azure Disk**
- ReadWriteOnce: да
- ReadWriteMany: нет
- ReadOnlyMany: да

**Azure Files**
- ReadWriteOnce: да
- ReadWriteMany: да
- ReadOnlyMany: да

### On-premise хранилище:

**NFS**
- ReadWriteOnce / ReadWriteMany / ReadOnlyMany: все да

**hostPath** (ТОЛЬКО ЛОКАЛЬНЫЙ УЗЕЛ)
- ReadWriteOnce: да (один узел)
- ReadWriteMany: нет (не сетевое хранилище!)
- ReadOnlyMany: да (один узел)

**iSCSI**
- ReadWriteOnce: да
- ReadWriteMany: нет
- ReadOnlyMany: да

**Ceph RBD**
- ReadWriteOnce: да
- ReadWriteMany: нет
- ReadOnlyMany: да

**CephFS**
- ReadWriteOnce / ReadWriteMany / ReadOnlyMany: все да

**GlusterFS**
- ReadWriteOnce / ReadWriteMany / ReadOnlyMany: все да

---

## Типичные ошибки с access mode

### Ошибка 1: Предположение, что все хранилища поддерживают RWX

```yaml
# Использование облачного блочного хранилища
storageClassName: gp2  # AWS EBS
accessModes:
  - ReadWriteMany  # EBS не поддерживает RWX!

# Результат: PVC зависнет в Pending
```

**Исправление:** используй подходящий storage class
```yaml
storageClassName: efs-sc  # AWS EFS
accessModes:
  - ReadWriteMany  # EFS поддерживает RWX
```

### Ошибка 2: Несоответствие access mode PV и PVC

```yaml
# PersistentVolume
accessModes:
  - ReadWriteOnce

# PersistentVolumeClaim
accessModes:
  - ReadWriteMany  # Не совпадает с PV!

# Результат: PVC не привяжется к PV
```

**Исправление:** сделай access modes одинаковыми

### Ошибка 3: RWO для Deployment с несколькими репликами

```yaml
kind: Deployment
replicas: 5  # Pod, скорее всего, распределятся по узлам

volumes:
- persistentVolumeClaim:
    claimName: my-pvc  # accessMode: ReadWriteOnce

# Результат: только pod на первом узле запустятся, остальные зависнут
```

**Исправление:** используй ReadWriteMany или уменьши до одной реплики

### Ошибка 4: Не проверил возможности StorageClass

```yaml
# Создан кастомный StorageClass
kind: StorageClass
provisioner: kubernetes.io/aws-ebs  # EBS = блочное хранилище

# Пользователь пытается использовать
accessModes:
  - ReadWriteMany  # EBS не умеет!
```

**Исправление:** проверяй возможности backend-хранилища

---

## Ключевой урок: Иммутабельность PVC

**Ты обнаружил это на уровне:** большинство полей PVC нельзя изменить после создания!

### Что нельзя изменить

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
spec:
  accessModes:           # НЕИЗМЕНЯЕМО
    - ReadWriteOnce
  storageClassName: gp2  # НЕИЗМЕНЯЕМО
  volumeName: pv-123     # НЕИЗМЕНЯЕМО

  resources:
    requests:
      storage: 10Gi      # Можно увеличить (если StorageClass разрешает)
```

### Ошибка, которую ты увидел

Когда ты попытался применить решение без удаления:

```bash
$ kubectl apply -f solution.yaml
The PersistentVolumeClaim "shared-pvc" is invalid:
spec: Forbidden: spec is immutable after creation except
resources.requests and volumeAttributesClassName for bound claims
```

### Почему существует это ограничение

1. **Хранилище уже подготовлено** — PV создан и привязан
2. **Согласованность данных** — изменение access mode может вызвать повреждение данных
3. **Ограничения облачных провайдеров** — нельзя изменить underlying хранилище
4. **Идентичность volume** — привязанный PV не может изменить свои характеристики

### Исправление: удали и пересоздай

```bash
# Шаг 1: удали ресурсы (порядок важен!)
kubectl delete deployment web-servers -n k8squest
kubectl delete pvc shared-pvc -n k8squest
kubectl delete pv shared-storage

# Шаг 2: примени исправленную конфигурацию
kubectl apply -f solution.yaml

# Шаг 3: проверь
kubectl get pvc -n k8squest
kubectl get pods -n k8squest
```

### Предупреждение для production

В production **удаление PVC может удалить твои данные!**

```yaml
# Сначала проверь reclaim policy!
persistentVolumeReclaimPolicy: Delete   # PV удаляется при удалении PVC
persistentVolumeReclaimPolicy: Retain   # PV сохраняется, данные в безопасности
```

**Безопасный рабочий процесс для production:**
1. Сначала сделай резервную копию данных
2. Убедись, что reclaim policy PV — `Retain`
3. Удали PVC (PV остаётся с данными)
4. Создай новый PVC с правильным access mode
5. Вручную привяжи к существующему PV (если нужно)
6. Восстанови deployment

### Что МОЖНО изменить: расширение volume

```yaml
# Оригинальный PVC
resources:
  requests:
    storage: 10Gi

# Можно увеличить (если StorageClass allowVolumeExpansion: true)
resources:
  requests:
    storage: 20Gi

# Это работает! (kubectl apply)
# PVC расширяется автоматически
```

---

## Реальные паттерны

### Паттерн 1: Раздельное хранилище для разных нужд

```yaml
# StatefulSet с per-pod RWO + общий RWX
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: web-app
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: app
        volumeMounts:
        - name: private-data     # Каждый pod получает своё хранилище
          mountPath: /data
        - name: shared-assets    # Все pod разделяют это
          mountPath: /assets
      volumes:
      - name: shared-assets
        persistentVolumeClaim:
          claimName: shared-pvc  # RWX
  volumeClaimTemplates:           # RWO для каждого pod
  - metadata:
      name: private-data
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests:
          storage: 10Gi
```

### Паттерн 2: Read-Write лидер, Read-Only последователи

```yaml
# Leader pod (чтение/запись)
apiVersion: v1
kind: Pod
metadata:
  name: leader
spec:
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: data-pvc
      readOnly: false  # Может писать

---
# Follower pods (только чтение)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: followers
spec:
  replicas: 5
  template:
    spec:
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: data-pvc
          readOnly: true  # Только чтение
```

---

## Реальная история: Крах e-commerce на $1,2 млн

### Инцидент: Чёрная Пятница 2025

**Компания:** Платформа онлайн-ретейла
**Дата:** Чёрная Пятница 2025
**Ущерб:** 4 часа простоя в пик продаж, $1,2 млн потерянного дохода

### Что произошло

Команда инфраструктуры мигрировала с on-premise на AWS:

```yaml
# On-premise (работало)
storageClassName: nfs-storage
accessModes:
  - ReadWriteMany
# NFS поддерживает RWX

# AWS миграция (не работает)
storageClassName: gp2  # EBS volumes
accessModes:
  - ReadWriteMany  # EBS не поддерживает это!
# PVCs зависли в Pending
```

### Хронология

**00:00** — Миграция Чёрной Пятницы начата (трафик уже высокий)
**00:15** — Deployment обновлён, PVCs подготовлены
**00:16** — Все PVC зависли в Pending
**00:17** — Все pod веб-серверов зависли в ContainerCreating
**00:20** — Сайт полностью недоступен, миллионы покупателей затронуты
**01:00** — Начат аварийный откат
**01:30** — Откат не удался (старые PVC удалены)
**02:00** — Быстрое исправление: изменён на ReadWriteOnce, уменьшено до 1 реплики
**02:30** — Сайт восстановлен с резко ограниченной мощностью
**04:00** — EFS deployment завершён, полная мощность восстановлена

### Первопричины

1. **Недостаточное тестирование:** миграция не тестировалась с production-конфигом
2. **Неверное предположение:** "всё хранилище в облаке одинаково"
3. **Нет валидации:** не проверяли, поддерживает ли storage class RWX
4. **Плохой тайминг:** крупные изменения в пик трафика
5. **Нет плана отката:** не смогли быстро вернуться к рабочему состоянию

### Исправление

```yaml
# Немедленное исправление
storageClassName: gp2
accessModes:
  - ReadWriteOnce  # EBS поддерживает это
replicas: 1        # Только один pod может работать

# Правильное исправление (развёрнуто через 4 часа)
storageClassName: efs-sc  # AWS EFS
accessModes:
  - ReadWriteMany  # EFS поддерживает это
replicas: 20       # Масштаб для Чёрной Пятницы
```

### Уроки

1. **Знай своё backend-хранилище:** разные типы имеют разные возможности
2. **Тестируй перед production:** особенно в критические периоды
3. **Валидируй конфигурации:** проверяй, поддерживает ли storage class нужные access modes
4. **Имей план отката:** тестируй процедуры отката заранее
5. **Мониторь статус PVC:** алерт при зависании в Pending
6. **Документируй зависимости:** делай требования к хранилищу явными

---

## Лучшие практики

### 1. Документируй требования к access mode

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: my-pvc
  annotations:
    description: "Требуется RWX для multi-pod deployment"
    storage-requirements: "Сетевая файловая система (NFS, EFS или CephFS)"
spec:
  accessModes:
    - ReadWriteMany
```

### 2. Валидируй возможности StorageClass

```bash
# Проверь доступные storage classes
kubectl get storageclass -o custom-columns=\
NAME:.metadata.name,\
PROVISIONER:.provisioner,\
VOLUME-BINDING:.volumeBindingMode

# Тестируй перед production
kubectl apply -f test-pvc.yaml
kubectl describe pvc test-pvc
# Ищи ошибки access mode
```

### 3. Мониторь состояние PVC

```yaml
# Алерт на PVC в Pending
apiVersion: v1
kind: Alert
metadata:
  name: pvc-pending
spec:
  expr: |
    kube_persistentvolumeclaim_status_phase{phase="Pending"} > 0
  for: 5m
  annotations:
    summary: "PVC завис в состоянии Pending"
    description: "Проверь, поддерживает ли storage class запрошенный access mode"
```

### 4. Выбирай правильный StorageClass

```yaml
# Для single-pod приложений (дешевле, лучше производительность)
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-rwo
  annotations:
    description: "Высокопроизводительное блочное хранилище (только RWO)"
provisioner: kubernetes.io/aws-ebs
parameters:
  type: io2
---
# Для multi-pod приложений (дороже, сетевое)
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: shared-rwx
  annotations:
    description: "Общая сетевая файловая система (поддерживает RWX)"
provisioner: efs.csi.aws.com
```

---

## Главное

1. **Access modes — это про УЗЛЫ, а не pod** — RWO = один узел, RWX = много узлов
2. **Не всё хранилище поддерживает все режимы** — проверяй возможности backend
3. **PV и PVC должны совпадать** — access modes должны быть совместимы
4. **Выбирай исходя из потребностей** — RWO для single-pod, RWX для общего доступа
5. **Тестируй перед production** — особенно при смене системы хранения
6. **Мониторь статус PVC** — алерт на состояние Pending
7. **Документируй требования** — делай потребности в access mode явными
8. **Знай своего облачного провайдера** — разные сервисы имеют разные возможности

---

## Следующие шаги

Теперь, когда ты понимаешь access modes, тебя ждут:

- **Уровень 34:** volumeClaimTemplates в StatefulSet (per-pod хранилище)
- **Уровень 35:** Конфигурация StorageClass и dynamic provisioning
- **Уровень 36:** Volumes с ConfigMap и управление ключами

---

**Отличная работа!** Ты освоил access modes в PV/PVC. Помни: выбирай правильный access mode для нужд твоего приложения!
