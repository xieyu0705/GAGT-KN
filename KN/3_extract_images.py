# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — 图片实体关系抽取脚本（Qwen-VL-Max）
遍历图片文件夹，调用 Qwen 多模态大模型抽取实体和关系
输出格式与文本抽取完全一致，可直接用于知识图谱构建
输出结果保存到 extracted_data/image_extraction.json
"""

import json
import os
import re
import time
import base64
from pathlib import Path
from openai import OpenAI

# ========================= 配置 =========================

QWEN_API_KEY = "sk-5d8e658d7e1d4c70a71b0c400ca17c73"
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
VISION_MODEL = "qwen-vl-max-latest"  # 使用最强视觉模型

DATA_DIR = Path(__file__).parent
IMAGE_DIR = DATA_DIR / "图片"
OUTPUT_DIR = DATA_DIR / "extracted_data"
OUTPUT_FILE = OUTPUT_DIR / "image_extraction.json"

# ========================= 本体 Schema（与文本抽取完全一致） =========================

ONTOLOGY_SCHEMA = """\
## 实体类型（严格只允许以下 15 类，不可自行新增）

| 编号 | 实体类型 | 说明 | 从图片中提取什么 |
|------|----------|------|-----------------|
| E1 | 车辆 | 具体车辆名称（唯一标识） | 车身文字标识的车辆名称，如"移动CT救护车""公卫移动DR车" |
| E2 | 车辆类型 | 车辆所属功能大类 | 根据图片判断，如"体检车""消防车""清扫车""高空作业车" |
| E3 | 功能 | 车辆具备的服务能力 | 根据可见设备/车身文字推断，如"CT扫描""道路清扫""灭火供水" |
| E4 | 应用场景 | 车辆使用情境 | 根据背景环境推断，如"城市道路保洁""展会展示""消防救援现场" |
| E5 | 服务对象 | 被服务群体 | 根据车身标语或现场人物推断，如"社区居民" |
| E6 | 色彩 | 外观主色调/配色 | 车辆外观主色调和配色，如"白色车身+红色条纹""全红色" |
| E7 | 材质 | 内外材质 | 车身/车厢/内饰材质，如"铝合金车厢""医用抗菌板材" |
| E8 | 内饰/空间分区 | 车内功能区域 | 仅车内照片适用，如"CT检查区""驾驶舱" |
| E9 | 所属机构 | 归属/运营单位 | 车身LOGO/文字标识的单位，如"ZOOMLION""依维柯" |
| E10 | 车载设备 | 搭载的设备/仪器 | 图中可见设备，如"CT设备""水炮""清扫刷""举升臂架" |
| E11 | 技术特征 | 关键技术 | 有明确依据才填，如"自动驾驶""5G通信" |
| E12 | 外观特征 | 外观结构 | 如"方舱结构""举升臂架""旋转清扫刷""水炮塔" |
| E13 | 用户角色 | 操作/使用人员角色（操作方） | 图中出现的操作人员，如"消防员""环卫作业人员" |
| E14 | 服务流程 | 车辆承载的业务流程 | 图片一般提取不到，除非图中有流程示意图 |
| E15 | 规范/约束 | 需遵守的标准/要求 | 图片一般提取不到，跳过 |

注意：
- "服务对象"(E5)是被服务方（患者、居民等），"用户角色"(E13)是操作方（医护、驾驶员等），不可混淆
- 只提取图片中有明确视觉证据的信息，不要凭空猜测
- 实体 name 要简洁准确，不要整句话

## 关系类型（严格只允许以下 17 类，不可自行新增）

| 编号 | 关系 | 起点实体类型 | 终点实体类型 |
|------|------|-------------|-------------|
| R1 | 属于类型 | 车辆 | 车辆类型 |
| R2 | 具备功能 | 车辆 | 功能 |
| R3 | 适用场景 | 车辆 | 应用场景 |
| R4 | 服务于 | 车辆 | 服务对象 |
| R5 | 归属机构 | 车辆 | 所属机构 |
| R6 | 采用色彩 | 车辆 | 色彩 |
| R7 | 使用材质 | 车辆 | 材质 |
| R8 | 包含分区 | 车辆 | 内饰/空间分区 |
| R9 | 搭载设备 | 车辆 | 车载设备 |
| R10 | 采用技术 | 车辆 | 技术特征 |
| R11 | 具有外观 | 车辆 | 外观特征 |
| R12 | 功能支撑场景 | 功能 | 应用场景 |
| R13 | 设备实现功能 | 车载设备 | 功能 |
| R14 | 承载流程 | 车辆 | 服务流程 |
| R15 | 操作/使用 | 用户角色 | 车辆 或 车载设备 |
| R16 | 受约束于 | 车辆 或 功能 或 内饰/空间分区 | 规范/约束 |
| R17 | 协同 | 车辆 | 车辆 |
"""

OUTPUT_FORMAT = """\
请严格输出以下 JSON 格式，不要输出任何其他内容：

```json
{
  "source": "image_文件名（不含扩展名）",
  "entities": [
    {
      "type": "实体类型编号，如 'E1'",
      "type_name": "实体类型名称，如 '车辆'",
      "name": "实体名称"
    }
  ],
  "relations": [
    {
      "type": "关系编号，如 'R1'",
      "type_name": "关系名称，如 '属于类型'",
      "source_entity": "起点实体的 name",
      "target_entity": "终点实体的 name"
    }
  ]
}
```

要求：
1. 严格只使用上述 15 类实体和 17 类关系，不得自行新增
2. 如果某个实体类型在图片中无法提取，则不输出该类型
3. 实体 name 要简洁准确，不要把整句话作为实体名
4. 只输出 JSON，不要输出解释文字
5. 每个实体必须包含 type、type_name、name 三个字段
6. 每个关系必须包含 type、type_name、source_entity、target_entity 四个字段
"""

SYSTEM_PROMPT = f"""\
你是一个专用车辆领域的知识图谱多模态抽取专家。
你的任务是从给定的车辆图片中，严格按照以下本体定义识别和抽取实体与关系。

图片中重点关注：
- 车身文字/标识 → 提取车辆名称(E1)、所属机构(E9)
- 车辆外观颜色 → 提取色彩(E6)
- 车身/车厢材质 → 提取材质(E7)
- 车内功能区域 → 提取内饰/空间分区(E8)
- 可见设备/仪器 → 提取车载设备(E10)
- 车辆结构特征 → 提取外观特征(E12)，如方舱结构、雨阳棚、举升臂架等
- 图中人员 → 提取用户角色(E13)
- 车辆整体类型判断 → 提取车辆类型(E2)
- 根据设备推断 → 提取功能(E3)

图片文件名会提供车辆类别上下文（如"医疗车""垃圾清扫车"），请结合文件名辅助判断。

{ONTOLOGY_SCHEMA}

{OUTPUT_FORMAT}
"""

# ========================= 工具函数 =========================


def init_client():
    if not QWEN_API_KEY:
        print("错误：请在脚本顶部 QWEN_API_KEY 中填入你的 API Key")
        print("获取地址：https://bailian.console.aliyun.com/")
        exit(1)
    return OpenAI(api_key=QWEN_API_KEY, base_url=QWEN_BASE_URL)


def image_to_base64_url(path: Path) -> str:
    suffix = path.suffix.lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(suffix, "image/png")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"


def get_image_files():
    supported = {".png", ".jpg", ".jpeg", ".webp"}
    if not IMAGE_DIR.exists():
        print(f"图片目录不存在: {IMAGE_DIR}")
        return []
    return sorted([f for f in IMAGE_DIR.iterdir() if f.suffix.lower() in supported])


def parse_response(raw: str):
    m = re.search(r"```json\s*([\s\S]*?)```", raw)
    if m:
        raw = m.group(1)
    else:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            raw = m.group(0)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def extract_one_image(client: OpenAI, img_path: Path):
    filename = img_path.stem
    b64_url = image_to_base64_url(img_path)

    user_content = [
        {
            "type": "text",
            "text": (
                f'这是一张专用车辆的图片，文件名为"{filename}"。\n'
                f'文件名提示了车辆类别（如"医疗车""垃圾清扫车""消防车""工程作业车辆"等），请结合文件名辅助判断。\n'
                f"请严格按照本体定义抽取实体和关系，只输出 JSON。\n"
                f"source 字段用 'image_{filename}' 标识。"
            ),
        },
        {
            "type": "image_url",
            "image_url": {"url": b64_url},
        },
    ]

    resp = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.1,
        max_tokens=4096,
    )
    return parse_response(resp.choices[0].message.content)


# ========================= 主流程 =========================


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    client = init_client()
    images = get_image_files()

    if not images:
        print("未找到图片，退出")
        return

    print(f"找到 {len(images)} 张图片，开始抽取...\n")

    results = []
    for i, img in enumerate(images, 1):
        print(f"[{i}/{len(images)}] {img.name}...", end=" ")
        try:
            parsed = extract_one_image(client, img)
            if parsed:
                results.append(parsed)
                ent_count = len(parsed.get("entities", []))
                rel_count = len(parsed.get("relations", []))
                print(f"OK {ent_count} entities, {rel_count} relations")
            else:
                print("FAIL: JSON parse error")
        except Exception as e:
            print(f"ERROR: {e}")
        time.sleep(1)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    total_ent = sum(len(r.get("entities", [])) for r in results)
    total_rel = sum(len(r.get("relations", [])) for r in results)
    print(f"\n完成！共处理 {len(results)}/{len(images)} 张图片")
    print(f"总计 {total_ent} 个实体, {total_rel} 条关系")
    print(f"结果保存至: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
