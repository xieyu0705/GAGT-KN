# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — Neo4j 图谱构建脚本
读取 extracted_data/merged_extraction.json，使用 py2neo 写入 Neo4j
"""

import json
from pathlib import Path
from py2neo import Graph, Node, Relationship

# ========================= 配置区 =========================

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

DATA_DIR = Path(__file__).parent
MERGED_FILE = DATA_DIR / "knowledge_graph_complete.json"

# 实体类型编号 → Neo4j 节点标签
ENTITY_LABELS = {
    "E1":  "车辆",
    "E2":  "车辆类型",
    "E3":  "功能",
    "E4":  "应用场景",
    "E5":  "服务对象",
    "E6":  "色彩",
    "E7":  "材质",
    "E8":  "空间分区",
    "E9":  "所属机构",
    "E10": "车载设备",
    "E11": "技术特征",
    "E12": "外观特征",
    "E13": "用户角色",
    "E14": "服务流程",
    "E15": "规范约束",
}

# 关系类型编号 → Neo4j 关系类型名
RELATION_TYPES = {
    "R1":  "属于类型",
    "R2":  "具备功能",
    "R3":  "适用场景",
    "R4":  "服务于",
    "R5":  "归属机构",
    "R6":  "采用色彩",
    "R7":  "使用材质",
    "R8":  "包含分区",
    "R9":  "搭载设备",
    "R10": "采用技术",
    "R11": "具有外观",
    "R12": "功能支撑场景",
    "R13": "设备实现功能",
    "R14": "承载流程",
    "R15": "操作使用",
    "R16": "受约束于",
    "R17": "协同",
}

# Neo4j 节点颜色（通过节点属性传递，可在 Neo4j Browser 中手动配色）
NODE_COLORS = {
    "车辆":     "#4C8BF5",
    "车辆类型": "#F5A623",
    "功能":     "#7ED321",
    "应用场景": "#D0021B",
    "服务对象": "#9013FE",
    "色彩":     "#F8E71C",
    "材质":     "#B8E986",
    "空间分区": "#50E3C2",
    "所属机构": "#E86850",
    "车载设备": "#BD10E0",
    "技术特征": "#4A90D9",
    "外观特征": "#8B572A",
    "用户角色": "#FF6B6B",
    "服务流程": "#45B7D1",
    "规范约束": "#96CEB4",
}


# ========================= 主逻辑 =========================


def load_data() -> dict:
    """加载合并后的抽取结果"""
    with open(MERGED_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def clear_graph(graph: Graph):
    """清空图数据库（谨慎使用）"""
    graph.run("MATCH (n) DETACH DELETE n")
    print("  已清空现有图数据")


def create_constraints(graph: Graph):
    """为每种实体类型创建唯一性约束"""
    for label in ENTITY_LABELS.values():
        try:
            graph.run(
                f"CREATE CONSTRAINT IF NOT EXISTS "
                f"FOR (n:`{label}`) REQUIRE n.name IS UNIQUE"
            )
        except Exception:
            pass
    print("  唯一性约束已创建")


def create_nodes(graph, entities):
    """创建所有节点，返回 name → Node 的映射"""
    tx = graph.begin()
    node_map = {}
    count = 0

    for ent in entities:
        etype = ent["type"]
        name = ent["name"]
        label = ENTITY_LABELS.get(etype, ent.get("type_name", "未知"))

        if name in node_map:
            continue

        node = Node(
            label,
            name=name,
            entity_type=etype,
            color=NODE_COLORS.get(label, "#CCCCCC"),
        )

        # 添加额外属性
        attrs = ent.get("attributes", {})
        for k, v in attrs.items():
            node[k] = v

        tx.create(node)
        node_map[name] = node
        count += 1

    graph.commit(tx)
    print(f"  创建了 {count} 个节点")
    return node_map


def create_relations(graph, relations, node_map):
    """创建所有关系"""
    tx = graph.begin()
    count = 0
    skipped = 0

    for rel in relations:
        rtype = rel["type"]
        src_name = rel["source_entity"]
        tgt_name = rel["target_entity"]
        rel_label = RELATION_TYPES.get(rtype, rel.get("type_name", "未知关系"))

        src_node = node_map.get(src_name)
        tgt_node = node_map.get(tgt_name)

        if not src_node or not tgt_node:
            skipped += 1
            continue

        relationship = Relationship(
            src_node,
            rel_label,
            tgt_node,
            relation_type=rtype,
        )
        tx.create(relationship)
        count += 1

    graph.commit(tx)
    print(f"  创建了 {count} 条关系（跳过 {skipped} 条因节点缺失）")


def print_stats(graph: Graph):
    """打印图谱统计信息"""
    node_count = graph.run("MATCH (n) RETURN count(n) AS c").data()[0]["c"]
    rel_count = graph.run("MATCH ()-[r]->() RETURN count(r) AS c").data()[0]["c"]
    label_stats = graph.run(
        "MATCH (n) RETURN labels(n)[0] AS label, count(n) AS cnt "
        "ORDER BY cnt DESC"
    ).data()

    print(f"\n{'='*50}")
    print(f"图谱统计")
    print(f"{'='*50}")
    print(f"  节点总数: {node_count}")
    print(f"  关系总数: {rel_count}")
    print(f"\n  各类型节点数量:")
    for item in label_stats:
        print(f"    {item['label']}: {item['cnt']}")


def generate_browser_style():
    """生成 Neo4j Browser 配色建议"""
    print(f"\n{'='*50}")
    print("Neo4j Browser 配色指南")
    print(f"{'='*50}")
    print("在 Neo4j Browser 中执行以下 Cypher 查看全图：")
    print()
    print("  MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 200")
    print()
    print("然后在左侧面板中按节点标签设置颜色：")
    for label, color in NODE_COLORS.items():
        print(f"  {label}: {color}")


def main():
    print("=" * 50)
    print("专用车辆知识图谱 — Neo4j 构建")
    print("=" * 50)

    # 加载数据
    print("\n[1/5] 加载抽取数据...")
    data = load_data()
    entities = data["entities"]
    relations = data["relations"]
    print(f"  实体: {len(entities)} 个, 关系: {len(relations)} 条")

    # 连接 Neo4j
    print("\n[2/5] 连接 Neo4j...")
    try:
        graph = Graph(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        print(f"  连接成功: {NEO4J_URI}")
    except Exception as e:
        print(f"  连接失败: {e}")
        print("  请确保 Neo4j 已启动，且账号密码正确")
        return

    # 清空并建立约束
    print("\n[3/5] 初始化图数据库...")
    clear_graph(graph)
    create_constraints(graph)

    # 创建节点
    print("\n[4/5] 创建节点...")
    node_map = create_nodes(graph, entities)

    # 创建关系
    print("\n[5/5] 创建关系...")
    create_relations(graph, relations, node_map)

    # 统计
    print_stats(graph)
    generate_browser_style()

    print(f"\n{'='*50}")
    print("构建完成！打开 Neo4j Browser 查看图谱")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
