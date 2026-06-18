import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

import re
import json
import math
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INDEX_PATH = os.path.join(BASE_DIR, "inverted_index.json")
DOC_MAP_PATH = os.path.join(BASE_DIR, "doc_id_map.json")
TOKENIZED_DIR = os.path.join(BASE_DIR, "tokenized_pages")
TEXT_DIR = os.path.join(BASE_DIR, "text_pages")


def load_resources(index_path=None, doc_map_path=None):
    if index_path is None:
        index_path = INDEX_PATH
    if doc_map_path is None:
        doc_map_path = DOC_MAP_PATH

    with open(index_path, "r", encoding="utf-8") as f:
        inverted_index = json.load(f)
    with open(doc_map_path, "r", encoding="utf-8") as f:
        doc_id_map = json.load(f)

    return inverted_index, doc_id_map


def compute_tf_idf(inverted_index, total_docs):
    tf_idf = defaultdict(dict)
    idf = {}

    for term, postings in inverted_index.items():
        df = len(postings)
        idf[term] = math.log10(total_docs / df) if df > 0 else 0
        for doc_id in postings:
            tf = 1
            tf_idf[str(doc_id)][term] = (1 + math.log10(tf)) * idf[term]

    return tf_idf, idf


def cosine_similarity(query_vector, doc_vectors):
    scores = {}
    query_norm = math.sqrt(sum(w ** 2 for w in query_vector.values()))
    if query_norm == 0:
        return scores

    for doc_id, vector in doc_vectors.items():
        numerator = sum(
            query_vector.get(term, 0) * weight
            for term, weight in vector.items()
        )
        doc_norm = math.sqrt(sum(w ** 2 for w in vector.values()))
        if doc_norm > 0:
            scores[doc_id] = numerator / (query_norm * doc_norm)

    return scores


def get_snippets(doc_name, query_tokens, tokenized_dir=None, text_dir=None):
    if tokenized_dir is None:
        tokenized_dir = TOKENIZED_DIR

    json_name = doc_name
    for ext in [".html", ".htm", ".txt"]:
        if json_name.endswith(ext):
            json_name = json_name[:-len(ext)] + ".json"
            break
    if not json_name.endswith(".json"):
        json_name += ".json"

    json_path = os.path.join(tokenized_dir, json_name)
    if not os.path.exists(json_path):
        return [], ""

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return [], ""

    title = data.get("title", "")
    matched_sentences = []

    for sent_data in data.get("sentences", []):
        sentence = sent_data.get("sentence", "")
        tokens = sent_data.get("tokens", [])
        if any(qt in tokens for qt in query_tokens):
            highlighted = highlight_query(sentence, query_tokens)
            matched_sentences.append(highlighted)

    return matched_sentences, title


def highlight_query(sentence, query_tokens):
    result = sentence
    for token in sorted(query_tokens, key=len, reverse=True):
        pattern = re.compile(re.escape(token), re.IGNORECASE)
        result = pattern.sub(f"#{token}#", result)
    return result


def search(query_tokens, inverted_index=None, doc_id_map=None, top_n=20):
    if inverted_index is None or doc_id_map is None:
        inverted_index, doc_id_map = load_resources()

    total_docs = len(doc_id_map)
    tf_idf, idf = compute_tf_idf(inverted_index, total_docs)

    query_vector = {}
    for token in query_tokens:
        if token in idf:
            query_vector[token] = idf[token]

    if not query_vector:
        return []

    scores = cosine_similarity(query_vector, tf_idf)
    sorted_results = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    results = []
    for doc_id_str, score in sorted_results[:top_n]:
        if score <= 0:
            continue
        doc_name = doc_id_map.get(doc_id_str, f"{doc_id_str}.txt")
        html_name = doc_name.replace(".txt", ".html")
        snippets, title = get_snippets(html_name, query_tokens)
        display_title = title if title else html_name
        results.append({
            "doc_id": doc_id_str,
            "doc_name": html_name,
            "title": display_title,
            "score": round(score, 4),
            "snippets": snippets[:5]
        })

    return results


def main():
    inverted_index, doc_id_map = load_resources()
    total_docs = len(doc_id_map)

    print(f"已加载倒排索引: {len(inverted_index)} 个词项, {total_docs} 个文档")
    print("网页排序模块就绪（作为查询模块的支撑模块）\n")

    while True:
        query = input("请输入查询词（输入 q 退出）: ").strip()
        if query.lower() == "q":
            break
        if not query:
            continue

        query_tokens = list(jieba_tokens_for_query(query, inverted_index))
        results = search(query_tokens, inverted_index, doc_id_map)

        if not results:
            print("未找到匹配结果。\n")
            continue

        print(f"\n找到 {len(results)} 个结果:\n")
        for r in results:
            print(f"[{r['score']:.4f}] {r['title']} ({r['doc_name']})")
            if r["snippets"]:
                for snip in r["snippets"][:3]:
                    print(f"    {snip}")
            print("-" * 60)
        print()


def jieba_tokens_for_query(query, inverted_index):
    import jieba
    dictionary = set(inverted_index.keys())
    tokens = list(jieba.cut(query, cut_all=False))
    result = []
    for t in tokens:
        t = t.strip()
        if t and t in dictionary:
            result.append(t)
    return result


if __name__ == "__main__":
    main()
