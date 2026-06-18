from bs4 import BeautifulSoup

# 示例 HTML 内容
html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>示例页面</title>
    <style>
        body {font-family: Arial;}
    </style>
    <script>
        console.log("这是一个脚本");
    </script>
</head>
<body>
    <h1>欢迎来到示例页面</h1>
    <p>这是一个段落。</p>
    <p>这是另一个段落，包含 <a href="https://example.com">链接</a>。</p>
    <!-- 这是一个注释 -->
</body>
</html>
"""

# 使用 BeautifulSoup 解析 HTML
print("原始 HTML 内容：")
print(html_content)

print("\n步骤 1: 使用 BeautifulSoup 解析 HTML")
soup = BeautifulSoup(html_content, "html.parser")
print(soup.prettify())  # 格式化输出解析后的 HTML


print("\n步骤 2: 移除 <script> 和 <style> 标签")
#<script> 和 <style> 是网页的功能性代码，不属于正文内容。
for tag in soup(["script", "style"]):
    tag.decompose()
print(soup.prettify())

print("\n步骤 3: 提取纯文本内容")
text = soup.get_text(separator="\n")
# get_text() 方法会提取所有文本内容
# separator 参数指定文本之间的分隔符。
print(text)

print("\n步骤 4: 还原 HTML 实体并规范化空白字符")
import html
import re
text = html.unescape(text)  # 还原 HTML 实体
text = text.replace('\xa0', ' ')  # 替换特殊空格
text = re.sub(r'[ \t]+', ' ', text)  # 合并多余空格
text = re.sub(r'\n\s*\n+', '\n', text)  # 合并多余空行
print(text.strip())