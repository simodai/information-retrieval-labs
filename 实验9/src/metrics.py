import math
from collections import defaultdict


def load_qrels(path):
    qrels = defaultdict(dict)
    with open(path, "r", encoding="utf-8") as f:
        header = f.readline().strip().split("\t")
        has_header = header[:3] == ["query-id", "corpus-id", "score"]
        if not has_header:
            f.seek(0)
        for line in f:
            line = line.strip()
            if not line:
                continue
            qid, docid, score = line.split("\t")[:3]
            qrels[qid][docid] = float(score)
    return dict(qrels)


def load_run(path):
    rows = defaultdict(list)
    with open(path, "r", encoding="utf-8") as f:
        header = f.readline().strip().split("\t")
        has_header = header[:4] == ["query_id", "doc_id", "score", "rank"]
        if not has_header:
            f.seek(0)
        for line in f:
            line = line.strip()
            if not line:
                continue
            qid, docid, score, rank = line.split("\t")[:4]
            rows[qid].append((docid, float(score), int(rank)))

    # 分数相同时固定用 doc_id 降序，避免 NDCG 因并列分数产生随机差异。
    run = {}
    for qid, items in rows.items():
        items.sort(key=lambda x: (x[1], x[0]), reverse=True)
        run[qid] = [docid for docid, _, _ in items]
    return run


def dcg(relevances, k):
    total = 0.0
    for i, rel in enumerate(relevances[:k], start=1):
        total += rel / math.log2(i + 1)
    return total


def ndcg_at_k(run_docs, qrel, k):
    actual_rels = [qrel.get(docid, 0.0) for docid in run_docs[:k]]
    ideal_rels = sorted(qrel.values(), reverse=True)[:k]
    ideal = dcg(ideal_rels, k)
    if ideal == 0:
        return 0.0
    return dcg(actual_rels, k) / ideal


def recall_at_k(run_docs, qrel, k):
    relevant_docs = {docid for docid, score in qrel.items() if score > 0}
    if not relevant_docs:
        return 0.0
    retrieved = set(run_docs[:k])
    return len(retrieved & relevant_docs) / len(relevant_docs)


def evaluate(run, qrels, ks):
    results = {}
    query_ids = sorted(qrels)
    for k in ks:
        ndcgs = []
        recalls = []
        for qid in query_ids:
            docs = run.get(qid, [])
            qrel = qrels[qid]
            ndcgs.append(ndcg_at_k(docs, qrel, k))
            recalls.append(recall_at_k(docs, qrel, k))
        results[f"NDCG@{k}"] = sum(ndcgs) / len(ndcgs) if ndcgs else 0.0
        results[f"Recall@{k}"] = sum(recalls) / len(recalls) if recalls else 0.0
    return results

