import argparse
import csv
import json
import random


def read_jsonl(path):
    rows = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                obj = json.loads(line)
                rows[obj["_id"]] = obj
    return rows


def read_run(path):
    rows = []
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
            rows.append(
                {
                    "query_id": qid,
                    "doc_id": docid,
                    "vsm_score": score,
                    "vsm_rank": rank,
                }
            )
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="runs/vsm.tsv")
    parser.add_argument("--queries", default="data/custom/queries.jsonl")
    parser.add_argument("--corpus", default="data/custom/corpus.jsonl")
    parser.add_argument("--output", default="runs/annotation_sheet.csv")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    queries = read_jsonl(args.queries)
    corpus = read_jsonl(args.corpus)
    rows = read_run(args.run)

    rng = random.Random(args.seed)
    rng.shuffle(rows)

    with open(args.output, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "query_id",
                "query_text",
                "doc_id",
                "title",
                "url",
                "text_preview",
                "label_score",
                "vsm_rank",
                "vsm_score",
            ],
        )
        writer.writeheader()
        for row in rows:
            q = queries[row["query_id"]]
            d = corpus[row["doc_id"]]
            writer.writerow(
                {
                    "query_id": row["query_id"],
                    "query_text": q.get("text", ""),
                    "doc_id": row["doc_id"],
                    "title": d.get("title", ""),
                    "url": d.get("metadata", {}).get("url", ""),
                    "text_preview": d.get("text", "")[:160],
                    "label_score": "",
                    "vsm_rank": row["vsm_rank"],
                    "vsm_score": row["vsm_score"],
                }
            )

    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()

