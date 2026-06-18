import json
import math
from collections import defaultdict
import os
import re

# 加载倒排索引
def load_inverted_index(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

# 加载摘要信息
def load_doc_summaries(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

# 分词函数（简单最大匹配分词）
def tokenize(query, dictionary):
    tokens = []
    max_len = max(len(word) for word in dictionary)
    i = 0
    while i < len(query):
        matched = False
        for j in range(max_len, 0, -1):
            if query[i:i+j] in dictionary:
                tokens.append(query[i:i+j])
                i += j
                matched = True
                break
        if not matched:
            tokens.append(query[i])
            i += 1
    return tokens

# 计算TF-IDF
def compute_tf_idf(inverted_index, total_docs):
    tf_idf = defaultdict(dict)
    idf = {}

    for term, postings in inverted_index.items():
        df = len(postings)
        idf[term] = math.log10(total_docs / df)
        for doc_id in postings:  # 假设词频为1
            tf = 1
            tf_idf[doc_id][term] = (1 + math.log10(tf)) * idf[term]

    return tf_idf, idf

# 构建向量
def build_vectors(query_tokens, tf_idf, idf):
    query_vector = {term: idf.get(term, 0) for term in query_tokens}
    doc_vectors = tf_idf
    return query_vector, doc_vectors

# 计算余弦相似度
def cosine_similarity(query_vector, doc_vectors):
    scores = {}
    for doc_id, vector in doc_vectors.items():
        numerator = sum(query_vector.get(term, 0) * weight for term, weight in vector.items())
        query_norm = math.sqrt(sum(weight**2 for weight in query_vector.values()))
        doc_norm = math.sqrt(sum(weight**2 for weight in vector.values()))
        if query_norm * doc_norm > 0:
            scores[doc_id] = numerator / (query_norm * doc_norm)
    return scores

# 新增：从原始文件中提取包含关键词的句子
def get_dynamic_summary(doc_name, query_tokens, corpus_path):
    file_path = os.path.join(corpus_path, doc_name)
    if not os.path.exists(file_path):
        return []

    relevant_sentences = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # 连同换行一块分割，提高准确性
            sentences = [s.strip() for s in content.replace('！', '。').replace('？', '。').replace('\n', '。').split('。') if s.strip()]
            
            for s in sentences:
                if any(token in s for token in query_tokens):
                    if s + "。" not in relevant_sentences:
                        relevant_sentences.append(s + "。")
    except Exception as e:
        print(f"读取文件 {doc_name} 出错: {e}")
    
    return relevant_sentences

# 主函数
def main():
    inverted_index_path = 'c:/Users/gjd2023/Desktop/大三下/大三下/E信息检索/实验7/source/inverted_index.json'
    doc_summaries_path = 'c:/Users/gjd2023/Desktop/大三下/大三下/E信息检索/实验7/source/doc_id_map.json'
    output_folder = 'c:/Users/gjd2023/Desktop/大三下/大三下/E信息检索/实验7/cos_sort'
    corpus_path = 'c:/Users/gjd2023/Desktop/大三下/大三下/E信息检索/实验7/source/result_1000'
    total_docs = 1000
    query = input("请输入查询：")

    # 加载倒排索引
    inverted_index = load_inverted_index(inverted_index_path)

    # 加载文档摘要
    doc_summaries = load_doc_summaries(doc_summaries_path)

    # 构建词典
    dictionary = set(inverted_index.keys())

    # 分词
    query_tokens = tokenize(query, dictionary)

    # 计算TF-IDF
    tf_idf, idf = compute_tf_idf(inverted_index, total_docs)

    # 构建向量
    query_vector, doc_vectors = build_vectors(query_tokens, tf_idf, idf)

    # 计算余弦相似度
    scores = cosine_similarity(query_vector, doc_vectors)

    # 排序并输出结果
    sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    # 确保输出文件夹存在
    os.makedirs(output_folder, exist_ok=True)
    # 将查询中不能作为文件名的特殊字符替换为下划线
    safe_query = re.sub(r'[\\/*?:"<>|]', "_", query)
    output_file = os.path.join(output_folder, f"{safe_query}.txt")

    # 严格按照图片格式写入
    with open(output_file, 'w', encoding='utf-8') as f:
        # 1. 写入文件头部统计信息
        f.write(f"查询语句: {query}\n")
        f.write(f"匹配的文件数: {len(sorted_docs)}\n")
        f.write("====================================================\n")

        # 2. 遍历并写入每个匹配文档的信息
        for doc_id, score in sorted_docs:
            doc_id_str = str(doc_id)
            # 从doc_id_map中获取实际文件名
            doc_name = doc_summaries.get(doc_id_str, f"{doc_id_str}.txt")
            if not doc_name.endswith('.txt'):
                doc_name += '.txt'

            # 写入标题行
            f.write(f"文件名: {doc_name} (序号: {doc_id_str}) 相关度: {score:.4f}\n")

            # 3. 动态提取摘要输出
            sentences = get_dynamic_summary(doc_name, query_tokens, corpus_path)

            if sentences:
                if len(sentences) == 1:
                    f.write(f"摘要: {sentences[0]}\n")
                else:
                    f.write("摘要:\n")
                    for i, sentence in enumerate(sentences[:5], 1):  # 限制最多输出5句摘要
                        f.write(f" {i}. {sentence}\n")
            else:
                f.write("摘要: \n")

            # 写入条目之间的分隔线
            f.write("----------------------------------------------------\n")

        print(f"处理完成，结果已保存至：{output_file}")

if __name__ == "__main__":
    main()
