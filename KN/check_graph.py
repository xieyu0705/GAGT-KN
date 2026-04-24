# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — Neo4j 图谱数据检查脚本
连接 Neo4j 数据库，输出详细的图谱统计信息
"""

from py2neo import Graph

# ========================= 配置 =========================

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

# ========================= 主逻辑 =========================


def main():
    print("=" * 60)
    print("专用车辆知识图谱 — Neo4j 数据检查")
    print("=" * 60)

    try:
        graph = Graph(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        print("连接成功: %s\n" % NEO4J_URI)
    except Exception as e:
        print("连接失败: %s" % e)
        return

    # 总量统计
    node_count = graph.run("MATCH (n) RETURN count(n) AS c").data()[0]["c"]
    rel_count = graph.run("MATCH ()-[r]->() RETURN count(r) AS c").data()[0]["c"]
    print("【总量】节点: %d   关系: %d" % (node_count, rel_count))

    # 各类型节点统计
    print("\n" + "-" * 60)
    print("【各类型节点数量】")
    print("-" * 60)
    label_stats = graph.run(
        "MATCH (n) "
        "RETURN labels(n)[0] AS label, count(n) AS cnt "
        "ORDER BY cnt DESC"
    ).data()
    for item in label_stats:
        print("  %-12s %d" % (item["label"], item["cnt"]))

    # 各类型关系统计
    print("\n" + "-" * 60)
    print("【各类型关系数量】")
    print("-" * 60)
    rel_stats = graph.run(
        "MATCH ()-[r]->() "
        "RETURN type(r) AS rel_type, count(r) AS cnt "
        "ORDER BY cnt DESC"
    ).data()
    for item in rel_stats:
        print("  %-16s %d" % (item["rel_type"], item["cnt"]))

    # E1 车辆节点列表
    print("\n" + "-" * 60)
    print("【所有车辆节点 (E1)】")
    print("-" * 60)
    vehicles = graph.run(
        "MATCH (n) WHERE n.entity_type = 'E1' "
        "RETURN n.name AS name ORDER BY name"
    ).data()
    for i, v in enumerate(vehicles, 1):
        print("  %3d. %s" % (i, v["name"]))

    # 关系最多的 Top 10 节点
    print("\n" + "-" * 60)
    print("【关系最多的 Top 10 节点】")
    print("-" * 60)
    top_nodes = graph.run(
        "MATCH (n)-[r]-() "
        "RETURN n.name AS name, labels(n)[0] AS label, count(r) AS degree "
        "ORDER BY degree DESC LIMIT 10"
    ).data()
    for i, item in enumerate(top_nodes, 1):
        print("  %2d. %-30s [%s] 度=%d" % (
            i, item["name"], item["label"], item["degree"]))

    # 孤立节点（无任何关系）
    print("\n" + "-" * 60)
    print("【孤立节点（无任何关系）】")
    print("-" * 60)
    orphans = graph.run(
        "MATCH (n) WHERE NOT (n)-[]-() "
        "RETURN n.name AS name, labels(n)[0] AS label "
        "ORDER BY label, name"
    ).data()
    if orphans:
        for item in orphans:
            print("  [%s] %s" % (item["label"], item["name"]))
        print("  共 %d 个孤立节点" % len(orphans))
    else:
        print("  无孤立节点")

    # 示例：某辆车的完整信息
    print("\n" + "-" * 60)
    print("【示例：湖北基层移动医疗卫生服务车 的完整关系】")
    print("-" * 60)
    sample = graph.run(
        "MATCH (n)-[r]-(m) "
        "WHERE n.name = '湖北基层移动医疗卫生服务车' "
        "RETURN n.name AS src, type(r) AS rel, m.name AS tgt, "
        "labels(m)[0] AS tgt_type "
        "ORDER BY type(r)"
    ).data()
    if sample:
        for item in sample:
            print("  %s -[%s]-> %s (%s)" % (
                item["src"], item["rel"], item["tgt"], item["tgt_type"]))
    else:
        print("  未找到该节点")

    print("\n" + "=" * 60)
    print("检查完成")
    print("=" * 60)


if __name__ == "__main__":
    main()
