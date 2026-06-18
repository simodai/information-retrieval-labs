import argparse
import json
import re
from pathlib import Path
from typing import Dict, List

# 定义基本路径和默认文件路径
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INDEX_PATH = BASE_DIR.parent / "实验5" / "inverted_index.json"
DEFAULT_DOCMAP_PATH = BASE_DIR.parent / "实验5" / "doc_id_map.json"

# 定义正则表达式，用于解析布尔查询和分割句子
TOKEN_RE = re.compile(r"\(|\)|AND|OR|NOT|[^\s()]+", flags=re.IGNORECASE)
SENT_SPLIT_RE = re.compile(r"[。！!\n\r]+")

# 加载 JSON 文件
def load_json(p: Path): 
    with p.open('r', encoding='utf-8') as f:
        return json.load(f)

# 计算两个列表的交集
def inter(a: List[int], b: List[int]) -> List[int]:
    i = j = 0; res = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]: res.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]: i += 1
        else: j += 1
    return res

# 计算两个列表的并集
def union(a: List[int], b: List[int]) -> List[int]:
    i = j = 0; res = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]: res.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]: res.append(a[i]); i += 1
        else: res.append(b[j]); j += 1
    if i < len(a): res.extend(a[i:])
    if j < len(b): res.extend(b[j:])
    return res

# 计算列表 a 中去除列表 b 的差集
def difference_lists(a: List[int], b: List[int]) -> List[int]:
    i = j = 0; res = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]: i += 1; j += 1
        elif a[i] < b[j]: res.append(a[i]); i += 1
        else: j += 1
    if i < len(a): res.extend(a[i:])
    return res

# 定义布尔查询引擎类
class Engine:
    # 定义操作符优先级和右结合操作符
    PRE = {'OR':1,'AND':2,'NOT':3}
    RIGHT = {'NOT'}

    def __init__(self, index: Dict[str, List[int]], all_ids: List[int]):
        self.index = index
        self.all_ids = all_ids

    # 将布尔查询转换为后缀表达式
    def to_postfix(self, q: str) -> List[str]:
        toks = TOKEN_RE.findall(q)
        toks = [t.upper() if t.upper() in {'AND','OR','NOT'} else t for t in toks]
        # 自动插入 AND 操作符
        exp = []
        prev = ''
        for t in toks:
            if prev:
                prev_term = prev not in {'AND','OR','NOT','('}
                prev_close = prev == ')'
                curr_start = t not in {'AND','OR',')'}
                if (prev_term or prev_close) and curr_start: exp.append('AND')
            exp.append(t); prev = t
        out = []; ops = []
        for t in exp:
            if t == '(': ops.append(t)
            elif t == ')':
                while ops and ops[-1] != '(':
                    out.append(ops.pop())
                if not ops: raise ValueError('括号不匹配')
                ops.pop()
            elif t in self.PRE:
                while ops and ops[-1] in self.PRE:
                    top = ops[-1]
                    if (self.PRE[top] > self.PRE[t]) or (self.PRE[top] == self.PRE[t] and t not in self.RIGHT):
                        out.append(ops.pop())
                    else: break
                ops.append(t)
            else: out.append(t)
        while ops:
            top = ops.pop()
            if top in {'(',')'}: raise ValueError('括号不匹配')
            out.append(top)
        return out

    # 获取查询词对应的文档列表
    def term_docs(self, term: str) -> List[int]:
        return self.index.get(term, [])

    # 评估布尔查询表达式
    def eval(self, q: str) -> List[int]:
        pf = self.to_postfix(q)
        stack: List[List[int]] = []
        for t in pf:
            if t == 'AND':
                b = stack.pop(); a = stack.pop(); stack.append(inter(a,b))
            elif t == 'OR':
                b = stack.pop(); a = stack.pop(); stack.append(union(a,b))
            elif t == 'NOT':
                a = stack.pop(); stack.append(difference_lists(self.all_ids, a))
            else:
                stack.append(self.term_docs(t))
        if len(stack) != 1: raise ValueError('表达式错误')
        return stack[0]

# 解析命令行参数
def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--index', type=Path, default=DEFAULT_INDEX_PATH)
    p.add_argument('--docmap', type=Path, default=DEFAULT_DOCMAP_PATH)
    p.add_argument('--query', type=str, default='')
    p.add_argument('--top', type=int, default=30)
    return p.parse_args()

# 主函数，支持交互式输入布尔查询，并将结果保存到文件
def main():
    args = parse_args()
    idx = load_json(args.index)
    dm = load_json(args.docmap)
    doc_map = {int(k): v for k, v in dm.items()}
    all_ids = sorted(doc_map.keys())
    eng = Engine(idx, all_ids)

    result_dir = BASE_DIR / "result"  # 定义结果保存目录
    result_dir.mkdir(exist_ok=True)  # 如果目录不存在则创建

    print("请输入布尔查询 (输入 'exit' 退出)：")
    while True:
        query = input("查询: ")
        if query.lower() == 'exit':
            print("退出程序。")
            break
        try:
            res = eng.eval(query)
            res_sorted = sorted(res, key=lambda i: doc_map.get(i, '').lower())
            print(f"命中文档数: {len(res_sorted)}")
            
            # 打印结果到控制台
            for i in res_sorted[:args.top]:
                print(i, doc_map.get(i, ''))

            # 保存结果到文件
            safe_query = query.replace(' ', '_').replace('/', '_').replace('\\', '_')  # 替换非法字符
            file_name = result_dir / f"{safe_query}.txt"
            with file_name.open('w', encoding='utf-8') as f:
                f.write(f"查询: {query}\n")
                f.write(f"命中文档数: {len(res_sorted)}\n")
                for i in res_sorted[:args.top]:
                    f.write(f"{i} {doc_map.get(i, '')}\n")
            print(f"结果已保存到文件: {file_name}")
        except ValueError as e:
            print(f"查询错误: {e}")

# 脚本入口
if __name__ == '__main__':
    main()

