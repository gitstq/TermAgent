<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependency-Core_Standard_Library-orange.svg" alt="Zero Dependency">
  <img src="https://img.shields.io/badge/PRs-Welcome-brightgreen.svg" alt="PRs Welcome">
</p>

<h1 align="center">🤖 TermAgent</h1>

<p align="center">
  <strong>轻量级终端 AI 编码代理 CLI 工具</strong><br>
  多 LLM 后端 · 交互式 REPL · 文件操作 · Shell 执行 · 会话持久化
</p>

<p align="center">
  <a href="#-项目介绍">简体中文</a> ·
  <a href="#-項目介紹">繁體中文</a> ·
  <a href="#-project-introduction">English</a>
</p>

---

## 🎉 项目介绍

**TermAgent** 是一款专为开发者打造的轻量级终端 AI 编码代理 CLI 工具。它将强大的大语言模型（LLM）能力直接集成到你的终端工作流中，让你无需离开命令行即可获得智能编码辅助。

### 💡 灵感来源

受 GitHub Trending 上热门的终端 AI 编码工具（如 DeepSeek-TUI、Claude Code 等）启发，我们希望打造一款**零核心依赖、多后端支持、开箱即用**的轻量级替代方案，让每位开发者都能轻松拥有终端 AI 编码助手。

### 🌟 自研差异化亮点

- **🪶 零核心依赖**：核心功能仅使用 Python 标准库实现，无需安装任何第三方包即可运行
- **🔄 多 LLM 后端**：统一接口支持 OpenAI、DeepSeek、Claude、Gemini 等主流模型
- **⚡ 流式输出**：SSE 实时流式响应，打字机效果展示 AI 回复
- **🎨 代码高亮**：纯正则实现的语法高亮，支持 Python/JS/Shell 等语言
- **💾 会话持久化**：对话历史自动保存，随时恢复之前的工作上下文
- **🛡️ 安全 Shell**：内置危险命令检测和超时控制，安全执行 Shell 命令

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🤖 **多 LLM 后端** | 支持 **OpenAI / DeepSeek / Claude / Gemini**，统一 OpenAI 兼容接口，一键切换 |
| 💬 **交互式 REPL** | 类似 Python REPL 的交互模式，支持多行输入、命令补全 |
| ⚡ **流式输出** | SSE 流式传输，实时显示 AI 回复，体验流畅 |
| 🎨 **代码高亮** | 纯正则实现的语法高亮，**零依赖**，支持多种编程语言 |
| 📁 **文件操作** | Agent 可读取、写入、搜索本地文件，理解项目上下文 |
| 🐚 **Shell 执行** | 安全执行 Shell 命令，内置危险命令黑名单和超时控制 |
| 💾 **会话管理** | 对话历史 JSON 持久化存储，支持保存/加载/列出会话 |
| ⚙️ **灵活配置** | 支持 `~/.termagent/config.toml` 配置文件 + 环境变量覆盖 |
| 🌓 **主题切换** | 内置暗色/亮色终端主题，适配不同终端环境 |
| 📦 **即装即用** | `pip install` 一键安装，开箱即用 |

---

## 🚀 快速开始

### 📋 环境要求

- **Python** >= 3.9
- **操作系统**：Windows / macOS / Linux
- **网络**：需要能访问对应 LLM API 服务

### 📦 安装

```bash
# 从 PyPI 安装（推荐）
pip install termagent

# 或从源码安装
git clone https://github.com/gitstq/TermAgent.git
cd TermAgent
pip install -e .
```

### 🔑 配置 API Key

**方式一：环境变量（推荐）**

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key-here"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key-here"

# Claude (通过 OpenAI 兼容接口)
export CLAUDE_API_KEY="sk-ant-your-key-here"

# Gemini
export GEMINI_API_KEY="your-key-here"
```

**方式二：配置文件**

创建 `~/.termagent/config.toml`：

```toml
[providers.deepseek]
api_key = "sk-your-key-here"
base_url = "https://api.deepseek.com/v1"
default_model = "deepseek-chat"

[providers.openai]
api_key = "sk-your-key-here"
base_url = "https://api.openai.com/v1"
default_model = "gpt-4o-mini"
```

### 🏃 启动

```bash
# 启动交互式 REPL（默认使用 DeepSeek）
termagent

# 指定提供者和模型
termagent -p openai -m gpt-4o

# 单次执行模式
termagent -e "用 Python 写一个快速排序"

# 指定系统提示词
termagent --system "你是一个 Rust 专家"

# 列出可用提供者
termagent --list-providers

# 列出历史会话
termagent --list-sessions
```

---

## 📖 详细使用指南

### 💬 交互式 REPL 命令

在交互模式中，输入以下斜杠命令：

| 命令 | 描述 |
|------|------|
| `/help` | 显示帮助信息 |
| `/clear` | 清空当前会话上下文 |
| `/exit` | 退出 REPL |
| `/model <name>` | 切换当前使用的模型 |
| `/save [name]` | 保存当前会话 |
| `/load <name>` | 加载历史会话 |
| `/compact` | 压缩会话历史（节省 Token） |
| `/config` | 显示当前配置 |
| `/theme <dark\|light>` | 切换终端主题 |
| `/undo` | 撤销上一条消息 |

### 📁 文件操作示例

在对话中，Agent 可以自动使用文件操作工具：

```
你：帮我读取 src/main.py 的内容
你：在当前目录创建一个 utils.py 文件，包含一个日期格式化函数
你：搜索项目中所有包含 "TODO" 的文件
你：列出 tests/ 目录下的所有文件
```

### 🐚 Shell 执行示例

```
你：运行 pytest 并告诉我测试结果
你：检查当前目录的 git 状态
你：查看系统内存使用情况
```

> ⚠️ **安全提示**：内置危险命令黑名单（如 `rm -rf /`、`mkfs`、`dd` 等），执行前会自动拦截。

### 🔧 高级配置

完整的 `config.toml` 示例：

```toml
# 默认提供者
default_provider = "deepseek"

# 默认模型
default_model = "deepseek-chat"

# 最大上下文轮数
max_context_turns = 20

# 提供者配置
[providers.deepseek]
api_key = "sk-your-key"
base_url = "https://api.deepseek.com/v1"
default_model = "deepseek-chat"

[providers.openai]
api_key = "sk-your-key"
base_url = "https://api.openai.com/v1"
default_model = "gpt-4o-mini"

[providers.claude]
api_key = "sk-ant-your-key"
base_url = "https://api.anthropic.com/v1"
default_model = "claude-3-5-sonnet-20241022"

[providers.gemini]
api_key = "your-key"
base_url = "https://generativelanguage.googleapis.com/v1beta/openai"
default_model = "gemini-2.0-flash"

# UI 配置
[ui]
theme = "dark"
show_tokens = true
code_highlight = true
```

---

## 💡 设计思路与迭代规划

### 🎯 设计理念

1. **极简主义**：核心功能零外部依赖，Python 标准库优先
2. **统一接口**：所有 LLM 提供者通过统一的 OpenAI 兼容接口接入
3. **安全第一**：Shell 执行内置安全检查，防止误操作
4. **开发者友好**：REPL 交互模式，符合开发者使用习惯

### 🛠️ 技术选型原因

| 技术 | 原因 |
|------|------|
| Python 标准库 | 零依赖安装，降低使用门槛 |
| OpenAI 兼容 API | 业界事实标准，几乎所有 LLM 提供者都支持 |
| JSON 持久化 | 人类可读，易于调试和迁移 |
| 正则代码高亮 | 避免引入 pygments 等重依赖 |

### 📅 后续迭代计划

- [ ] **v0.2.0**：MCP（Model Context Protocol）工具集成
- [ ] **v0.3.0**：Git 仓库感知（自动理解项目结构）
- [ ] **v0.4.0**：多模态支持（图片理解）
- [ ] **v0.5.0**：插件系统（自定义工具扩展）
- [ ] **v1.0.0**：TUI 界面（基于 textual/curses）

---

## 📦 打包与部署指南

### 📥 从源码安装

```bash
git clone https://github.com/gitstq/TermAgent.git
cd TermAgent
pip install -e .

# 安装可选依赖（更好的 HTTP 性能）
pip install httpx
```

### 🐍 使用 pipx 安装（隔离环境）

```bash
pipx install termagent
```

### 🐳 Docker 部署

```bash
docker run -it --rm \
  -e DEEPSEEK_API_KEY="your-key" \
  -v $(pwd):/workspace \
  gitstq/termagent
```

### 🔧 兼容环境

| 环境 | 最低版本 | 推荐版本 |
|------|---------|---------|
| Python | 3.9 | 3.11+ |
| 操作系统 | Windows 10 / macOS 12 / Ubuntu 20.04 | 最新版 |
| 终端 | 支持 ANSI 颜色的终端 | iTerm2 / Windows Terminal / Alacritty |

---

## 🤝 贡献指南

我们欢迎所有形式的贡献！🎉

### 📋 贡献流程

1. **Fork** 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m "feat: 添加你的特性"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 📝 提交规范

遵循 **Angular 提交规范**：

- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具变更

### 🐛 Issue 反馈

- 使用 GitHub Issues 提交 Bug 或功能建议
- 请附上完整的复现步骤和环境信息
- 标记合适的 Label（bug / feature / question）

---

## 📄 开源协议

本项目基于 **MIT License** 开源。

```
MIT License

Copyright (c) 2026 gitstq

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
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

## 🇹🇼 繁體中文

<h2>🎉 項目介紹</h2>

<p><strong>TermAgent</strong> 是一款專為開發者打造的輕量級終端 AI 編碼代理 CLI 工具。它將強大的大語言模型（LLM）能力直接整合到你的終端工作流中，讓你無需離開命令列即可獲得智慧編碼輔助。</p>

<h3>💡 靈感來源</h3>
<p>受 GitHub Trending 上熱門的終端 AI 編碼工具啟發，我們希望打造一款<strong>零核心依賴、多後端支援、開箱即用</strong>的輕量級替代方案。</p>

<h3>🌟 自研差異化亮點</h3>
<ul>
<li><strong>🪶 零核心依賴</strong>：核心功能僅使用 Python 標準函式庫實現</li>
<li><strong>🔄 多 LLM 後端</strong>：統一介面支援 OpenAI、DeepSeek、Claude、Gemini</li>
<li><strong>⚡ 串流輸出</strong>：SSE 即時串流回應，打字機效果展示 AI 回覆</li>
<li><strong>🎨 程式碼高亮</strong>：純正則實現的語法高亮，支援多種程式語言</li>
<li><strong>💾 會話持久化</strong>：對話歷史自動儲存，隨時恢復工作上下文</li>
<li><strong>🛡️ 安全 Shell</strong>：內建危險命令偵測和逾時控制</li>
</ul>

<h2>✨ 核心特性</h2>

<table>
<tr><td>🤖 <strong>多 LLM 後端</strong></td><td>支援 OpenAI / DeepSeek / Claude / Gemini，統一介面，一鍵切換</td></tr>
<tr><td>💬 <strong>互動式 REPL</strong></td><td>類似 Python REPL 的互動模式，支援多行輸入</td></tr>
<tr><td>⚡ <strong>串流輸出</strong></td><td>SSE 串流傳輸，即時顯示 AI 回覆</td></tr>
<tr><td>🎨 <strong>程式碼高亮</strong></td><td>純正則實現，零依賴，支援多種程式語言</td></tr>
<tr><td>📁 <strong>檔案操作</strong></td><td>Agent 可讀取、寫入、搜尋本地檔案</td></tr>
<tr><td>🐚 <strong>Shell 執行</strong></td><td>安全執行 Shell 命令，內建危險命令黑名單</td></tr>
<tr><td>💾 <strong>會話管理</strong></td><td>對話歷史 JSON 持久化儲存</td></tr>
<tr><td>⚙️ <strong>靈活配置</strong></td><td>支援 TOML 設定檔 + 環境變數覆蓋</td></tr>
<tr><td>🌓 <strong>主題切換</strong></td><td>內建暗色/亮色終端主題</td></tr>
<tr><td>📦 <strong>即裝即用</strong></td><td>pip install 一鍵安裝</td></tr>
</table>

<h2>🚀 快速開始</h2>

<h3>📋 環境需求</h3>
<ul>
<li><strong>Python</strong> &gt;= 3.9</li>
<li><strong>作業系統</strong>：Windows / macOS / Linux</li>
<li><strong>網路</strong>：需能存取對應 LLM API 服務</li>
</ul>

<h3>📦 安裝</h3>

```bash
# 從 PyPI 安裝（推薦）
pip install termagent

# 或從原始碼安裝
git clone https://github.com/gitstq/TermAgent.git
cd TermAgent
pip install -e .
```

<h3>🔑 配置 API Key</h3>

<p><strong>方式一：環境變數（推薦）</strong></p>

```bash
export DEEPSEEK_API_KEY="sk-your-key-here"
export OPENAI_API_KEY="sk-your-key-here"
```

<p><strong>方式二：設定檔</strong></p>

建立 <code>~/.termagent/config.toml</code>：

```toml
[providers.deepseek]
api_key = "sk-your-key-here"
base_url = "https://api.deepseek.com/v1"
default_model = "deepseek-chat"
```

<h3>🏃 啟動</h3>

```bash
termagent                    # 啟動互動式 REPL
termagent -p openai -m gpt-4o  # 指定提供者和模型
termagent -e "用 Python 寫一個快速排序"  # 單次執行
termagent --list-providers    # 列出可用提供者
termagent --list-sessions     # 列出歷史會話
```

<h2>📖 詳細使用指南</h2>

<h3>💬 互動式 REPL 命令</h3>

<table>
<tr><th>命令</th><th>描述</th></tr>
<tr><td><code>/help</code></td><td>顯示幫助資訊</td></tr>
<tr><td><code>/clear</code></td><td>清空當前會話上下文</td></tr>
<tr><td><code>/exit</code></td><td>退出 REPL</td></tr>
<tr><td><code>/model &lt;name&gt;</code></td><td>切換當前使用的模型</td></tr>
<tr><td><code>/save [name]</code></td><td>儲存當前會話</td></tr>
<tr><td><code>/load &lt;name&gt;</code></td><td>載入歷史會話</td></tr>
<tr><td><code>/compact</code></td><td>壓縮會話歷史</td></tr>
<tr><td><code>/config</code></td><td>顯示當前配置</td></tr>
<tr><td><code>/theme &lt;dark|light&gt;</code></td><td>切換終端主題</td></tr>
<tr><td><code>/undo</code></td><td>撤銷上一條訊息</td></tr>
</table>

<h2>🤝 貢獻指南</h2>

<p>我們歡迎所有形式的貢獻！🎉</p>

<ol>
<li><strong>Fork</strong> 本倉庫</li>
<li>建立特性分支：<code>git checkout -b feature/your-feature</code></li>
<li>提交更改：<code>git commit -m "feat: 新增你的特性"</code></li>
<li>推送分支：<code>git push origin feature/your-feature</code></li>
<li>提交 <strong>Pull Request</strong></li>
</ol>

<h2>📄 開源協議</h2>
<p>本項目基於 <strong>MIT License</strong> 開源。</p>

---

## 🇬🇧 English

<h2>🎉 Project Introduction</h2>

<p><strong>TermAgent</strong> is a lightweight terminal AI coding agent CLI tool designed for developers. It integrates powerful Large Language Model (LLM) capabilities directly into your terminal workflow, enabling intelligent coding assistance without leaving the command line.</p>

<h3>💡 Inspiration</h3>
<p>Inspired by trending terminal AI coding tools on GitHub (such as DeepSeek-TUI, Claude Code, etc.), we aim to build a <strong>zero-core-dependency, multi-backend, ready-to-use</strong> lightweight alternative that every developer can easily set up.</p>

<h3>🌟 Differentiation Highlights</h3>
<ul>
<li><strong>🪶 Zero Core Dependencies</strong> — Core features implemented using only Python standard library</li>
<li><strong>🔄 Multi-LLM Backend</strong> — Unified interface supporting OpenAI, DeepSeek, Claude, Gemini</li>
<li><strong>⚡ Streaming Output</strong> — Real-time SSE streaming with typewriter effect</li>
<li><strong>🎨 Code Highlighting</strong> — Pure regex-based syntax highlighting, zero dependencies</li>
<li><strong>💾 Session Persistence</strong> — Auto-save conversation history, restore anytime</li>
<li><strong>🛡️ Safe Shell</strong> — Built-in dangerous command detection and timeout control</li>
</ul>

<h2>✨ Core Features</h2>

<table>
<tr><td>🤖 <strong>Multi-LLM Backend</strong></td><td>Support OpenAI / DeepSeek / Claude / Gemini with unified interface</td></tr>
<tr><td>💬 <strong>Interactive REPL</strong></td><td>Python REPL-like interaction with multi-line input support</td></tr>
<tr><td>⚡ <strong>Streaming Output</strong></td><td>SSE streaming for real-time AI response display</td></tr>
<tr><td>🎨 <strong>Code Highlighting</strong></td><td>Pure regex implementation, zero dependencies, multi-language</td></tr>
<tr><td>📁 <strong>File Operations</strong></td><td>Agent can read, write, and search local files</td></tr>
<tr><td>🐚 <strong>Shell Execution</strong></td><td>Safely execute shell commands with blacklist protection</td></tr>
<tr><td>💾 <strong>Session Management</strong></td><td>JSON-based conversation history persistence</td></tr>
<tr><td>⚙️ <strong>Flexible Config</strong></td><td>TOML config file + environment variable override</td></tr>
<tr><td>🌓 <strong>Theme Switching</strong></td><td>Built-in dark/light terminal themes</td></tr>
<tr><td>📦 <strong>Ready to Use</strong></td><td>One-command pip install</td></tr>
</table>

<h2>🚀 Quick Start</h2>

<h3>📋 Requirements</h3>
<ul>
<li><strong>Python</strong> &gt;= 3.9</li>
<li><strong>OS</strong>: Windows / macOS / Linux</li>
<li><strong>Network</strong>: Access to corresponding LLM API services</li>
</ul>

<h3>📦 Installation</h3>

```bash
# Install from PyPI (Recommended)
pip install termagent

# Install from source
git clone https://github.com/gitstq/TermAgent.git
cd TermAgent
pip install -e .
```

<h3>🔑 Configure API Key</h3>

<p><strong>Option 1: Environment Variables (Recommended)</strong></p>

```bash
export DEEPSEEK_API_KEY="sk-your-key-here"
export OPENAI_API_KEY="sk-your-key-here"
```

<p><strong>Option 2: Config File</strong></p>

Create <code>~/.termagent/config.toml</code>:

```toml
[providers.deepseek]
api_key = "sk-your-key-here"
base_url = "https://api.deepseek.com/v1"
default_model = "deepseek-chat"
```

<h3>🏃 Launch</h3>

```bash
termagent                        # Start interactive REPL
termagent -p openai -m gpt-4o    # Specify provider and model
termagent -e "Write a quicksort in Python"  # One-shot execution
termagent --list-providers       # List available providers
termagent --list-sessions        # List saved sessions
```

<h2>📖 Detailed Usage Guide</h2>

<h3>💬 Interactive REPL Commands</h3>

<table>
<tr><th>Command</th><th>Description</th></tr>
<tr><td><code>/help</code></td><td>Show help information</td></tr>
<tr><td><code>/clear</code></td><td>Clear current session context</td></tr>
<tr><td><code>/exit</code></td><td>Exit REPL</td></tr>
<tr><td><code>/model &lt;name&gt;</code></td><td>Switch the current model</td></tr>
<tr><td><code>/save [name]</code></td><td>Save current session</td></tr>
<tr><td><code>/load &lt;name&gt;</code></td><td>Load a saved session</td></tr>
<tr><td><code>/compact</code></td><td>Compress session history</td></tr>
<tr><td><code>/config</code></td><td>Show current configuration</td></tr>
<tr><td><code>/theme &lt;dark|light&gt;</code></td><td>Switch terminal theme</td></tr>
<tr><td><code>/undo</code></td><td>Undo last message</td></tr>
</table>

<h3>📁 File Operations Examples</h3>

```
You: Read the contents of src/main.py
You: Create a utils.py file with a date formatting function
You: Search for all files containing "TODO" in the project
You: List all files in the tests/ directory
```

<h3>🐚 Shell Execution Examples</h3>

```
You: Run pytest and tell me the test results
You: Check the git status of the current directory
You: Show system memory usage
```

> ⚠️ **Security Note**: Built-in dangerous command blacklist (e.g., `rm -rf /`, `mkfs`, `dd`) automatically intercepts unsafe operations.

<h2>💡 Design Philosophy & Roadmap</h2>

<h3>🎯 Design Principles</h3>
<ol>
<li><strong>Minimalism</strong> — Zero external dependencies for core features</li>
<li><strong>Unified Interface</strong> — All LLM providers via OpenAI-compatible API</li>
<li><strong>Safety First</strong> — Built-in shell command safety checks</li>
<li><strong>Developer-Friendly</strong> — REPL interaction matching developer habits</li>
</ol>

<h3>📅 Roadmap</h3>
<ul>
<li><strong>v0.2.0</strong> — MCP (Model Context Protocol) tool integration</li>
<li><strong>v0.3.0</strong> — Git repository awareness</li>
<li><strong>v0.4.0</strong> — Multimodal support (image understanding)</li>
<li><strong>v0.5.0</strong> — Plugin system (custom tool extensions)</li>
<li><strong>v1.0.0</strong> — Full TUI interface (textual/curses-based)</li>
</ul>

<h2>📦 Build & Deployment</h2>

<h3>📥 Install from Source</h3>

```bash
git clone https://github.com/gitstq/TermAgent.git
cd TermAgent
pip install -e .

# Optional: better HTTP performance
pip install httpx
```

<h3>🐍 Install with pipx (Isolated)</h3>

```bash
pipx install termagent
``>

<h3>🔧 Compatible Environments</h3>

<table>
<tr><th>Environment</th><th>Minimum</th><th>Recommended</th></tr>
<tr><td>Python</td><td>3.9</td><td>3.11+</td></tr>
<tr><td>OS</td><td>Win 10 / macOS 12 / Ubuntu 20.04</td><td>Latest</td></tr>
<tr><td>Terminal</td><td>ANSI color support</td><td>iTerm2 / Windows Terminal</td></tr>
</table>

<h2>🤝 Contributing</h2>

<p>We welcome all forms of contributions! 🎉</p>

<ol>
<li><strong>Fork</strong> this repository</li>
<li>Create a feature branch: <code>git checkout -b feature/your-feature</code></li>
<li>Commit changes: <code>git commit -m "feat: add your feature"</code></li>
<li>Push branch: <code>git push origin feature/your-feature</code></li>
<li>Submit a <strong>Pull Request</strong></li>
</ol>

<h3>📝 Commit Convention</h3>

<p>Follow <strong>Angular Commit Convention</strong>:</p>
<ul>
<li><code>feat:</code> New feature</li>
<li><code>fix:</code> Bug fix</li>
<li><code>docs:</code> Documentation update</li>
<li><code>refactor:</code> Code refactoring</li>
<li><code>test:</code> Test related</li>
<li><code>chore:</code> Build/tooling changes</li>
</ul>

<h2>📄 License</h2>

<p>This project is licensed under the <strong>MIT License</strong>.</p>

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a> · Powered by Python 🐍
</p>
