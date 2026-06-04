import csv
import json
import os
import time
from pathlib import Path

CSV_PATH      = "mymoviedb.csv"
OUTPUT_PATH   = "movies_analyzed_hf.json"
MODEL         = "deepseek-ai/DeepSeek-V4-Pro:novita"
BATCH_SIZE    = 1
MAX_MOVIES    = 20
DELAY_SECONDS = 1.0
MAX_RETRIES   = 3

HF_BASE_URL   = "https://router.huggingface.co/v1"
HF_TOKEN      = os.environ.get("HF_TOKEN", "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")

SYSTEM_PROMPT = """You are a film database assistant. Analyze each movie's metadata and return structured data:

Return ONLY a valid JSON array. each element must have exactly these fields:
{
  "title": "exact movie title from input",
  "mood": "one of: uplifting, dark, thrilling, romantic, comedic, dramatic, mysterious, adventurous, scary",
  "target_audience": "one of: children, family, teens, adults, all_ages",
  "themes": ["2 to 4 short theme strings"],
  "recommended_for": "one sentence describing the ideal viewer",
  "complexity": "one of: simple, moderate, complex",
  "has_twist": true or false
}

No markdown, no explanation, only the JSON array"""


def load_movies(path: str, limit: int) -> list[dict]:
    movies = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if i >= limit:
                break
            movies.append({
                "title":        row["Title"].strip(),
                "overview":     row["Overview"].strip(),
                "genre":        row.get("Genre", "").strip(),
                "vote_average": row.get("Vote_Average", ""),
                "release_date": row.get("Release_Date", ""),
            })
    print(f"[+] Загружено {len(movies)} фильмов из {path}")
    return movies


def build_messages(batch: list[dict]) -> list[dict]:
    user_content = "\n---\n".join(
        f"TITLE: {m['title']}\nGENRE: {m['genre']}\nOVERVIEW: {m['overview']}"
        for m in batch
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": user_content},
    ]


def call_llm(messages: list[dict]) -> str:
    try:
        from openai import OpenAI
        client = OpenAI(base_url=HF_BASE_URL, api_key=HF_TOKEN)
        completion = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=600,
            temperature=0.1,
        )
        return completion.choices[0].message.content or ""
    except ImportError:
        import urllib.request
        payload = json.dumps({
            "model": MODEL, "messages": messages,
            "max_tokens": 600, "temperature": 0.1,
        }).encode()
        req = urllib.request.Request(
            f"{HF_BASE_URL}/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {HF_TOKEN}"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            body = json.loads(resp.read())
        return body["choices"][0]["message"]["content"] or ""


def parse_json_response(raw: str) -> list[dict]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        parts = cleaned.split("```")
        cleaned = parts[1] if len(parts) > 1 else cleaned
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())


def call_with_retry(batch: list[dict]) -> list[dict] | None:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            messages = build_messages(batch)
            raw = call_llm(messages)

            if not raw.strip():
                print(f"    [пустой ответ, попытка {attempt}/{MAX_RETRIES}]")
                time.sleep(2 * attempt)
                continue

            return parse_json_response(raw)

        except json.JSONDecodeError as e:
            print(f"    [JSON ошибка попытка {attempt}/{MAX_RETRIES}]: {e}")
            print(f"    raw: {raw[:150]!r}")
            time.sleep(2 * attempt)
        except Exception as e:
            print(f"    [ошибка попытка {attempt}/{MAX_RETRIES}]: {e}")
            time.sleep(2 * attempt)

    return None


def enrich(analyzed: list[dict], original_map: dict) -> list[dict]:
    result = []
    for item in analyzed:
        orig = original_map.get(item.get("title", ""), {})
        result.append({**item,
                        "vote_average": orig.get("vote_average"),
                        "release_date": orig.get("release_date"),
                        "genre":        orig.get("genre")})
    return result


def main():
    print("=" * 60)
    print("  MOVIE ANALYSIS PIPELINE")
    print(f"  Model : {MODEL}")
    print(f"  API   : {HF_BASE_URL}")
    print(f"  Batch : {BATCH_SIZE} фильм(ов), retries: {MAX_RETRIES}")
    print("=" * 60)

    movies = load_movies(CSV_PATH, MAX_MOVIES)
    original_map = {m["title"]: m for m in movies}

    all_results: list[dict] = []
    failed: list[str] = []
    batches = [movies[i:i + BATCH_SIZE] for i in range(0, len(movies), BATCH_SIZE)]

    for idx, batch in enumerate(batches, start=1):
        title = batch[0]["title"]
        print(f"\n[{idx:2d}/{len(batches)}] {title}")

        parsed = call_with_retry(batch)

        if parsed:
            enriched = enrich(parsed, original_map)
            all_results.extend(enriched)
            print(f"       ✓ ok  →  mood={parsed[0].get('mood')}, "
                  f"audience={parsed[0].get('target_audience')}")
        else:
            print(f"       ✗ пропущен после {MAX_RETRIES} попыток")
            failed.append(title)

        if idx < len(batches):
            time.sleep(DELAY_SECONDS)

    output = {
        "meta": {
            "total_processed": len(all_results),
            "total_failed":    len(failed),
            "failed_titles":   failed,
            "model":           MODEL,
            "provider":        "novita via huggingface router",
            "source":          CSV_PATH,
        },
        "movies": all_results,
    }
    Path(OUTPUT_PATH).parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n{'=' * 60}")
    print(f"Обработано : {len(all_results)}/{len(movies)}")
    if failed:
        print(f"Пропущено  : {len(failed)} → {failed}")
    print(f"Сохранено  : {OUTPUT_PATH}")
    print("=" * 60)

    if all_results:
        print("\nПример первой записи:")
        print(json.dumps(all_results[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()