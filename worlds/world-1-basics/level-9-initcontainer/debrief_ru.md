# Разбор миссии: Тупик Init Container

## Что произошло

Твой init container ждал Service, которого не существовало. Init container должны завершиться до запуска основных container, поэтому твой Pod навсегда завис в статусе "Init:0/1".

## Как вёл себя Kubernetes

**Init container** запускаются перед container приложения и должны завершиться успешно:

1. Init container запускаются последовательно (один за другим)
2. Каждый должен завершиться с кодом 0 (успех)
3. Только после завершения ВСЕХ init container запускаются container приложения
4. Если init container падает, Pod перезапускается (в соответствии с restartPolicy)

## Правильная модель мышления

**Жизненный цикл**:
```
Init Container 1 → Init Container 2 → Основной Container 1 и Основной Container 2
  (последовательно)   (последовательно)         (параллельно)
```

**Распространённые сценарии использования**:
- Ожидание зависимостей (баз данных, Service)
- Клонирование git-репозиториев
- Генерация конфигурационных файлов
- Настройка прав доступа
- Миграции схемы базы данных

## Команды, которые ты освоил

```bash
# Проверить статус init container
kubectl get pod <name> -n <namespace>
# Ищи "Init:0/1" или "Init:Error"

# Посмотреть логи init container
kubectl logs <pod> -c <init-container-name> -n <namespace>

# Посмотреть детали init container
kubectl describe pod <name> -n <namespace>
# Смотри раздел "Init Containers:"
```

## Что дальше

Последний уровень: проблемы с изоляцией namespace!
