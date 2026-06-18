import argparse
import json
from collections import defaultdict

import torch
from tqdm import tqdm
from transformers import AutoModel, AutoTokenizer


def read_jsonl(path):
    rows = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                obj = json.loads(line)
                rows[obj["_id"]] = obj
    return rows


def read_candidates(path):
    candidates = defaultdict(list)
    with open(path, "r", encoding="utf-8") as f:
        header = f.readline().strip().split("\t")
        has_header = header[:4] == ["query_id", "doc_id", "score", "rank"]
        if not has_header:
            f.seek(0)
        for line in f:
            line = line.strip()
            if not line:
                continue
            qid, docid, _, _ = line.split("\t")[:4]
            candidates[qid].append(docid)
    return dict(candidates)


def mean_pool(last_hidden_state, attention_mask):
    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    summed = torch.sum(last_hidden_state * mask, dim=1)
    counts = torch.clamp(mask.sum(dim=1), min=1e-9)
    return summed / counts


@torch.no_grad()
def encode(texts, tokenizer, model, device, batch_size):
    vectors = []
    for start in range(0, len(texts), batch_size):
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="facebook/mcontriever")
    parser.add_argument("--cache-dir", default="models/huggingface")
    parser.add_argument("--queries", default="data/custom/queries.jsonl")
    parser.add_argument("--corpus", default="data/custom/corpus.jsonl")
    parser.add_argument("--candidates", default="runs/vsm.tsv")
    parser.add_argument("--output", default="runs/contriever.tsv")
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()

    queries = read_jsonl(args.queries)
    corpus = read_jsonl(args.corpus)
    candidates = read_candidates(args.candidates)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(args.model, cache_dir=args.cache_dir)
    model = AutoModel.from_pretrained(args.model, cache_dir=args.cache_dir).to(device)
    model.eval()

    with open(args.output, "w", encoding="utf-8") as out:
        out.write("query_id\tdoc_id\tscore\trank\n")
        for qid, docids in tqdm(candidates.items(), desc="rerank"):
            query_text = queries[qid]["text"]
            doc_texts = [
                f"{corpus[docid].get('title', '')} {corpus[docid].get('text', '')}"
                for docid in docids
            ]
            q_emb = encode([query_text], tokenizer, model, device, args.batch_size)[0]
            d_emb = encode(doc_texts, tokenizer, model, device, args.batch_size)
            scores = torch.mv(d_emb, q_emb)
            scored = list(zip(docids, scores.tolist()))
            scored.sort(key=lambda x: (x[1], x[0]), reverse=True)
            for rank, (docid, score) in enumerate(scored, start=1):
                out.write(f"{qid}\t{docid}\t{score:.8f}\t{rank}\n")

    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
