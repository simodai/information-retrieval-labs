# 实验九执行说明

本文件夹已经按实验要求搭好一个可填写、可运行的骨架。整体任务分两部分：

1. 复现 Contriever 在 BEIR 数据集上的部分结果。
2. 针对自己的“苏大计算机官网搜索引擎”，比较 VSM 和 Contriever 的排序效果。

## 目录结构

```text
实验9/
├── 要求.md
├── README_实验九执行说明.md
├── requirements.txt
├── data/
│   ├── beir/                  # 放下载后的 BEIR 数据集
│   └── custom/                # 放自己的苏大计算机网页数据
│       ├── corpus.jsonl       # 文档集合
│       ├── queries.jsonl      # 查询集合
│       └── qrels/
│           └── test.tsv       # 人工标注结果
├── runs/                      # VSM 和 Contriever 的排序结果
├── src/
│   ├── metrics.py             # 自己实现 Recall@k、NDCG@k
│   ├── run_vsm.py             # VSM 检索，输出 top50
│   ├── rerank_contriever.py   # Contriever 对 VSM top50 重排序
│   └── evaluate_run.py        # 评价 run 文件
└── docs/
    ├── 标注说明.md
    └── 实验报告模板.md
```

## 一、准备自己的搜索数据

编辑 `data/custom/queries.jsonl`，每一行一个 query：

```json
{"_id": "q1", "text": "计算机学院导师信息", "metadata": {}}
```

编辑 `data/custom/corpus.jsonl`，每一行一个网页或文档：

```json
{"_id": "d1", "title": "师资队伍", "text": "这里放网页正文文本", "metadata": {"url": "https://example.com"}}
```

## 二、运行 VSM 返回 50 个结果

```bash
python src/run_vsm.py --topk 50
```

输出：

```text
runs/vsm.tsv
```

格式：

```text
query_id    doc_id    score    rank
```

## 三、人工标注

先生成随机打乱后的标注表：

```bash
python src/make_annotation_sheet.py
```

输出：

```text
runs/annotation_sheet.csv
```

打开这个 CSV，根据每个 query 的候选网页，把相关性分数填到 `label_score` 列。之后再整理为：

```text
data/custom/qrels/test.tsv
```

建议评分：

```text
3 = 非常相关
2 = 比较相关
1 = 有一点相关
0 = 不相关
```

`test.tsv` 格式：

```text
query-id    corpus-id    score
q1          d1           3
q1          d2           0
```

## 四、用 Contriever 重排序

中文网页建议用多语言版本：

```bash
python src/rerank_contriever.py --model facebook/mcontriever
```

如果网络或显存有限，也可以先只跑少量 query 测试。

输出：

```text
runs/contriever.tsv
```

## 五、计算评价指标

评价 VSM：

```bash
python src/evaluate_run.py --run runs/vsm.tsv --qrels data/custom/qrels/test.tsv --ks 5 10 20
```

评价 Contriever：

```bash
python src/evaluate_run.py --run runs/contriever.tsv --qrels data/custom/qrels/test.tsv --ks 5 10 20
```

## 六、报告里要写

报告可以从 `docs/实验报告模板.md` 开始填。重点写：

- 自己设计了哪些 query。
- 如何人工标注相关性。
- VSM 和 Contriever 的 NDCG@5、NDCG@10、NDCG@20 对比。
- 哪类 query 是 VSM 更好，哪类 query 是 Contriever 更好。
- 遇到的问题，比如模型下载、运行慢、中文文本处理、并列分数等。

## 七、BEIR 复现实验

如果已经把数据集解压到 `data/beir`，并且目录如下：

```text
data/beir/scifact/corpus.jsonl
data/beir/scifact/queries.jsonl
data/beir/scifact/qrels/test.tsv
```

可以先用最小数据集 `scifact` 测试：

```bash
python src/run_beir_contriever.py --datasets scifact
```

模型会默认下载到当前文件夹下：

```text
models/huggingface
```

全部 7 个数据集：

```bash
python src/run_beir_contriever.py
```

输出：

```text
runs/beir/summary.tsv
runs/beir/*_contriever.tsv
```

如果只是调试代码是否能跑通，可以先限制数量：

```bash
python src/run_beir_contriever.py --datasets scifact --limit-docs 100 --limit-queries 5
```

注意：正式写实验结果时不要使用 `--limit-docs` 和 `--limit-queries`。
