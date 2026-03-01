# Разбор уровня 35: Конфигурация StorageClass

**Поздравляем!** Ты освоил устранение неполадок StorageClass — основу dynamic provisioning хранилища в Kubernetes!

---

## Что ты починил

**Проблема:**
```yaml
spec:
  storageClassName: premium-ssd  # Не существует!
```
Результат: PVC завис в Pending навсегда

**Решение:**
```yaml
spec:
  storageClassName: standard  # Используем существующий StorageClass
```
Результат: PVC автоматически подготовлен и привязан

---

## Понимание StorageClass

### Что такое StorageClass?

StorageClass — это ресурс Kubernetes, описывающий разные "классы" хранилища:
- **Provisioner:** что создаёт хранилище (AWS EBS, GCE PD, NFS и т.д.)
- **Parameters:** конфигурация (тип диска, IOPS, шифрование и т.д.)
- **Reclaim Policy:** что происходит при удалении PVC
- **Volume Binding Mode:** когда подготавливать (Immediate или WaitForFirstConsumer)

### Static vs Dynamic Provisioning

**Static Provisioning (ручной):**
1. Администратор вручную создаёт PersistentVolume
2. Пользователь создаёт PVC
3. Kubernetes привязывает PVC к подходящему PV

**Dynamic Provisioning (автоматический):**
1. Пользователь создаёт PVC со storageClassName
2. Provisioner StorageClass автоматически создаёт PV
3. Kubernetes привязывает PVC к новому PV

---

## Примеры StorageClass

### AWS EBS (блочное хранилище)

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ebs
provisioner: kubernetes.io/aws-ebs
parameters:
  type: gp3
  iopsPerGB: "10"
  encrypted: "true"
reclaimPolicy: Delete
volumeBindingMode: WaitForFirstConsumer
```

### Google Cloud Persistent Disk

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-gce
provisioner: kubernetes.io/gce-pd
parameters:
  type: pd-ssd
  replication-type: regional-pd
```

### Azure Disk

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-azure
provisioner: kubernetes.io/azure-disk
parameters:
  storageaccounttype: Premium_LRS
  kind: Managed
```

### NFS (Network File System)

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: nfs-storage
provisioner: example.com/nfs
parameters:
  server: nfs-server.example.com
  path: /exported/path
  readOnly: "false"
```

---

## Типичные ошибки

### Ошибка 1: Несуществующий StorageClass

```yaml
# PVC
spec:
  storageClassName: super-fast  # Не существует!
```
Исправление: используй `kubectl get sc`, чтобы найти доступные классы

### Ошибка 2: Неверный provisioner для облака

```yaml
# На AWS, но с provisioner для GCE
kind: StorageClass
provisioner: kubernetes.io/gce-pd  # Неверное облако!
```
Исправление: соответствуй provisioner своей инфраструктуре

### Ошибка 3: Отсутствие дефолтного StorageClass

```yaml
# Нет дефолтного, PVC с пустым storageClassName не работают
```
Исправление: отметь один как дефолтный:
```yaml
metadata:
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"
```

---

## Реальный инцидент: Недостающий StorageClass

**Компания:** E-commerce платформа
**Ущерб:** 2 часа простоя, $400К потерянного дохода

**Что произошло:**
- Новый разработчик создал PVC с `storageClassName: fast-storage`
- StorageClass не существовал
- Deployment завис, pod не могли запуститься
- Трафик Чёрной Пятницы потерян

**Первопричина:** Нет валидации существования StorageClass

**Исправление:**
- Документировать доступные StorageClasses
- Добавить admission webhook для валидации
- Создать стандартные storage classes во всех окружениях

---

## Лучшие практики

1. **Список доступных классов:**
   ```bash
   kubectl get storageclass
   ```

2. **Установи дефолтный:**
   ```yaml
   annotations:
     storageclass.kubernetes.io/is-default-class: "true"
   ```

3. **Используй WaitForFirstConsumer для multi-zone:**
   ```yaml
   volumeBindingMode: WaitForFirstConsumer
   # Гарантирует создание PV в той же зоне, что и pod
   ```

4. **Документируй свои классы:**
   ```yaml
   metadata:
     annotations:
       description: "Быстрое SSD-хранилище для баз данных"
       cost: "high"
       performance: "high-iops"
   ```

---

## Главное

1. **StorageClass включает dynamic provisioning** — нет ручного создания PV
2. **Должен существовать до создания PVC** — иначе PVC остаётся в Pending
3. **Разные классы для разных нужд** — быстрые/медленные, дешёвые/дорогие
4. **Provisioners специфичны для облака** — AWS EBS, GCE PD, Azure Disk
5. **Сначала проверь доступность** — `kubectl get sc`

---

**Отличная работа!** Ты понимаешь основы StorageClass!
