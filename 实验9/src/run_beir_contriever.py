import argparse
import json
import time
from pathlib import Path

import torch
from tqdm import tqdm
from transformers import AutoModel, AutoTokenizer

from metrics import evaluate, load_qrels, load_run


def read_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def mean_pool(last_hidden_state, attention_mask):
    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    summed = torch.sum(last_hidden_state * mask, dim=1)
    counts = torch.clamp(mask.sum(dim=1), min=1e-9)
    return summed / counts


@torch.no_grad()
def encode_texts(texts, tokenizer, model, device, batch_size, desc):
    vectors = []
    for start in tqdm(range(0, len(texts), batch_size), desc=desc):
        batch = texts[start : start + batch_size]
        encoded = tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors="pt",
        ).to(device)
        output = model(**encoded)
        vectors.append(mean_pool(output.last_hidden_state, encoded["attention_mask"]).cpu())
    return torch.cat(vectors, dim=0)


def write_topk_run(query_ids, doc_ids, query_emb, doc_emb, output_path, topk, score_batch_size, score_device):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc_score_emb = doc_emb.to(score_device)
    with open(output_path, "w", encoding="utf-8") as out:
        out.write("query_id\tdoc_id\tscore\trank\n")
        for start in tqdm(range(0, len(query_ids), score_batch_size), desc="score"):
            q = query_emb[start : start + score_batch_size].to(score_device)
            scores = torch.matmul(q, doc_score_emb.T)
            values, indices = torch.topk(scores, k=min(topk, len(doc_ids)), dim=1)
            values = values.cpu()
            indices = indices.cpu()
            for row, qid in enumerate(query_ids[start : start + score_batch_size]):
                pairs = [
                    (doc_ids[indices[row, col].item()], values[row, col].item())
                    for col in range(values.size(1))
                ]
                pairs.sort(key=lambda x: (x[1], x[0]), reverse=True)
                for rank, (docid, score) in enumerate(pairs, start=1):
                    out.write(f"{qid}\t{docid}\t{score:.8f}\t{rank}\n")


def load_summary(path):
    rows = {}
    if not path.exists():
        return rows
    with open(path, "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.strip()
            if not line:
                continue
            dataset, ndcg, recall, seconds, run_file = line.split("\t")[:5]
            rows[dataset] = {
                "NDCG@10": ndcg,
                "Recall@100": recall,
                "seconds": seconds,
                "run_file": run_file,
            }
    return rows


def write_summary(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("dataset\tNDCG@10\tRecall@100\tseconds\trun_file\n")
        for dataset in sorted(rows):
            row = rows[dataset]
            f.write(
                f"{dataset}\t{row['NDCG@10']}\t{row['Recall@100']}\t"
                f"{row['seconds']}\t{row['run_file']}\n"
            )


def run_dataset(dataset_dir, output_dir, tokenizer, model, device, args):
    dataset_name = dataset_dir.name
    started = time.time()

    qrels_path = dataset_dir / "qrels" / "test.tsv"
    qrels = load_qrels(qrels_path)
    test_query_ids = set(qrels)

    corpus = read_jsonl(dataset_dir / "corpus.jsonl")
    queries = [query for query in read_jsonl(dataset_dir / "queries.jsonl") if query["_id"] in test_query_ids]

    if args.limit_docs:
        corpus = corpus[: args.limit_docs]
    if args.limit_queries:
        queries = queries[: args.limit_queries]

    doc_ids = [doc["_id"] for doc in corpus]
    doc_texts = [f"{doc.get('title', '')} {doc.get('text', '')}" for doc in corpus]
    query_ids = [query["_id"] for query in queries]
    query_texts = [query["text"] for query in queries]

    print(f"\n[{dataset_name}] docs={len(doc_ids)} queries={len(query_ids)}")
    doc_emb = encode_texts(doc_texts, tokenizer, model, device, args.batch_size, f"{dataset_name} docs")
    query_emb = encode_texts(query_texts, tokenizer, model, device, args.batch_size, f"{dataset_name} queries")

    suffix = "_debug" if args.limit_docs or args.limit_queries else ""
    run_path = output_dir / f"{dataset_name}_contriever{suffix}.tsv"
    write_topk_run(
        query_ids,
        doc_ids,
        query_emb,
        doc_emb,
        run_path,
        topk=args.topk,
        score_batch_size=args.score_batch_size,
        score_device=device,
    )

    run = load_run(run_path)
    results = evaluate(run, qrels, args.ks)
    elapsed = time.time() - started

    return dataset_name, run_path, results, elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/beir")
    parser.add_argument("--output-dir", default="runs/beir")
    parser.add_argument("--model", default="facebook/contriever")
    parser.add_argument("--cache-dir", default="models/huggingface")
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=["trec-covid", "nfcorpus", "fiqa", "arguana", "quora", "scidocs", "scifact"],
    )
    parser.add_argument("--topk", type=int, default=100)
    parser.add_argument("--ks", nargs="+", type=int, default=[10, 100])
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--score-batch-size", type=int, default=16)
    parser.add_argument("--limit-docs", type=int, default=0, help="调试用：只取前 N 个文档，正式实验不要设置")
    parser.add_argument("--limit-queries", type=int, default=0, help="调试用：只取前 N 个查询，正式实验不要设置")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"model={args.model}")
    print(f"device={device}")

    tokenizer = AutoTokenizer.from_pretrained(args.model, cache_dir=args.cache_dir)
    model = AutoModel.from_pretrained(args.model, cache_dir=args.cache_dir).to(device)
    model.eval()

    summary_path = output_dir / "summary.tsv"
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_rows = load_summary(summary_path)
    for name in args.datasets:
        dataset_dir = data_dir / name
        if not dataset_dir.exists():
            print(f"skip missing dataset: {dataset_dir}")
            continue
        dataset_name, run_path, results, elapsed = run_dataset(
            dataset_dir, output_dir, tokenizer, model, device, args
        )
        if args.limit_docs or args.limit_queries:
            print("debug limits are set; skip updating formal summary.tsv")
            continue
        summary_rows[dataset_name] = {
            "NDCG@10": f"{results.get('NDCG@10', 0.0):.4f}",
            "Recall@100": f"{results.get('Recall@100', 0.0):.4f}",
            "seconds": f"{elapsed:.2f}",
            "run_file": str(run_path),
        }
        write_summary(summary_path, summary_rows)
        print(
            f"[{dataset_name}] "
            f"NDCG@10={results.get('NDCG@10', 0.0):.4f} "
            f"Recall@100={results.get('Recall@100', 0.0):.4f} "
            f"time={elapsed:.2f}s"
        )

    print(f"\nWrote {summary_path}")


if __name__ == "__main__":
    main()
