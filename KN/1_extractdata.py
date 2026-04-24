# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — 知识抽取脚本
使用 Qwen (通义千问) 多模态大模型 API 进行文本和图片的实体/关系抽取
严格按照 ontology.md 中定义的 15 类实体 + 17 类关系输出
"""

import json
import os
import re
import time
import base64
from pathlib import Path
from openai import OpenAI

# ========================= 配置区 =========================

QWEN_API_KEY = ""  # ← 填入你的 Qwen API Key（阿里云百炼平台获取）
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

TEXT_MODEL = "qwen-plus-latest"       # 文本抽取模型
VISION_MODEL = "qwen-vl-plus-latest"  # 图片抽取模型（多模态）

DATA_DIR = Path(__file__).parent
TEXT_FILE = DATA_DIR / "data.txt"
IMAGE_DIR = DATA_DIR / "图片"
OUTPUT_DIR = DATA_DIR / "extracted_data"

BATCH_SIZE = 3  # 每次向模型传入几条文本记录

# ========================= 本体 Schema =========================

ONTOLOGY_SCHEMA = """\
## 实体类型（严格只允许以下 15 类，不可自行新增）

| 编号 | 实体类型 | 说明 |
|------|----------|------|
| E1 | 车辆 | 具体车辆名称（唯一标识），如"宇通CT体检车" |
| E2 | 车辆类型 | 车辆所属功能大类，如"体检车""巡诊车""消防车" |
| E3 | 功能 | 车辆具备的服务能力，如"低剂量CT扫描""灭火供水" |
| E4 | 应用场景 | 车辆使用情境，如"社区巡诊""高层火灾救援" |
| E5 | 服务对象 | 被服务群体，如"老年慢病患者""社区居民" |
| E6 | 色彩 | 外观主色调/配色，如"白色车身+红色条纹" |
| E7 | 材质 | 内外材质，如"医用抗菌板材""铝合金车厢" |
| E8 | 内饰/空间分区 | 车内功能区域，如"CT检查室""中药调剂区" |
| E9 | 所属机构 | 归属/运营单位，如"宇通客车""福建省立医院" |
| E10 | 车载设备 | 搭载的设备/仪器，如"便携式彩超""除颤仪" |
| E11 | 技术特征 | 关键技术，如"5G通信""车载信息系统" |
| E12 | 外观特征 | 外观结构，如"雨阳棚""方舱结构""模块化箱体" |
| E13 | 用户角色 | 操作/使用车辆的人员角色（操作方），如"医护人员""驾驶员" |
| E14 | 服务流程 | 车辆承载的业务流程，如"问诊→检查→建档→回传" |
| E15 | 规范/约束 | 需遵守的标准/要求，如"医疗卫生要求""安全规范" |

注意：
- "服务对象"(E5)是被服务方（老年患者、居民等）
- "用户角色"(E13)是操作方（医护人员、驾驶员等）
- 两者不可混淆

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

# ========================= 输出格式定义 =========================

OUTPUT_FORMAT = """\
请严格输出以下 JSON 格式，不要输出任何其他内容：

```json
{
  "source": "来源标识，如 'text_31' 或 'image_医疗车(1)'",
  "entities": [
    {
      "id": "实体唯一标识，如 'E1_福建口腔诊疗车'",
      "type": "实体类型编号，如 'E1'",
      "type_name": "实体类型名称，如 '车辆'",
      "name": "实体名称",
      "attributes": {}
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
2. 如果某个实体类型在文本/图片中无法提取，则不输出该类型
3. 实体 name 要简洁准确，不要把整句话作为实体名
4. 服务流程用"→"连接步骤，如"问诊→检查→建档"
5. 只输出 JSON，不要输出解释文字
"""

# ========================= 提示词 =========================

TEXT_SYSTEM_PROMPT = f"""\
你是一个专用车辆领域的知识图谱实体关系抽取专家。
你的任务是从给定的中文文本中，严格按照以下本体定义抽取实体和关系。

{ONTOLOGY_SCHEMA}

{OUTPUT_FORMAT}
"""

IMAGE_SYSTEM_PROMPT = f"""\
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
    """初始化 Qwen API 客户端"""
    if not QWEN_API_KEY:
        print("错误：请在脚本顶部 QWEN_API_KEY 中填入你的 API Key")
        print("获取地址：https://bailian.console.aliyun.com/")
        exit(1)
    return OpenAI(api_key=QWEN_API_KEY, base_url=QWEN_BASE_URL)


def parse_text_records(filepath: Path):
    """将 data.txt 按序号分段，返回 [{id, title, content}, ...]"""
    text = filepath.read_text(encoding="utf-8")
    pattern = r"(?:^|\n)(\d+)\.\s*(.+)\n([\s\S]*?)(?=\n\d+\.\s|\Z)"
    matches = re.findall(pattern, text)

    records = []
    for idx, title, body in matches:
        body = body.strip()
        if body:
            records.append({
                "id": int(idx),
                "title": title.strip(),
                "content": body
            })
        else:
            records.append({
                "id": int(idx),
                "title": title.strip(),
                "content": title.strip()
            })

    # 处理没有序号的段落（如 data.txt 121行开始的部分）
    no_num_pattern = r"(?:^|\n)(?!\d+\.)([^\n]+)\n([\s\S]*?)(?=\n(?!\d+\.)[^\n]+\n|\Z)"
    remaining = re.sub(r"\d+\.\s*.+\n[\s\S]*?(?=\n\d+\.\s|\Z)", "", text).strip()
    if remaining:
        lines = remaining.split("\n")
        i = 0
        auto_id = 1000
        while i < len(lines):
            title_line = lines[i].strip()
            if not title_line:
                i += 1
                continue
            body_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() and not (
                len(lines[i].strip()) < 30
                and i + 1 < len(lines)
                and len(lines[i + 1].strip()) > 30
            ):
                body_lines.append(lines[i].strip())
                i += 1
            content = "\n".join(body_lines).strip() if body_lines else title_line
            existing_ids = {r["id"] for r in records}
            if auto_id not in existing_ids:
                records.append({
                    "id": auto_id,
                    "title": title_line,
                    "content": content
                })
            auto_id += 1

    return records


def image_to_base64_url(image_path: Path) -> str:
    """将图片转为 base64 data URL"""
    suffix = image_path.suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(suffix, "image/png")

    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"


def call_text_extraction(client: OpenAI, records):
    """对一批文本记录调用模型抽取"""
    user_content = "请从以下文本中抽取实体和关系：\n\n"
    for r in records:
        user_content += f"【第{r['id']}条】{r['title']}\n{r['content']}\n\n"

    if len(records) > 1:
        user_content += (
            f"\n请将以上 {len(records)} 条文本的抽取结果合并为一个 JSON，"
            f"source 字段用 'text_{records[0]['id']}_to_{records[-1]['id']}' 标识。"
        )
    else:
        user_content += f"\nsource 字段用 'text_{records[0]['id']}' 标识。"

    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": TEXT_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.1,
        max_tokens=4096,
    )
    return resp.choices[0].message.content


def call_image_extraction(client: OpenAI, image_path: Path) -> dict:
    """对一张图片调用多模态模型抽取"""
    filename = image_path.stem
    b64_url = image_to_base64_url(image_path)

    user_content = [
        {
            "type": "text",
            "text": (
                f"这是一张专用车辆的图片，文件名为"{filename}"。\n"
                f"请根据图片内容严格按照本体定义抽取实体和关系。\n"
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
            {"role": "system", "content": IMAGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.1,
        max_tokens=4096,
    )
    return resp.choices[0].message.content


def parse_model_response(raw: str):
    """从模型回复中提取 JSON"""
    json_match = re.search(r"```json\s*([\s\S]*?)```", raw)
    if json_match:
        raw = json_match.group(1)
    else:
        json_match = re.search(r"\{[\s\S]*\}", raw)
        if json_match:
            raw = json_match.group(0)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print(f"  [警告] JSON 解析失败，跳过此条")
        return None


def get_image_files(image_dir: Path):
    """获取图片目录下所有支持的图片文件"""
    supported = {".png", ".jpg", ".jpeg", ".webp"}
    if not image_dir.exists():
        print(f"  [警告] 图片目录不存在: {image_dir}")
        return []
    files = [f for f in image_dir.iterdir() if f.suffix.lower() in supported]
    return sorted(files)


# ========================= 主流程 =========================


def extract_from_text(client: OpenAI):
    """文本抽取主流程"""
    print("=" * 60)
    print("阶段一：文本知识抽取")
    print("=" * 60)

    records = parse_text_records(TEXT_FILE)
    print(f"共解析出 {len(records)} 条文本记录")

    results = []
    for i in range(0, len(records), BATCH_SIZE):
        batch = records[i: i + BATCH_SIZE]
        ids = [r["id"] for r in batch]
        print(f"  处理第 {ids} 条...")

        try:
            raw = call_text_extraction(client, batch)
            parsed = parse_model_response(raw)
            if parsed:
                results.append(parsed)
                print(f"    抽取到 {len(parsed.get('entities', []))} 个实体, "
                      f"{len(parsed.get('relations', []))} 条关系")
            else:
                # 保存原始回复以便调试
                fail_path = OUTPUT_DIR / f"text_fail_{ids[0]}.txt"
                fail_path.write_text(raw, encoding="utf-8")
                print(f"    解析失败，原始回复已保存到 {fail_path}")
        except Exception as e:
            print(f"    API 调用失败: {e}")

        time.sleep(1)  # 避免触发速率限制

    return results


def extract_from_images(client: OpenAI):
    """图片抽取主流程"""
    print("\n" + "=" * 60)
    print("阶段二：图片知识抽取")
    print("=" * 60)

    images = get_image_files(IMAGE_DIR)
    if not images:
        print("未找到图片文件，跳过图片抽取")
        return []

    print(f"共找到 {len(images)} 张图片")

    results = []
    for img in images:
        print(f"  处理图片: {img.name}...")

        try:
            raw = call_image_extraction(client, img)
            parsed = parse_model_response(raw)
            if parsed:
                results.append(parsed)
                print(f"    抽取到 {len(parsed.get('entities', []))} 个实体, "
                      f"{len(parsed.get('relations', []))} 条关系")
            else:
                fail_path = OUTPUT_DIR / f"image_fail_{img.stem}.txt"
                fail_path.write_text(raw, encoding="utf-8")
                print(f"    解析失败，原始回复已保存到 {fail_path}")
        except Exception as e:
            print(f"    API 调用失败: {e}")

        time.sleep(1)

    return results


def merge_and_save(text_results, image_results):
    """合并所有抽取结果并保存"""
    print("\n" + "=" * 60)
    print("阶段三：合并与保存")
    print("=" * 60)

    # 分别保存
    text_output = OUTPUT_DIR / "text_extraction.json"
    image_output = OUTPUT_DIR / "image_extraction.json"
    merged_output = OUTPUT_DIR / "merged_extraction.json"

    with open(text_output, "w", encoding="utf-8") as f:
        json.dump(text_results, f, ensure_ascii=False, indent=2)
    print(f"  文本抽取结果 → {text_output}")

    with open(image_output, "w", encoding="utf-8") as f:
        json.dump(image_results, f, ensure_ascii=False, indent=2)
    print(f"  图片抽取结果 → {image_output}")

    # 合并：实体去重（按 type + name），关系去重（按三元组）
    all_entities = {}
    all_relations = set()
    relations_list = []

    for result in text_results + image_results:
        for ent in result.get("entities", []):
            key = (ent["type"], ent["name"])
            if key not in all_entities:
                all_entities[key] = ent

        for rel in result.get("relations", []):
            key = (rel["type"], rel["source_entity"], rel["target_entity"])
            if key not in all_relations:
                all_relations.add(key)
                relations_list.append(rel)

    merged = {
        "entities": list(all_entities.values()),
        "relations": relations_list,
        "stats": {
            "total_entities": len(all_entities),
            "total_relations": len(relations_list),
            "text_batches": len(text_results),
            "image_count": len(image_results),
        }
    }

    with open(merged_output, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print(f"  合并结果 → {merged_output}")
    print(f"\n  总计: {merged['stats']['total_entities']} 个实体, "
          f"{merged['stats']['total_relations']} 条关系")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    client = init_client()

    text_results = extract_from_text(client)
    image_results = extract_from_images(client)
    merge_and_save(text_results, image_results)

    print("\n" + "=" * 60)
    print("全部完成！")
    print(f"结果保存在: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
