# Разбор миссии: Загадка в логах Pod

## Что произошло

Container с PostgreSQL требовал переменную окружения `POSTGRES_PASSWORD` для инициализации, но она не была указана. Container запускался, мгновенно падал, перезапускался и повторял это — входя в CrashLoopBackOff. Обнаружить это можно было только через логи.

## Правильная модель мышления

**Логи — твоя суперсила при отладке**. Не все сбои видны в `kubectl describe`. Некоторые приложения:
- Запускаются успешно (Pod показывает "Running")
- Падают из-за ошибок конфигурации
- Завершаются мгновенно
- Перезапускаются и повторяют

**Расположение логов в Kubernetes**:
- Логи container: захватываются из stdout/stderr
- Доступны через: `kubectl logs`
- Хранятся временно на ноде
- Ротируются при достижении большого размера

## Команды, которые ты освоил

```bash
# Посмотреть текущие логи
kubectl logs <pod> -n <namespace>

# Посмотреть логи предыдущего container (после краша)
kubectl logs <pod> --previous -n <namespace>

# Следить за логами в реальном времени
kubectl logs <pod> -f -n <namespace>

# Конкретный container в multi-container Pod
kubectl logs <pod> -c <container> -n <namespace>

# Последние N строк
kubectl logs <pod> --tail=50 -n <namespace>

# Логи с определённого момента времени
kubectl logs <pod> --since=1h -n <namespace>
```

## Что дальше

Следующий уровень: init container, блокирующие запуск Pod!
