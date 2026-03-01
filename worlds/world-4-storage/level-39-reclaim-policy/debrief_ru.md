# Разбор уровня 39: Reclaim Policies в PV

**Поздравляем!** Ты освоил reclaim policies — это критически важно для предотвращения случайной потери данных!

---

## Что ты починил

**Проблема:**
```yaml
spec:
  persistentVolumeReclaimPolicy: Delete  # Опасно!
```
Результат: при удалении PVC -> PV удаляется -> все данные навсегда потеряны!

**Решение:**
```yaml
spec:
  persistentVolumeReclaimPolicy: Retain  # Безопасно!
```
Результат: при удалении PVC -> PV помечается как "Released" -> данные сохраняются

---

## Понимание reclaim policies

### Три политики

**1. Delete (автоматическая очистка)**
```yaml
persistentVolumeReclaimPolicy: Delete
```
При удалении PVC:
- PV автоматически удаляется
- Хранилище возвращается в пул
- **Все данные навсегда теряются**

Для: окружений разработки, тестирования, эфемерных данных

**2. Retain (ручная очистка)**
```yaml
persistentVolumeReclaimPolicy: Retain
```
При удалении PVC:
- Статус PV -> "Released"
- Данные остаются на диске
- Требует ручной очистки
- **Данные сохраняются**

Для: production, баз данных, критических данных

**3. Recycle (устарело)**
```yaml
persistentVolumeReclaimPolicy: Recycle
```
- Запускает `rm -rf` на volume
- Больше не рекомендуется
- Вместо него используй Delete или Retain

---

## Типичные ошибки

### Ошибка 1: Delete для production
```yaml
# Production-база данных
persistentVolumeReclaimPolicy: Delete  # Риск потери данных!
```

Исправление:
```yaml
persistentVolumeReclaimPolicy: Retain  # Безопасно
```

### Ошибка 2: Нетестированное удаление
```bash
# Никогда не тестировали, что происходит при удалении PVC
kubectl delete pvc my-data
# Упс! Все данные исчезли с политикой Delete
```

### Ошибка 3: Забытая ручная очистка
```yaml
# Используется Retain, но Released PV никогда не очищаются
# В итоге: нехватка ёмкости хранилища
```

---

## Лучшие практики

1. **Используй Retain для production:**
   ```yaml
   persistentVolumeReclaimPolicy: Retain
   ```

2. **Документируй политику в аннотациях:**
   ```yaml
   metadata:
     annotations:
       policy-reason: "Production database - Retain required"
   ```

3. **Устанавливай в StorageClass:**
   ```yaml
   apiVersion: storage.k8s.io/v1
   kind: StorageClass
   reclaimPolicy: Retain  # По умолчанию для всех PV
   ```

4. **Процесс ручной очистки для Retain:**
   ```bash
   # 1. Убедись, что данные больше не нужны
   # 2. Сделай резервную копию, если сомневаешься
   # 3. Вручную удали PV
   kubectl delete pv my-pv
   # 4. Очисти underlying хранилище
   ```

5. **Мониторь Released PV:**
   ```bash
   kubectl get pv | grep Released
   # Алерт при накоплении слишком многих
   ```

---

## Главное

1. **Retain = безопасно** — данные сохраняются при удалении PVC
2. **Delete = автоматически** — данные теряются при удалении PVC
3. **Используй Retain для production** — предотвращай случайную потерю данных
4. **Ручная очистка обязательна** — с политикой Retain
5. **Устанавливай в StorageClass** — для согласованности

---

**Отличная работа!** Ты понимаешь reclaim policies!
