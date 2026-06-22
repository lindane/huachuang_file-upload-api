# 文件上传 API 服务

## 1. 项目概述

基于 Python + Flask + SQLite 实现的轻量级文件上传 REST API 服务，支持单文件上传、批量上传、按类型筛选查询、文件下载、文件删除等功能，内置文件类型校验、大小限制和同名文件冲突处理等安全防护。

**技术栈：**
- **后端框架**：Python 3 + Flask 3.x
- **数据库**：SQLite 3（通过原生 `sqlite3` 模块操作，无 ORM）
- **存储方案**：本地文件系统 + 按日期分子目录

---

## 2. 项目结构

```
huachuang_file-upload-api/
├── app.py            # Flask 应用入口，定义所有路由与核心业务逻辑
├── models.py         # 数据库模型层，封装 SQLite 增删查操作
├── config.py         # 全局配置（上传目录、允许类型、大小限制、数据库路径）
├── uploads/          # 上传文件存放根目录（自动按日期创建子目录）
│   └── 2026-06-22/   # 日期子目录示例
│       ├── test.txt
│       └── photo.jpg
└── files.db          # SQLite 数据库文件（首次运行自动创建）
```

**各文件说明：**

| 文件 | 作用 |
|------|------|
| [config.py](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/config.py) | 集中管理所有配置项，包括上传目录、允许的文件扩展名、文件大小上限、数据库路径 |
| [models.py](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/models.py) | 数据访问层，封装 `sqlite3` 操作，提供文件记录的增、删、查等函数 |
| [app.py](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py) | Flask 应用主体，定义 5 个 REST API 路由，处理上传、下载、删除、查询等请求 |

---

## 3. API 接口文档

### 3.1 POST /upload — 单文件上传

**功能说明：** 接收单个文件上传，保存到 `uploads/YYYY-MM-DD/` 目录，写入数据库记录。

**请求：**
- Content-Type：`multipart/form-data`
- 表单字段名：`file`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| file | File | 是 | 待上传的文件 |

**成功响应（200）：**
```json
{
  "id": "6795b44d-77ff-4a78-bfb8-330be6aa2133",
  "filename": "report.pdf"
}
```

| 字段 | 说明 |
|------|------|
| id | 文件唯一标识（UUID v4） |
| filename | 实际保存的文件名（同名时已自动加后缀） |

**错误码：**
| 状态码 | 场景 | 响应示例 |
|--------|------|---------|
| 400 | 缺少 file 字段 | `{"error": "未找到文件字段"}` |
| 400 | 文件名为空 | `{"error": "未选择文件"}` |
| 400 | 文件类型不允许 | `{"error": "不支持的文件类型，仅允许 .txt .pdf .png .jpg"}` |
| 413 | 文件超过 16MB | `{"error": "文件超过大小限制，最大 16MB"}` |

**curl 示例：**
```bash
curl -X POST http://localhost:5000/upload \
  -F "file=@/path/to/document.pdf"
```

---

### 3.2 POST /upload/batch — 批量文件上传

**功能说明：** 接收多个文件同时上传，逐个处理，部分成功部分失败时整体返回 200。

**请求：**
- Content-Type：`multipart/form-data`
- 表单字段名：`files`（多个文件使用相同字段名）

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| files | File[] | 是 | 多个待上传文件 |

**成功响应（200）：**
```json
{
  "success": [
    {"id": "6795b44d-77ff-4a78-bfb8-330be6aa2133", "filename": "a.txt"},
    {"id": "e3cb209b-8a21-44a0-a23e-3e8fa49fb596", "filename": "b.pdf"}
  ],
  "failed": [
    {"filename": "virus.exe", "reason": "不支持的文件类型，仅允许 .txt .pdf .png .jpg"},
    {"filename": "huge.zip", "reason": "文件超过大小限制，最大 16MB"}
  ]
}
```

| 字段 | 说明 |
|------|------|
| success | 上传成功的文件列表（id + filename） |
| failed | 上传失败的文件列表（filename + reason 失败原因） |

**错误码：**
| 状态码 | 场景 | 响应示例 |
|--------|------|---------|
| 400 | 未提交任何文件 | `{"error": "未找到文件字段"}` |

> **注意：** 批量上传在路由内部逐个校验文件大小，避免了 Flask 全局 413 拦截导致整个请求失败。因此单个文件超限不会影响其他文件。

**curl 示例：**
```bash
curl -X POST http://localhost:5000/upload/batch \
  -F "files=@/path/to/doc1.txt" \
  -F "files=@/path/to/doc2.pdf" \
  -F "files=@/path/to/bad.exe"
```

---

### 3.3 GET /files — 获取文件列表

**功能说明：** 返回所有已上传文件的列表，支持按文件类型筛选。

**请求参数（Query String）：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| type | string | 否 | 文件扩展名（不含点），如 `pdf`、`png`。不传则返回全部 |

**成功响应（200）：**
```json
[
  {
    "filename": "report.pdf",
    "size": "2.5 MB",
    "uploaded_at": "2026-06-22 10:30:00"
  },
  {
    "filename": "photo.jpg",
    "size": "856.3 KB",
    "uploaded_at": "2026-06-22 09:15:00"
  }
]
```

| 字段 | 说明 |
|------|------|
| filename | 保存的文件名 |
| size | 格式化后的文件大小，≥ 1MB 显示 MB，否则显示 KB，保留 1 位小数 |
| uploaded_at | 上传时间（格式：`YYYY-MM-DD HH:MM:SS`） |

**curl 示例：**
```bash
# 获取全部文件
curl http://localhost:5000/files

# 只获取 PDF 文件
curl "http://localhost:5000/files?type=pdf"

# 只获取 PNG 图片
curl "http://localhost:5000/files?type=png"
```

---

### 3.4 GET /files/<file_id> — 下载文件

**功能说明：** 根据文件 ID 下载文件，以附件形式返回，设置正确的 Content-Type。

**路径参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| file_id | string | 文件的 UUID（上传接口返回的 id） |

**成功响应（200）：**
- 返回文件二进制内容
- 响应头设置：
  - `Content-Disposition: attachment; filename=<原文件名>`
  - `Content-Type`：根据扩展名自动识别（见下表）

| 扩展名 | Content-Type |
|--------|-------------|
| .txt | `text/plain` |
| .pdf | `application/pdf` |
| .png | `image/png` |
| .jpg | `image/jpeg` |

**错误码：**
| 状态码 | 场景 | 响应示例 |
|--------|------|---------|
| 404 | 文件 ID 不存在 | `{"error": "文件不存在"}` |

**curl 示例：**
```bash
curl -O http://localhost:5000/files/6795b44d-77ff-4a78-bfb8-330be6aa2133
```

---

### 3.5 DELETE /files/<file_id> — 删除文件

**功能说明：** 根据文件 ID 删除文件，同时删除磁盘上的物理文件和数据库记录。

**路径参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| file_id | string | 文件的 UUID |

**成功响应（200）：**
```json
{
  "message": "删除成功",
  "id": "6795b44d-77ff-4a78-bfb8-330be6aa2133",
  "filename": "report.pdf"
}
```

**错误码：**
| 状态码 | 场景 | 响应示例 |
|--------|------|---------|
| 404 | 文件 ID 不存在 | `{"error": "文件不存在"}` |

**curl 示例：**
```bash
curl -X DELETE http://localhost:5000/files/6795b44d-77ff-4a78-bfb8-330be6aa2133
```

---

## 4. 数据库设计

数据库文件：`files.db`（SQLite 格式），位于项目根目录。

### 4.1 files 表结构

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | TEXT | PRIMARY KEY | 文件唯一标识，UUID v4 字符串 |
| filename | TEXT | NOT NULL | 保存的文件名（含扩展名，同名冲突时已加后缀） |
| filepath | TEXT | NOT NULL | 磁盘绝对路径，如 `/project/uploads/2026-06-22/test.txt` |
| size | INTEGER | NOT NULL | 文件大小，单位：字节 |
| uploaded_at | TEXT | NOT NULL | 上传时间，格式 `YYYY-MM-DD HH:MM:SS` |

建表语句见 [models.py#L14-L27](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/models.py#L14-L27)。

---

## 5. 核心逻辑说明

### 5.1 按日期子目录存放文件

**实现位置：** [app.py#L60-L62](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L60-L62)（单文件）和 [app.py#L87-L89](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L87-L89)（批量）

**逻辑：**
```python
date_str = datetime.now().strftime('%Y-%m-%d')
date_dir = os.path.join(UPLOAD_FOLDER, date_str)
os.makedirs(date_dir, exist_ok=True)
```
每天上传的文件自动存放到 `uploads/YYYY-MM-DD/` 子目录中，目录不存在时自动创建。这有助于按时间归档管理文件，避免单目录文件过多。

---

### 5.2 同名文件冲突自动加后缀

**实现位置：** [app.py#L30-L37](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L30-L37) 中的 `generate_unique_filename()` 函数

**逻辑：**
```python
def generate_unique_filename(date_dir, filename):
    base, ext = os.path.splitext(filename)
    candidate = filename
    counter = 1
    while os.path.exists(os.path.join(date_dir, candidate)):
        candidate = f'{base}_{counter}{ext}'
        counter += 1
    return candidate
```
以循环递增计数器的方式检测文件名是否存在：
- 第 1 次上传 `test.txt` → `test.txt`
- 第 2 次上传同名文件 → `test_1.txt`
- 第 3 次上传同名文件 → `test_2.txt`

每个文件都会生成独立的数据库记录，旧文件不会被覆盖。

---

### 5.3 文件大小格式化为可读字符串

**实现位置：** [app.py#L40-L44](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L40-L44) 中的 `format_size()` 函数

**逻辑：**
```python
def format_size(size_bytes):
    if size_bytes >= 1024 * 1024:
        return f'{round(size_bytes / (1024 * 1024), 1)} MB'
    else:
        return f'{round(size_bytes / 1024, 1)} KB'
```
- **≥ 1,048,576 字节（1 MB）**：转换为 MB，保留 1 位小数
- **< 1 MB**：转换为 KB，保留 1 位小数

示例：`500 → "0.5 KB"`，`2621440 → "2.5 MB"`

---

### 5.4 批量上传的部分成功处理

**实现位置：** [app.py#L80-L123](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L80-L123) 中的 `upload_batch()` 路由

**关键设计：**
1. **独立校验**：每个文件依次进行空文件名检查、类型校验、大小校验，任一校验失败则记录到 `failed` 列表并跳过后续步骤
2. **内部大小检查**：通过 `file.seek(0, 2)` 跳到流末尾读取字节数，避免 Flask 全局 `MAX_CONTENT_LENGTH` 拦截导致整个请求 413 失败
3. **独立保存**：成功的文件写入磁盘和数据库，追加到 `success` 列表
4. **统一响应**：无论全部成功、部分成功或全部失败，HTTP 状态码均为 200，调用方通过 `success` 和 `failed` 两个数组判断每个文件的结果

---

### 5.5 下载时设置正确的 Content-Type

**实现位置：** [app.py#L17-L27](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L17-L27) 中的 `MIME_TYPES` 映射表和 `get_content_type()` 函数

**逻辑：**
```python
MIME_TYPES = {
    'txt': 'text/plain',
    'pdf': 'application/pdf',
    'png': 'image/png',
    'jpg': 'image/jpeg'
}
```
下载路由 [app.py#L138-L154](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L138-L154) 根据文件扩展名查找对应的 MIME 类型，通过 `send_from_directory()` 的 `mimetype` 参数设置响应头。这样浏览器可以正确处理文件（例如图片直接预览，PDF 用阅读器打开）。

---

### 5.6 删除时同步清理磁盘和数据库

**实现位置：** [app.py#L157-L172](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L157-L172) 中的 `delete_file_route()` 路由

**执行顺序：**
1. **先校验存在性**：调用 `get_file_by_id()` 查询数据库，不存在直接返回 404
2. **删除物理文件**：`os.remove(file_info['filepath'])`，并先检查文件是否存在（避免磁盘文件已丢失导致异常）
3. **删除数据库记录**：调用 `delete_file()` 执行 SQL DELETE

这种"先文件后数据库"的顺序可以避免出现"数据库记录已删但磁盘文件残留"的不一致情况。即使物理文件删除失败，数据库记录仍然存在，后续可以通过接口重试删除。

---

## 6. 安全措施

| 防护项 | 实现方式 | 代码位置 |
|--------|---------|---------|
| **文件类型校验** | 白名单机制，仅允许 `.txt .pdf .png .jpg` 四种扩展名，通过 `allowed_file()` 函数比对 `ALLOWED_EXTENSIONS` 集合 | [app.py#L13-L14](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L13-L14)、[config.py#L7](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/config.py#L7) |
| **文件大小限制** | 单文件上传：Flask 全局 `MAX_CONTENT_LENGTH = 16MB`，超限触发 413 错误处理器；批量上传：路由内部 `file.tell()` 逐文件读取大小校验 | [config.py#L9](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/config.py#L9)、[app.py#L10](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L10)、[app.py#L103-L109](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L103-L109) |
| **路径穿越防护** | 文件名保存前由服务端生成安全路径（`os.path.join(UPLOAD_FOLDER, date_str, safe_filename)`），下载时通过数据库中的绝对路径 + `send_from_directory()` 返回，杜绝客户端构造 `../` 访问任意目录 | [app.py#L66-L67](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L66-L67)、[app.py#L144-L154](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L144-L154) |
| **SQL 注入防护** | 所有数据库查询均使用参数化查询（`?` 占位符），不拼接 SQL 字符串 | models.py 所有 SQL 语句 |
| **文件 ID 防猜解** | 使用 UUID v4（128 位随机）作为文件 ID，无法被枚举或顺序猜测 | [models.py#L31](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/models.py#L31) |
| **同名文件不覆盖** | 文件名冲突时自动追加 `_1`、`_2` 后缀，防止上传覆盖重要文件 | [app.py#L30-L37](file:///Users/lindan/Desktop/solo/task_project/huachuang_file-upload-api/app.py#L30-L37) |

---

## 7. 运行方式

### 7.1 环境要求

- Python **3.8+**
- pip（Python 包管理器）

### 7.2 安装依赖

本项目仅依赖 Flask 一个第三方库：

```bash
pip install flask
```

或使用 requirements.txt（如已生成）：
```bash
pip install -r requirements.txt
```

### 7.3 启动服务

```bash
cd huachuang_file-upload-api
python3 app.py
```

服务默认启动在 `http://localhost:5000`，首次运行会自动：
- 创建 `uploads/` 目录结构
- 创建 `files.db` 数据库文件和 `files` 表

### 7.4 快速测试（Python 脚本）

```python
import io
from app import app

client = app.test_client()

# 上传文件
resp = client.post(
    '/upload',
    data={'file': (io.BytesIO(b'Hello World!'), 'hello.txt')},
    content_type='multipart/form-data'
)
print(resp.get_json())
# 输出: {'id': 'xxx', 'filename': 'hello.txt'}

file_id = resp.get_json()['id']

# 查看列表
print(client.get('/files').get_json())

# 按类型筛选
print(client.get('/files?type=txt').get_json())

# 下载
resp = client.get(f'/files/{file_id}')
print(resp.data)  # b'Hello World!'

# 删除
print(client.delete(f'/files/{file_id}').get_json())
```

### 7.5 快速测试（curl 命令）

```bash
# 1. 上传文件
curl -X POST http://localhost:5000/upload \
  -F "file=@./example.txt"

# 2. 批量上传
curl -X POST http://localhost:5000/upload/batch \
  -F "files=@./a.txt" \
  -F "files=@./b.pdf"

# 3. 查询所有文件
curl http://localhost:5000/files

# 4. 只查询 PDF
curl "http://localhost:5000/files?type=pdf"

# 5. 下载文件（替换 <file_id>）
curl -O http://localhost:5000/files/<file_id>

# 6. 删除文件（替换 <file_id>）
curl -X DELETE http://localhost:5000/files/<file_id>
```
