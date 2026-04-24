# -*- coding: utf-8 -*-
"""
专用车辆知识图谱 — Neo4j 图谱数据清理与修复
合并重复节点、删除无意义节点、修复孤立节点
"""

from py2neo import Graph

# ========================= 配置 =========================

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

# ========================= 需要合并的重复车辆 =========================
# 格式: (要保留的名字, 要删除并合并的名字)

MERGE_VEHICLES = [
    ("扎鲁特旗移动DR体检车", "扎鲁特旗移动体检DR车"),
    ("呼伦街道移动医学影像体检车", "呼伦街道社区卫生服务中心移动医学影像体检车"),
    ("通达电气移动PCR实验室", "移动PCR实验室"),
    ("通达电气5G救护车", "5G救护车"),
    ("抢险救援消防车", "抢险救援车"),
    ("应急通信指挥车", "应急通讯指挥车"),
]

# 无意义节点，直接删除
DELETE_NODES = ["未标识", "未知"]


def merge_node(graph, keep_name, remove_name):
    """把 remove_name 节点的所有关系转移到 keep_name，然后删除 remove_name"""
    check = graph.run(
        "MATCH (n) WHERE n.name = $name RETURN count(n) AS c",
        name=keep_name
    ).data()[0]["c"]
    if check == 0:
        print("  SKIP: '%s' not found" % keep_name)
        return

    check2 = graph.run(
        "MATCH (n) WHERE n.name = $name RETURN count(n) AS c",
        name=remove_name
    ).data()[0]["c"]
    if check2 == 0:
        print("  SKIP: '%s' not found" % remove_name)
        return

    # 转移所有出边: (remove)-[r]->(x) => (keep)-[r]->(x)
    graph.run("""
        MATCH (old) WHERE old.name = $old_name
        MATCH (keep) WHERE keep.name = $keep_name
        MATCH (old)-[r]->(target)
        WHERE target.name <> $keep_name
        WITH keep, target, type(r) AS rtype, properties(r) AS props
        CALL apoc.create.relationship(keep, rtype, props, target) YIELD rel
        RETURN count(rel)
    """, old_name=remove_name, keep_name=keep_name)

    # 转移所有入边: (x)-[r]->(remove) => (x)-[r]->(keep)
    graph.run("""
        MATCH (old) WHERE old.name = $old_name
        MATCH (keep) WHERE keep.name = $keep_name
        MATCH (source)-[r]->(old)
        WHERE source.name <> $keep_name
        WITH keep, source, type(r) AS rtype, properties(r) AS props
        CALL apoc.create.relationship(source, rtype, props, keep) YIELD rel
        RETURN count(rel)
    """, old_name=remove_name, keep_name=keep_name)

    # 删除旧节点及其所有关系
    graph.run(
        "MATCH (n) WHERE n.name = $name DETACH DELETE n",
        name=remove_name
    )
    print("  MERGED: '%s' -> '%s'" % (remove_name, keep_name))


def merge_node_simple(graph, keep_name, remove_name):
    """不依赖 APOC 的简单合并：用原生 Cypher 转移关系"""
    check = graph.run(
        "MATCH (n) WHERE n.name = $name RETURN count(n) AS c",
        name=keep_name
    ).data()[0]["c"]
    if check == 0:
        print("  SKIP: '%s' not found" % keep_name)
        return

    check2 = graph.run(
        "MATCH (n) WHERE n.name = $name RETURN count(n) AS c",
        name=remove_name
    ).data()[0]["c"]
    if check2 == 0:
        print("  SKIP: '%s' not found" % remove_name)
        return

    # 获取旧节点的所有出边
    out_rels = graph.run("""
        MATCH (old)-[r]->(target)
        WHERE old.name = $old_name AND target.name <> $keep_name
        RETURN type(r) AS rtype, target.name AS tgt_name
    """, old_name=remove_name, keep_name=keep_name).data()

    # 获取旧节点的所有入边
    in_rels = graph.run("""
        MATCH (source)-[r]->(old)
        WHERE old.name = $old_name AND source.name <> $keep_name
        RETURN type(r) AS rtype, source.name AS src_name
    """, old_name=remove_name, keep_name=keep_name).data()

    # 逐条创建出边到 keep
    for rel in out_rels:
        cypher = (
            "MATCH (keep) WHERE keep.name = $keep_name "
            "MATCH (tgt) WHERE tgt.name = $tgt_name "
            "MERGE (keep)-[:`%s`]->(tgt)" % rel["rtype"]
        )
        graph.run(cypher, keep_name=keep_name, tgt_name=rel["tgt_name"])

    # 逐条创建入边到 keep
    for rel in in_rels:
        cypher = (
            "MATCH (keep) WHERE keep.name = $keep_name "
            "MATCH (src) WHERE src.name = $src_name "
            "MERGE (src)-[:`%s`]->(keep)" % rel["rtype"]
        )
        graph.run(cypher, keep_name=keep_name, src_name=rel["src_name"])

    # 删除旧节点
    graph.run(
        "MATCH (n) WHERE n.name = $name DETACH DELETE n",
        name=remove_name
    )
    transferred = len(out_rels) + len(in_rels)
    print("  MERGED: '%s' -> '%s' (transferred %d rels)" % (
        remove_name, keep_name, transferred))


def delete_meaningless_nodes(graph, names):
    """删除无意义节点"""
    for name in names:
        result = graph.run(
            "MATCH (n) WHERE n.name = $name DETACH DELETE n RETURN count(*) AS c",
            name=name
        ).data()
        print("  DELETED: '%s'" % name)


def fix_orphan_relations(graph):
    """尝试为孤立节点建立合理关系"""
    orphans = graph.run(
        "MATCH (n) WHERE NOT (n)-[]-() "
        "RETURN n.name AS name, labels(n)[0] AS label, n.entity_type AS etype"
    ).data()

    if not orphans:
        print("  无孤立节点")
        return

    print("  剩余 %d 个孤立节点:" % len(orphans))
    for o in orphans:
        print("    [%s] %s" % (o["label"], o["name"]))


def print_stats(graph):
    node_count = graph.run("MATCH (n) RETURN count(n) AS c").data()[0]["c"]
    rel_count = graph.run("MATCH ()-[r]->() RETURN count(r) AS c").data()[0]["c"]
    print("\n  清理后: %d 节点, %d 关系" % (node_count, rel_count))


def main():
    print("=" * 60)
    print("专用车辆知识图谱 — 数据清理修复")
    print("=" * 60)

    try:
        graph = Graph(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        print("连接成功: %s\n" % NEO4J_URI)
    except Exception as e:
        print("连接失败: %s" % e)
        return

    # 清理前统计
    n_before = graph.run("MATCH (n) RETURN count(n) AS c").data()[0]["c"]
    r_before = graph.run("MATCH ()-[r]->() RETURN count(r) AS c").data()[0]["c"]
    print("清理前: %d 节点, %d 关系\n" % (n_before, r_before))

    # Step 1: 合并重复车辆
    print("[1/3] 合并重复/近似车辆节点...")
    for keep, remove in MERGE_VEHICLES:
        merge_node_simple(graph, keep, remove)

    # Step 2: 删除无意义节点
    print("\n[2/3] 删除无意义节点...")
    delete_meaningless_nodes(graph, DELETE_NODES)

    # Step 3: 删除剩余孤立节点
    print("\n[3/3] 检查孤立节点...")
    fix_orphan_relations(graph)

    # 清理后统计
    print_stats(graph)

    print("\n" + "=" * 60)
    print("清理完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
