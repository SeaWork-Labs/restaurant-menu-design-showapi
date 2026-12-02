---
name: restaurant-menu-design-showapi
description: 根据餐馆名称、菜品价目、风格及Logo自动设计定制化餐馆菜单图片；自动分析Logo主色调并融合配色方案（主色+2种背景辅助色+1种文字对比色），生成专业排版提示词，调用高清生图模型输出包含简体中文的菜单图；适用于餐饮菜单制作、价目表设计、开店物料设计、换季菜单更新、品牌视觉统一场景
dependency:
  python: []
---

# 餐馆菜单设计

## 任务目标
- 输入餐馆名称与菜品价目原文，一键生成包含简体中文、可直接使用的定制化餐馆菜单图片
- 支持上传 Logo 自动分析主色调，输出主色 RGB、2 种适合做菜单背景的辅助色 RGB 与 1 种适合做菜单文字的对比色 RGB，并将配色结论融合进菜单设计，保证品牌视觉统一
- 支持自定义菜单风格、主色调与宽高比（1:1 / 3:4 / 4:3 / 16:9 / 9:16），适配传单、立牌、灯箱、屏幕展示等多种场景
- 触发场景：餐饮开店物料设计、菜单排版制作、价目表更新、换季菜单生成、品牌视觉统一设计

## 能力组成

### 能力流程描述
该技能采用「校验 → Logo配色分析 → 提示词生成 → 条件分支生图 → 轮询取图」的五段式流水线，各阶段能力拆解与数据流转如下：

1. **合规校验优化（step_0，入口安全层）**：对用户提交的餐馆名称、菜品价目等文本进行合规性校验与优化，拦截违规内容，保障生成内容安全合规。
2. **Logo主色分析与配色建议（step_1，条件执行）**：当 `logo_url` 非空时触发。分析 Logo 图主色调并输出主色 RGB 色号，同时推荐 2 种适合作为菜单背景的辅助色 RGB 和 1 种适合作为菜单文字的对比色 RGB；配色分析结论（structured_analysis）注入下一步提示词生成环节，实现品牌配色自动融合。未提供 Logo 时自动跳过此步骤。
3. **菜单生图提示词生成（step_2）**：汇总餐馆名称、菜品价目原文（严格原样保留、禁止改写）、菜单风格、主色调、宽高比，以及（如有的话）Logo 配色分析结论，构建专业的菜单排版生图提示词。
4. **生成菜单图片（step_3，条件双分支）**：调用高清生图模型按指定宽高比出图。**有 Logo 分支**将 Logo 作为参考图（referImages）融入菜单版面设计；**无 Logo 分支**仅依据提示词直接生成。
5. **轮询菜单图片生成状态（step_4）**：以 5 秒间隔轮询图片生成任务状态，超时上限 1200 秒，成功条件为 `task_status === 'SUCCEEDED'`，完成后输出最终菜单图片 URL。

数据流转与人机协作：用户一次性提交全部入参（restaurant_name、menu、style、color、ratio、logo_url）→ 系统异步执行全流程并返回 task_id → 用户凭 task_id 轮询查询，每轮将中间进度即时同步给用户 → 任务完成后获得 `menu_image_url`（菜单图片）与 `prompt_used`（所用提示词），可直接下载使用或基于提示词微调后再次生成。

### 技能能力组成流程图

```mermaid
flowchart TD
    A["用户输入<br/>restaurant_name / menu / style / color / ratio / logo_url"] --> B["step_0 合规校验优化<br/>(prompt_guardian)"]
    B --> C{"是否提供 Logo?"}
    C -- "是 (logo_url 非空)" --> D["step_1 Logo主色分析与配色建议<br/>输出主色RGB + 2个背景辅助色RGB + 1个文字对比色RGB"]
    D --> E["step_2 菜单生图提示词生成<br/>融合菜品价目原文/风格/配色/宽高比"]
    C -- "否 (logo_url 为空)" --> E
    E --> F{"生图分支"}
    F -- "有Logo" --> G["step_3 生成菜单图片<br/>Logo作为参考图融入设计"]
    F -- "无Logo" --> H["step_3 生成菜单图片(无Logo分支)<br/>纯提示词生成"]
    G --> I["step_4 轮询生成状态<br/>间隔5秒 / 超时1200秒"]
    H --> J["step_4 轮询生成状态(无Logo分支)<br/>间隔5秒 / 超时1200秒"]
    I --> K["输出<br/>menu_image_url + prompt_used"]
    J --> K
```

官方能力流程图：![技能能力组成流程图](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a7c10173c51f2ec21043a85/snapshot/flow_chart/4af4d31dc3.jpg?t=1786516252)

## API 信息与参数说明

### 接口信息
- **任务执行接口**：`POST https://route.showapi.com/flow/execute/6a7c10173c51f2ec21043a85`（Body 为 JSON 入参，URL 查询参数携带 `appKey` 与 `mode`）
- **任务查询接口**：`GET https://route.showapi.com/flow/task/query/{task_id}`（URL 查询参数携带 `appKey`）
- **鉴权方式**：所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`

### 入参说明

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|:----:|--------|------|
| restaurant_name | string | 是 | - | 餐馆名称（示例：山脚米线馆） |
| menu | string | 是 | - | 菜品和价目原文（必须原样保留，禁止修改） |
| style | string | 否 | 简约 | 菜单风格描述（示例：高端大气） |
| logo_url | string | 否 | （空） | 餐馆Logo图片URL（若提供将自动提取主色调并融合至菜单设计中） |
| color | string | 否 | （空） | 菜单主色调（可为颜色名或RGB色号，若上传Logo将优先根据Logo主色调确定；示例：淡紫色） |
| ratio | string | 否 | 3:4 | 生成菜单的宽高比（可选值：1:1, 3:4, 4:3, 16:9, 9:16） |

### 出参说明

| 参数名 | 类型 | 说明 |
|--------|------|------|
| menu_image_url | string | 最终生成的包含简体中文的餐馆菜单图片访问地址（必返回） |
| prompt_used | string | 为生成菜单所构建的专业排版提示词 |

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a7c10173c51f2ec21043a85"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现图片内容（菜单图片）。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   确认餐馆名称（必填）与菜品价目原文（必填，**必须原样保留、禁止修改品名与价格**）；可选收集菜单风格（默认"简约"）、Logo图片URL、菜单主色调、宽高比（默认3:4）。

2. **异步提交生成任务**
   调用脚本异步执行菜单设计任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例：
   ```bash
   python scripts/execute_task.py --restaurant-name "山脚米线馆" --menu "传统过桥米线 28元，野生菌过桥米线(季节限定) 38元，番茄肥牛过桥米线 26元，臭豆腐小锅米线 12元，秘制卤米线 10元，凉拌米线 10元" --style "简约" --color "淡紫色" --ratio "3:4" --async
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料同步反馈给用户**，直至获取完整结果。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```

4. **等待结果完成**
   必须轮询直到完成。图片生成通常需要数十秒至数分钟，轮询超时上限为 1200 秒。

5. **结果解析与落地应用**
   提取 `menu_image_url` 下载/展示菜单图片，参考 `prompt_used` 了解配色与排版设计思路；如需调整风格或配色，可修改 style/color/ratio 后重新提交任务。

6. **生成HTML页面**
   生成一个简单的HTML页面来融合返回的主要信息，特别是菜单图片。

## 使用示例
### 示例1：米线馆竖版菜单设计（无Logo）
- 输入：餐馆名称「山脚米线馆」，过桥米线类菜品价目原文，简约风格，淡紫色主调
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：竖版 3:4 菜单图片，完整呈现菜品名与价格，淡紫色系简约排版
- 配置要点：style=简约，color=淡紫色，ratio=3:4，不传 logo_url

### 示例2：咖啡店菜单设计（含Logo自动配色）
- 输入：餐馆名称「山屿咖啡」，咖啡与轻食价目，文艺清新风格，Logo图片URL
- 流程：异步提交任务（带 logo_url）→ 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：自动分析 Logo 主色调，菜单背景/文字配色与品牌 Logo 统一，Logo 融入版面
- 配置要点：logo_url 必传，color 可省略（优先采用 Logo 主色调）

### 示例3：火锅店横版菜单（屏幕展示）
- 输入：餐馆名称「渝味老火锅」，火锅菜品价目，高端大气风格
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：横版 16:9 菜单图片，适合门店大屏或灯箱展示
- 配置要点：style=高端大气，color=中国红，ratio=16:9

## 生成效果示例
### 描述
该技能实际运行后输出两项核心结果：
- **menu_image_url**：一张可直接使用的定制化餐馆菜单图片。图内以简体中文完整呈现菜品名称与价格（内容与入参 menu 原文一致），版式依据所选风格（如简约/高端大气）自动排版；配色遵循指定主色调或 Logo 主色分析结论——主色定基调、辅助色铺背景、对比色呈现文字；支持 1:1 / 3:4 / 4:3 / 16:9 / 9:16 多种宽高比输出。
- **prompt_used**：本次生图所使用的专业排版提示词，记录配色方案、版式结构与菜品内容组织方式，可用于复盘设计思路或微调后二次生成。

可视化呈现建议：以图片形式直接展示 menu_image_url，并配合展示 prompt_used 文本说明设计逻辑。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

![菜单设计效果示例1](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a7c10173c51f2ec21043a85/snapshot/caseImgs/2c077522eb.png?t=1786516198)

![菜单设计效果示例2](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a7c10173c51f2ec21043a85/snapshot/caseImgs/69130a7a04.png?t=1786516199)

![菜单设计效果示例3](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a7c10173c51f2ec21043a85/snapshot/caseImgs/727790a99e.png?t=1786516200)

接口返回 JSON 实际形态示例：

```json
{
  "showapi_res_body": {
    "task_status": "SUCCEEDED",
    "menu_image_url": "https://oss.showapi.com/.../menu_image_xxxx.png",
    "prompt_used": "为「山脚米线馆」设计的简约风格餐馆菜单，竖版3:4构图，主色调淡紫色，背景采用辅助色浅紫白渐变，菜品文字使用深灰色对比色确保可读性，版面清晰分栏呈现以下菜品与价格：传统过桥米线 28元，野生菌过桥米线(季节限定) 38元，番茄肥牛过桥米线 26元……"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交餐馆菜单设计任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
```json
{
  "showapi_res_body": {
    "task_status": "SUCCEEDED",
    "menu_image_url": "最终生成的包含简体中文的餐馆菜单图片访问地址",
    "prompt_used": "为生成菜单所构建的专业排版提示词"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

> 说明：`task_status` 反映图片生成任务状态（处理中为 PENDING/RUNNING，成功为 SUCCEEDED）；仅当 `task_status === 'SUCCEEDED'` 时 `menu_image_url` 与 `prompt_used` 为最终有效结果。

## 异常说明

| 异常场景 | 触发原因 | 处理建议 |
|----------|----------|----------|
| AppKey 未配置或无效 | 环境变量 SHOWAPI_APP_KEY 未设置且未交互输入；或凭证失效 | 按「前置准备-鉴权配置」通过手机验证获取 AppKey 并配置后重试 |
| 必填参数缺失 | restaurant_name 或 menu 为空 | 补全必填参数后重新提交；menu 必须为菜品价目原文 |
| 宽高比参数非法 | ratio 不在 1:1 / 3:4 / 4:3 / 16:9 / 9:16 范围内 | 改用支持的宽高比取值 |
| Logo 拉取失败 | logo_url 无法访问或指向非图片资源 | 检查 URL 可访问性；或去掉 Logo 走无 Logo 生成分支 |
| 生成超时 | 图片生成超过 1200 秒仍未完成（轮询上限） | 稍后用原 task_id 再查询一次；仍无结果则重新提交任务 |
| task_id 无效 | 任务 ID 拼写错误或任务已过期 | 核对 execute_task.py 返回的 task_id；必要时重新提交任务 |
| API 业务错误 | showapi_res_code 不为 0 | 查看 showapi_res_error 描述，调整入参后重试或联系平台 |

## 注意事项
1. `restaurant_name` 与 `menu` 为必填项；`menu` 必须**原样保留菜品与价格原文，禁止修改**，以确保菜单内容与实际价目一致。
2. 所有任务**强制异步执行**，不支持同步模式。
3. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容反馈给用户**。
4. 提供 `logo_url` 时将自动进行 Logo 主色分析，`color` 参数将被 Logo 主色调优先覆盖；未提供 Logo 时可自由指定主色调。
5. 图片生成耗时较长（数十秒至数分钟），轮询间隔建议 5 秒以上，超时上限 1200 秒。
6. **模拟运行说明**：无 appKey 时系统自动触发模拟调用（POST `https://www.showapi.com/_nuxt3/api/2405-105`，body: `{"flow_id":"6a7c10173c51f2ec21043a85"}`），一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。