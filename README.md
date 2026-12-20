# 🎮 Shorts Factory — "Gaming Funnies" (English)

Автоматический конвейер YouTube Shorts: **2 ролика в день, без участия человека**.
Контент на английском: озвучка, субтитры, заголовки, описания, теги.

---

## Для чайника: 4 шага

### Шаг 1. Установить Python (один раз)
Откройте https://www.python.org/downloads/ → большая жёлтая кнопка **Download Python** →
запустите скачанный файл → **поставьте галочку «Add python.exe to PATH» внизу окна** → **Install Now**.

### Шаг 2. Распаковать архив
Скачайте `shorts-factory-en.zip` из чата → правой кнопкой → «Извлечь все…» → Рабочий стол.
Внутри уже лежит ваш ключ `client_secret.json` — ничего вставлять вручную не нужно.

### Шаг 3. Два двойных клика
- **Windows:** `1-INSTALL-WINDOWS.bat` (подождать 1–2 минуты), затем `2-AUTH-WINDOWS.bat`
- **Mac:** `1-INSTALL-MAC.command`, затем `2-AUTH-MAC.command`
  (если Mac не даёт открыть — правой кнопкой → «Открыть» → «Открыть»)

Откроется браузер: выберите свой канал → «Google hasn't verified this app» →
**Advanced → Go to… → Allow**. В папке появится файл **SECRETS.txt** — в нём две длинные строки.

### Шаг 4. GitHub (только мышкой, в браузере)
1. https://github.com → зарегистрироваться.
2. Справа сверху **+** → **New repository** → имя `shorts-factory` → **Public** → **Create repository**.
3. На странице репозитория ссылка **uploading an existing file** → перетащите туда **всё**
   из папки `shorts-factory`, **кроме** файлов `client_secret.json`, `token.json`, `SECRETS.txt`
   → **Commit changes**.
4. **Settings → Secrets and variables → Actions → New repository secret**:
   - `YT_TOKEN` → первая строка из SECRETS.txt
   - `YT_CLIENT_SECRET` → вторая строка
5. Вкладка **Actions** → если просит, нажмите **I understand my workflows, go ahead and enable them** →
   слева **shorts-factory** → **Run workflow** → **Run workflow**.

Через 5 минут ролик появится в YouTube Studio → Контент (приватный, с датой публикации).
Дальше всё само: каждый день в 08:00 и 18:00 МСК.

---

## Проверка без загрузки
```bash
python -m src.main --dry-run             # собрать 1 ролик в out/... (не грузит)
python -m src.main --dry-run --count 2   # пачку
python -m src.stats                      # просмотры/лайки по загруженным
```

## Что менять под себя
| Файл | Что там |
|---|---|
| `content/jokes.yaml` | банк шуток (36 шт.): `id`, `tag`, `title`, `setup`, `punch` |
| `content/phrases.yaml` | хуки (24), добивки (12), концовки (12) |
| `config.yaml` | голос, темп, слоты публикации, субтитры, музыка, баннер |

## Лимиты и нюансы
- **Квота API**: 10 000 units/сутки, загрузка = 1600 → до ~6 роликов/сутки. Наши 2 — с запасом.
- **Расписание**: ролик грузится private + `publishAt`, YouTube открывает его сам.
- **OAuth**: токен живёт бесконечно, если приложение в статусе *In production*
  (OAuth consent screen → Publish app). В *Testing* — 7 дней.
- **Безопасность**: `client_secret.json`, `token.json`, `SECRETS.txt` в `.gitignore` — на GitHub их не загружайте.
  Ключ вы присылали в чат — после настройки нажмите **Reset secret** у клиента в Cloud Console и обновите `YT_CLIENT_SECRET` в секретах GitHub.
- **Авторские права**: фон и музыка генерируются кодом, озвучка — бесплатный TTS.

## Структура
```
1-INSTALL-WINDOWS.bat / 2-AUTH-WINDOWS.bat     кнопки для Windows
1-INSTALL-MAC.command / 2-AUTH-MAC.command     кнопки для Mac
config.yaml                настройки
requirements.txt
client_secret.json         ваш Desktop OAuth-ключ (в git не попадает)
content/jokes.yaml         36 шуток (EN)
content/phrases.yaml       хуки, добивки, концовки (EN)
src/                       код конвейера (main, script_gen, voice, visuals, music, captions, assemble, upload, stats)
scripts/load_creds.py      раскладывает секреты в CI
.github/workflows/         shorts.yml (2/день), stats.yml (раз в неделю)
state/state.json           память конвейера
```
