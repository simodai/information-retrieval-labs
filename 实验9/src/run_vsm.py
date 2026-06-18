import argparse
import json
import math
import re
from collections import Counter, defaultdict


def tokenize(text):
    text = text.lower()
    return re.findall(r"[\u4e00-\u9fff]|[a-z0-9]+", text)


def read_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_tfidf(corpus):
    doc_tokens = {}
    df = Counter()
    for doc in corpus:
        text = f"{doc.get('title', '')} {doc.get('text', '')}"
        tokens = tokenize(text)
        doc_tokens[doc["_id"]] = tokens
        df.update(set(tokens))

    n_docs = len(corpus)
    vectors = {}
    norms = {}
    for docid, tokens in doc_tokens.items():
        tf = Counter(tokens)
        vec = {}
        for term, count in tf.items():
            idf = math.log((n_docs + 1) / (df[term] + 1)) + 1
            vec[term] = count * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vectors[docid] = vec
        norms[docid] = norm
    return vectors, norms, df, n_docs


def query_vector(text, df, n_docs):
    tf = Counter(tokenize(text))
    vec = {}
    for term, count in tf.items():
        idf = math.log((n_docs + 1) / (df.get(term, 0) + 1)) + 1
        vec[term] = count * idf
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return vec, norm


def cosine(qvec, qnorm, dvec, dnorm):
    if len(qvec) > len(dvec):
        qvec, dvec = dvec, qvec
    dot = sum(weight * dvec.get(term, 0.0) for term, weight in qvec.items())
    return dot / (qnorm * dnorm)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="data/custom/queries.jsonl")
    parser.add_argument("--corpus", default="data/custom/corpus.jsonl")
    parser.add_argument("--output", default="runs/vsm.tsv")
    parser.add_argument("--topk", type=int, default=50)
    args = parser.parse_args()

    queries = read_jsonl(args.queries)
    corpus = read_jsonl(args.corpus)
    doc_vectors, doc_norms, df, n_docs = build_tfidf(corpus)

    with open(args.output, "w", encoding="utf-8") as out:
        out.write("query_id\tdoc_id\tscore\trank\n")
        for query in queries:
            qvec, qnorm = query_vector(query["text"], df, n_docs)
            scored = []
            for doc in corpus:
                docid = doc["_id"]
                score = cosine(qvec, qnorm, doc_vectors[docid], doc_norms[docid])
                scored.append((docid, score))
            scored.sort(key=lambda x: (x[1], x[0]), reverse=True)
            for rank, (docid, score) in enumerate(scored[: args.topk], start=1):
                out.write(f"{query['_id']}\t{docid}\t{score:.8f}\t{rank}\n")

    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()

