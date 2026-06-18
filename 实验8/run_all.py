import sys
import os

sys.stdout.reconfigure(encoding='utf-8')
os.environ['PYTHONIOENCODING'] = 'utf-8'

import spider
import content_extractor
import tokenizer
import inverted_index

print("=" * 60)
print("  信息检索实验八 - 完整流水线")
print("=" * 60)

STAGE = sys.argv[1] if len(sys.argv) > 1 else "all"


def stage_spider():
    print("\n[阶段 1/4] 任务一：爬取网页\n")
    spider.main()


def stage_extract():
    print("\n[阶段 2/4] 任务二.1：网页正文提取\n")
    content_extractor.main()


def stage_tokenize():
    print("\n[阶段 3/4] 任务二.2：分句、分词\n")
    tokenizer.main()


def stage_index():
    print("\n[阶段 4/4] 任务二.3：构建倒排索引\n")
    stats = inverted_index.main()
    print("\n" + "=" * 60)
    print("  统计信息")
    print("=" * 60)
    print(f"  网页（文档）数: {stats['doc_count']}")
    print(f"  句子数:        {stats['sentence_count']}")
    print(f"  单词数:        {stats['word_count']}")
    print(f"  词项总数:      {stats['term_count']}")
    print("=" * 60)
    return stats


def main():
    if STAGE == "all":
        stage_spider()
        stage_extract()
        stage_tokenize()
        stats = stage_index()
        print("\n流水线全部完成！")
        print("启动查询系统:")
        print("  命令行模式: python app.py --cli")
        print("  Web界面模式: python app.py --web")
    elif STAGE == "spider":
        stage_spider()
    elif STAGE == "extract":
        stage_extract()
    elif STAGE == "tokenize":
        stage_tokenize()
    elif STAGE == "index":
        stage_index()
    else:
        print("用法:")
        print("  python run_all.py          运行全部流水线")
        print("  python run_all.py spider   仅运行爬虫")
        print("  python run_all.py extract  仅运行正文提取")
        print("  python run_all.py tokenize 仅运行分词")
        print("  python run_all.py index    仅运行倒排索引")


if __name__ == "__main__":
    main()
