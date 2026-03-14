import requests
import re

# 正确数据源
URL_2 = "https://raw.githubusercontent.com/orgtre/google-books-ngram-frequency/main/ngrams/English/2-grams_en.csv"
URL_3 = "https://raw.githubusercontent.com/orgtre/google-books-ngram-frequency/main/ngrams/English/3-grams_en.csv"

def camel_case(phrase: str) -> str:
    parts = phrase.strip().lower().split()
    return parts[0] + ''.join(p.capitalize() for p in parts[1:])

def fetch_unique_ngrams(url: str, top_n: int) -> set[str]:
    print(f"📥 Fetching: {url}")
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"❌ Fetch failed: {e}")
        return set()
    
    lines = resp.text.strip().splitlines()
    seen = set()
    phrases = set()

    for line in lines[1:]:  # 跳过 header
        cols = line.split(';')
        if len(cols) < 1:
            continue
        phrase = cols[0].strip()
        if phrase in seen:
            continue  # 去重
        if re.fullmatch(r"[a-zA-Z ]+", phrase):
            seen.add(phrase)
            camel = camel_case(phrase)
            phrases.add(camel)
            if len(phrases) >= top_n:
                break

    print(f"✅ 提取 {len(phrases)} 条 CamelCase 短语")
    return phrases

def main():
    phrases_2gram = fetch_unique_ngrams(URL_2, 5000)
    phrases_3gram = fetch_unique_ngrams(URL_3, 3000)

    all_phrases = phrases_2gram | phrases_3gram
    print(f"\n✨ 总共短语数（去重后）：{len(all_phrases)}")

    with open("phrasesCamelCase.txt", "w", encoding="utf-8") as f:
        for phrase in sorted(all_phrases):
            f.write(phrase + "\n")

    print("📄 文件已保存为 phrasesCamelCase.txt")

if __name__ == "__main__":
    main()
