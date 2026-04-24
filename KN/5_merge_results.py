# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — 合并所有抽取结果
合并文本抽取 + 图片抽取，去重后输出完整知识图谱 JSON
"""
import json
from pathlib import Path

DATA_DIR = Path(r"e:\Project_dl")
OUTPUT_DIR = DATA_DIR / "extracted_data"
OUTPUT_FILE = DATA_DIR / "knowledge_graph_complete.json"

ENTITY_TYPE_NAMES = {
    "E1": "车辆", "E2": "车辆类型", "E3": "功能", "E4": "应用场景",
    "E5": "服务对象", "E6": "色彩", "E7": "材质", "E8": "内饰/空间分区",
    "E9": "所属机构", "E10": "车载设备", "E11": "技术特征", "E12": "外观特征",
    "E13": "用户角色", "E14": "服务流程", "E15": "规范/约束",
}

RELATION_TYPE_NAMES = {
    "R1": "属于类型", "R2": "具备功能", "R3": "适用场景", "R4": "服务于",
    "R5": "归属机构", "R6": "采用色彩", "R7": "使用材质", "R8": "包含分区",
    "R9": "搭载设备", "R10": "采用技术", "R11": "具有外观", "R12": "功能支撑场景",
    "R13": "设备实现功能", "R14": "承载流程", "R15": "操作/使用",
    "R16": "受约束于", "R17": "协同",
}

BATCH_FILES = [
    OUTPUT_DIR / "text_extraction.json",
    DATA_DIR / "kg_extraction_16_30.json",
    DATA_DIR / "kg_extraction_31_45.json",
    DATA_DIR / "kg_extraction_46_60.json",
    DATA_DIR / "knowledge_graph_extraction.json",
    OUTPUT_DIR / "image_extraction.json",
]


def normalize_entity(ent):
    etype = ent.get("type", "")
    return {
        "type": etype,
        "type_name": ent.get("type_name") or ENTITY_TYPE_NAMES.get(etype, ""),
        "name": ent.get("name", ""),
    }


def normalize_relation(rel):
    rtype = rel.get("type", rel.get("relation", ""))
    src = rel.get("source_entity", rel.get("source", rel.get("head", "")))
    tgt = rel.get("target_entity", rel.get("target", rel.get("tail", "")))
    return {
        "type": rtype,
        "type_name": rel.get("type_name") or RELATION_TYPE_NAMES.get(rtype, ""),
        "source_entity": src,
        "target_entity": tgt,
    }


def load_batch(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        entities, relations = [], []
        for item in data:
            entities.extend(item.get("entities", []))
            relations.extend(item.get("relations", []))
    else:
        entities = data.get("entities", [])
        relations = data.get("relations", [])
    return entities, relations


def main():
    all_entities = {}
    all_relations = set()
    relations_list = []

    for fp in BATCH_FILES:
        if not fp.exists():
            print(f"SKIP (not found): {fp.name}")
            continue
        ents, rels = load_batch(fp)
        print(f"Loaded {fp.name}: {len(ents)} entities, {len(rels)} relations")

        for e in ents:
            ne = normalize_entity(e)
            if not ne["name"]:
                continue
            key = (ne["type"], ne["name"])
            if key not in all_entities:
                all_entities[key] = ne

        for r in rels:
            nr = normalize_relation(r)
            if not nr["source_entity"] or not nr["target_entity"]:
                continue
            key = (nr["type"], nr["source_entity"], nr["target_entity"])
            if key not in all_relations:
                all_relations.add(key)
                relations_list.append(nr)

    merged = {
        "entities": list(all_entities.values()),
        "relations": relations_list,
        "stats": {
            "total_entities": len(all_entities),
            "total_relations": len(relations_list),
        }
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    print(f"\nDone: {merged['stats']['total_entities']} entities, "
          f"{merged['stats']['total_relations']} relations")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
