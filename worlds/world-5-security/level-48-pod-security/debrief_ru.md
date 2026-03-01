# УРОВЕНЬ 48: Pod Security Standards

**Поздравляем!** Ты освоил Pod Security Standards!

---

## Pod Security Standards

Три уровня применения политики безопасности:

### 1. Privileged (Без ограничений)
Никаких ограничений — используй с осторожностью!

### 2. Baseline (Минимальные ограничения)
Предотвращает известные повышения привилегий:
- Нет привилегированных контейнеров
- Нет hostPath-томов
- Нет host-сети

### 3. Restricted (Усиленный режим)
Лучшие практики безопасности (то, что ты только что реализовал):
- runAsNonRoot: true
- allowPrivilegeEscalation: false
- capabilities убраны
- seccompProfile
- Пользователь без root

---

## Лейблы Namespace

```yaml
metadata:
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

- **enforce**: Блокирует несоответствующие Pod'ы
- **audit**: Логирует нарушения
- **warn**: Предупреждает пользователей

---

## Ключевые выводы

1. **Restricted = наиболее безопасный** — используй в production
2. **Требует полный SecurityContext** — все поля обязательны
3. **Применяется при admission** — Pod'ы отклоняются при несоответствии
4. **Лучшая практика** — всегда запускай без root
5. **Эшелонированная защита** — сочетай с NetworkPolicy, RBAC

---

## Что дальше

- **Уровень 49:** PriorityClass
- **Уровень 50:** ХАОС-ФИНАЛ!

**Превосходная работа!**
