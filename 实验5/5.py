# 实验5 构建倒排索引

# 分词/停用词处理
# 构建倒排索引
# 保存 inverted_index.json 和 doc_id_map.json

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

import jieba


# 代码结构分为四层：基础配置、文本预处理、倒排索引构建、程序入口。
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = BASE_DIR / "result_1000"
DEFAULT_STOPWORDS = BASE_DIR / "stopwords" / "merged_stopwords.txt"
DEFAULT_DICT = BASE_DIR / "word_dict" / "dict.txt.big.txt"
DEFAULT_INDEX_PATH = BASE_DIR / "inverted_index.json"
DEFAULT_DOCMAP_PATH = BASE_DIR / "doc_id_map.json"

TOKEN_CLEAN_RE = re.compile(r"^[\W_]+|[\W_]+$")


# 文本预处理层：分句、分词、去停用词，输出可用于索引的词项序列。
def load_stopwords(stopwords_path: Path) -> Set[str]:
	# 读取停用词表并返回去重后的词集合。
	with stopwords_path.open("r", encoding="utf-8", errors="ignore") as f:
		return {line.strip() for line in f if line.strip()}


def configure_jieba(dict_path: Path) -> None:
	# 加载自定义 jieba 词典。
	jieba.set_dictionary(str(dict_path))


def normalize_word(word: str) -> str:
	# 清理词项两端的符号和空白。
	word = TOKEN_CLEAN_RE.sub("", word.strip())
	return word


def jieba_max_match(sentence: str) -> List[str]:
	# 使用 jieba 对句子进行分词。
	"""步骤1: 使用jieba.cut进行最大匹配分词（词典驱动）。"""
	return list(jieba.cut(sentence, cut_all=False))


def remove_stopwords(words: List[str], stopwords: Set[str]) -> List[str]:
	# 过滤停用词并保留有效词项。
	"""步骤2: 去停用词，只保留有检索意义的词。"""
	filtered: List[str] = []
	for raw_word in words:
		word = normalize_word(raw_word)
		if not word:
			continue
		# 过滤停用词
		if word in stopwords:
			continue
		# 过滤全数字的无效项（如文档编号、编号串等）
		if re.fullmatch(r"\d+", word):
			continue
		filtered.append(word)
	return filtered


def tokenize_text(text: str, stopwords: Set[str]) -> List[str]:
	# 实验4已完成 html 清洗，这里直接对 txt 正文整体分词。
	segmented = jieba_max_match(text)
	return remove_stopwords(segmented, stopwords)


# 倒排索引构建层：遍历文档目录，生成“词 -> 文档ID列表”的索引。
def build_inverted_index(data_dir: Path, stopwords: Set[str]) -> Tuple[Dict[str, List[int]], Dict[int, str]]:
	# 遍历文档目录，构建词项到文档ID的倒排索引。
	if not data_dir.exists():
		raise FileNotFoundError(f"数据目录不存在: {data_dir}")

	files = sorted([p for p in data_dir.iterdir() if p.is_file() and p.suffix.lower() == ".txt"])
	if not files:
		raise ValueError(f"目录中未找到txt文件: {data_dir}")

	inverted_index: Dict[str, List[int]] = {}
	doc_id_map: Dict[int, str] = {}

	total = len(files)
	for doc_id, file_path in enumerate(files, start=1):
		with file_path.open("r", encoding="utf-8", errors="ignore") as f:
			text = f.read()

		tokens = set(tokenize_text(text, stopwords))
		doc_id_map[doc_id] = file_path.name

		for token in tokens:
			inverted_index.setdefault(token, []).append(doc_id)

		if doc_id % 100 == 0 or doc_id == total:
			print(f"已处理文档: {doc_id}/{total}")

	for token in inverted_index:
		inverted_index[token].sort()

	return inverted_index, doc_id_map


def save_json(data, output_path: Path) -> None:
	# 将数据保存为 JSON 文件。
	output_path.parent.mkdir(parents=True, exist_ok=True)
	with output_path.open("w", encoding="utf-8") as f:
		json.dump(data, f, ensure_ascii=False, indent=2)


def save_inverted_index_pretty(index: Dict[str, List[int]], output_path: Path, per_line: int = 10) -> None:
	"""将倒排索引保存为 JSON，但数组每行最多写 `per_line` 个元素，便于阅读。
	生成的文件仍然是有效 JSON。只用于倒排索引（term -> [docid,...])。
	"""
	output_path.parent.mkdir(parents=True, exist_ok=True)
	keys = sorted(index.keys())
	with output_path.open("w", encoding="utf-8") as f:
		f.write('{\n')

		for ki, key in enumerate(keys):
			postings = index[key]
			# 写入键
			f.write('  ' + json.dumps(key, ensure_ascii=False) + ': [')
			if postings:
				# 分块写入，每行 per_line 个数字
				f.write('\n')
				lines = []
				for i in range(0, len(postings), per_line):
					chunk = postings[i : i + per_line]
					chunk_str = ', '.join(str(x) for x in chunk)
					lines.append('    ' + chunk_str)
				f.write(',\n'.join(lines))
				f.write('\n  ]')
			else:
				f.write(']')

			if ki != len(keys) - 1:
				f.write(',\n')
			else:
				f.write('\n')
		f.write('}\n')

def load_json(input_path: Path):
	# 从 JSON 文件加载数据。
	with input_path.open("r", encoding="utf-8") as f:
		return json.load(f)


# 程序入口层：解析参数，串联索引构建、查询和结果输出。
def parse_args() -> argparse.Namespace:
	# 解析命令行参数。
	parser = argparse.ArgumentParser(description="实验5: 倒排索引构建")
	parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="1000个文本文件目录")
	parser.add_argument("--stopwords", type=Path, default=DEFAULT_STOPWORDS, help="停用词表路径")
	parser.add_argument("--dict", type=Path, default=DEFAULT_DICT, help="jieba词典路径")
	parser.add_argument("--index-out", type=Path, default=DEFAULT_INDEX_PATH, help="倒排索引输出路径")
	parser.add_argument("--docmap-out", type=Path, default=DEFAULT_DOCMAP_PATH, help="文档ID映射输出路径")
	parser.add_argument("--rebuild", action="store_true", help="强制重建倒排索引")
	return parser.parse_args()


def main() -> None:
	# 主流程：加载资源并构建或加载倒排索引。
	args = parse_args()
	configure_jieba(args.dict)
	stopwords = load_stopwords(args.stopwords)

	if args.rebuild or not args.index_out.exists() or not args.docmap_out.exists():
		print("开始构建倒排索引...")
		index, doc_id_map = build_inverted_index(args.data_dir, stopwords)
		save_inverted_index_pretty(index, args.index_out, per_line=10)
		save_json(doc_id_map, args.docmap_out)
		print(f"倒排索引已保存: {args.index_out}")
		print(f"文档映射已保存: {args.docmap_out}")
	else:
		print("检测到已有索引文件，直接加载...")
		index = load_json(args.index_out)
		raw_doc_map = load_json(args.docmap_out)
		doc_id_map = {int(k): v for k, v in raw_doc_map.items()}

	print(f"词项总数: {len(index)}")
	print(f"文档总数: {len(doc_id_map)}")
	print("实验5已完成：倒排索引构建与持久化。布尔查询请使用实验6脚本。")


if __name__ == "__main__":
	main()
