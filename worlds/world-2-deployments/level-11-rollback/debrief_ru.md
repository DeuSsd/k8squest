# Разбор миссии: Обновление Deployment зависло

## Что произошло

Ваш Deployment попытался выкатить новую версию с image `nginx:nonexistent-v2.0-xyz`, которого не существует в Docker Hub. Deployment завис: часть Pod работала на старой рабочей версии, а новые Pod не могли запуститься.

Стратегия RollingUpdate в Kubernetes защитила вас от полного простоя, сохранив старые Pod запущенными, пока новые давали сбой.

## Как вёл себя Kubernetes

**Стратегия RollingUpdate** (по умолчанию для Deployment):

```
1. Создать новый ReplicaSet с новым шаблоном Pod
2. Масштабировать новый ReplicaSet (создать новые Pod)
3. Дождаться готовности новых Pod
4. Масштабировать старый ReplicaSet вниз (завершить старые Pod)
5. Повторять до обновления всех реплик
```

Ваш Deployment завис на **шаге 3** — новые Pod так и не стали Ready, потому что image не существовал. Kubernetes продолжал попытки, но при этом сохранял старые Pod запущенными, предотвращая полный сбой сервиса!

**Состояния Deployment**:
- **Progressing**: обновление выполняется
- **Complete**: все реплики обновлены и работоспособны
- **Failed**: обновление не удалось завершить (застряли здесь!)

## Правильная ментальная модель

**Как Deployment управляет ReplicaSet**:

```
Deployment: web-app
├── ReplicaSet-abc123 (старая версия, replicas: 3)
│   ├── Pod-1 (Running) ✅
│   ├── Pod-2 (Running) ✅
│   └── Pod-3 (Running) ✅
└── ReplicaSet-xyz789 (новая версия, replicas: 0 → попытка стать 3)
    ├── Pod-4 (ImagePullBackOff) ❌
    ├── Pod-5 (ImagePullBackOff) ❌
    └── Pod-6 (ещё не создан)
```

**Параметры RollingUpdate**:
```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1        # Макс. дополнительных Pod во время обновления (1 = всего 4 Pod)
    maxUnavailable: 0  # Макс. недоступных Pod (0 = всегда держать 3 запущенными)
```

**Механизм rollback**:
- Kubernetes сохраняет старые ReplicaSet (масштабированные до 0)
- `kubectl rollout undo` просто переключает, какой ReplicaSet масштабируется вверх
- Почти мгновенное восстановление (Pod уже существуют, просто масштабируются)

## Реальный пример инцидента

**Компания**: Платформа электронной коммерции в Чёрную пятницу
**Последствия**: 2 часа частичного простоя, затронуто 30% пользователей
**Стоимость**: $1.2 млн потерянных продаж + $200 тыс. штрафов по SLA

**Что произошло**:
Разработчик отметил и отправил image `checkout-service:v2.3.1` в CI/CD-пайплайн, который начал деплой. Но он забыл запушить этот тег в Docker Hub — был запушен только коммит, но не тег.

Deployment начал выкатываться в самый пик трафика Чёрной пятницы (16:00 EST). Половина Pod обновилась до сломанной версии и перешла в ImagePullBackOff. Вторая половина осталась на v2.3.0 (рабочей).

Пользователи испытывали:
- 50% запросов на checkout завершались ошибкой (попадали на сломанные Pod)
- Периодические ошибки корзины
- Таймауты обработки платежей

**Почему это заняло 2 часа**:
1. Команда не знала о `kubectl rollout undo` (новички в K8s)
2. Пытались «починить вперёд», собрав новый image (30 мин в CI/CD)
3. Новая сборка тоже упала (снова неправильный тег)
4. Пробовали удалять Pod вручную (не помогло — Deployment продолжал создавать сломанные)
5. Наконец, старший инженер предложил проверить историю rollout
6. Выполнили `kubectl rollout undo deployment/checkout-service`
7. **Мгновенное восстановление за 30 секунд**

**Урок**: Одна команда могла сэкономить $1.4 млн и 2 часа хаоса.

## Команды, которые вы освоили

```bash
# Проверить статус Deployment
kubectl get deployment <name> -n <namespace>
kubectl describe deployment <name> -n <namespace>

# Проверить статус rollout (показывает, завис/выполняется/завершён)
kubectl rollout status deployment/<name> -n <namespace>

# Посмотреть историю rollout
kubectl rollout history deployment/<name> -n <namespace>

# Посмотреть детали конкретной ревизии
kubectl rollout history deployment/<name> --revision=2 -n <namespace>

# Откатиться к предыдущей версии (САМОЕ ВАЖНОЕ!)
kubectl rollout undo deployment/<name> -n <namespace>

# Откатиться к конкретной ревизии
kubectl rollout undo deployment/<name> --to-revision=3 -n <namespace>

# Приостановить rollout (остановить обновления на середине)
kubectl rollout pause deployment/<name> -n <namespace>

# Возобновить приостановленный rollout
kubectl rollout resume deployment/<name> -n <namespace>

# Перезапустить Deployment (rolling restart с тем же image)
kubectl rollout restart deployment/<name> -n <namespace>

# Посмотреть все ReplicaSet (старые сохраняются для rollback!)
kubectl get replicasets -n <namespace>
```

## Понимание аннотаций Deployment

Аннотация `kubernetes.io/change-cause` помогает отслеживать, почему были внесены изменения:

```yaml
metadata:
  annotations:
    kubernetes.io/change-cause: "Update to v2.0 for new features"
```

Отображается в `kubectl rollout history`:
```
REVISION  CHANGE-CAUSE
1         Initial deployment v1.0
2         Update to v2.0 (broken)
```

**Лучшая практика**: всегда устанавливайте эту аннотацию при обновлении Deployment!

## Стратегии предотвращения

1. **Валидация существования image**:
   ```bash
   # Перед деплоем убедитесь, что image существует
   docker pull nginx:v2.0  # Завершится ошибкой, если не существует
   ```

2. **Проверки в CI/CD-пайплайне**:
   - Убедитесь, что image отправлен в реестр
   - Запустите smoke-тесты перед деплоем
   - Используйте дайджесты image вместо тегов для неизменности

3. **Прогрессивный rollout**:
   ```yaml
   spec:
     replicas: 100
     strategy:
       rollingUpdate:
         maxUnavailable: 10%  # Только 10 Pod за раз
   ```

4. **Readiness gates для Deployment**:
   - Используйте readiness probe, чтобы плохие Pod не получали трафик
   - Установите `minReadySeconds`, чтобы убедиться в стабильности Pod перед продолжением

5. **Автоматический rollback**:
   - Мониторьте состояние Deployment
   - Автоматически откатывайтесь при росте частоты ошибок
   - Инструменты: Flagger, Argo Rollouts

6. **Canary deployments**:
   - Сначала обновите 10% Pod
   - Следите за метриками
   - Продолжайте, если всё хорошо; откатывайтесь, если нет

## Что дальше?

Вы освоили важнейший производственный навык: **как откатить неудавшийся Deployment**.

Следующий уровень: вы узнаете о ReplicaSet и о том, как Deployment использует их под капотом!

**Совет профессионала**: в продакшене всегда сохраняйте историю rollout. По умолчанию — 10 ревизий. Можно изменить с помощью:
```yaml
spec:
  revisionHistoryLimit: 10  # Хранить последние 10 ReplicaSet
```
