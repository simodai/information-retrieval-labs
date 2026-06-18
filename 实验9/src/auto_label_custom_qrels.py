import argparse
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path


RULES = {
    "q1": {
        "strong": ["导师简介", "导师", "博士生导师", "硕士生导师", "专任教师", "教师名录"],
        "weak": ["师资", "教师", "研究方向", "人才队伍", "师资概况"],
    },
    "q2": {
        "strong": ["人工智能", "智能", "大模型", "机器学习", "深度学习", "计算机视觉", "自然语言处理", "智能体"],
        "weak": ["教师", "导师", "讲座", "学术活动", "科学研究", "科研"],
    },
    "q3": {
        "strong": ["本科生", "本科", "培养方案", "专业培养", "课程设置", "人才培养"],
        "weak": ["教学", "课程", "教务", "图灵班", "培养"],
    },
    "q4": {
        "strong": ["研究生招生", "招生信息", "招生", "复试", "推免", "硕士生", "博士生", "博士研究生", "硕士研究生"],
        "weak": ["研究生", "导师", "培养", "通知公告"],
    },
    "q5": {
        "strong": ["实验室", "科研项目", "科学研究", "科研机构", "重点实验室", "项目", "大学生创新", "创新训练"],
        "weak": ["科研", "学术活动", "学生", "竞赛", "办学资源", "研究中心"],
    },
    "q6": {
        "strong": ["就业信息", "就业", "招聘", "宣讲", "岗位", "求职", "双选", "实习"],
        "weak": ["学生工作", "通知公告", "企业", "用人单位"],
    },
    "q7": {
        "strong": ["现任领导", "机构设置", "领导", "党委", "行政", "组织机构"],
        "weak": ["学院简介", "学院概况", "联系方式", "党群工作"],
    },
    "q8": {
        "strong": ["图灵班"],
        "weak": ["卓越工程师班", "本科生", "人才培养", "培养方案", "课程"],
    },
    "q9": {
        "strong": ["竞赛", "比赛", "大赛", "获奖", "挑战杯", "计算机设计大赛", "学科竞赛"],
        "weak": ["学生", "科研项目", "创新创业", "实践", "活动"],
    },
    "q10": {
        "strong": ["国际合作与交流", "国际交流", "国际合作", "交流项目", "海外", "出国", "联合培养", "留学", "交换生"],
        "weak": ["国际", "合作", "交流", "学术交流", "访问"],
    },
}


def read_jsonl(path):
    rows = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                obj = json.loads(line)
                rows[obj["_id"]] = obj
    return rows


def read_run(path):
    with Path(path).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def label(qid, doc):
    title = doc.get("title", "")
    text = doc.get("text", "")
    haystack = title + "\n" + text[:2500]

    # The crawled pages keep the site navigation in the body, so body keyword
    # matches are noisy. These labels intentionally trust the title first.
    if qid == "q1":
        if any(k in title for k in ["导师简介", "导师名单", "专任教师", "教师名录"]):
            return 2
        if any(k in title for k in ["师资", "教师", "工作队伍", "师生风采", "研究生"]):
            return 1
        return 0

    if qid == "q2":
        ai_title = any(k in title for k in ["人工智能", "智能", "大模型", "机器学习", "深度学习", "NLP"])
        people_context = any(k in haystack for k in ["教授", "副教授", "导师", "老师", "报告人", "主讲"])
        if ai_title and people_context:
            return 2
        if ai_title or any(k in title for k in ["学术活动", "科学研究", "科研", "讲座"]):
            return 1
        return 0

    if qid == "q3":
        if any(k in title for k in ["本科生", "本科", "培养方案", "人才培养"]):
            return 2
        if any(k in title for k in ["图灵班", "卓越工程师班", "教学", "课程"]):
            return 1
        return 0

    if qid == "q4":
        if any(k in title for k in ["招生信息", "研究生招生", "推免", "复试", "拟录取", "综合考核", "博士学位研究生招生", "硕士研究生"]):
            return 2
        if any(k in title for k in ["招生", "研究生", "硕士生", "博士生", "导师名单"]):
            return 1
        return 0

    if qid == "q5":
        if any(k in title for k in ["科研项目", "科研机构", "实验室", "重点实验室", "学生科创", "研究中心"]):
            return 2
        if any(k in title for k in ["科学研究", "办学资源", "学术活动", "竞赛", "创新"]):
            return 1
        return 0

    if qid == "q6":
        if any(k in title for k in ["就业信息", "就业创业", "就业指导", "招聘", "宣讲", "一周就业信息"]):
            return 2
        if any(k in title for k in ["学生工作", "企业", "通知公告", "公示信息"]):
            return 1
        return 0

    if qid == "q7":
        if any(k in title for k in ["现任领导", "机构设置", "组织机构"]):
            return 2
        if any(k in title for k in ["学院简介", "学院概况", "历史沿革", "联系方式", "党群工作", "学科情况"]):
            return 1
        return 0

    if qid == "q8":
        if "图灵班" in title:
            return 2
        if any(k in title for k in ["图灵讲堂", "卓越工程师班", "本科生", "人才培养"]):
            return 1
        return 0

    if qid == "q9":
        if any(k in title for k in ["竞赛", "比赛", "大赛", "获奖", "挑战杯", "ACM"]):
            return 2
        if any(k in title for k in ["学生科创", "荣誉获奖", "创新创业", "实践", "活动"]):
            return 1
        return 0

    if qid == "q10":
        if any(k in title for k in ["国际合作与交流", "国际交流", "留学项目", "合作交流", "国际合作"]):
            return 2
        if any(k in title for k in ["校企合作与交流", "交流", "合作", "访问"]):
            return 1
        return 0

    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="data/custom/queries.jsonl")
    parser.add_argument("--corpus", default="data/custom/corpus.jsonl")
    parser.add_argument("--run", default="runs/vsm.tsv")
    parser.add_argument("--annotation", default="runs/annotation_sheet.csv")
    parser.add_argument("--qrels", default="data/custom/qrels/test.tsv")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    queries = read_jsonl(args.queries)
    corpus = read_jsonl(args.corpus)
    run_rows = read_run(args.run)

    shuffled = run_rows[:]
    random.Random(args.seed).shuffle(shuffled)

    annotation_path = Path(args.annotation)
    annotation_path.parent.mkdir(parents=True, exist_ok=True)
    with annotation_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "query_id",
                "query_text",
                "doc_id",
                "title",
                "source_file",
                "text_preview",
                "label_score",
                "vsm_rank",
                "vsm_score",
            ],
        )
        writer.writeheader()
        for row in shuffled:
            qid = row["query_id"]
            docid = row["doc_id"]
            doc = corpus[docid]
            writer.writerow(
                {
                    "query_id": qid,
                    "query_text": queries[qid]["text"],
                    "doc_id": docid,
                    "title": doc.get("title", ""),
                    "source_file": doc.get("metadata", {}).get("source_file", ""),
                    "text_preview": re.sub(r"\s+", " ", doc.get("text", "")[:180]),
                    "label_score": label(qid, doc),
                    "vsm_rank": row["rank"],
                    "vsm_score": row["score"],
                }
            )

    qrels_path = Path(args.qrels)
    qrels_path.parent.mkdir(parents=True, exist_ok=True)
    with qrels_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("query-id\tcorpus-id\tscore\n")
        for row in run_rows:
            qid = row["query_id"]
            docid = row["doc_id"]
            f.write(f"{qid}\t{docid}\t{label(qid, corpus[docid])}\n")

    counts = defaultdict(Counter)
    for row in run_rows:
        qid = row["query_id"]
        docid = row["doc_id"]
        counts[qid][label(qid, corpus[docid])] += 1

    print(f"Wrote {annotation_path}")
    print(f"Wrote {qrels_path}")
    for qid in sorted(counts, key=lambda value: int(value[1:])):
        print(qid, dict(sorted(counts[qid].items())))


if __name__ == "__main__":
    main()
