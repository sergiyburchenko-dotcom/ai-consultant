# SSL Certificates

Помістіть сюди ваші SSL сертифікати:

- `cert.pem` - SSL сертифікат
- `key.pem` - приватний ключ

## Для розробки (самопідписаний)

Згенеруйте самопідписаний сертифікат:

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout key.pem \
    -out cert.pem \
    -subj "/C=UA/ST=Kyiv/L=Kyiv/O=University/OU=IT/CN=localhost"
```

Або використайте скрипт з кореня проекту:

```bash
./scripts/generate_ssl.sh
```

## Для Production

Використовуйте Let's Encrypt:

```bash
certbot certonly --standalone -d yourdomain.com
# Скопіюйте згенеровані файли в цю директорію
cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem ./cert.pem
cp /etc/letsencrypt/live/yourdomain.com/privkey.pem ./key.pem
```

**УВАГА**: Файли `cert.pem` та `key.pem` додані в `.gitignore` і НЕ повинні комітитися в репозиторій!
