import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

import json
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TOKENIZED_DIR = os.path.join(BASE_DIR, "tokenized_pages")
INDEX_PATH = os.path.join(BASE_DIR, "inverted_index.json")
DOC_MAP_PATH = os.path.join(BASE_DIR, "doc_id_map.json")


def build_inverted_index(tokenized_dir=None):
    if tokenized_dir is None:
        tokenized_dir = TOKENIZED_DIR

    if not os.path.exists(tokenized_dir):
        print(f"分词目录不存在: {tokenized_dir}")
        return {}, {}

    files = sorted([f for f in os.listdir(tokenized_dir) if f.endswith(".json")])
    if not files:
        print("分词目录中没有找到JSON文件")
        return {}, {}

    inverted_index = defaultdict(list)
    doc_id_map = {}
    total_sentences = 0
    total_words = 0

    for doc_id, filename in enumerate(files, start=1):
        filepath = os.path.join(tokenized_dir, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"读取文件 {filename} 失败: {e}")
            continue

        html_filename = data.get("filename", filename.replace(".json", ".txt"))
        doc_id_map[str(doc_id)] = html_filename

        doc_tokens = set()
        for sent_data in data.get("sentences", []):
            tokens = sent_data.get("tokens", [])
            total_words += len(tokens)
            total_sentences += 1
            for token in tokens:
                doc_tokens.add(token)

        for token in doc_tokens:
            inverted_index[token].append(doc_id)

        if doc_id % 50 == 0 or doc_id == len(files):
            print(f"已处理文档: {doc_id}/{len(files)}")

    for token in inverted_index:
        inverted_index[token].sort()

    inverted_index = dict(inverted_index)

    return inverted_index, doc_id_map, total_sentences, total_words


def save_inverted_index(inverted_index, doc_id_map, index_path=None, doc_map_path=None):
    if index_path is None:
        index_path = INDEX_PATH
    if doc_map_path is None:
        doc_map_path = DOC_MAP_PATH

    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    os.makedirs(os.path.dirname(doc_map_path), exist_ok=True)

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(inverted_index, f, ensure_ascii=False, indent=2)

    with open(doc_map_path, "w", encoding="utf-8") as f:
        json.dump(doc_id_map, f, ensure_ascii=False, indent=2)

    return index_path, doc_map_path


def load_inverted_index(index_path=None, doc_map_path=None):
    if index_path is None:
        index_path = INDEX_PATH
    if doc_map_path is None:
        doc_map_path = DOC_MAP_PATH

    with open(index_path, "r", encoding="utf-8") as f:
        inverted_index = json.load(f)

    with open(doc_map_path, "r", encoding="utf-8") as f:
        doc_id_map = json.load(f)

    return inverted_index, doc_id_map


def main():
    print("开始构建倒排索引...")
    print(f"分词目录: {TOKENIZED_DIR}")

    inverted_index, doc_id_map, total_sentences, total_words = build_inverted_index()
    index_path, doc_map_path = save_inverted_index(inverted_index, doc_id_map)

    doc_count = len(doc_id_map)
    print(f"\n倒排索引构建完成！")
    print(f"网页（文档）数: {doc_count}")
    print(f"句子数: {total_sentences}")
    print(f"单词数: {total_words}")
    print(f"词项总数: {len(inverted_index)}")
    print(f"倒排索引已保存: {index_path}")
    print(f"文档映射已保存: {doc_map_path}")

    return {
        "doc_count": doc_count,
        "sentence_count": total_sentences,
        "word_count": total_words,
        "term_count": len(inverted_index)
    }


if __name__ == "__main__":
    main()
