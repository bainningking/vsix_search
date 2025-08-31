import httpx
from typing import List, Dict, Any


async def get_extension_versions(publisher_name: str, extension_name: str):
    """
    查询指定插件的所有历史版本详细信息。
    :param publisher_name: 发布者名称
    :param extension_name: 插件名称
    :return: 插件详细信息（含所有历史版本）
    """

    url = "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json;api-version=7.2-preview.1;excludeUrls=true",
    }
    payload = {
        "assetTypes": ["Microsoft.VisualStudio.Services.Icons.Default"],
        "filters": [
            {
                "criteria": [
                    {
                        "filterType": 7,
                        "value": f"{publisher_name}.{extension_name}",
                    }
                ],
                "direction": 2,
                "pageSize": 100,
                "pageNumber": 1,
                "sortBy": 0,
                "sortOrder": 0,
                "pagingToken": None,
            }
        ],
        "flags": 2151,
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        data = resp.json()
        results = []
        total_count = 0
        extensions = []
        if data.get("results") and data["results"]:
            extensions = data["results"][0].get("extensions", [])
            for meta in data["results"][0].get("resultMetadata", []):
                if meta.get("metadataType") == "ResultCount":
                    for item in meta.get("metadataItems", []):
                        if item.get("name") == "TotalCount":
                            total_count = item.get("count", 0)
        for ext in extensions:
            publisher = ext.get("publisher", {})
            versions = ext.get("versions", [])
            all_versions = []
            for v in versions:
                all_versions.append(
                    {
                        "version": v.get("version"),
                        "lastUpdated": v.get("lastUpdated"),
                        "targetPlatform": v.get("targetPlatform"),
                        "files": parse_files(v.get("files", [])),
                        "properties": parse_properties(
                            v.get("properties", [])
                        ),
                    }
                )
            results.append(
                {
                    "name": ext.get("displayName"),
                    "publisher": publisher.get("publisherName"),
                    "extensionName": ext.get("extensionName"),
                    "shortDescription": ext.get("shortDescription"),
                    "url": f"https://marketplace.visualstudio.com/items?itemName={publisher.get('publisherName')}.{ext.get('extensionName')}",
                    "icon": all_versions[0]["files"].get(
                        "Microsoft.VisualStudio.Services.Icons.Default"
                    )
                    if all_versions
                    else None,
                    "lastUpdated": ext.get("lastUpdated"),
                    "installCount": next(
                        (
                            s["value"]
                            for s in ext.get("statistics", [])
                            if s["statisticName"] == "install"
                        ),
                        None,
                    ),
                    "rating": next(
                        (
                            s["value"]
                            for s in ext.get("statistics", [])
                            if s["statisticName"] == "averagerating"
                        ),
                        None,
                    ),
                    "tags": ext.get("tags", []),
                    "categories": ext.get("categories", []),
                    "all_versions": all_versions,
                }
            )
        return {"items": results, "total": total_count}


def parse_properties(properties: List[Dict[str, Any]]) -> Dict[str, str]:
    return {p["key"]: p["value"] for p in properties}


def parse_files(files: List[Dict[str, Any]]) -> Dict[str, str]:
    return {f["assetType"]: f["source"] for f in files}


async def search_extensions(keyword: str, page: int = 1, page_size: int = 9):
    url = "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json;api-version=7.2-preview.1;excludeUrls=true",
    }
    payload = {
        "assetTypes": [
            "Microsoft.VisualStudio.Services.Icons.Default",
            "Microsoft.VisualStudio.Services.Icons.Branding",
            "Microsoft.VisualStudio.Services.Icons.Small",
        ],
        "filters": [
            {
                "criteria": [
                    {"filterType": 8, "value": "Microsoft.VisualStudio.Code"},
                    {"filterType": 10, "value": keyword},
                    {"filterType": 12, "value": "37888"},
                ],
                "direction": 2,
                "pageSize": page_size,
                "pageNumber": page,
                "sortBy": 0,
                "sortOrder": 0,
                "pagingToken": None,
            }
        ],
        "flags": 870,
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        data = resp.json()
        results = []
        total_count = 0
        extensions = []
        if data.get("results") and data["results"]:
            extensions = data["results"][0].get("extensions", [])
            # 获取总数
            for meta in data["results"][0].get("resultMetadata", []):
                if meta.get("metadataType") == "ResultCount":
                    for item in meta.get("metadataItems", []):
                        if item.get("name") == "TotalCount":
                            total_count = item.get("count", 0)
    for ext in extensions:
        publisher = ext.get("publisher", {})
        versions = ext.get("versions", [])
        latest_version = versions[0] if versions else {}
        properties = parse_properties(latest_version.get("properties", []))
        files = parse_files(latest_version.get("files", []))
        # 收集所有版本信息（只保留必要字段）
        all_versions = []
        for v in versions:
            all_versions.append(
                {
                    "version": v.get("version"),
                    "lastUpdated": v.get("lastUpdated"),
                    "targetPlatform": v.get("targetPlatform"),
                }
            )
        results.append(
            {
                "name": ext.get("displayName"),
                "publisher": publisher.get("publisherName"),
                "extensionName": ext.get("extensionName"),
                "shortDescription": ext.get("shortDescription"),
                "url": f"https://marketplace.visualstudio.com/items?itemName={publisher.get('publisherName')}.{ext.get('extensionName')}",
                "icon": files.get(
                    "Microsoft.VisualStudio.Services.Icons.Default"
                ),
                "lastUpdated": ext.get("lastUpdated"),
                "installCount": next(
                    (
                        s["value"]
                        for s in ext.get("statistics", [])
                        if s["statisticName"] == "install"
                    ),
                    None,
                ),
                "rating": next(
                    (
                        s["value"]
                        for s in ext.get("statistics", [])
                        if s["statisticName"] == "averagerating"
                    ),
                    None,
                ),
                "tags": ext.get("tags", []),
                "categories": ext.get("categories", []),
                "properties": properties,
                "version": latest_version.get("version"),
                "platform": latest_version.get("targetPlatform"),
                "all_versions": all_versions,
            }
        )
    return {
        "items": results,
        "total": total_count,
        "page": page,
        "page_size": page_size,
    }
