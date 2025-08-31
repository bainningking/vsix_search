from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from .query import search_extensions, get_extension_versions
from .get_vscode_version import VSCodeVersionFetcher
from .config import config
import os
import json
from datetime import datetime

app = FastAPI()

# 应用启动时显示配置信息
@app.on_event("startup")
async def startup_event():
    print(f"应用启动 - 当前环境: {config.environment}")
    print(f"调试模式: {config.debug}")
    if config.github_token:
        print("GitHub Token 已配置")
    else:
        print("警告: GitHub Token 未配置")
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

# 注册自定义 filter
def format_install_count(count):
    try:
        count = float(count)
    except (TypeError, ValueError):
        return count
    if count >= 1e9:
        return f"{count/1e9:.1f}B"
    elif count >= 1e6:
        return f"{count/1e6:.1f}M"
    elif count >= 1e3:
        return f"{count/1e3:.1f}K"
    else:
        return str(int(count))
templates.env.filters['format_install_count'] = format_install_count


def get_vscode_versions_offline(page: int = 1, page_size: int = 20):
    # 修正路径，直接读取同级目录下的vscode_versions.json
    json_path = os.path.join(os.path.dirname(__file__), "..", "..", "cache", "vscode_versions.json")
    json_path = os.path.abspath(json_path)
    
    # 创建版本获取器
    fetcher = VSCodeVersionFetcher()
    
    # 读取现有版本记录
    existing_versions = []
    latest_recorded_time = None
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            existing_versions = json.load(f)
            if existing_versions:
                # 获取最新版本的发布时间
                latest_recorded_time = datetime.fromisoformat(existing_versions[0]["published_at"].rstrip("Z"))
                print(f"发现历史记录，最新版本发布于: {latest_recorded_time}")
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"无有效历史记录，将获取全部版本。错误: {e}")

    try:
        # 获取自 latest_recorded_time 之后的新版本
        new_releases = fetcher.get_all_releases(since=latest_recorded_time)
        new_releases.sort(key=lambda x: x['published_at'], reverse=True)
        
        # 统计并打印新增版本
        print(f"共获取 {len(new_releases)} 个新版本")
        for release in new_releases[:20]:  # 打印前20个作为示例
            print(f"新版本: {release['version']}, Commit: {release['commit']}, 发布日期: {release['published_at']}")
        
        # 将新版本合并到现有版本的前面，保持从新到旧
        all_releases = new_releases + existing_versions
        
        # 保存到文件
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_releases, f, indent=2, ensure_ascii=False)
        print(f"版本信息已更新，文件中共有 {len(all_releases)} 个版本。")
        
    except Exception as e:
        print(f"获取版本信息失败: {e}")
        # 如果获取失败，仍然使用现有版本
        all_releases = existing_versions

    # 过滤掉没有version字段的项
    all_releases = [v for v in all_releases if v.get("version")]
    total = len(all_releases)
    start = (page - 1) * page_size
    end = start + page_size
    page_versions = all_releases[start:end]
    return page_versions, total

@app.get("/", response_class=HTMLResponse)
async def index(request: Request, keyword: str = '', page: int = 1, page_size: int = 9, tab: str = 'vscode-plugins', vscode_page: int = 1, vscode_page_size: int = 20):
    results = None
    vscode_versions = None
    vscode_total = 0
    if tab == 'vscode-download':
        vscode_versions, vscode_total = get_vscode_versions_offline(vscode_page, vscode_page_size)
    if keyword:
        results = await search_extensions(keyword, page, page_size)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "results": results,
        "keyword": keyword,
        "page": page,
        "page_size": page_size,
        "tab": tab,
        "vscode_versions": vscode_versions,
        "vscode_page": vscode_page,
        "vscode_page_size": vscode_page_size,
        "vscode_total": vscode_total
    })


@app.get("/search", response_class=HTMLResponse)
async def search(request: Request, keyword: str = '', page: int = 1, page_size: int = 9):
    results = None
    if keyword:
        results = await search_extensions(keyword, page, page_size)
    return templates.TemplateResponse("index.html", {"request": request, "results": results, "keyword": keyword, "page": page, "page_size": page_size})

@app.get("/api/extension_versions")
async def api_extension_versions(publisher: str, extensionName: str):
    data = await get_extension_versions(publisher, extensionName)
    return JSONResponse(content=data)
