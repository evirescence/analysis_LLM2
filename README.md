# Movie Analysis Pipeline

Пайплайн автоматически читает данные о фильмах из CSV-файла, отправляет описания в LLM через API и возвращает структурированный анализ каждого фильма в формате JSON.

---

## Задача

**Извлечение характеристик из описаний фильмов.**

Для каждого фильма модель определяет:
- настроение (`mood`)
- целевую аудиторию (`target_audience`)
- основные темы (`themes`)
- кому подойдёт (`recommended_for`)
- сложность (`complexity`)
- наличие неожиданного поворота сюжета (`has_twist`)

---

## Стек

| Компонент | Значение |
|-----------|----------|
| Язык | Python 3.10+ |
| LLM API | HuggingFace Inference Router |
| Модель | `deepseek-ai/DeepSeek-V4-Pro:novita` |
| Эндпоинт | `https://router.huggingface.co/v1` (OpenAI-совместимый) |
| SDK | `openai` (опционально) или `urllib` из stdlib |

---

## Структура проекта

```
.
├── lab2.py                      # основной скрипт пайплайна
├── mymoviedb.csv                # входные данные (фильмы)
├── movies_analyzed_hf.json      # выходные данные (создаётся автоматически)
└── README.md
```

---

## Установка и запуск

### 1. Клонировать / скопировать файлы

Убедитесь, что `lab2.py` и `mymoviedb.csv` лежат в одной папке.

### 2. Установить зависимости

```bash
pip install openai
```

### 3. Получить токен HuggingFace

1. Зайдите на [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
2. Создайте токен с правами **Read**
3. Скопируйте токен вида `hf_xxxxxxxxxxxxxxxx`

### 4. Задать токен

**Windows (cmd):**
```cmd
set HF_TOKEN=hf_xxxxxxxxxxxxxxxx
```

Или прописать прямо в скрипте (строка 20):
```python
HF_TOKEN = "hf_xxxxxxxxxxxxxxxx"
```

### 5. Запустить

```bash
python lab2.py
```

---

## Конфигурация

В начале файла `lab2.py` можно изменить параметры:

```python
CSV_PATH      = "mymoviedb.csv"   # путь к входному CSV
OUTPUT_PATH   = "movies_analyzed_hf.json"  # путь к выходному JSON
MODEL         = "deepseek-ai/DeepSeek-V4-Pro:novita"
BATCH_SIZE    = 1      # фильмов за один запрос (1 — безопаснее для content filter)
MAX_MOVIES    = 20     # сколько фильмов обработать (убрать лимит: float('inf'))
DELAY_SECONDS = 1.0    # пауза между запросами (сек)
MAX_RETRIES   = 3      # повторов при пустом ответе
```

---

## Входные данные

Файл `mymoviedb.csv`. Используемые столбцы:

| Столбец | Тип | Описание |
|---------|-----|----------|
| `Title` | str | Название фильма |
| `Overview` | str | Описание сюжета |
| `Genre` | str | Жанры через запятую |
| `Vote_Average` | float | Средняя оценка (0–10) |
| `Release_Date` | str | Дата выхода |

**Пример строк из CSV:**

```
Title,Genre,Vote_Average,Release_Date,Overview
Spider-Man: No Way Home,"Action, Adventure, Science Fiction",8.3,2021-12-15,"Peter Parker is unmasked and no longer able to separate his normal life..."
The Batman,"Crime, Mystery, Thriller",8.1,2022-03-01,"In his second year of fighting crime, Batman uncovers corruption in Gotham City..."
No Exit,Thriller,6.3,2022-02-25,"Stranded at a rest stop in the mountains during a blizzard, a recovering addict discovers..."
```

---

## Выходные данные

Файл `movies_analyzed_hf.json`:

```json
{
  "meta": {
    "total_processed": 18,
    "total_failed": 2,
    "failed_titles": ["No Exit", "Texas Chainsaw Massacre"],
    "model": "deepseek-ai/DeepSeek-V4-Pro:novita",
    "provider": "novita via huggingface router",
    "source": "mymoviedb.csv"
  },
  "movies": [
    {
      "title": "Spider-Man: No Way Home",
      "mood": "adventurous",
      "target_audience": "all_ages",
      "themes": ["identity", "sacrifice", "multiverse", "friendship"],
      "recommended_for": "Fans of superhero films who enjoy emotional storytelling alongside spectacular action.",
      "complexity": "moderate",
      "has_twist": true,
      "vote_average": "8.3",
      "release_date": "2021-12-15",
      "genre": "Action, Adventure, Science Fiction"
    },
    {
      "title": "The Batman",
      "mood": "dark",
      "target_audience": "adults",
      "themes": ["corruption", "justice", "identity", "crime"],
      "recommended_for": "Viewers who enjoy gritty detective noir with psychological depth.",
      "complexity": "complex",
      "has_twist": true,
      "vote_average": "8.1",
      "release_date": "2022-03-01",
      "genre": "Crime, Mystery, Thriller"
    }
  ]
}
```

### Поля результата

| Поле | Возможные значения |
|------|--------------------|
| `mood` | `uplifting`, `dark`, `thrilling`, `romantic`, `comedic`, `dramatic`, `mysterious`, `adventurous`, `scary` |
| `target_audience` | `children`, `family`, `teens`, `adults`, `all_ages` |
| `themes` | массив из 2–4 строк |
| `recommended_for` | одно предложение |
| `complexity` | `simple`, `moderate`, `complex` |
| `has_twist` | `true` / `false` |
| `vote_average` | из исходного CSV |
| `release_date` | из исходного CSV |
| `genre` | из исходного CSV |

---
