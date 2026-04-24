import numpy as np


def normalize_matrix(matrix, method='square_sum'):
    """
    对决策矩阵进行归一化处理

    参数:
    - matrix: 原始决策矩阵，形状为(n, m)，n为方案数，m为指标数
    - method: 归一化方法，'square_sum'表示平方和归一化，'minmax'表示最大最小值归一化

    返回:
    - 归一化后的矩阵
    """
    matrix = np.array(matrix, dtype=float)
    normalized = np.zeros_like(matrix)

    if method == 'square_sum':
        # 平方和归一化
        for j in range(matrix.shape[1]):
            col_sum = np.sqrt(np.sum(matrix[:, j] ** 2))
            if col_sum > 0:
                normalized[:, j] = matrix[:, j] / col_sum

    elif method == 'minmax':
        # 最大最小值归一化
        for j in range(matrix.shape[1]):
            col_min = np.min(matrix[:, j])
            col_max = np.max(matrix[:, j])
            if col_max > col_min:
                normalized[:, j] = (matrix[:, j] - col_min) / (col_max - col_min)
            else:
                normalized[:, j] = np.ones(matrix.shape[0])

    return normalized


def calculate_gra(matrix, weights=None, reference=None):
    """
    计算灰色关联系数

    参数:
    - matrix: 归一化后的决策矩阵，形状为(n, m)，n为方案数，m为指标数
    - weights: 指标权重向量，长度为m
    - reference: 参考序列，长度为m；如果为None，则取每列的最大值作为参考序列

    返回:
    - 灰色关联系数矩阵，形状为(n, m)
    """
    matrix = np.array(matrix, dtype=float)

    # 如果没有提供权重，则使用均匀权重
    if weights is None:
        weights = np.ones(matrix.shape[1]) / matrix.shape[1]
    else:
        weights = np.array(weights, dtype=float)
        weights = weights / np.sum(weights)  # 确保权重和为1

    # 如果没有提供参考序列，则取每列的最大值作为参考序列
    if reference is None:
        reference = np.max(matrix, axis=0)

    # 计算每个指标与参考序列的绝对差值
    delta = np.abs(matrix - reference)

    # 计算最小差值和最大差值
    delta_min = np.min(delta)
    delta_max = np.max(delta)

    # 计算灰色关联系数，ρ通常取0.5
    rho = 0.5
    gra_coef = (delta_min + rho * delta_max) / (delta + rho * delta_max)

    return gra_coef


def calculate_topsis(matrix, weights=None, criteria_type=None):
    """
    使用TOPSIS方法计算方案的优劣

    参数:
    - matrix: 归一化后的决策矩阵，形状为(n, m)，n为方案数，m为指标数
    - weights: 指标权重向量，长度为m
    - criteria_type: 指标类型，1表示效益型(越大越好)，-1表示成本型(越小越好)；默认全部为效益型

    返回:
    - 相对接近度向量，长度为n
    """
    matrix = np.array(matrix, dtype=float)

    # 如果没有提供权重，则使用均匀权重
    if weights is None:
        weights = np.ones(matrix.shape[1]) / matrix.shape[1]
    else:
        weights = np.array(weights, dtype=float)
        weights = weights / np.sum(weights)  # 确保权重和为1

    # 如果没有提供指标类型，则默认全部为效益型
    if criteria_type is None:
        criteria_type = np.ones(matrix.shape[1])
    else:
        criteria_type = np.array(criteria_type, dtype=float)

    # 计算加权归一化矩阵
    weighted_matrix = matrix * weights

    # 确定正理想解和负理想解
    ideal_best = np.zeros(matrix.shape[1])
    ideal_worst = np.zeros(matrix.shape[1])

    for j in range(matrix.shape[1]):
        if criteria_type[j] > 0:  # 效益型，越大越好
            ideal_best[j] = np.max(weighted_matrix[:, j])
            ideal_worst[j] = np.min(weighted_matrix[:, j])
        else:  # 成本型，越小越好
            ideal_best[j] = np.min(weighted_matrix[:, j])
            ideal_worst[j] = np.max(weighted_matrix[:, j])

    # 计算到正理想解和负理想解的距离
    dist_best = np.sqrt(np.sum((weighted_matrix - ideal_best) ** 2, axis=1))
    dist_worst = np.sqrt(np.sum((weighted_matrix - ideal_worst) ** 2, axis=1))

    # 计算相对接近度
    closeness = dist_worst / (dist_best + dist_worst)

    return closeness


def ahp_gra_topsis_evaluation(scores, standard_weights, indicator_weights):
    """
    使用AHP-GRA-TOPSIS集成方法进行评价

    参数:
    - scores: 评分数据，形状为(n, s, i)，n为方案数，s为标准数，i为每个标准下的指标数
    - standard_weights: 标准层权重字典
    - indicator_weights: 指标层权重字典，每个标准对应一个权重字典

    返回:
    - 综合评价结果
    """
    # 将评分数据转换为NumPy数组进行处理
    design_ids = list(scores.keys())
    standards = list(standard_weights.keys())

    # 创建一个结果字典
    results = {}

    # 为每个标准单独计算GRA-TOPSIS
    for standard in standards:
        # 获取该标准下的指标
        indicators = list(indicator_weights[standard].keys())

        # 构建该标准下的决策矩阵
        decision_matrix = []
        for design_id in design_ids:
            design_scores = []
            for indicator in indicators:
                # 获取该设计在该指标下的评分
                score = scores[design_id][standard][indicator]
                design_scores.append(score)
            decision_matrix.append(design_scores)

        # 转换为NumPy数组
        decision_matrix = np.array(decision_matrix, dtype=float)

        # 获取该标准下的指标权重
        weights = [indicator_weights[standard][indicator] for indicator in indicators]
        weights = np.array(weights, dtype=float)

        # 归一化决策矩阵
        normalized_matrix = normalize_matrix(decision_matrix)

        # 计算灰色关联系数
        gra_coef = calculate_gra(normalized_matrix, weights)

        # 计算灰色关联度
        gra_degrees = np.mean(gra_coef, axis=1)

        # 使用TOPSIS计算相对接近度
        topsis_closeness = calculate_topsis(normalized_matrix, weights)

        # 该标准下的综合得分（灰色关联度和TOPSIS相对接近度的综合）
        standard_scores = 0.5 * gra_degrees + 0.5 * topsis_closeness

        # 将该标准下的得分存入结果字典
        for i, design_id in enumerate(design_ids):
            if design_id not in results:
                results[design_id] = {}
            results[design_id][standard] = standard_scores[i]

    # 计算最终综合得分
    final_scores = {}
    for design_id in design_ids:
        final_score = 0
        for standard in standards:
            standard_weight = standard_weights[standard]
            final_score += standard_weight * results[design_id][standard]
        final_scores[design_id] = final_score

    # 排序并返回结果
    sorted_designs = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)

    # 构建最终结果
    final_results = {}
    for rank, (design_id, score) in enumerate(sorted_designs):
        final_results[design_id] = {
            'gra_score': score,
            'rank': rank + 1,
            'standard_scores': results[design_id]
        }

    return final_results