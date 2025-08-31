# VSCode 插件查询工具

## 简介
本工具基于 FastAPI + Jinja2，支持通过关键字查询 VSCode 插件市场插件，并展示插件详细信息。

## 目录结构
```
vsix_search/
├─ src/
│   └─ vsix_search/
│       ├─ main.py           # FastAPI 主程序
│       ├─ query.py          # 查询 VSCode 插件的逻辑
│       ├─ get_vscode_version.py  # VSCode 版本获取
│       ├─ config.py         # 环境配置管理
│       ├─ templates/
│       │    └─ index.html   # 前端页面（Jinja2 模板）
│       └─ static/
│            └─ style.css    # 样式文件
├─ .env.example             # 环境变量模板
├─ requirements.txt
└─ README.md
```

## 环境配置

### 快速开始
1. 复制环境变量模板文件：
   ```bash
   cp .env.example .env.development
   cp .env.example .env.production
   ```

2. 编辑配置文件，填入你的 GitHub Token：
   - 开发环境：编辑 `.env.development`
   - 生产环境：编辑 `.env.production`

3. 申请 GitHub Token：
   - 访问 https://github.com/settings/tokens
   - 点击 "Generate new token" → "Generate new token (classic)"
   - 勾选 `repo` 权限
   - 生成 token 并复制到配置文件中

### 环境配置文件
- [`.env.example`](.env.example) - 环境变量模板文件（提交到版本控制）
- `.env.development` - 开发环境配置（不提交到版本控制）
- `.env.production` - 生产环境配置（不提交到版本控制）

### 配置文件格式
参考 [`.env.example`](.env.example) 文件：
```env
# GitHub Personal Access Token
# 申请地址: https://github.com/settings/tokens
# 需要 repo 权限
GITHUB_TOKEN=your_github_token_here

# 环境类型: development 或 production
ENVIRONMENT=development

# 调试模式: true 或 false
DEBUG=true
```

### 环境切换
```bash
# 开发环境（默认）
uv run python -m src.vsix_search.main

# 生产环境
ENVIRONMENT=production uv run python -m src.vsix_search.main
```

## 安装依赖
```bash
uv sync
# 或者
pip install -r requirements.txt
```

## 启动服务
```bash
# 开发环境
uv run python -m src.vsix_search.main

# 或者使用 uvicorn
uvicorn src.vsix_search.main:app --reload
```

## 访问页面
浏览器打开: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

## 功能
- 关键字查询 VSCode 插件，展示插件名、发布者、简介、评分、安装量、更新时间、分类、标签、图标等
- 支持 VSCode 版本信息查询和缓存
- 开发环境和生产环境配置分离
- 自动加载对应环境的配置文件

## 配置加载逻辑
1. 首先检查 `ENVIRONMENT` 环境变量
2. 根据 `ENVIRONMENT` 值加载对应的 `.env.{environment}` 文件
3. 如果找不到对应环境的文件，则尝试加载默认的 `.env` 文件
4. 如果都找不到，则使用系统环境变量

## 安全注意事项
- 只有 `.env.example` 模板文件会提交到版本控制
- 所有包含实际敏感信息的 `.env*` 文件都已添加到 `.gitignore` 中，不会被提交到版本控制
- 请确保在生产环境中使用真实的 GitHub Token
