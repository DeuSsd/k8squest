# УРОВЕНЬ 46: Taints и Tolerations

**Поздравляем!** Ты освоил taints и tolerations — стражей планирования на узлах!

---

## Что ты исправил

**Проблема:** Узел помечен taint'ом, у Pod'а нет toleration
```yaml
# Узел: dedicated=gpu:NoSchedule
# Pod: нет tolerations → не может планироваться
```

**Решение:** Добавлен подходящий toleration
```yaml
tolerations:
- key: "dedicated"
  operator: "Equal"
  value: "gpu"
  effect: "NoSchedule"
```

**Результат:** Pod успешно запланирован

---

## Понимание Taints и Tolerations

### Taint'ы (на уровне узла)

**Назначение:** Отталкивают Pod'ы от узлов

```bash
kubectl taint nodes node1 key=value:Effect
```

**Эффекты:**
- **NoSchedule**: Новые Pod'ы не могут планироваться
- **PreferNoSchedule**: Избегать планирования (мягко)
- **NoExecute**: Выселять существующие + блокировать новые

### Tolerations (на уровне Pod'а)

**Назначение:** Разрешают планирование на узлах с taint'ами

```yaml
tolerations:
- key: "gpu"
  operator: "Equal"
  value: "true"
  effect: "NoSchedule"
```

---

## Распространённые паттерны

### Выделенные узлы
```bash
# Пометить GPU-узлы
kubectl taint nodes gpu-node dedicated=gpu:NoSchedule

# Только GPU-нагрузки допускают это
tolerations:
- key: "dedicated"
  value: "gpu"
  effect: "NoSchedule"
```

### Режим обслуживания
```bash
# Вывести узел из эксплуатации (NoExecute)
kubectl taint nodes node1 maintenance=true:NoExecute

# Выселяет все Pod'ы без toleration
```

### Spot-инстансы
```bash
# Пометить как spot
kubectl taint nodes spot-1 node.kubernetes.io/instance-type=spot:PreferNoSchedule

# Dev-нагрузки допускают это
tolerations:
- key: "node.kubernetes.io/instance-type"
  operator: "Exists"
```

---

## Типичные ошибки

1. **Отсутствует effect**: Должен совпадать с эффектом taint'а
2. **Опечатка в key/value**: Чувствительно к регистру!
3. **Неверный operator**: "Equal" требует value, "Exists" — нет
4. **Забытый NoExecute**: Выселяет запущенные Pod'ы

---

## Ключевые выводы

1. **Taint отталкивает**, **toleration разрешает**
2. **Все части должны совпадать**: key, value, effect
3. **NoExecute выселяет** существующие Pod'ы
4. **operator: Exists** допускает любое значение
5. **Применяй для**: выделенных узлов, обслуживания, специального оборудования

---

## Что дальше

- **Уровень 47:** PodDisruptionBudget
- **Уровень 48:** Pod Security Standards
- **Уровень 49:** PriorityClass
- **Уровень 50:** ХАОС-ФИНАЛ!

**Превосходная работа!**
