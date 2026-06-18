import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

import re
import json
import jieba

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TEXT_DIR = os.path.join(BASE_DIR, "text_pages")
TOKENIZED_DIR = os.path.join(BASE_DIR, "tokenized_pages")
DICT_FILE = os.path.join(os.path.dirname(BASE_DIR), "实验3", "Dict.txt")

STOPWORDS_DEFAULT = {
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "他", "她", "它", "们", "那", "些",
    "所", "为", "所以", "因为", "但是", "然而", "而且", "或者", "如果",
    "虽然", "可以", "这个", "那个", "什么", "怎么", "怎样", "如何", "哪",
    "吗", "呢", "吧", "啊", "呀", "哦", "嗯", "哈", "哇", "呵", "嘿",
    "与", "及", "之", "以", "则", "而", "且", "或", "但", "从", "被",
    "把", "向", "对", "将", "让", "给", "比", "除了", "除了", "还",
    "又", "再", "才", "便", "即", "却", "只", "仅", "等等", "等",
    "www", "com", "cn", "org", "net", "html", "htm", "http", "https",
    "nbsp", "amp", "quot", "gt", "lt", "copy", "reg",
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "can", "shall", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "through", "during",
    "before", "after", "above", "below", "between", "under", "again",
    "further", "then", "once", "here", "there", "when", "where", "why",
    "how", "all", "both", "each", "few", "more", "most", "other",
    "some", "such", "only", "own", "same", "so", "than", "too",
    "very", "just", "now", "also",
}


def load_dict(dict_path=None):
    if dict_path is None:
        dict_path = DICT_FILE
    word_dict = set()
    max_len = 0
    if os.path.exists(dict_path):
        with open(dict_path, "r", encoding="utf-8", errors="ignore") as f:
            header = f.readline().strip().split()
            if len(header) >= 2:
                max_len = int(header[1])
            for line in f:
                word = line.strip()
                if word:
                    word_dict.add(word)
    return word_dict, max_len


def forward_max_match(sentence, word_dict, max_len):
    result = []
    i = 0
    while i < len(sentence):
        matched = False
        for length in range(max_len, 0, -1):
            chunk = sentence[i:i + length]
            if chunk in word_dict:
                result.append(chunk)
                i += length
                matched = True
                break
        if not matched:
            result.append(sentence[i])
            i += 1
    return result


def split_sentences(text):
    text = re.sub(r'([。！？!?\n])', r'\1<SPLIT>', text)
    text = re.sub(r'([；;])', r'\1<SPLIT>', text)
    parts = text.split("<SPLIT>")
    sentences = []
    for part in parts:
        part = part.strip()
        if part and len(part) >= 2:
            sentences.append(part)
    return sentences


def tokenize_sentence(sentence, stopwords, use_jieba=True):
    if use_jieba:
        words = list(jieba.cut(sentence, cut_all=False))
    else:
        word_dict, max_len = load_dict()
        words = forward_max_match(sentence, word_dict, max_len)

    result = []
    for w in words:
        w = w.strip()
        if not w or len(w) <= 1 and not w.isalpha() and not w.isdigit():
            continue
        if re.fullmatch(r"[\s\t\r\n]+", w):
            continue
        if re.fullmatch(r"[^\w\u4e00-\u9fff]+", w):
            continue
        if w.lower() in stopwords:
            continue
        if re.fullmatch(r"\d+", w) and len(w) > 4:
            continue
        result.append(w)
    return result


def process_text_file(filepath, stopwords, use_jieba=True):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    title = ""
    title_match = re.match(r"^title:\s*(.+)$", content, re.M)
    if title_match:
        title = title_match.group(1).strip()

    separator_index = content.find("-" * 50)
    if separator_index != -1:
        text = content[separator_index + 50:].strip()
    else:
        text = content.strip()

    sentences = split_sentences(text)
    tokenized_sentences = []
    for sent in sentences:
        tokens = tokenize_sentence(sent, stopwords, use_jieba)
        if tokens:
            tokenized_sentences.append({
                "sentence": sent,
                "tokens": tokens
            })

    return title, tokenized_sentences


def batch_tokenize(stopwords, use_jieba=True):
    os.makedirs(TOKENIZED_DIR, exist_ok=True)

    if not os.path.exists(TEXT_DIR):
        print(f"TEXT目录不存在: {TEXT_DIR}")
        return

    files = sorted([f for f in os.listdir(TEXT_DIR) if f.endswith(".txt")])
    if not files:
        print("TEXT目录中没有找到txt文件")
        return

    for i, filename in enumerate(files):
        filepath = os.path.join(TEXT_DIR, filename)
        try:
            title, tokenized_sentences = process_text_file(
                filepath, stopwords, use_jieba
            )
        except Exception as e:
            print(f"处理文件 {filename} 失败: {e}")
            continue

        output_name = filename.replace(".txt", ".json")
        output_path = os.path.join(TOKENIZED_DIR, output_name)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump({
                "filename": filename,
                "title": title,
                "sentences": tokenized_sentences
            }, f, ensure_ascii=False, indent=2)

        if (i + 1) % 50 == 0 or i == len(files) - 1:
            print(f"已处理 {i + 1}/{len(files)} 个文件")


def main(stopwords=None, use_jieba=True):
    if stopwords is None:
        stopwords = STOPWORDS_DEFAULT
    print("开始分句、分词处理...")
    print(f"源目录: {TEXT_DIR}")
    print(f"输出目录: {TOKENIZED_DIR}")
    print(f"分词模式: {'jieba' if use_jieba else '最大匹配分词'}")
    batch_tokenize(stopwords, use_jieba)
    print("分句、分词处理完成！")


if __name__ == "__main__":
    main()
