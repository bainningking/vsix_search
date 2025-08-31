import requests
import time
import json
import os
from typing import List, Dict, Optional
from datetime import datetime
from .config import config

class VSCodeVersionFetcher:
    def __init__(self, github_token=None):
        self.session = requests.Session()
        # 优先使用传入的 token，然后尝试从配置模块读取
        self.github_token = github_token or config.get_github_token()
        if self.github_token:
            self.session.headers.update({
                "Authorization": f"token {self.github_token}"
            })
    
    def get_tag_commit(self, tag_name: str) -> str:
        try:
            url = f"https://api.github.com/repos/microsoft/vscode/git/ref/tags/{tag_name}"
            response = self.session.get(url)
            response.raise_for_status()
            data = response.json()
            
            if data['object']['type'] == 'tag':
                tag_response = self.session.get(data['object']['url'])
                tag_response.raise_for_status()
                return tag_response.json()['object']['sha']
            return data['object']['sha']
        except Exception as e:
            print(f"获取标签 {tag_name} 的 commit 失败: {e}")
            return "unknown"
    
    def get_all_releases(self, since: Optional[datetime] = None) -> List[Dict]:
        """
        获取 VSCode 发布版本。
        
        Args:
            since: datetime 对象，仅返回在此时间之后发布的版本。None 表示返回所有版本。
        
        Returns:
            包含版本信息的字典列表。
        """
        releases = []
        page = 1
        while True:
            url = f"https://api.github.com/repos/microsoft/vscode/releases?page={page}&per_page=10"
            response = self.session.get(url)
            
            # 处理速率限制
            if response.status_code == 403:
                reset_time = int(response.headers.get('X-RateLimit-Reset', time.time() + 60))
                sleep_time = max(reset_time - time.time(), 0) + 10
                print(f"达到速率限制，等待 {sleep_time:.0f} 秒...")
                time.sleep(sleep_time)
                continue
            
            response.raise_for_status()
            data = response.json()
            if not data:
                break
                
            for release in data:
                # 跳过 draft 发布
                if release.get('draft', False):
                    continue
                    
                # 解析发布时间
                published_at = datetime.fromisoformat(release['published_at'].rstrip("Z"))
                # 如果 since 不为 None 且此版本发布时间早于或等于 since 时间，则停止获取
                if since and published_at <= since:
                    print(f"发现已记录的版本 {release['tag_name']}，停止获取更旧的版本。")
                    return releases
                
                commit_id = self.get_tag_commit(release['tag_name'])
                releases.append({
                    "version": release['tag_name'].lstrip('v'),  # 移除 'v' 前缀
                    "commit": commit_id,
                    "published_at": release['published_at']
                })
                time.sleep(0.5)  # 避免触发速率限制
            
            page += 1
        
        return releases

if __name__ == "__main__":
    # 使用环境变量中的 GitHub token，如果没有则使用 None
    fetcher = VSCodeVersionFetcher()
    
    # 检查文件修改时间
    try:
        file_stat = os.stat("cache/vscode_versions.json")
        file_mtime = datetime.fromtimestamp(file_stat.st_mtime)
        days_since_modified = (datetime.now() - file_mtime).days
        
        if days_since_modified <= 7:
            print(f"文件在 {days_since_modified} 天内已更新，使用本地缓存版本信息。")
            with open("cache/vscode_versions.json", "r", encoding="utf-8") as f:
                existing_versions = json.load(f)
                print(f"从缓存加载了 {len(existing_versions)} 个版本。")
                # 直接退出，不再进行网络请求
                exit(0)
    except (FileNotFoundError, OSError) as e:
        print(f"无法获取文件状态，将获取最新版本信息。错误: {e}")

    # 读取现有版本记录
    existing_versions = []
    latest_recorded_time = None
    try:
        with open("cache/vscode_versions.json", "r", encoding="utf-8") as f:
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
        with open("cache/vscode_versions.json", "w", encoding="utf-8") as f:
            json.dump(all_releases, f, indent=2, ensure_ascii=False)
        print(f"版本信息已更新，文件中共有 {len(all_releases)} 个版本。")
        
    except Exception as e:
        print(f"获取版本信息失败: {e}")