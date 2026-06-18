# 布尔查询程序使用说明

## 环境要求
1. Python 版本：3.7 或更高。
2. 需要安装以下 Python 库：
   - `argparse`（Python 标准库，无需额外安装）
   - `json`（Python 标准库，无需额外安装）
   - `re`（Python 标准库，无需额外安装）
   - `pathlib`（Python 标准库，无需额外安装）

## 文件说明
- `6bool.py`：主程序文件，用于执行布尔查询。
- `实验5/inverted_index.json`：倒排索引文件，存储单词与文档 ID 的映射关系。
- `实验5/doc_id_map.json`：文档 ID 映射文件，存储文档 ID 与文档名称的映射关系。
- `实验6/result/`：查询结果保存目录，每次查询的结果会保存为一个以查询语句命名的 `.txt` 文件。

## 运行步骤
1. 确保 `实验5/inverted_index.json` 和 `实验5/doc_id_map.json` 文件存在，并且内容正确。
2. 打开终端，进入 `实验6` 目录。
3. 运行以下命令启动程序：
   ```bash
   python 6bool.py
   ```
4. 程序启动后，会提示：
   ```
   请输入布尔查询 (输入 'exit' 退出)：
   ```
   输入布尔查询表达式，例如：
   - `Australia`
   - `Australia AND Press`
   - `Australia OR Press`
   - `NOT Australia`
   - `Australia AND (Press OR Canberra)`

5. 按下回车后，程序会输出查询结果，并将结果保存到 `实验6/result/` 目录下，文件名为查询语句（非法字符会被替换）。
6. 输入 `exit` 退出程序。

## 注意事项
- 查询语句支持以下布尔操作符：`AND`、`OR`、`NOT`。
- 查询语句中的括号 `()` 用于指定优先级。
- 如果查询语句有语法错误，程序会提示错误信息。

## 示例
### 示例查询
输入：
```bash
Australia AND Press
```
输出：
```bash
命中文档数: 2
1 Document 1
2 Document 2
```
结果文件：`实验6/result/Australia_AND_Press.txt`
内容：
```
查询: Australia AND Press
命中文档数: 2
1 Document 1
2 Document 2
```