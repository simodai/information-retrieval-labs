import argparse

from metrics import evaluate, load_qrels, load_run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--qrels", default="data/custom/qrels/test.tsv")
    parser.add_argument("--ks", nargs="+", type=int, default=[5, 10, 20])
    args = parser.parse_args()

    qrels = load_qrels(args.qrels)
    run = load_run(args.run)
    results = evaluate(run, qrels, args.ks)

    for name, value in results.items():
        print(f"{name}: {value:.4f}")


if __name__ == "__main__":
    main()

