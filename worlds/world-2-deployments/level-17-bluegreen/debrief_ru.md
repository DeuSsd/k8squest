# Разбор миссии: Blue-Green деплой пошёл не так

## Что произошло

Вы задеплоили новую версию приложения (GREEN) с использованием стратегии blue-green deployment, но пользователи по-прежнему видели старую версию (BLUE).

Первопричина: **selector Service не был обновлён для указания на новый Deployment**.

Оба Deployment были запущены, но Service направлял трафик только к blue (старым) Pod из-за несоответствия label selector.

## Как вёл себя Kubernetes

**Сопоставление selector Service**:

```
Selector Service:
  app: myapp
  version: blue

Pod app-blue (СТАРЫЕ):
  labels:
    app: myapp ✅
    version: blue ✅
  Результат: СОВПАДЕНИЕ → Получают трафик ✅

Pod app-green (НОВЫЕ):
  labels:
    app: myapp ✅
    version: green ❌ (не соответствует "blue")
  Результат: НЕТ СОВПАДЕНИЯ → Трафика нет ❌
```

**Endpoints Service**:

```
До исправления:
kubectl get endpoints app-service
NAME          ENDPOINTS
app-service   10.1.0.5:8080,10.1.0.6:8080,10.1.0.7:8080
              ↑ Это IP-адреса BLUE Pod

После исправления (selector изменён на version: green):
kubectl get endpoints app-service
NAME          ENDPOINTS
app-service   10.1.0.8:8080,10.1.0.9:8080,10.1.0.10:8080
              ↑ Это IP-адреса GREEN Pod
```

## Правильная ментальная модель

### Стратегия blue-green deployment

**Концепция**: запустить два идентичных продакшен-окружения (Blue и Green), мгновенно переключать трафик обновлением selector Service.

```
ШАГ 1: Начальное состояние
  Service (selector: version=blue) → Blue Pods (v1.0, 3 реплики)
  Пользователи → Service → Blue (v1.0)

ШАГ 2: Деплой Green (новая версия)
  Service (selector: version=blue) → Blue Pods (v1.0)
  Green Pods (v2.0) запущены, но без трафика ↑

ШАГ 3: Тестирование Green (внутренний трафик)
  Service (selector: version=blue) → Blue Pods
  Тестовый Service (selector: version=green) → Green Pods
  Пользователи → Blue (v1.0)
  QA/команда → Test Service → Green (v2.0)

ШАГ 4: Переключение! (Обновление selector)
  Service (selector: version=GREEN) → Green Pods (v2.0) ✅
  МГНОВЕННОЕ ПЕРЕКЛЮЧЕНИЕ

ШАГ 5: Очистка (или сохранение для rollback)
  Service → Green Pods (v2.0)
  Вариант A: Удалить blue Deployment
  Вариант B: Держать blue для мгновенного rollback
```

### Blue-Green vs Rolling Update

| Аспект | Blue-Green | Rolling Update |
|--------|------------|----------------|
| **Использование ресурсов** | 2x (обе версии запущены) | 1x + surge |
| **Переключение** | Мгновенное (смена selector) | Постепенное (Pod за Pod) |
| **Тестирование** | Полная продакшен-среда | Ограниченное окно тестирования |
| **Rollback** | Мгновенный (откат selector) | Медленнее (re-deploy) |
| **Риск** | Ниже (протестировано до переключения) | Средний (постепенное воздействие) |
| **Стоимость** | Выше (двойные ресурсы) | Ниже |

## Реальный пример инцидента

**Компания**: Видеостриминговая платформа (5 млн одновременных пользователей)
**Последствия**: 45-минутная задержка в выкатке критического исправления, продолжение деградации сервиса
**Стоимость**: $850 тыс. в CDN overage + возвраты клиентам

**Что произошло**:

В продакшене (v1.5) был обнаружен критический баг: видеоплеер запрашивал полные видеофайлы вместо использования HLS-стриминга, что приводило к потреблению в 100 раз больше пропускной способности.

Команда быстро исправила баг и задеплоила v1.6 с использованием стратегии blue-green. Они протестировали green внутри — исправление сработало! Но они забыли один важный шаг: **переключить selector основного Service**.

**Каскад** (пятница вечером, пиковая нагрузка):

```
18:00 - Обнаружен баг (массивный всплеск пропускной способности)
18:15 - Разработано исправление (v1.6)
18:30 - Деплой green Deployment (v1.6)
18:35 - Тест green Deployment через тестовый Service — работает! ✅
18:40 - Объявляем команде: "исправление задеплоено"
18:45 - Ждём снижения расходов на CDN...
18:50 - Расходы на CDN всё ещё растут 📈
18:55 - Проверка метрик: пользователи всё ещё на v1.5!
19:00 - Паника: "Почему пользователи на старой версии??"
19:05 - Проверка selector Service: version: blue ❌ ВСЕГО УКАЗЫВАЕТ НА СТАРУЮ ВЕРСИЮ!
19:10 - Осознание ошибки
19:12 - Обновление selector на version: green
19:13 - Трафик мгновенно переключается
19:15 - Пропускная способность CDN возвращается к норме
19:30 - Инцидент разрешён
```

**Извлечённые уроки**:
1. **Автоматизируйте переключение** — не полагайтесь на ручные шаги
2. **Проверяйте маршрутизацию трафика** — проверяйте endpoints, а не только статус Pod
3. **Следите за полным потоком** — от Service → endpoints → Pod
4. **Используйте чеклисты** — критические шаги не должны быть забыты
5. **Тестируйте переключение** — практикуйте полный процесс в staging

## Команды, которые вы освоили

```bash
# Проверить selector Service
kubectl get service <name> -n <namespace> -o yaml | grep -A 5 selector

# Проверить, какие Pod соответствуют Service
kubectl get endpoints <service-name> -n <namespace>

# Обновить selector Service (атомарное обновление)
kubectl patch service <name> -n <namespace> -p '{"spec":{"selector":{"version":"green"}}}'

# Редактировать Service вручную
kubectl edit service <name> -n <namespace>

# Проверить, какая версия обслуживает трафик
kubectl run -it --rm test --image=busybox --restart=Never -n <namespace> -- wget -q -O- <service-name>

# Получить IP Pod и их метки
kubectl get pods -n <namespace> -o wide -L version

# Проверить метки Pod
kubectl get pods -n <namespace> --show-labels

# Port-forward к конкретному Pod (тест green напрямую)
kubectl port-forward deployment/app-green 8080:8080 -n <namespace>
```

## Лучшие практики для blue-green deployment

### Делайте:

1. **Автоматизируйте переключение**:
   ```bash
   # Скрипт для переключения трафика
   kubectl patch service app-service -p '{"spec":{"selector":{"version":"green"}}}'
   ```

2. **Тестируйте green до переключения**:
   ```yaml
   # Создайте тестовый Service для green
   apiVersion: v1
   kind: Service
   metadata:
     name: app-service-test
   spec:
     selector:
       app: myapp
       version: green  # Только Pod green
   ```

3. **Держите blue для rollback**:
   ```bash
   # Не удаляйте blue немедленно
   # Держите для быстрого rollback (1-24 часа)
   ```

4. **Следите после переключения**:
   ```
   # Наблюдайте за частотой ошибок, задержкой, трафиком
   # не менее 15-30 минут
   ```

### Не делайте:

1. **Не забывайте обновлять selector**:
   ```bash
   # Проверяйте после деплоя
   kubectl get endpoints app-service
   ```

2. **Не удаляйте blue слишком быстро**:
   ```bash
   # Плохо: удалить blue немедленно
   kubectl delete deployment app-blue

   # Хорошо: держать в период валидации
   # Удалить после подтверждения
   ```

## Чеклист blue-green deployment

```
☐ 1. Деплой green Deployment
☐ 2. Убедиться, что green Pod запущены (3/3 ready)
☐ 3. Протестировать green Deployment (внутренний Service)
☐ 4. Запустить smoke tests
☐ 5. ОБНОВИТЬ SELECTOR SERVICE ← Не забудьте!
☐ 6. Убедиться, что трафик переключился (проверить endpoints)
☐ 7. Следить за метриками 15 минут
☐ 8. Держать blue запущенным 1 час (быстрый rollback)
☐ 9. Удалить blue Deployment после валидации
```

## Что дальше?

Вы научились использовать blue-green deployment для мгновенного переключения трафика и безопасного rollback.

Следующий уровень: canary deployment! Вы узнаете, как неправильное соотношение реплик влияет на точность canary-тестирования.

**Главный вывод**: в blue-green deployment деплой новой версии — это только половина работы. Вы также должны обновить selector Service, чтобы направить трафик на неё!
