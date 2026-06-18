实验4说明文档（网页正文抽取）

一、运行环境
1. 操作系统：Windows 10/11（其他系统也可运行，命令需自行调整）
2. Python：建议 Python 3.8 及以上
3. 依赖库：beautifulsoup4
4. 目录结构要求（与本工程保持一致）
   - official_task.py
   - Ir-2022-spring-all-html/   （输入：1000个html文件）
   - result_1000/               （输出：1000个txt文件）

二、代码编译说明
本实验使用 Python 脚本，不需要传统“编译”步骤。
仅需完成环境准备和依赖安装即可运行。

三、环境准备
在实验4所在目录打开终端，执行：

1) 创建并激活虚拟环境（可选，但推荐）
   python -m venv .venv
   .venv\Scripts\activate

2) 安装依赖
   pip install beautifulsoup4

四、如何执行程序
在实验4目录执行：

python official_task.py

程序行为：
1. 从 Ir-2022-spring-all-html/ 读取所有 .html 文件
2. 去除 script/style 和注释
3. 提取纯文本并规范化空白字符
4. 将结果写入 result_1000/，文件名与原html对应（后缀改为.txt）

五、如何测试并复现实验输出
目标：复现“批量抽取1000个网页正文文本并输出到 result_1000/”的结果。

测试步骤：
1. 清理旧结果（可选）
   - 删除 result_1000/ 目录下已有 .txt 文件，避免与旧结果混淆

2. 运行主程序
   python official_task.py

3. 检查终端输出
   - 过程应出现“已处理 xxx / 1000 个文件...”的进度提示
   - 结束应出现“实战作业完成！共处理 1000 个文件。”

4. 检查输出目录
   - result_1000/ 下应生成约 1000 个 .txt 文件
   - 可随机打开若干文件，确认内容为清洗后的纯文本（无脚本、样式、注释）

六、常见问题
1. 报错“ModuleNotFoundError: No module named 'bs4'”
   - 说明依赖未安装，执行：pip install beautifulsoup4

2. 输出文件数量不对
   - 检查 Ir-2022-spring-all-html/ 中 html 文件数量是否完整
   - 检查运行目录是否为实验4目录

3. 编码问题
   - 程序按 utf-8 并忽略异常字符读取，若源文件异常严重，个别字符可能丢失

七、设计原则说明
本系统按“输入目录 -> 清洗函数 -> 输出目录”的最小流程设计，
逻辑直观、命令少、依赖少，便于教学场景复现与批量处理。