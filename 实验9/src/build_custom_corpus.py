import argparse
import json
import re
from pathlib import Path


def clean_text(text):
    text = text.replace("\ufeff", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_text_page(path):
    raw = path.read_text(encoding="utf-8", errors="ignore")
    lines = raw.splitlines()

    title = path.stem
    body_start = 0
    if lines and lines[0].lower().startswith("title:"):
        title = lines[0].split(":", 1)[1].strip() or title
        body_start = 1
        if len(lines) > 1 and set(lines[1].strip()) <= {"-"}:
            body_start = 2

    text = clean_text("\n".join(lines[body_start:]))
    return title, text


def main():
    parser = argparse.ArgumentParser(
        description="Convert Experiment 8 text_pages into Experiment 9 custom corpus.jsonl."
    )
    parser.add_argument(
        "--input-dir",
        default=r"..\实验8\text_pages",
        help="Directory containing extracted .txt web pages from Experiment 8.",
    )
    parser.add_argument(
        "--output",
        default=r"data\custom\corpus.jsonl",
        help="Output corpus JSONL path used by Experiment 9.",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir).resolve()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    files = sorted(input_dir.glob("*.txt"))
    if not files:
        raise FileNotFoundError(f"No .txt files found in {input_dir}")

    written = 0
    with output_path.open("w", encoding="utf-8", newline="\n") as out:
        for idx, path in enumerate(files, start=1):
            title, text = parse_text_page(path)
            if not text:
                continue
            doc = {
                "_id": f"d{idx:04d}",
                "title": title,
                "text": text,
                "metadata": {
                    "source_file": path.name,
                    "url": "",
                },
            }
            out.write(json.dumps(doc, ensure_ascii=False) + "\n")
            written += 1

    print(f"Read {len(files)} text files from {input_dir}")
    print(f"Wrote {written} documents to {output_path}")


if __name__ == "__main__":
    main()
