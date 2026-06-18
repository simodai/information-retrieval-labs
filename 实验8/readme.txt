================================================================================
  信息检索实验八 —— 网页检索系统 说明文档
  戴庭章 2327405038
================================================================================

一、项目概述
--------------------------------------------------------------------------------
本项目实现了一个完整的网页检索系统，包括：
  任务一：爬取苏州大学计算机科学与技术学院(scst.suda.edu.cn)的静态网页
  任务二：基于爬取的网页构建完整的检索系统（正文提取/分词/倒排索引/排序/查询）

二、文件目录结构
--------------------------------------------------------------------------------
实验8/
  ├── spider.py              # 模块1：爬虫
  ├── content_extractor.py   # 模块2：正文提取
  ├── tokenizer.py           # 模块3：分句、分词
  ├── inverted_index.py      # 模块4：倒排索引构建
  ├── ranker.py              # 模块5：网页相关性排序
  ├── app.py                 # 模块6：查询接口（CLI + Web UI）
  ├── run_all.py             # 流水线整合脚本
  ├── readme.txt             # 本说明文档
  ├── html_pages/            # 爬取的原始HTML文件
  ├── text_pages/            # 提取的正文文件
  ├── tokenized_pages/       # 分词后的JSON文件
  ├── inverted_index.json    # 倒排索引文件（必备提交）
  └── doc_id_map.json        # 文档ID映射文件


三、一键运行流水线
--------------------------------------------------------------------------------
文件：run_all.py
功能：按顺序调用爬虫、正文提取、分词、倒排索引四个模块
使用方法：
        python run_all.py             运行全部流水线
        python run_all.py spider      仅运行爬虫
        python run_all.py extract     仅运行正文提取
        python run_all.py tokenize    仅运行分词
        python run_all.py index       仅运行倒排索引


四、统计信息
--------------------------------------------------------------------------------
| 指标             | 数值      |
|------------------|-----------|
| 网页（文档）数    | 267       |
| 句子数           | 31352     |
| 单词数           | 93991     |
| 词项总数         | 7723      |


五、模块划分（共6个模块）及对应文件
--------------------------------------------------------------------------------

模块1：爬虫模块
  文件：spider.py
  功能：从种子URL出发，采用BFS广度优先策略爬取苏州大学计算机学院的静态网页
        （.html/.htm后缀），自动提取页面中的所有超链接并加入待爬队列。
        支持域名过滤、非HTML文件过滤、重复URL去重、爬取间隔控制。
  使用方法：
        python spider.py
  配置参数（可在文件顶部修改）：
        SEED_URL       - 种子URL，默认 http://scst.suda.edu.cn
        MAX_PAGES      - 最大爬取页面数，默认 100
        DELAY          - 爬取间隔（秒），默认 1.0
  输出：html_pages/ 目录下的 .html 文件

模块2：网页正文提取模块
  文件：content_extractor.py
  功能：使用BeautifulSoup解析HTML，移除script/style/注释等非正文标签，
        提取纯文本正文和网页标题（<title>标签内容）。
        输出格式：第一行 "title: 标题"，然后分隔线，然后是正文。
  使用方法：
        python content_extractor.py
  输入：html_pages/ 目录下的 .html 文件
  输出：text_pages/ 目录下的 .txt 文件

模块3：分句、分词模块
  文件：tokenizer.py
  功能：
        (1) 分句：基于句号、问号、感叹号、换行等标点进行句子切分
        (2) 分词：默认使用jieba分词器（也可切换为前向最大匹配分词）
        (3) 去停用词：过滤常见的无意义词汇（中英文停用词）
        (4) 保存为JSON格式，包含原始句子和分词结果
  使用方法：
        python tokenizer.py
  输入：text_pages/ 目录下的 .txt 文件
  输出：tokenized_pages/ 目录下的 .json 文件
  切换分词器：修改 main() 中的 use_jieba 参数为 False 即可使用最大匹配分词

模块4：倒排索引模块
  文件：inverted_index.py
  功能：遍历分词后的文档，对每个文档去重后构建 "词项→文档ID列表" 的倒排索引。
        同时构建 "文档ID→文件名" 的映射表。
        保存为 inverted_index.json 和 doc_id_map.json。
  使用方法：
        python inverted_index.py
  输入：tokenized_pages/ 目录下的 .json 文件
  输出：
        inverted_index.json  - 倒排索引文件
        doc_id_map.json      - 文档ID映射文件

模块5：网页排序模块
  文件：ranker.py
  功能：实现基于TF-IDF加权的余弦相似度排序算法。
        - 计算每个词项的IDF值
        - 构建查询向量和文档向量
        - 计算余弦相似度并降序排列
        - 支持动态摘要生成，对查询词进行 #高亮# 处理
  使用方法：该模块被 app.py 调用，也可单独测试：
        python ranker.py
  主要函数：
        search(query_tokens, inverted_index, doc_id_map, top_n=20)
        compute_tf_idf(inverted_index, total_docs)
        cosine_similarity(query_vector, doc_vectors)
        get_snippets(doc_name, query_tokens)

模块6：查询模块
  文件：app.py
  功能：提供两种查询接口：
        (1) 命令行模式：python app.py --cli
            用户输入查询词后，显示相关网页名、包含查询词的句子，查询词高亮
        (2) Web UI 模式：python app.py --web  (加分项)
            基于Flask框架提供Web界面，支持浏览器访问 http://127.0.0.1:5000
            支持实时搜索、结果展示、查询词高亮
  使用方法：
        命令行模式：python app.py --cli
        Web界面模式：python app.py --web
  输入：倒排索引文件（inverted_index.json + doc_id_map.json）
  输出：按相关度排序的检索结果，含标题、摘要、查询词高亮


六、依赖库
--------------------------------------------------------------------------------
  pip install jieba beautifulsoup4 flask requests


七、检索示例
--------------------------------------------------------------------------------
查询词：计算机

结果：
  [0.1156] 校友会 (xyh_list.html)
    共商学院发展新蓝图 | 苏州大学#计算机#校友会第一届理事会第二次...
    苏州大学#计算机#校友会第一届理事会成员

  [0.0939] 工作队伍 (28212_list.html)
    #计算机#学院本科生、研究生在校人数（2025年4月）

  注：#...# 表示查询词高亮处理
