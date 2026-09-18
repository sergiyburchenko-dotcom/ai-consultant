# Як створити та завантажити 3D аватар

## Поточна архітектура

Система підтримує два режими аватара:
- **2D** — LivePortrait (анімація обличчя з фото)
- **3D** — Three.js + VRM ( повноцінна 3D модель)

Зараз використовується **billboard-режим** — фото Ейнштейна в 3D просторі з lip-sync.

---

## Спосіб 1: VRoid Studio (найпростіший, аніме-стиль)

### Крок 1: Встановіть VRoid Studio
- Завантажте з https://vroid.com/studio
- Доступно для Windows, macOS
- Безкоштовно

### Крок 2: Створіть аватар
1. Відкрийте VRoid Studio
2. Оберіть шаблон (або створіть з нуля)
3. Налаштуйте зовнішність:
   - Форма обличчя
   - Очі, ніс, рот
   - Волосся
   - Одяг
4. Експортуйте у VRM 0.x або VRM 1.0

### Крок 3: Завантажте на сервер
```bash
# З сервера (port 22382):
scp -P 22382 -i ~/.ssh/id_ed25519 avatar.vrm admin2@csai02.srv.karazin.ua:/opt/ai-consultant/frontend/public/models/avatar.vrm

# Перезапустіть frontend:
ssh -p 22382 -i ~/.ssh/id_ed25519 admin2@csai02.srv.karazin.ua \
  "docker compose -f /opt/ai-consultant/docker-compose.yml up -d frontend"
```

### Крок 4: Перевірте
Відкрийте `/chat` — 3D аватар повинен завантажитися автоматично.

---

## Спосіб 2: Meshy.ai (AI, фото → 3D)

### Крок 1: Створіть акаунт
- Перейдіть на https://www.meshy.ai
- Зареєструйтесь (безкоштовно: 200 кредитів/місяць)

### Крок 2: Згенеруйте 3D модель
1. Оберіть "Image to 3D"
2. Завантажте фото Ейнштейна
3. Натисніть "Generate"
4. Зачекайте 1-3 хвилини

### Крок 3: Завантажте GLB
1. Оберіть найкращий варіант
2. Натисніть "Download" → формат **GLB**
3. Перейменуйте файл в `avatar.glb`

### Крок 4: Конвертуйте GLB → VRM

#### Варіант A: Blender (безкоштовно)
1. Встановіть Blender https://www.blender.org
2. Встановіть VRM плагін: https://github.com/saturday06/VRM_Addon_for_Blender
3. Відкрийте Blender → File → Import → glTF 2.0
4. Імпортуйте `avatar.glb`
5. Додайте скелет (Armature) з Human MetaRig
6. File → Export → VRM 0.x
7. Збережіть як `avatar.vrm`

#### Варіант B: Online конвертер
- https://vrm.dev/en/ (офіційний VRM сайт)
- Завантажте GLB → отримайте VRM

### Крок 5: Завантажте VRM на сервер
```bash
scp -P 22382 -i ~/.ssh/id_ed25519 avatar.vrm admin2@csai02.srv.karazin.ua:/opt/ai-consultant/frontend/public/models/avatar.vrm

ssh -p 22382 -i ~/.ssh/id_ed25519 admin2@csai02.srv.karazin.ua \
  "docker compose -f /opt/ai-consultant/docker-compose.yml up -d frontend"
```

---

## Спосіб 3: Tripo3D (AI, фото → 3D)

### Крок 1: Створіть акаунт
- Перейдіть на https://studio.tripo3d.ai
- Зареєструйтесь (безкоштовний тариф)

### Крок 2: Згенеруйте модель
1. "Image to 3D"
2. Завантажте фото
3. Зачекайте результат

### Крок 3: Завантажте GLB → конвертуйте в VRM
(див. Спосіб 2, Крок 4)

---

## Спосіб 4: Blender з нуля (найбільший контроль)

### Крок 1: Створіть модель
1. Встановіть Blender + VRM плагін
2. Створіть 3D-модель голови/обличчя
3. Додайте текстури (можна з фото)
4. Додайте скелет (rigging)
5. Експортуйте у VRM

### Поради щодо текстур
- Зробіть UV-розгортку моделі
- Використайте фото як текстуру
- Налаштуйте MToon shader для аніме-стилю

---

## Вимоги до VRM файлу

| Параметр | Значення |
|----------|----------|
| Формат | VRM 0.x або VRM 1.0 |
| Скелет | Humanoid (стандартний VRM) |
| Розмір | < 10 MB (бажано < 5 MB) |
| Морфи | aa, ih, ou, ee, oh (для lip-sync) |
| Текстури | PNG/JPEG, < 2048x2048 |

---

## Структура файлів на сервері

```
/opt/ai-consultant/
├── frontend/
│   └── public/
│       ├── models/
│       │   └── avatar.vrm        ← 3D модель (автовизначення)
│       └── einstein.jpg          ← fallback фото
└── avatar-service/
    └── assets/
        └── consultant_avatar.jpg ← 2D avatar (LivePortrait)
```

---

## Автовизначення режиму

Код автоматично визначає тип аватара:

1. **Якщо є `/models/avatar.vrm`** → 3D режим (Three.js + VRM)
2. **Якщо немає** → 2D fallback (LivePortrait) або billboard

Щоб переключити на 3D:
```bash
# Завантажте VRM файл:
scp -P 22382 avatar.vrm admin2@csai02.srv.karazin.ua:/opt/ai-consultant/frontend/public/models/avatar.vrm

# Перезапустіть:
ssh -p 22382 admin2@csai02.srv.karazin.ua "docker compose -f /opt/ai-consultant/docker-compose.yml up -d frontend"
```

Щоб повернути на 2D:
```bash
ssh -p 22382 admin2@csai02.srv.karazin.ua "rm /opt/ai-consultant/frontend/public/models/avatar.vrm && docker compose -f /opt/ai-consultant/docker-compose.yml up -d frontend"
```

---

## Тестування lip-sync

1. Відкрийте `/chat`
2. Напишіть повідомлення
3. Дочекайтеся відповіді + TTS
4. Аватар повинен:
   - Дивитися в камеру
   - "Дихати" (легка анімація)
   - Рухатися під час мовлення (lip-sync)

---

## Troubleshooting

### Аватар не завантажується
```bash
# Перевірте VRM файл:
ssh -p 22382 admin2@csai02.srv.karazin.ua "curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/models/avatar.vrm"
# Має бути 200
```

### Lip-sync не працює
- Перевірте, що TTS увімкнений в налаштуваннях
- Перевірте консоль браузера на помилки

### Чорний екран
- Перезавантажте сторінку (Ctrl+Shift+R)
- Перевірте, що VRM файл валідний (відкрийте в VRM Inspector)

## Zafiksovane rishennya: default avatar (P4-S1, 2026-09)
- 3D VRM za zamovchuvannyam: vrm:brunette (docker-compose build-arg + Dockerfile default + settings store fallback).
- 2D LivePortrait za zamovchuvannyam: consultant_avatar (okremyi pipeline).
- Realne foto konsultanta: VIDKLADENO. Vymogy: frontalnyi portret, neitralnyi fon, 1024px+, pipeline vrm-generator.
- Zmina defaulta vymagaye: onovyty 3 mistsya + perebuduvaty frontend (NEXT_PUBLIC_* bakes at build).

## 2D vs 3D split + P4-S2 QA (2026-09)
- Realtime path: 3D VRM (brunette) + frontend frequency lip-sync. Zero server GPU per frame.
- 2D LivePortrait: OFFLINE/PREVIEW ONLY. QA 1s audio -> 25 frames in 12.2s (RTF 12.2), no crash. VRAM 9710->10382MB (92% of 11GB). NEVER run together with LLM peak load.
- mediasoup FFmpeg broadcaster wired (VP8 RTP via PlainTransport). 2D fallback kept, not deleted.
