<p align="center">
  <img src="https://img.shields.io/badge/version-v1.0.0-blue" alt="Version">
  <img src="https://img.shields.io/badge/python-3.9%2B-green" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-orange" alt="License">
  <img src="https://img.shields.io/badge/dependencies-zero-red" alt="Dependencies">
</p>

<h1 align="center">TimeScope-CLI</h1>

<p align="center">
  <b>轻量级终端时效性多源研究引擎</b><br>
  <i>Lightweight Terminal Time-Sensitive Multi-Source Research Engine</i>
</p>

<p align="center">
  <a href="https://github.com/gitstq/TimeScope-CLI">GitHub</a> | MIT License | by <a href="https://github.com/gitstq">gitstq (琦琦)</a>
</p>

---

**[简体中文](#简体中文)** | **[繁體中文](#繁體中文)** | **[English](#english)**

---

<a id="简体中文"></a>

# 简体中文

## 🎉 项目介绍

**TimeScope-CLI** 是一个轻量级的终端时效性多源研究引擎，专为开发者和技术爱好者打造。它能够从 **Hacker News、Reddit、GitHub、Product Hunt、Dev.to** 等多个主流技术平台搜索任意话题，按自定义时间范围过滤结果，并使用 **TF-IDF 算法**生成结构化智能摘要——全程零 LLM 依赖、零外部依赖。

### 解决什么问题？

- **信息分散**：技术话题散落在 HN、Reddit、GitHub 等不同平台，逐个搜索效率低下
- **时效性缺失**：传统搜索引擎难以按时间范围精准过滤技术内容
- **工具臃肿**：现有研究工具依赖复杂，安装配置繁琐，动辄需要 Node.js、Docker 等环境
- **成本高昂**：大多数 AI 摘要工具依赖 LLM API，存在调用成本和隐私顾虑

### 自研差异化亮点

灵感来源于 GitHub Trending 上的 **last30days-skill** 项目，但 TimeScope-CLI 完全独立自研，在以下方面实现了差异化突破：

| 特性 | last30days-skill | TimeScope-CLI |
|------|-----------------|---------------|
| 数据源数量 | 较少 | **5+ 数据源** |
| 中文支持 | 无 | **完整中英文双语** |
| 本地缓存 | 无 | **SQLite 增量缓存** |
| 外部依赖 | 有 | **零依赖（纯标准库）** |
| 智能摘要 | 依赖 LLM | **TF-IDF 本地计算** |
| 输出格式 | 单一 | **表格/Markdown/JSON** |
| 架构 | 多文件 | **单文件架构** |

---

## ✨ 核心特性

1. 🔍 **多源数据采集** — 覆盖 Hacker News、Reddit、GitHub、Product Hunt、Dev.to 五大平台，一键跨源搜索
2. ⏰ **时效性过滤** — 自定义时间范围（1天~365天），精准捕获最新技术动态，综合评分融合新鲜度权重
3. 🧠 **TF-IDF 智能摘要** — 纯 Python 实现关键词提取与结构化摘要生成，零 LLM 依赖，零 API 成本
4. 📊 **多格式输出** — 支持终端 Unicode 表格、Markdown 报告、JSON 结构化数据三种输出格式
5. 💾 **SQLite 本地缓存** — 基于 SQLite 的增量缓存系统，支持 TTL 过期策略，避免重复请求
6. 🌍 **中英文双语支持** — 完整的中英文停用词表与分词策略，中英文话题均可高效处理
7. 📦 **零外部依赖** — 仅使用 Python 标准库（urllib、sqlite3、json、re 等），无需 pip install 任何第三方包
8. 🚀 **单文件架构** — 全部功能封装在一个 `timescope.py` 文件中，下载即用，绿色便携

---

## 🚀 快速开始

### 环境要求

- **Python 3.9+**（推荐 3.10 或更高版本）
- 无需安装任何第三方依赖
- 需要网络连接以访问各数据源 API

### 安装

**方式一：直接下载（推荐）**

```bash
# 克隆仓库
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI

# 直接运行，无需安装依赖
python timescope.py version
```

**方式二：pip 安装**

```bash
pip install timescope-cli

# 安装后可直接使用 timescope 命令
timescope version
```

**方式三：手动安装**

```bash
# 下载 timescope.py 到本地
curl -O https://raw.githubusercontent.com/gitstq/TimeScope-CLI/main/timescope.py

# 赋予执行权限（可选）
chmod +x timescope.py

# 运行
python timescope.py version
```

### 第一次使用

```bash
# 查看版本信息，验证安装成功
python timescope.py version

# 查看所有可用数据源
python timescope.py sources --list

# 搜索近30天内关于 "AI agents" 的内容
python timescope.py research "AI agents" --days 30 --sources hn,reddit,github --format table
```

---

## 📖 详细使用指南

### 基础用法

**搜索特定话题：**

```bash
# 搜索近30天内关于 "AI agents" 的内容（默认时间范围）
python timescope.py research "AI agents"

# 搜索近7天内关于 "Rust" 的内容
python timescope.py research "Rust" --days 7

# 搜索中文话题
python timescope.py research "大语言模型" --days 14 --sources hn,github
```

**查看技术趋势：**

```bash
# 查看近7天的技术趋势（默认从 GitHub + Hacker News 获取）
python timescope.py trending --category technology --days 7

# 查看近30天的 AI 趋势
python timescope.py trending --category AI --days 30
```

### 高级用法

**自定义数据源：**

```bash
# 仅从 Hacker News 和 Reddit 搜索
python timescope.py research "LLM" --sources hn,reddit --days 14

# 从所有可用数据源搜索
python timescope.py research "web development" --sources hn,reddit,github,producthunt,devto --days 30
```

**自定义输出格式：**

```bash
# Markdown 格式输出并保存到文件
python timescope.py research "AI agents" --days 30 --format markdown --output report.md

# JSON 格式输出（便于程序处理）
python timescope.py research "Python" --days 7 --format json --output data.json

# 终端表格格式（默认）
python timescope.py research "Kubernetes" --days 14 --format table
```

**缓存管理：**

```bash
# 查看缓存统计信息
python timescope.py cache --stats

# 清理过期缓存
python timescope.py cache --clean

# 同时查看统计并清理
python timescope.py cache --clean --stats
```

**禁用缓存：**

```bash
# 强制重新获取数据，不使用缓存
python timescope.py research "machine learning" --days 7 --no-cache
```

### 命令参考

| 命令 | 说明 | 示例 |
|------|------|------|
| `research <topic>` | 研究指定话题 | `python timescope.py research "AI"` |
| `trending` | 获取趋势话题 | `python timescope.py trending --category tech` |
| `cache` | 缓存管理 | `python timescope.py cache --stats` |
| `sources` | 列出可用数据源 | `python timescope.py sources --list` |
| `version` | 显示版本信息 | `python timescope.py version` |

**research 命令参数：**

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `topic` | 研究话题（必填） | - |
| `--days` | 时间范围（天） | 30 |
| `--sources` | 数据源（逗号分隔） | 全部 |
| `--format` | 输出格式：table/markdown/md/json | table |
| `--output` | 输出文件路径 | 终端输出 |
| `--no-cache` | 禁用缓存 | false |

**trending 命令参数：**

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--category` | 趋势分类 | technology |
| `--days` | 时间范围（天） | 7 |
| `--no-cache` | 禁用缓存 | false |

### 使用场景示例

**场景一：技术选型调研**

```bash
# 调研 "Web framework" 近30天在各平台的热度
python timescope.py research "web framework" --days 30 --sources hn,reddit,github,devto --format markdown --output web_framework_report.md
```

**场景二：竞品追踪**

```bash
# 追踪 "Cursor AI" 近14天的动态
python timescope.py research "Cursor AI" --days 14 --sources hn,reddit,github,producthunt --format table
```

**场景三：每日技术速报**

```bash
# 每天获取最新技术趋势
python timescope.py trending --category technology --days 1
```

**场景四：开源项目发现**

```bash
# 发现近30天热门开源项目
python timescope.py research "CLI tool" --days 30 --sources github,hn --format table
```

---

## 💡 设计思路与迭代规划

### 设计理念

TimeScope-CLI 遵循以下核心设计理念：

- **极简主义**：零外部依赖，单文件架构，下载即用，不污染系统环境
- **时效优先**：以时间维度为核心过滤条件，确保研究结果具有时效价值
- **离线友好**：SQLite 本地缓存 + TF-IDF 本地计算，最小化网络依赖
- **隐私至上**：所有计算在本地完成，不调用任何 LLM API，不上传用户数据

### 技术选型原因

| 技术选择 | 原因 |
|----------|------|
| Python 标准库 | 零依赖安装，降低用户使用门槛 |
| SQLite | 内置于 Python，轻量可靠，无需额外数据库服务 |
| TF-IDF | 经典且高效的文本摘要算法，无需 GPU/AI 推理 |
| 单文件架构 | 便于分发和部署，降低维护复杂度 |
| REST/JSON API | 各数据源普遍支持，无需浏览器渲染 |

### 后续迭代计划

- [ ] **更多数据源**：接入 Lobsters、Stack Overflow、HackerNoon 等平台
- [ ] **交互式模式**：添加 TUI（终端用户界面），支持交互式浏览和筛选
- [ ] **导出增强**：支持 HTML、PDF 报告导出
- [ ] **定时任务**：支持 cron 式定时采集与推送通知
- [ ] **配置系统**：支持 YAML/TOML 配置文件自定义数据源和参数
- [ ] **插件机制**：允许用户编写自定义数据源插件
- [ ] **Product Hunt 完整支持**：实现 GraphQL API 认证与数据采集

---

## 📦 安装与部署

### pip 安装

```bash
# 从 PyPI 安装（发布后可用）
pip install timescope-cli

# 验证安装
timescope version
```

### 手动安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI

# 直接运行
python timescope.py version

# 或者使用 pip 从本地安装
pip install .
```

### Docker 部署（可选）

```bash
# 使用 Docker 运行
docker run --rm -it \
  -v $(pwd)/output:/output \
  python:3.11-slim \
  bash -c "pip install timescope-cli && timescope research 'AI agents' --days 30 --format markdown --output /output/report.md"
```

### 从源码运行

```bash
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI
python timescope.py research "your topic" --days 30
```

---

## 🤝 贡献指南

我们欢迎并感谢所有形式的贡献！无论是提交 Bug、改进文档，还是贡献新功能。

### PR 提交规范

1. **Fork** 本仓库并创建你的分支：`git checkout -b feature/your-feature`
2. **编写代码**，确保遵循现有代码风格
3. **测试**：运行 `python -m pytest tests/` 确保所有测试通过
4. **提交**：使用清晰的 commit message 描述变更内容
5. **发起 Pull Request**，详细说明改动内容和目的

### Issue 反馈规则

- 使用 **清晰的标题** 描述问题或建议
- 提供足够的 **复现步骤** 和 **环境信息**（Python 版本、操作系统等）
- 附上相关的 **日志输出** 或截图
- 一个 Issue 只讨论 **一个主题**，避免混杂多个问题

---

## 📄 开源协议

本项目基于 **MIT License** 开源。

```
MIT License

Copyright (c) 2024 gitstq (琦琦)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

这意味着你可以自由地使用、修改、分发本项目，包括用于商业用途，只需保留版权声明即可。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq (琦琦)</a>
</p>

---
---

<a id="繁體中文"></a>

# 繁體中文

## 🎉 專案介紹

**TimeScope-CLI** 是一個輕量級的終端時效性多源研究引擎，專為開發者與技術愛好者打造。它能夠從 **Hacker News、Reddit、GitHub、Product Hunt、Dev.to** 等多個主流技術平台搜尋任意話題，按自訂時間範圍過濾結果，並使用 **TF-IDF 演算法**生成結構化智慧摘要——全程零 LLM 依賴、零外部依賴。

### 解決什麼問題？

- **資訊分散**：技術話題散落在 HN、Reddit、GitHub 等不同平台，逐一搜尋效率低下
- **時效性缺失**：傳統搜尋引擎難以按時間範圍精準過濾技術內容
- **工具臃腫**：現有研究工具依賴複雜，安裝配置繁瑣，動輒需要 Node.js、Docker 等環境
- **成本高昂**：大多數 AI 摘要工具依賴 LLM API，存在呼叫成本與隱私顧慮

### 自研差異化亮點

靈感來源於 GitHub Trending 上的 **last30days-skill** 專案，但 TimeScope-CLI 完全獨立自研，在以下方面實現了差異化突破：

| 特性 | last30days-skill | TimeScope-CLI |
|------|-----------------|---------------|
| 資料源數量 | 較少 | **5+ 資料源** |
| 中文支援 | 無 | **完整中英文雙語** |
| 本地快取 | 無 | **SQLite 增量快取** |
| 外部依賴 | 有 | **零依賴（純標準庫）** |
| 智慧摘要 | 依賴 LLM | **TF-IDF 本地計算** |
| 輸出格式 | 單一 | **表格/Markdown/JSON** |
| 架構 | 多檔案 | **單檔案架構** |

---

## ✨ 核心特性

1. 🔍 **多源資料採集** — 覆蓋 Hacker News、Reddit、GitHub、Product Hunt、Dev.to 五大平台，一鍵跨源搜尋
2. ⏰ **時效性過濾** — 自訂時間範圍（1天~365天），精準捕獲最新技術動態，綜合評分融合新鮮度權重
3. 🧠 **TF-IDF 智慧摘要** — 純 Python 實現關鍵詞提取與結構化摘要生成，零 LLM 依賴，零 API 成本
4. 📊 **多格式輸出** — 支援終端 Unicode 表格、Markdown 報告、JSON 結構化資料三種輸出格式
5. 💾 **SQLite 本地快取** — 基於 SQLite 的增量快取系統，支援 TTL 過期策略，避免重複請求
6. 🌍 **中英文雙語支援** — 完整的中英文停用詞表與分詞策略，中英文話題均可高效處理
7. 📦 **零外部依賴** — 僅使用 Python 標準庫（urllib、sqlite3、json、re 等），無需 pip install 任何第三方套件
8. 🚀 **單檔案架構** — 全部功能封裝在一個 `timescope.py` 檔案中，下載即用，綠色便攜

---

## 🚀 快速開始

### 環境要求

- **Python 3.9+**（推薦 3.10 或更高版本）
- 無需安裝任何第三方依賴
- 需要網路連線以存取各資料源 API

### 安裝

**方式一：直接下載（推薦）**

```bash
# 克隆倉庫
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI

# 直接運行，無需安裝依賴
python timescope.py version
```

**方式二：pip 安裝**

```bash
pip install timescope-cli

# 安裝後可直接使用 timescope 命令
timescope version
```

**方式三：手動安裝**

```bash
# 下載 timescope.py 到本地
curl -O https://raw.githubusercontent.com/gitstq/TimeScope-CLI/main/timescope.py

# 賦予執行權限（可選）
chmod +x timescope.py

# 運行
python timescope.py version
```

### 第一次使用

```bash
# 查看版本資訊，驗證安裝成功
python timescope.py version

# 查看所有可用資料源
python timescope.py sources --list

# 搜尋近30天內關於 "AI agents" 的內容
python timescope.py research "AI agents" --days 30 --sources hn,reddit,github --format table
```

---

## 📖 詳細使用指南

### 基礎用法

**搜尋特定話題：**

```bash
# 搜尋近30天內關於 "AI agents" 的內容（預設時間範圍）
python timescope.py research "AI agents"

# 搜尋近7天內關於 "Rust" 的內容
python timescope.py research "Rust" --days 7

# 搜尋中文話題
python timescope.py research "大語言模型" --days 14 --sources hn,github
```

**查看技術趨勢：**

```bash
# 查看近7天的技術趨勢（預設從 GitHub + Hacker News 取得）
python timescope.py trending --category technology --days 7

# 查看近30天的 AI 趨勢
python timescope.py trending --category AI --days 30
```

### 進階用法

**自訂資料源：**

```bash
# 僅從 Hacker News 和 Reddit 搜尋
python timescope.py research "LLM" --sources hn,reddit --days 14

# 從所有可用資料源搜尋
python timescope.py research "web development" --sources hn,reddit,github,producthunt,devto --days 30
```

**自訂輸出格式：**

```bash
# Markdown 格式輸出並儲存到檔案
python timescope.py research "AI agents" --days 30 --format markdown --output report.md

# JSON 格式輸出（便於程式處理）
python timescope.py research "Python" --days 7 --format json --output data.json

# 終端表格格式（預設）
python timescope.py research "Kubernetes" --days 14 --format table
```

**快取管理：**

```bash
# 查看快取統計資訊
python timescope.py cache --stats

# 清理過期快取
python timescope.py cache --clean

# 同時查看統計並清理
python timescope.py cache --clean --stats
```

**停用快取：**

```bash
# 強制重新取得資料，不使用快取
python timescope.py research "machine learning" --days 7 --no-cache
```

### 命令參考

| 命令 | 說明 | 範例 |
|------|------|------|
| `research <topic>` | 研究指定話題 | `python timescope.py research "AI"` |
| `trending` | 取得趨勢話題 | `python timescope.py trending --category tech` |
| `cache` | 快取管理 | `python timescope.py cache --stats` |
| `sources` | 列出可用資料源 | `python timescope.py sources --list` |
| `version` | 顯示版本資訊 | `python timescope.py version` |

**research 命令參數：**

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `topic` | 研究話題（必填） | - |
| `--days` | 時間範圍（天） | 30 |
| `--sources` | 資料源（逗號分隔） | 全部 |
| `--format` | 輸出格式：table/markdown/md/json | table |
| `--output` | 輸出檔案路徑 | 終端輸出 |
| `--no-cache` | 停用快取 | false |

**trending 命令參數：**

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `--category` | 趨勢分類 | technology |
| `--days` | 時間範圍（天） | 7 |
| `--no-cache` | 停用快取 | false |

### 使用場景範例

**場景一：技術選型調研**

```bash
# 調研 "Web framework" 近30天在各平台的熱度
python timescope.py research "web framework" --days 30 --sources hn,reddit,github,devto --format markdown --output web_framework_report.md
```

**場景二：競品追蹤**

```bash
# 追蹤 "Cursor AI" 近14天的動態
python timescope.py research "Cursor AI" --days 14 --sources hn,reddit,github,producthunt --format table
```

**場景三：每日技術速報**

```bash
# 每天取得最新技術趨勢
python timescope.py trending --category technology --days 1
```

**場景四：開源專案發現**

```bash
# 發現近30天熱門開源專案
python timescope.py research "CLI tool" --days 30 --sources github,hn --format table
```

---

## 💡 設計思路與迭代規劃

### 設計理念

TimeScope-CLI 遵循以下核心設計理念：

- **極簡主義**：零外部依賴，單檔案架構，下載即用，不汙染系統環境
- **時效優先**：以時間維度為核心過濾條件，確保研究結果具有時效價值
- **離線友善**：SQLite 本地快取 + TF-IDF 本地計算，最小化網路依賴
- **隱私至上**：所有計算在本地完成，不呼叫任何 LLM API，不上傳使用者資料

### 技術選型原因

| 技術選擇 | 原因 |
|----------|------|
| Python 標準庫 | 零依賴安裝，降低使用者使用門檻 |
| SQLite | 內建於 Python，輕量可靠，無需額外資料庫服務 |
| TF-IDF | 經典且高效的文字摘要演算法，無需 GPU/AI 推理 |
| 單檔案架構 | 便於分發和部署，降低維護複雜度 |
| REST/JSON API | 各資料源普遍支援，無需瀏覽器渲染 |

### 後續迭代計畫

- [ ] **更多資料源**：接入 Lobsters、Stack Overflow、HackerNoon 等平台
- [ ] **互動式模式**：新增 TUI（終端使用者介面），支援互動式瀏覽與篩選
- [ ] **匯出增強**：支援 HTML、PDF 報告匯出
- [ ] **定時任務**：支援 cron 式定時採集與推播通知
- [ ] **配置系統**：支援 YAML/TOML 配置檔自訂資料源與參數
- [ ] **外掛機制**：允許使用者編寫自訂資料源外掛
- [ ] **Product Hunt 完整支援**：實現 GraphQL API 認證與資料採集

---

## 📦 安裝與部署

### pip 安裝

```bash
# 從 PyPI 安裝（發佈後可用）
pip install timescope-cli

# 驗證安裝
timescope version
```

### 手動安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI

# 直接運行
python timescope.py version

# 或者使用 pip 從本地安裝
pip install .
```

### Docker 部署（可選）

```bash
# 使用 Docker 運行
docker run --rm -it \
  -v $(pwd)/output:/output \
  python:3.11-slim \
  bash -c "pip install timescope-cli && timescope research 'AI agents' --days 30 --format markdown --output /output/report.md"
```

### 從原始碼運行

```bash
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI
python timescope.py research "your topic" --days 30
```

---

## 🤝 貢獻指南

我們歡迎並感謝所有形式的貢獻！無論是提交 Bug、改進文件，還是貢獻新功能。

### PR 提交規範

1. **Fork** 本倉庫並建立你的分支：`git checkout -b feature/your-feature`
2. **編寫程式碼**，確保遵循現有程式碼風格
3. **測試**：運行 `python -m pytest tests/` 確保所有測試通過
4. **提交**：使用清晰的 commit message 描述變更內容
5. **發起 Pull Request**，詳細說明改動內容和目的

### Issue 回饋規則

- 使用 **清晰的標題** 描述問題或建議
- 提供足夠的 **重現步驟** 和 **環境資訊**（Python 版本、作業系統等）
- 附上相關的 **日誌輸出** 或截圖
- 一個 Issue 只討論 **一個主題**，避免混雜多個問題

---

## 📄 開源協議

本專案基於 **MIT License** 開源。

```
MIT License

Copyright (c) 2024 gitstq (琦琦)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

這意味著你可以自由地使用、修改、分發本專案，包括用於商業用途，只需保留版權聲明即可。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq (琦琦)</a>
</p>

---
---

<a id="english"></a>

# English

## 🎉 Project Introduction

**TimeScope-CLI** is a lightweight terminal-based time-sensitive multi-source research engine, designed for developers and tech enthusiasts. It searches any topic across **Hacker News, Reddit, GitHub, Product Hunt, and Dev.to**, filters results by customizable time ranges, and generates structured intelligent summaries using the **TF-IDF algorithm** -- all with zero LLM dependency and zero external dependencies.

### What Problems Does It Solve?

- **Scattered Information**: Tech topics are spread across HN, Reddit, GitHub, and other platforms; searching each one individually is inefficient
- **Lack of Timeliness**: Traditional search engines struggle to filter tech content by precise time ranges
- **Bloated Tools**: Existing research tools have complex dependencies, tedious installation processes, and often require Node.js, Docker, or other heavy runtimes
- **High Costs**: Most AI summary tools rely on LLM APIs, incurring usage costs and raising privacy concerns

### Differentiation Highlights

Inspired by the **last30days-skill** project on GitHub Trending, TimeScope-CLI is fully independently developed with the following differentiating breakthroughs:

| Feature | last30days-skill | TimeScope-CLI |
|---------|-----------------|---------------|
| Number of Sources | Fewer | **5+ Sources** |
| Chinese Support | None | **Full Bilingual (EN/ZH)** |
| Local Cache | None | **SQLite Incremental Cache** |
| External Dependencies | Yes | **Zero Dependencies (Stdlib Only)** |
| Smart Summaries | LLM-dependent | **TF-IDF Local Computation** |
| Output Formats | Single | **Table/Markdown/JSON** |
| Architecture | Multi-file | **Single-File Architecture** |

---

## ✨ Core Features

1. 🔍 **Multi-Source Data Collection** -- Covers five major platforms: Hacker News, Reddit, GitHub, Product Hunt, and Dev.to with one-click cross-source search
2. ⏰ **Time-Sensitive Filtering** -- Customizable time ranges (1 to 365 days), precisely capturing the latest tech trends with composite scoring that incorporates freshness weights
3. 🧠 **TF-IDF Intelligent Summaries** -- Pure Python keyword extraction and structured summary generation, zero LLM dependency, zero API costs
4. 📊 **Multi-Format Output** -- Supports terminal Unicode tables, Markdown reports, and structured JSON data output
5. 💾 **SQLite Local Cache** -- SQLite-based incremental caching system with TTL expiration policies to avoid redundant requests
6. 🌍 **Bilingual Support** -- Complete Chinese and English stopword lists and tokenization strategies for efficient processing of both languages
7. 📦 **Zero External Dependencies** -- Uses only the Python standard library (urllib, sqlite3, json, re, etc.), no third-party packages needed
8. 🚀 **Single-File Architecture** -- All functionality encapsulated in a single `timescope.py` file; download and run, fully portable

---

## 🚀 Quick Start

### Requirements

- **Python 3.9+** (Python 3.10 or higher recommended)
- No third-party dependencies required
- Internet connection needed to access source platform APIs

### Installation

**Option 1: Direct Download (Recommended)**

```bash
# Clone the repository
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI

# Run directly, no dependency installation needed
python timescope.py version
```

**Option 2: pip Install**

```bash
pip install timescope-cli

# Use the timescope command directly after installation
timescope version
```

**Option 3: Manual Install**

```bash
# Download timescope.py locally
curl -O https://raw.githubusercontent.com/gitstq/TimeScope-CLI/main/timescope.py

# Make it executable (optional)
chmod +x timescope.py

# Run it
python timescope.py version
```

### First Run

```bash
# Check version info to verify installation
python timescope.py version

# List all available data sources
python timescope.py sources --list

# Search for "AI agents" content from the last 30 days
python timescope.py research "AI agents" --days 30 --sources hn,reddit,github --format table
```

---

## 📖 Detailed Usage Guide

### Basic Usage

**Search a specific topic:**

```bash
# Search for "AI agents" content from the last 30 days (default time range)
python timescope.py research "AI agents"

# Search for "Rust" content from the last 7 days
python timescope.py research "Rust" --days 7

# Search Chinese topics
python timescope.py research "大语言模型" --days 14 --sources hn,github
```

**View tech trends:**

```bash
# View tech trends from the last 7 days (default: GitHub + Hacker News)
python timescope.py trending --category technology --days 7

# View AI trends from the last 30 days
python timescope.py trending --category AI --days 30
```

### Advanced Usage

**Custom data sources:**

```bash
# Search only from Hacker News and Reddit
python timescope.py research "LLM" --sources hn,reddit --days 14

# Search from all available sources
python timescope.py research "web development" --sources hn,reddit,github,producthunt,devto --days 30
```

**Custom output formats:**

```bash
# Markdown format output saved to a file
python timescope.py research "AI agents" --days 30 --format markdown --output report.md

# JSON format output (for programmatic processing)
python timescope.py research "Python" --days 7 --format json --output data.json

# Terminal table format (default)
python timescope.py research "Kubernetes" --days 14 --format table
```

**Cache management:**

```bash
# View cache statistics
python timescope.py cache --stats

# Clean expired cache entries
python timescope.py cache --clean

# View stats and clean simultaneously
python timescope.py cache --clean --stats
```

**Disable cache:**

```bash
# Force fresh data retrieval, bypassing cache
python timescope.py research "machine learning" --days 7 --no-cache
```

### Command Reference

| Command | Description | Example |
|---------|-------------|---------|
| `research <topic>` | Research a specific topic | `python timescope.py research "AI"` |
| `trending` | Get trending topics | `python timescope.py trending --category tech` |
| `cache` | Cache management | `python timescope.py cache --stats` |
| `sources` | List available data sources | `python timescope.py sources --list` |
| `version` | Display version info | `python timescope.py version` |

**research command parameters:**

| Parameter | Description | Default |
|-----------|-------------|---------|
| `topic` | Research topic (required) | - |
| `--days` | Time range (days) | 30 |
| `--sources` | Data sources (comma-separated) | All |
| `--format` | Output format: table/markdown/md/json | table |
| `--output` | Output file path | Terminal output |
| `--no-cache` | Disable cache | false |

**trending command parameters:**

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--category` | Trending category | technology |
| `--days` | Time range (days) | 7 |
| `--no-cache` | Disable cache | false |

### Usage Scenarios

**Scenario 1: Technology Selection Research**

```bash
# Research "web framework" popularity across platforms over the last 30 days
python timescope.py research "web framework" --days 30 --sources hn,reddit,github,devto --format markdown --output web_framework_report.md
```

**Scenario 2: Competitor Tracking**

```bash
# Track "Cursor AI" developments over the last 14 days
python timescope.py research "Cursor AI" --days 14 --sources hn,reddit,github,producthunt --format table
```

**Scenario 3: Daily Tech Briefing**

```bash
# Get the latest tech trends daily
python timescope.py trending --category technology --days 1
```

**Scenario 4: Open Source Discovery**

```bash
# Discover trending open source projects from the last 30 days
python timescope.py research "CLI tool" --days 30 --sources github,hn --format table
```

---

## 💡 Design Philosophy & Roadmap

### Design Philosophy

TimeScope-CLI follows these core design principles:

- **Minimalism**: Zero external dependencies, single-file architecture, download and run, no system pollution
- **Timeliness First**: Time dimension as the core filter criterion, ensuring research results have temporal value
- **Offline Friendly**: SQLite local cache + TF-IDF local computation, minimizing network dependency
- **Privacy First**: All computation happens locally, no LLM API calls, no user data uploaded

### Technical Choices

| Technology | Rationale |
|------------|-----------|
| Python Standard Library | Zero-dependency installation, lowering the barrier to entry |
| SQLite | Built into Python, lightweight and reliable, no external database service needed |
| TF-IDF | Classic and efficient text summarization algorithm, no GPU/AI inference required |
| Single-File Architecture | Easy to distribute and deploy, reduces maintenance complexity |
| REST/JSON API | Universally supported by data sources, no browser rendering needed |

### Roadmap

- [ ] **More Sources**: Integrate Lobsters, Stack Overflow, HackerNoon, and other platforms
- [ ] **Interactive Mode**: Add TUI (Terminal User Interface) for interactive browsing and filtering
- [ ] **Export Enhancements**: Support HTML and PDF report exports
- [ ] **Scheduled Tasks**: Support cron-style scheduled collection and push notifications
- [ ] **Configuration System**: Support YAML/TOML config files for customizing sources and parameters
- [ ] **Plugin System**: Allow users to write custom data source plugins
- [ ] **Full Product Hunt Support**: Implement GraphQL API authentication and data collection

---

## 📦 Installation & Deployment

### pip Install

```bash
# Install from PyPI (available after release)
pip install timescope-cli

# Verify installation
timescope version
```

### Manual Install

```bash
# Clone the repository
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI

# Run directly
python timescope.py version

# Or install from local source with pip
pip install .
```

### Docker Deployment (Optional)

```bash
# Run with Docker
docker run --rm -it \
  -v $(pwd)/output:/output \
  python:3.11-slim \
  bash -c "pip install timescope-cli && timescope research 'AI agents' --days 30 --format markdown --output /output/report.md"
```

### Run from Source

```bash
git clone https://github.com/gitstq/TimeScope-CLI.git
cd TimeScope-CLI
python timescope.py research "your topic" --days 30
```

---

## 🤝 Contributing

We welcome and appreciate contributions of all kinds -- whether it's reporting bugs, improving documentation, or contributing new features.

### PR Submission Guidelines

1. **Fork** this repository and create your branch: `git checkout -b feature/your-feature`
2. **Write code**, ensuring it follows the existing code style
3. **Test**: Run `python -m pytest tests/` to ensure all tests pass
4. **Commit**: Use clear commit messages describing the changes
5. **Open a Pull Request**, detailing what was changed and why

### Issue Reporting Guidelines

- Use a **clear title** to describe the problem or suggestion
- Provide sufficient **steps to reproduce** and **environment details** (Python version, OS, etc.)
- Attach relevant **log output** or screenshots
- Keep each Issue focused on **one topic**; avoid mixing multiple issues

---

## 📄 License

This project is open-sourced under the **MIT License**.

```
MIT License

Copyright (c) 2024 gitstq (琦琦)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

This means you are free to use, modify, and distribute this project, including for commercial purposes, as long as you retain the copyright notice.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq (琦琦)</a>
</p>
