# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — 文本实体关系抽取脚本（Qwen）
读取 data.txt，调用 Qwen 大模型按本体定义抽取实体和关系
输出格式与图片抽取完全一致，可直接用于知识图谱构建
输出结果保存到 extracted_data/text_extraction.json
"""

import json
import re
import time
from pathlib import Path
from openai import OpenAI

# ========================= 配置 =========================

QWEN_API_KEY = "sk-5d8e658d7e1d4c70a71b0c400ca17c73"  # <- 填入你的阿里云百炼 API Key
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
TEXT_MODEL = "qwen-plus-latest"

DATA_DIR = Path(__file__).parent
TEXT_FILE = DATA_DIR / "data.txt"
OUTPUT_DIR = DATA_DIR / "extracted_data"
OUTPUT_FILE = OUTPUT_DIR / "text_extraction.json"

BATCH_SIZE = 3

# ========================= 本体 Schema =========================

ONTOLOGY_SCHEMA = """\
## 实体类型（严格只允许以下 15 类，不可自行新增）

| 编号 | 实体类型 | 说明 |
|------|----------|------|
| E1 | 车辆 | 具体车辆名称（唯一标识），如"宇通CT体检车""水罐消防车" |
| E2 | 车辆类型 | 车辆所属功能大类，如"体检车""巡诊车""消防车""环卫车" |
| E3 | 功能 | 车辆具备的服务能力，如"低剂量CT扫描""灭火供水""道路冲洗" |
| E4 | 应用场景 | 车辆使用情境，如"社区巡诊""高层火灾救援""道路养护" |
| E5 | 服务对象 | 被服务群体（被服务方），如"老年慢病患者""社区居民""消防员" |
| E6 | 色彩 | 外观主色调/配色，如"白色车身+红色条纹"（文本中较少出现） |
| E7 | 材质 | 内外材质，如"医用抗菌板材""铝合金车厢""铅防护板材" |
| E8 | 内饰/空间分区 | 车内功能区域，如"CT检查室""中药调剂区""会议区" |
| E9 | 所属机构 | 归属/运营单位，如"宇通客车""福建省立医院""北京市应急部门" |
| E10 | 车载设备 | 搭载的设备/仪器，如"便携式彩超""除颤仪""卫星天线系统" |
| E11 | 技术特征 | 关键技术，如"5G通信""车载信息系统""双向压缩技术" |
| E12 | 外观特征 | 外观结构，如"雨阳棚""方舱结构""模块化箱体""举升臂架" |
| E13 | 用户角色 | 操作/使用车辆的人员角色（操作方），如"医护人员""驾驶员""消防员" |
| E14 | 服务流程 | 车辆承载的业务流程，如"问诊->检查->建档->回传" |
| E15 | 规范/约束 | 需遵守的标准/要求，如"医疗卫生要求""消防车国家标准" |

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

OUTPUT_FORMAT = """\
请严格输出以下 JSON 格式，不要输出任何其他内容：

```json
{
  "source": "来源标识",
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
2. 如果某个实体类型在文本中无法提取，则不输出该类型
3. 实体 name 要简洁准确，不要把整句话作为实体名
4. 服务流程用"->"连接步骤，如"问诊->检查->建档"
5. 只输出 JSON，不要输出解释文字
6. 每个实体必须包含 type、type_name、name 三个字段
7. 每个关系必须包含 type、type_name、source_entity、target_entity 四个字段
8. 尽可能充分地从文本中抽取所有实体和关系，不要遗漏
"""

SYSTEM_PROMPT = (
    "你是一个专用车辆领域的知识图谱实体关系抽取专家。\n"
    "你的任务是从给定的中文文本中，严格按照以下本体定义抽取实体和关系。\n"
    "要尽可能完整地抽取所有可识别的实体和关系，不要遗漏。\n\n"
    + ONTOLOGY_SCHEMA + "\n" + OUTPUT_FORMAT
)

# ========================= 工具函数 =========================


def init_client():
    if not QWEN_API_KEY:
        print("错误：请在脚本顶部 QWEN_API_KEY 中填入你的 API Key")
        print("获取地址：https://bailian.console.aliyun.com/")
        exit(1)
    return OpenAI(api_key=QWEN_API_KEY, base_url=QWEN_BASE_URL)


def parse_text_records(filepath):
    """将 data.txt 按序号分段 + 无序号段"""
    text = filepath.read_text(encoding="utf-8")

    # 有序号的记录: "1. 标题\n正文..."
    pattern = r"(?:^|\n)(\d+)\.\s*(.+)\n([\s\S]*?)(?=\n\d+\.\s|\Z)"
    matches = re.findall(pattern, text)

    records = []
    max_numbered_id = 0
    for idx, title, body in matches:
        nid = int(idx)
        max_numbered_id = max(max_numbered_id, nid)
        body = body.strip()
        records.append({
            "id": nid,
            "title": title.strip(),
            "content": body if body else title.strip(),
        })

    # 无序号段落（大型应急指挥车、消防车、环卫车等）
    numbered_span_end = 0
    for m in re.finditer(r"(\d+)\.\s*.+\n[\s\S]*?(?=\n\d+\.\s|\Z)", text):
        numbered_span_end = max(numbered_span_end, m.end())

    remaining = text[numbered_span_end:].strip()
    if remaining:
        lines = remaining.split("\n")
        i = 0
        auto_id = max_numbered_id + 1
        while i < len(lines):
            title_line = lines[i].strip()
            if not title_line:
                i += 1
                continue
            body_lines = []
            i += 1
            while i < len(lines):
                line = lines[i].strip()
                if not line:
                    i += 1
                    break
                if len(line) < 30 and i + 1 < len(lines) and len(lines[i + 1].strip()) > 30:
                    break
                body_lines.append(line)
                i += 1
            content = "\n".join(body_lines).strip() if body_lines else title_line
            records.append({
                "id": auto_id,
                "title": title_line,
                "content": content,
            })
            auto_id += 1

    return records


def parse_response(raw):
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


def extract_batch(client, records):
    """对一批文本记录调用模型抽取"""
    user_text = "请从以下文本中抽取实体和关系：\n\n"
    for r in records:
        user_text += "【第%d条】%s\n%s\n\n" % (r["id"], r["title"], r["content"])

    if len(records) > 1:
        source_tag = "text_%d_to_%d" % (records[0]["id"], records[-1]["id"])
    else:
        source_tag = "text_%d" % records[0]["id"]

    user_text += (
        "\n请将以上 %d 条文本的抽取结果合并为一个 JSON，"
        "source 字段用 '%s' 标识。" % (len(records), source_tag)
    )

    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
        temperature=0.1,
        max_tokens=8192,
    )
    return parse_response(resp.choices[0].message.content)


# ========================= 主流程 =========================


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    client = init_client()

    print("解析 data.txt ...")
    records = parse_text_records(TEXT_FILE)
    print("共 %d 条文本记录\n" % len(records))

    results = []
    for i in range(0, len(records), BATCH_SIZE):
        batch = records[i: i + BATCH_SIZE]
        ids = [r["id"] for r in batch]
        print("[batch %d-%d] ..." % (ids[0], ids[-1]), end=" ")

        try:
            parsed = extract_batch(client, batch)
            if parsed:
                results.append(parsed)
                ent_count = len(parsed.get("entities", []))
                rel_count = len(parsed.get("relations", []))
                print("OK %d entities, %d relations" % (ent_count, rel_count))
            else:
                print("FAIL: JSON parse error")
        except Exception as e:
            print("ERROR: %s" % e)

        time.sleep(1)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    total_ent = sum(len(r.get("entities", [])) for r in results)
    total_rel = sum(len(r.get("relations", [])) for r in results)
    print("\n完成！共处理 %d 批" % len(results))
    print("总计 %d 个实体, %d 条关系" % (total_ent, total_rel))
    print("结果保存至: %s" % OUTPUT_FILE)


if __name__ == "__main__":
    main()
