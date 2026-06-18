import os
import sys
# 确保标准输出使用UTF-8编码
sys.stdout.reconfigure(encoding='utf-8') 
import json
import jieba

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from flask import Flask, request, render_template_string, jsonify
from inverted_index import load_inverted_index
from ranker import search

INDEX_PATH = os.path.join(BASE_DIR, "inverted_index.json")
DOC_MAP_PATH = os.path.join(BASE_DIR, "doc_id_map.json")

app = Flask(__name__)

_inverted_index = None
_doc_id_map = None
_dict_cache = None


def get_resources():
    global _inverted_index, _doc_id_map, _dict_cache
    if _inverted_index is None or _doc_id_map is None:
        _inverted_index, _doc_id_map = load_inverted_index(INDEX_PATH, DOC_MAP_PATH)
    if _dict_cache is None:
        _dict_cache = set(_inverted_index.keys())
    return _inverted_index, _doc_id_map, _dict_cache


def tokenize_query(query):
    _, _, dictionary = get_resources()
    tokens = list(jieba.cut(query, cut_all=False))
    result = []
    for t in tokens:
        t = t.strip()
        if t and t in dictionary:
            result.append(t)
        elif t and len(t) >= 2:
            result.append(t)
    return result


HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>苏州大学计算机学院 - 网页检索系统</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: "Microsoft YaHei", "SimHei", sans-serif; background: #f5f7fa; min-height: 100vh; }
        .header { background: linear-gradient(135deg, #1a5276, #2980b9); color: #fff; padding: 30px 0; text-align: center; box-shadow: 0 2px 10px rgba(0,0,0,0.15); }
        .header h1 { font-size: 2em; margin-bottom: 6px; }
        .header p { opacity: 0.85; font-size: 0.95em; }
        .container { max-width: 900px; margin: 0 auto; padding: 20px; }
        .search-box { background: #fff; border-radius: 10px; padding: 25px; margin-top: 24px; box-shadow: 0 2px 12px rgba(0,0,0,0.08); }
        .search-form { display: flex; gap: 10px; }
        .search-input { flex: 1; padding: 12px 18px; font-size: 1.05em; border: 2px solid #e0e0e0; border-radius: 8px; outline: none; transition: border-color 0.3s; }
        .search-input:focus { border-color: #2980b9; }
        .search-btn { padding: 12px 28px; font-size: 1.05em; background: #2980b9; color: #fff; border: none; border-radius: 8px; cursor: pointer; transition: background 0.3s; }
        .search-btn:hover { background: #1a5276; }
        .stats { margin-top: 16px; color: #666; font-size: 0.9em; }
        .result-item { background: #fff; border-radius: 10px; padding: 20px; margin-top: 16px; box-shadow: 0 1px 6px rgba(0,0,0,0.06); border-left: 4px solid #2980b9; }
        .result-title { font-size: 1.15em; color: #1a5276; margin-bottom: 6px; }
        .result-title a { text-decoration: none; color: #1a5276; }
        .result-title a:hover { text-decoration: underline; }
        .result-score { font-size: 0.85em; color: #888; margin-bottom: 8px; }
        .highlight { background: #fff3cd; color: #c0392b; padding: 1px 3px; border-radius: 2px; font-weight: bold; }
        .snippet { font-size: 0.9em; color: #444; line-height: 1.6; margin-bottom: 4px; padding: 4px 0; }
        .no-results { text-align: center; padding: 40px; color: #999; font-size: 1.1em; }
        .no-results .icon { font-size: 3em; margin-bottom: 10px; }
        .loading { text-align: center; padding: 20px; color: #666; }
        .footer { text-align: center; padding: 20px; color: #999; font-size: 0.85em; margin-top: 30px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>苏州大学计算机学院 网页检索系统</h1>
        <p>基于倒排索引与TF-IDF的全文检索</p>
    </div>
    <div class="container">
        <div class="search-box">
            <form class="search-form" onsubmit="handleSearch(event)">
                <input type="text" class="search-input" id="query" placeholder="请输入查询词..." value="{{ query }}" autofocus>
                <button type="submit" class="search-btn">搜索</button>
            </form>
            <div class="stats" id="stats"></div>
        </div>
        <div id="results"></div>
    </div>
    <div class="footer">
        <p>信息检索实验八 · 教师：戴庭章 2327405038</p>
    </div>
    <script>
        {% if results %}
        showResults({{ results | tojson | safe }}, "{{ query }}");
        {% endif %}

        function handleSearch(e) {
            e.preventDefault();
            var query = document.getElementById('query').value.trim();
            if (!query) return;

            document.getElementById('results').innerHTML = '<div class="loading">正在搜索中...</div>';
            document.getElementById('stats').textContent = '';

            fetch('/api/search?q=' + encodeURIComponent(query))
                .then(function(r) { return r.json(); })
                .then(function(data) {
                    showResults(data.results, data.query);
                    document.getElementById('stats').textContent =
                        '共找到 ' + data.results.length + ' 个结果，索引包含 ' +
                        data.index_info.term_count + ' 个词项，' +
                        data.index_info.doc_count + ' 个文档';
                })
                .catch(function() {
                    document.getElementById('results').innerHTML = '<div class="no-results">搜索出错，请重试</div>';
                });
        }

        function showResults(results, query) {
            var container = document.getElementById('results');
            if (!results || results.length === 0) {
                container.innerHTML = '<div class="no-results"><div class="icon">&#128269;</div>未找到与 "' + query + '" 相关的结果</div>';
                return;
            }

            var html = '';
            for (var i = 0; i < results.length; i++) {
                var r = results[i];
                html += '<div class="result-item">';
                html += '<div class="result-title"><a href="#" onclick="return false;">' + (r.title || r.doc_name) + '</a></div>';
                html += '<div class="result-score">相关度: ' + r.score.toFixed(4) + ' | 文档: ' + r.doc_name + '</div>';
                if (r.snippets && r.snippets.length > 0) {
                    for (var j = 0; j < r.snippets.length; j++) {
                    html += '<div class="snippet">' + (j + 1) + '. ' + r.snippets[j] + '</div>';
                    }
                }
                html += '</div>';
            }
            container.innerHTML = html;
        }
    </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE, query="", results=None)


@app.route("/api/search")
def api_search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"results": [], "query": query, "index_info": {}})

    inverted_index, doc_id_map, _ = get_resources()
    query_tokens = tokenize_query(query)
    results = search(query_tokens, inverted_index, doc_id_map)

    return jsonify({
        "results": results,
        "query": query,
        "index_info": {
            "term_count": len(inverted_index),
            "doc_count": len(doc_id_map)
        }
    })


@app.route("/search")
def search_page():
    query = request.args.get("q", "").strip()
    if not query:
        return render_template_string(HTML_TEMPLATE, query="", results=None)

    inverted_index, doc_id_map, _ = get_resources()
    query_tokens = tokenize_query(query)
    results = search(query_tokens, inverted_index, doc_id_map)

    return render_template_string(HTML_TEMPLATE, query=query, results=results)


def cli_mode():
    print("=" * 60)
    print("  苏州大学计算机学院 - 网页检索系统 (命令行模式)")
    print("=" * 60)

    inverted_index, doc_id_map, _ = get_resources()
    print(f"已加载索引: {len(inverted_index)} 个词项, {len(doc_id_map)} 个文档\n")

    while True:
        try:
            query = input("请输入查询 (输入 q 退出): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if query.lower() == "q":
            print("再见！")
            break
        if not query:
            continue

        query_tokens = tokenize_query(query)
        if not query_tokens:
            print("未识别到有效查询词，请重新输入。\n")
            continue

        results = search(query_tokens, inverted_index, doc_id_map)

        if not results:
            print(f"未找到与 '{query}' 相关的结果。\n")
            continue

        print(f"\n找到 {len(results)} 个结果:\n")
        for i, r in enumerate(results, 1):
            print(f"[{i}] {r['title']}  (相关度: {r['score']:.4f})")
            print(f"    文档: {r['doc_name']}")
            if r["snippets"]:
                for j, snip in enumerate(r["snippets"][:3], 1):
                    print(f"    {j}. {snip}")
            print("-" * 60)
        print()


def main():
    if not os.path.exists(INDEX_PATH) or not os.path.exists(DOC_MAP_PATH):
        print("错误: 未找到倒排索引文件。请先运行 inverted_index.py 构建索引。")
        sys.exit(1)

    if len(sys.argv) > 1 and sys.argv[1] == "--web":
        print("启动 Web 检索界面...")
        print("请在浏览器中打开: http://127.0.0.1:5000")
        app.run(host="127.0.0.1", port=5000, debug=False)
    elif len(sys.argv) > 1 and sys.argv[1] == "--cli":
        cli_mode()
    else:
        print("用法:")
        print("  python app.py --cli   命令行查询模式")
        print("  python app.py --web   Web界面查询模式（加分项）")
        print()
        choice = input("请选择模式 (cli/web): ").strip().lower()
        if choice == "web":
            print("启动 Web 检索界面...")
            print("请在浏览器中打开: http://127.0.0.1:5000")
            app.run(host="127.0.0.1", port=5000, debug=False)
        else:
            cli_mode()


if __name__ == "__main__":
    main()
