#!/usr/bin/env python3
"""
餐馆菜单设计 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --restaurant-name "餐馆名称" --menu "菜品价目原文" --async

根据用户提供的餐馆名称、菜品价目、风格及Logo等信息，自动分析Logo主色调（如有），
生成专业排版提示词，并调用高清生图模型生成包含简体中文的定制化餐馆菜单图片。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse

# 支持的菜单宽高比可选值
VALID_RATIOS = {"1:1", "3:4", "4:3", "16:9", "9:16"}


def execute_task(
    restaurant_name: str,
    menu: str,
    style: str = "简约",
    logo_url: str = "",
    color: str = "",
    ratio: str = "3:4",
    mode: str = "sync"
) -> dict:
    """
    执行餐馆菜单设计任务

    Args:
        restaurant_name: 餐馆名称（必填）
        menu: 菜品和价目原文（必填，必须原样保留，禁止修改）
        style: 菜单风格描述，默认"简约"
        logo_url: 餐馆Logo图片URL，若提供将自动提取主色调并融合至菜单设计中
        color: 菜单主色调（可为颜色名或RGB色号），若上传Logo将优先根据Logo主色调确定
        ratio: 生成菜单的宽高比，可选 1:1, 3:4, 4:3, 16:9, 9:16
        mode: 调用模式 async 或 sync（菜单生图耗时较长，推荐使用 async）

    Returns:
        dict: 包含 showapi_res_body、showapi_res_code 等字段的响应
    """
    # 0. 入参校验与数据清洗
    if not restaurant_name or not restaurant_name.strip():
        raise ValueError("restaurant_name（餐馆名称）为必填项，不能为空。")
    if not menu or not menu.strip():
        raise ValueError("menu（菜品和价目原文）为必填项，不能为空，且必须原样保留，禁止修改。")
    if ratio not in VALID_RATIOS:
        raise ValueError(
            f"ratio 参数非法: {ratio}，可选值：1:1, 3:4, 4:3, 16:9, 9:16"
        )

    restaurant_name = restaurant_name.strip()
    menu = menu.strip()

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求
    url = "https://route.showapi.com/flow/execute/6a7c10173c51f2ec21043a85"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体（必填参数 + 默认参数）
    payload = {
        "restaurant_name": restaurant_name,
        "menu": menu,
        "style": style,
        "logo_url": logo_url,
        "ratio": ratio
    }

    # 可选参数：菜单主色调（未提供时不传，若已提供Logo则后端优先使用Logo主色调）
    if color:
        payload["color"] = color

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="餐馆菜单设计 - 执行任务")
    parser.add_argument("--restaurant-name", "-n", required=True, help="餐馆名称（必填）")
    parser.add_argument("--menu", "-m", required=True, help="菜品和价目原文（必填，必须原样保留，禁止修改）")
    parser.add_argument("--style", "-s", default="简约", help="菜单风格描述，默认：简约")
    parser.add_argument("--logo-url", "-l", default="", help="餐馆Logo图片URL，可选；提供后将自动分析主色调并融合设计")
    parser.add_argument("--color", "-c", default="", help="菜单主色调（颜色名或RGB色号），可选")
    parser.add_argument("--ratio", "-r", default="3:4", choices=["1:1", "3:4", "4:3", "16:9", "9:16"], help="菜单宽高比，默认3:4")
    parser.add_argument("--async", dest="mode", action="store_const", const="async", default="sync", help="使用异步模式（菜单生图推荐异步）")

    args = parser.parse_args()

    result = execute_task(
        restaurant_name=args.restaurant_name,
        menu=args.menu,
        style=args.style,
        logo_url=args.logo_url,
        color=args.color,
        ratio=args.ratio,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()