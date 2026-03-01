# Разбор уровня 37: Base64-кодирование — не шифрование

**Поздравляем!** Ты открыл для себя критически важный урок о безопасности Kubernetes Secrets!

---

## Критически важный урок: Base64 — это не безопасность

**Что ты увидел:**
```yaml
data:
  username: YWRtaW4=  # Выглядит зашифрованным... но это не так!
  password: c2VjcmV0cGFzczEyMw==  # Любой может это декодировать!
```

**Что происходит на самом деле:**
```bash
# Любой с доступом kubectl может мгновенно декодировать:
$ kubectl get secret db-credentials -n k8squest -o jsonpath='{.data.username}' | base64 -d
admin

$ kubectl get secret db-credentials -n k8squest -o jsonpath='{.data.password}' | base64 -d
secretpass123
```

Результат: **Нулевая безопасность** — base64 это просто кодирование, а не шифрование!

---

## Понимание разницы

### Base64-кодирование (то, что использует Kubernetes)

**Цель:** преобразование бинарных данных в текстовый формат

**Характеристики:**
- Обрабатывает бинарные данные (сертификаты, ключи)
- Избегает специальных символов YAML
- Обеспечивает НУЛЕВУЮ безопасность
- Тривиально обратимо (ключ не нужен)
- Любой с доступом kubectl может декодировать

**Пример:**
```bash
echo -n "admin" | base64          # Кодируем: YWRtaW4=
echo "YWRtaW4=" | base64 -d       # Декодируем: admin (ключ не нужен!)
```

### Шифрование (то, что тебе действительно нужно)

**Цель:** скрыть данные от несанкционированного доступа

**Характеристики:**
- Требует секретный ключ для расшифровки
- Нельзя обратить без ключа
- Действительно обеспечивает безопасность
- Защищает от несанкционированного доступа

**Пример:**
```bash
# С AES-шифрованием (нужен ключ!)
echo "admin" | openssl enc -aes-256-cbc -k "secret-key" -base64
# Расшифровать можно только с правильным ключом
```

**Способ 2: Автокодирование Kubernetes (stringData)**
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-creds
type: Opaque
stringData:  # Kubernetes кодирует за тебя!
  username: admin  # Обычный текст — допустимо здесь
  password: secret  # Обычный текст — допустимо здесь
```

### Команды кодирования

```bash
# Кодирование
echo -n "admin" | base64
# YWRtaW4=

# Декодирование
echo "YWRtaW4=" | base64 -d
# admin

# ВАЖНО: используй -n, чтобы не кодировать перенос строки!
echo "admin" | base64     # Включает перенос строки
echo -n "admin" | base64  # Верно
```

---

## Типичные ошибки

### Ошибка 1: Забытый флаг -n
```bash
echo "password" | base64
# cGFzc3dvcmQK  # Закодирован лишний перенос строки!

echo -n "password" | base64
# cGFzc3dvcmQ=  # Верно
```

### Ошибка 2: Двойное кодирование
```bash
# Первое кодирование
ENCODED=$(echo -n "secret" | base64)
# Второе кодирование (неверно!)
echo $ENCODED | base64  # Закодировано дважды!
```

### Ошибка 3: Обычный текст в поле data
```yaml
data:
  password: mysecret  # Должно быть base64!
# Kubernetes не выдаст ошибку, но pod получит неверное значение
```

---

## Лучшие практики

1. **Используй stringData для простоты:**
   ```yaml
   stringData:  # Ручное кодирование не нужно
     password: my-secret
   ```

2. **Используй kubectl create secret:**
   ```bash
   kubectl create secret generic db-creds \
     --from-literal=username=admin \
     --from-literal=password=secret
   # Автоматически кодируется в base64
   ```

3. **Валидируй кодирование:**
   ```bash
   # Проверь secret
   kubectl get secret db-creds -o jsonpath='{.data.password}' | base64 -d
   ```

4. **Никогда не коммить декодированные секреты:**
   ```bash
   # НЕ делай так
   echo "password: mysecret" > secret.yaml

   # Делай так
   echo -n "mysecret" | base64
   # Скопируй вывод в yaml
   ```

---

## Настоящие решения для безопасности Secret

Поскольку base64 не обеспечивает безопасности, вот что действительно использовать:

### 1. Encryption at Rest (шифрование etcd)
```yaml
# /etc/kubernetes/encryption-config.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources:
    - secrets
    providers:
    - aescbc:
        keys:
        - name: key1
          secret: <base64-encoded-32-byte-key>
    - identity: {}
```
Secrets шифруются в etcd, а не просто в base64

### 2. Sealed Secrets (Bitnami)
```bash
# Зашифруй secret, который может быть расшифрован только в кластере
kubeseal --format=yaml < secret.yaml > sealed-secret.yaml
# Sealed-secret.yaml безопасно коммитить в git!
```
Криптография с открытым ключом, безопасно для version control

### 3. External Secrets Operator
```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: db-creds
spec:
  secretStoreRef:
    name: aws-secrets-manager
  target:
    name: db-credentials
  data:
  - secretKey: password
    remoteRef:
      key: prod/db/password
```
Secrets хранятся в AWS Secrets Manager / Vault / Azure Key Vault

### 4. HashiCorp Vault
```bash
# Инжектируй secrets напрямую в pods
vault kv put secret/db username=admin password=secret
# Pods используют Vault Agent Injector
```
Централизованное управление секретами, аудит, ротация

### 5. RBAC (Role-Based Access Control)
```yaml
# Ограничь, кто может читать secrets
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: secret-reader
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list"]
  resourceNames: ["specific-secret"]  # Ограничь конкретными secrets
```
Принцип минимальных привилегий

---

## Главное

1. **Base64 — кодирование, НЕ шифрование** — обеспечивает нулевую безопасность
2. **Любой с доступом kubectl может декодировать secrets** — RBAC критически важен
3. **Secrets в etcd просто в base64 по умолчанию** — включай encryption at rest
4. **Используй внешние менеджеры секретов** — Vault, Sealed Secrets, ESO
5. **Эшелонированная защита** — RBAC + encryption at rest + внешние secrets
6. **Никогда не коммить декодированные secrets в git** — используй Sealed Secrets или ESO

---

**Отличная работа!** Ты понимаешь, почему Kubernetes Secrets нуждаются в дополнительных уровнях защиты!
