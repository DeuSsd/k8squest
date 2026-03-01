# УРОВЕНЬ 45: Node Affinity и продвинутое планирование

**Поздравляем!** Ты освоил NodeAffinity — ключ к интеллектуальному размещению Pod'ов в Kubernetes!

---

## Что ты исправил

**Проблема:**
```yaml
nodeAffinity:
  requiredDuringSchedulingIgnoredDuringExecution:
    nodeSelectorTerms:
    - matchExpressions:
      - key: gpu-type  # Узлы не имеют этого лейбла
        values: [nvidia-tesla]  # Неверное значение
```

**Результат:** Pod застрял в Pending, "didn't match node affinity"

**Решение:**
```yaml
# 1. Пометить узел
kubectl label nodes kind-control-plane accelerator=gpu

# 2. Исправить affinity
nodeAffinity:
  requiredDuringSchedulingIgnoredDuringExecution:
    nodeSelectorTerms:
    - matchExpressions:
      - key: accelerator  # Совпадает с лейблом узла
        values: [gpu]  # Верное значение
```

**Результат:** Pod успешно запланирован на помеченном узле

---

## Понимание NodeAffinity

### Что такое NodeAffinity?

**Определение:** Правила, ограничивающие, на каких узлах Pod'ы могут быть запланированы, на основе лейблов узлов.

**Сценарии использования:**
- GPU-нагрузки → GPU-узлы
- Ресурсоёмкие приложения → узлы с большим объёмом памяти
- Географические требования → узлы в конкретном регионе
- Оптимизация стоимости → spot-инстансы для dev

### NodeAffinity vs NodeSelector

**NodeSelector (простой):**
```yaml
spec:
  nodeSelector:
    accelerator: gpu
```
- Простое сопоставление ключ-значение
- Ограниченная гибкость

**NodeAffinity (продвинутый):**
```yaml
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: accelerator
            operator: In
            values: [gpu, tpu]
```
- Множество операторов (In, NotIn, Exists и т.д.)
- OR-логика между terms
- Required vs Preferred
- Более выразительный

---

## Типы NodeAffinity

### 1. Required (Жёсткое ограничение)

```yaml
nodeAffinity:
  requiredDuringSchedulingIgnoredDuringExecution:
    nodeSelectorTerms:
    - matchExpressions:
      - key: node-type
        operator: In
        values: [gpu]
```

**Поведение:**
- Pod ДОЛЖЕН совпасть, иначе не будет запланирован
- Pod остаётся в Pending, если нет совпадения
- Жёсткое требование

### 2. Preferred (Мягкое ограничение)

```yaml
nodeAffinity:
  preferredDuringSchedulingIgnoredDuringExecution:
  - weight: 100  # 1-100, чем выше — тем предпочтительнее
    preference:
      matchExpressions:
      - key: disk-type
        operator: In
        values: [ssd]
```

**Поведение:**
- Pod предпочитает, но не требует
- Запланируется на других узлах, если нет совпадения
- Вес определяет силу предпочтения

### 3. Комбинирование обоих типов

```yaml
nodeAffinity:
  # ОБЯЗАТЕЛЬНО иметь GPU
  requiredDuringSchedulingIgnoredDuringExecution:
    nodeSelectorTerms:
    - matchExpressions:
      - key: accelerator
        operator: In
        values: [gpu]
  # ПРЕДПОЧТИТЕЛЬНО регион us-west
  preferredDuringSchedulingIgnoredDuringExecution:
  - weight: 100
    preference:
      matchExpressions:
      - key: region
        operator: In
        values: [us-west]
```

---

## Операторы в matchExpressions

### In

```yaml
- key: node-type
  operator: In
  values: [gpu, tpu]
```
**Означает:** node-type должен быть "gpu" ИЛИ "tpu"

### NotIn

```yaml
- key: environment
  operator: NotIn
  values: [test]
```
**Означает:** environment НЕ должен быть "test"

### Exists

```yaml
- key: gpu
  operator: Exists
```
**Означает:** Узел должен иметь лейбл "gpu" (любое значение)

### DoesNotExist

```yaml
- key: spot-instance
  operator: DoesNotExist
```
**Означает:** Узел НЕ должен иметь лейбл "spot-instance"

### Gt (больше)

```yaml
- key: cpu-cores
  operator: Gt
  values: ["16"]
```
**Означает:** cpu-cores должен быть > 16

### Lt (меньше)

```yaml
- key: age-days
  operator: Lt
  values: ["30"]
```
**Означает:** age-days должен быть < 30

---

## Реальные примеры

### Пример 1: GPU-нагрузка

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: ml-training
spec:
  containers:
  - name: tensorflow
    image: tensorflow/tensorflow:latest-gpu
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: accelerator
            operator: In
            values: [nvidia-tesla-v100, nvidia-tesla-p100]
      preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 100
        preference:
          matchExpressions:
          - key: accelerator
            operator: In
            values: [nvidia-tesla-v100]  # Предпочитать V100 перед P100
```

### Пример 2: База данных с большим объёмом памяти

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: postgres
spec:
  containers:
  - name: postgres
    image: postgres:13
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: memory-size
            operator: In
            values: [large, xlarge]
          - key: disk-type
            operator: In
            values: [ssd]
```

### Пример 3: Региональное размещение

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: api-server
spec:
  containers:
  - name: api
    image: myapi:latest
  affinity:
    nodeAffinity:
      preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 80
        preference:
          matchExpressions:
          - key: topology.kubernetes.io/region
            operator: In
            values: [us-west-2]
      - weight: 20
        preference:
          matchExpressions:
          - key: topology.kubernetes.io/zone
            operator: In
            values: [us-west-2a]
```

### Пример 4: Избегать spot-инстансов

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: critical-app
spec:
  containers:
  - name: app
    image: critical:latest
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: node.kubernetes.io/instance-type
            operator: NotIn
            values: [spot]
```

---

## Логика nodeSelectorTerms

### OR-логика между terms

```yaml
nodeSelectorTerms:
- matchExpressions:  # Term 1
  - key: zone
    operator: In
    values: [us-west-1a]
- matchExpressions:  # Term 2
  - key: zone
    operator: In
    values: [us-west-1b]
```

**Означает:** (zone=us-west-1a) ИЛИ (zone=us-west-1b)

### AND-логика внутри term

```yaml
nodeSelectorTerms:
- matchExpressions:
  - key: gpu  # И
    operator: Exists
  - key: memory  # И
    operator: In
    values: [high]
```

**Означает:** (есть лейбл gpu) И (memory=high)

---

## Типичные ошибки

### Ошибка 1: Неверный ключ лейбла

```yaml
# Опечатка в ключе лейбла
- key: accellerator  # Написано с ошибкой!
  operator: In
  values: [gpu]
```

**Исправление:** Точно совпадай с ключом лейбла на узлах

### Ошибка 2: Чувствительность к регистру

```yaml
# Неверный регистр
- key: Environment  # Заглавная E
  values: [Production]  # Заглавная P

# Узлы имеют: environment=production (строчные)
```

**Исправление:** Лейблы чувствительны к регистру!

### Ошибка 3: Забытая пометка узлов

```yaml
# Affinity настроена
nodeAffinity:
  required...:
    - key: gpu

# Но ни один узел не помечен!
```

**Исправление:** `kubectl label nodes <узел> gpu=true`

### Ошибка 4: Использование только Preferred

```yaml
# Только preferred, нет required
preferredDuringSchedulingIgnoredDuringExecution:
- weight: 100
  preference:
    matchExpressions:
    - key: gpu
      operator: Exists
```

Если нет GPU-узлов, Pod может запланироваться на обычном узле!

**Исправление:** Используй `required` для обязательных ограничений

---

## Лучшие практики

### 1. Используй стандартные лейблы

```yaml
# Стандартные лейблы Kubernetes
topology.kubernetes.io/region: us-west-2
topology.kubernetes.io/zone: us-west-2a
node.kubernetes.io/instance-type: m5.2xlarge
kubernetes.io/arch: amd64
kubernetes.io/os: linux
```

### 2. Комбинируй Required + Preferred

```yaml
nodeAffinity:
  required...:  # Обязательно
    - key: accelerator
      values: [gpu]
  preferred...:  # Желательно
    - weight: 100
      preference:
        matchExpressions:
        - key: gpu-generation
          values: [latest]
```

### 3. Разумно используй веса

```yaml
preferred...:
- weight: 100  # Самое важное
  preference:
    matchExpressions:
    - key: region
      values: [us-west]
- weight: 50  # Средняя важность
  preference:
    matchExpressions:
    - key: zone
      values: [us-west-1a]
- weight: 10  # Желательно
  preference:
    matchExpressions:
    - key: disk-type
      values: [nvme]
```

### 4. Документируй схему лейблов

```yaml
# Пример схемы лейблов для кластера
# GPU-узлы:
#   accelerator: gpu
#   gpu-type: nvidia-tesla-v100
#   gpu-count: "4"
#
# Узлы с большой памятью:
#   memory-size: xlarge  # 256GB+
#   memory-size: large   # 128GB+
```

---

## Ключевые выводы

1. **NodeAffinity = интеллектуальное планирование** — Совмещение Pod'ов с подходящими узлами
2. **Required vs Preferred** — Жёсткие vs мягкие ограничения
3. **Сначала пометь узлы** — Affinity работает только с помеченными узлами
4. **Используй стандартные лейблы** — Встроенные лейблы Kubernetes
5. **Комбинируй с taint'ами** — NodeAffinity + Taints = полный контроль
6. **Тщательно тестируй** — Проверяй, что Pod'ы планируются как ожидается
7. **Документируй лейблы** — Понятная схема для кластера

---

## Что дальше

Теперь, когда ты понимаешь NodeAffinity, ты готов к:

- **Уровень 46:** Taints и Tolerations — дополнение к affinity
- **Уровень 47:** PodDisruptionBudget — доступность во время обновлений
- **Уровень 48:** Pod Security Standards — расширенное применение политик безопасности

---

**Превосходная работа!** Ты освоил продвинутое планирование Pod'ов!
