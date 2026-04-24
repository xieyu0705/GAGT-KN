from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import numpy as np
import os
import json
import uuid
from werkzeug.utils import secure_filename
from gra_topsis_module import ahp_gra_topsis_evaluation

app = Flask(__name__)
app.secret_key = 'human-machine-cocreation-key'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload-file', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return redirect(request.url)

    file = request.files['file']
    if file.filename == '':
        return redirect(request.url)

    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Here you would process the file to extract requirements
        # For now, we'll just store the filename and proceed
        session['requirements_source'] = 'file'
        session['requirements_data'] = {'filename': filename}

        return redirect(url_for('ahp_setup'))


@app.route('/deepseek-api', methods=['POST'])
def deepseek_api():
    api_key = request.form.get('api_key')
    prompt = request.form.get('prompt')

    # Here you would call DeepSeek API
    # For now, we'll just store the prompt and proceed
    session['requirements_source'] = 'deepseek'
    session['requirements_data'] = {'api_key': api_key, 'prompt': prompt}

    # Simulate DeepSeek API response with default data
    session['requirements_results'] = get_default_requirements()

    return redirect(url_for('ahp_setup'))


@app.route('/manual-input', methods=['POST'])
def manual_input():
    text_input = request.form.get('text_input')

    # Store the manual input and proceed
    session['requirements_source'] = 'manual'
    session['requirements_data'] = {'text': text_input}

    return redirect(url_for('ahp_setup'))


@app.route('/ahp-setup')
def ahp_setup():
    # Default AHP structure based on the paper example
    default_structure = {
        'target': 'Community Medical Vehicle Design',
        'standards': ['Functionality', 'Privacy', 'Human-friendly', 'Environmental Adaptability'],
        'indicators': {
            'Functionality': ['Modular Design', 'Information Integration', 'Equipment Functionality',
                              'Expansion Capability'],
            'Privacy': ['Space Separation', 'Information Security', 'Personal Data Protection', 'Queue Management'],
            'Human-friendly': ['Accessibility Design', 'Interface Simplicity', 'Comfort Level',
                               'Communication Friendliness'],
            'Environmental Adaptability': ['All-terrain Capability', 'Weather Resistance', 'Urban Integration',
                                           'Noise Control']
        }
    }

    if 'ahp_structure' not in session:
        session['ahp_structure'] = default_structure

    return render_template('ahp_setup.html', structure=session['ahp_structure'])


@app.route('/update-ahp-structure', methods=['POST'])
def update_ahp_structure():
    data = request.json
    session['ahp_structure'] = data
    return jsonify({'status': 'success'})


@app.route('/expert-evaluation')
def expert_evaluation():
    structure = session.get('ahp_structure', {})

    # Generate empty matrices for each level
    standard_matrix = generate_empty_matrix(structure['standards'])
    indicator_matrices = {}
    for standard in structure['standards']:
        indicators = structure['indicators'].get(standard, [])
        indicator_matrices[standard] = generate_empty_matrix(indicators)

    # Load default values from the paper example
    if 'expert_evaluation_data' not in session:
        session['expert_evaluation_data'] = get_default_evaluation_data()

    return render_template('expert_evaluation.html',
                           structure=structure,
                           standard_matrix=session['expert_evaluation_data']['standard_matrix'],
                           indicator_matrices=session['expert_evaluation_data']['indicator_matrices'])


@app.route('/save-expert-evaluation', methods=['POST'])
def save_expert_evaluation():
    data = request.json
    session['expert_evaluation_data'] = data
    return jsonify({'status': 'success'})


@app.route('/calculate-weights')
def calculate_weights():
    evaluation_data = session.get('expert_evaluation_data', {})

    # Calculate weights for standards
    standard_weights = calculate_ahp_weights(evaluation_data['standard_matrix'])

    # Calculate weights for indicators
    indicator_weights = {}
    for standard, matrix in evaluation_data['indicator_matrices'].items():
        indicator_weights[standard] = calculate_ahp_weights(matrix)

    # Store weights in session
    session['weights'] = {
        'standard_weights': standard_weights,
        'indicator_weights': indicator_weights
    }

    # Format weights for display with percentages
    display_standard_weights = {k: f"{v * 100:.2f}%" for k, v in standard_weights.items()}
    display_indicator_weights = {}
    for standard, weights in indicator_weights.items():
        display_indicator_weights[standard] = {k: f"{v * 100:.2f}%" for k, v in weights.items()}

    return render_template('weights_result.html',
                           standard_weights=display_standard_weights,
                           indicator_weights=display_indicator_weights)


@app.route('/concept-design')
def concept_design():
    weights = session.get('weights', {})

    # Generate prompt for image generation
    # This would be used for Midjourney integration
    prompt = generate_midjourney_prompt(weights)

    return render_template('concept_design.html', prompt=prompt)


@app.route('/image-evaluation')
def image_evaluation():
    structure = session.get('ahp_structure', {})
    weights = session.get('weights', {})

    # Default design options (placeholders for Midjourney outputs)
    design_options = [
        {'id': 'design1', 'name': 'Design Concept 1', 'image_url': '/static/images/placeholder1.jpg'},
        {'id': 'design2', 'name': 'Design Concept 2', 'image_url': '/static/images/placeholder2.jpg'},
        {'id': 'design3', 'name': 'Design Concept 3', 'image_url': '/static/images/placeholder3.jpg'}
    ]

    return render_template('image_evaluation.html',
                           structure=structure,
                           weights=weights,
                           design_options=design_options)


@app.route('/save-image-evaluation', methods=['POST'])
def save_image_evaluation():
    data = request.json
    session['image_evaluation_data'] = data
    return jsonify({'status': 'success'})


@app.route('/final-evaluation')
def final_evaluation():
    # 获取评估数据
    evaluation_data = session.get('image_evaluation_data', {})
    weights = session.get('weights', {})

    # 如果有评估数据，使用AHP-GRA-TOPSIS计算结果
    if evaluation_data and 'designs' in evaluation_data:
        # 标准权重
        standard_weights = weights.get('standard_weights', {})
        # 指标权重
        indicator_weights = weights.get('indicator_weights', {})

        # 转换权重格式 (从字符串转为浮点数)
        standard_weights_float = {}
        for standard, weight_str in standard_weights.items():
            try:
                # 去除百分号并转为小数
                standard_weights_float[standard] = float(weight_str.strip('%')) / 100
            except (ValueError, AttributeError):
                standard_weights_float[standard] = 0.25  # 默认权重

        indicator_weights_float = {}
        for standard, indicators in indicator_weights.items():
            indicator_weights_float[standard] = {}
            for indicator, weight_str in indicators.items():
                try:
                    # 去除百分号并转为小数
                    indicator_weights_float[standard][indicator] = float(weight_str.strip('%')) / 100
                except (ValueError, AttributeError):
                    indicator_weights_float[standard][indicator] = 0.25  # 默认权重

        # 评分数据
        scores = evaluation_data.get('designs', {})

        # 使用AHP-GRA-TOPSIS计算
        results = ahp_gra_topsis_evaluation(scores, standard_weights_float, indicator_weights_float)
    else:
        # 使用论文中的默认结果
        results = {
            'design1': {'gra_score': 0.48524037, 'rank': 2, 'standard_scores': {
                'Functionality': 0.52, 'Privacy': 0.45, 'Human-friendly': 0.47, 'Environmental Adaptability': 0.46
            }},
            'design2': {'gra_score': 0.56422696, 'rank': 1, 'standard_scores': {
                'Functionality': 0.54, 'Privacy': 0.58, 'Human-friendly': 0.55, 'Environmental Adaptability': 0.60
            }},
            'design3': {'gra_score': 0.46433338, 'rank': 3, 'standard_scores': {
                'Functionality': 0.48, 'Privacy': 0.44, 'Human-friendly': 0.43, 'Environmental Adaptability': 0.52
            }}
        }

    # 获取设计选项
    design_options = [
        {'id': 'design1', 'name': 'Design Concept 1', 'image_url': '/static/images/placeholder1.jpg'},
        {'id': 'design2', 'name': 'Design Concept 2', 'image_url': '/static/images/placeholder2.jpg'},
        {'id': 'design3', 'name': 'Design Concept 3', 'image_url': '/static/images/placeholder3.jpg'}
    ]

    # 获取结构信息
    structure = session.get('ahp_structure', {})

    return render_template('final_evaluation.html',
                           results=results,
                           design_options=design_options,
                           structure=structure,
                           weights=weights)


@app.route('/detailed_results')
def detailed_results():
    """添加详细结果页面，展示GRA和TOPSIS的中间计算过程"""
    # 获取评估数据
    evaluation_data = session.get('image_evaluation_data', {})
    weights = session.get('weights', {})
    structure = session.get('ahp_structure', {})

    # 使用论文中的示例数据（如果没有评估数据）
    if not evaluation_data or 'designs' not in evaluation_data:
        # 论文中的示例评分数据
        sample_scores = {
            'design1': {
                'Functionality': {'Modular Design': 6.50, 'Information Integration': 5.64,
                                  'Equipment Functionality': 5.40, 'Expansion Capability': 5.48},
                'Privacy': {'Space Separation': 5.88, 'Information Security': 5.80, 'Personal Data Protection': 5.58,
                            'Queue Management': 5.46},
                'Human-friendly': {'Accessibility Design': 5.78, 'Interface Simplicity': 5.36, 'Comfort Level': 5.80,
                                   'Communication Friendliness': 5.60},
                'Environmental Adaptability': {'All-terrain Capability': 5.62, 'Weather Resistance': 5.44,
                                               'Urban Integration': 5.64, 'Noise Control': 6.06}
            },
            'design2': {
                'Functionality': {'Modular Design': 5.30, 'Information Integration': 5.68,
                                  'Equipment Functionality': 5.66, 'Expansion Capability': 5.44},
                'Privacy': {'Space Separation': 5.62, 'Information Security': 5.54, 'Personal Data Protection': 5.94,
                            'Queue Management': 5.30},
                'Human-friendly': {'Accessibility Design': 5.38, 'Interface Simplicity': 5.52, 'Comfort Level': 5.74,
                                   'Communication Friendliness': 5.48},
                'Environmental Adaptability': {'All-terrain Capability': 5.64, 'Weather Resistance': 5.66,
                                               'Urban Integration': 5.48, 'Noise Control': 5.92}
            },
            'design3': {
                'Functionality': {'Modular Design': 5.18, 'Information Integration': 5.44,
                                  'Equipment Functionality': 5.16, 'Expansion Capability': 5.70},
                'Privacy': {'Space Separation': 5.48, 'Information Security': 5.36, 'Personal Data Protection': 5.58,
                            'Queue Management': 5.78},
                'Human-friendly': {'Accessibility Design': 5.96, 'Interface Simplicity': 5.90, 'Comfort Level': 5.70,
                                   'Communication Friendliness': 5.62},
                'Environmental Adaptability': {'All-terrain Capability': 5.50, 'Weather Resistance': 5.68,
                                               'Urban Integration': 5.22, 'Noise Control': 5.36}
            }
        }

        evaluation_data = {'designs': sample_scores}
        session['image_evaluation_data'] = evaluation_data

    # 转换评分数据为更易处理的格式
    scores = evaluation_data.get('designs', {})

    # 准备计算过程数据
    calculation_data = {
        'original_scores': scores,
        'normalized_data': {},
        'weighted_data': {},
        'gra_coefficients': {},
        'topsis_distances': {},
        'final_results': {}
    }

    # 获取标准权重
    standard_weights = weights.get('standard_weights', {})
    # 获取指标权重
    indicator_weights = weights.get('indicator_weights', {})

    # 转换权重格式 (从字符串转为浮点数)
    standard_weights_float = {}
    for standard, weight_str in standard_weights.items():
        try:
            if isinstance(weight_str, str) and '%' in weight_str:
                standard_weights_float[standard] = float(weight_str.strip('%')) / 100
            else:
                standard_weights_float[standard] = float(weight_str)
        except (ValueError, AttributeError):
            standard_weights_float[standard] = 0.25  # 默认权重

    indicator_weights_float = {}
    for standard, indicators in indicator_weights.items():
        indicator_weights_float[standard] = {}
        for indicator, weight_str in indicators.items():
            try:
                if isinstance(weight_str, str) and '%' in weight_str:
                    indicator_weights_float[standard][indicator] = float(weight_str.strip('%')) / 100
                else:
                    indicator_weights_float[standard][indicator] = float(weight_str)
            except (ValueError, AttributeError):
                indicator_weights_float[standard][indicator] = 0.25  # 默认权重

    # 计算最终结果
    results = ahp_gra_topsis_evaluation(scores, standard_weights_float, indicator_weights_float)

    # 准备样本计算数据
    sample_standard = list(standard_weights.keys())[0] if standard_weights else 'Functionality'
    sample_indicators = structure.get('indicators', {}).get(sample_standard, [])
    sample_matrix = []

    design_ids = list(scores.keys())
    for design_id in design_ids:
        if sample_standard in scores[design_id]:
            row = []
            for indicator in sample_indicators:
                if indicator in scores[design_id][sample_standard]:
                    row.append(scores[design_id][sample_standard][indicator])
                else:
                    row.append(5.0)  # 默认值
            sample_matrix.append(row)

    # 设计选项
    design_options = [
        {'id': 'design1', 'name': 'Design Concept 1', 'image_url': '/static/images/placeholder1.jpg'},
        {'id': 'design2', 'name': 'Design Concept 2', 'image_url': '/static/images/placeholder2.jpg'},
        {'id': 'design3', 'name': 'Design Concept 3', 'image_url': '/static/images/placeholder3.jpg'}
    ]

    # 渲染详细结果页面
    return render_template('detailed_results.html',
                           results=results,
                           calculation_data=calculation_data,
                           sample_matrix=sample_matrix,
                           sample_standard=sample_standard,
                           sample_indicators=sample_indicators,
                           design_ids=design_ids,
                           design_options=design_options,
                           structure=structure,
                           weights=weights)


# Utility functions
def generate_empty_matrix(items):
    matrix = {}
    for i in items:
        matrix[i] = {}
        for j in items:
            if i == j:
                matrix[i][j] = 1
            else:
                matrix[i][j] = ''
    return matrix


def calculate_ahp_weights(matrix):
    """Calculate weights using AHP method"""
    # Convert the matrix dictionary to numpy array
    items = list(matrix.keys())
    n = len(items)
    A = np.ones((n, n))

    for i, item_i in enumerate(items):
        for j, item_j in enumerate(items):
            value = matrix[item_i][item_j]
            if isinstance(value, str) and '/' in value:
                num, denom = value.split('/')
                A[i, j] = float(num) / float(denom)
            else:
                try:
                    A[i, j] = float(value)
                except (ValueError, TypeError):
                    # Default to 1 if value is invalid
                    A[i, j] = 1

    # Calculate the eigenvector
    eigenvalues, eigenvectors = np.linalg.eig(A)
    max_idx = np.argmax(eigenvalues.real)
    eigenvector = eigenvectors[:, max_idx].real

    # Normalize the eigenvector to get weights
    weights = eigenvector / np.sum(eigenvector)

    # Return weights as a dictionary
    return {item: weight for item, weight in zip(items, weights)}


def generate_midjourney_prompt(weights):
    """Generate a prompt for Midjourney based on weights"""
    # This is a simplified example
    prompt = "A community medical vehicle design with: "

    standard_weights = weights.get('standard_weights', {})
    sorted_standards = sorted(standard_weights.items(), key=lambda x: x[1], reverse=True)

    for standard, weight in sorted_standards:
        # 处理权重字符串
        if isinstance(weight, str) and '%' in weight:
            weight_value = float(weight.strip('%')) / 100
        else:
            try:
                weight_value = float(weight)
            except (ValueError, TypeError):
                weight_value = 0.25  # 默认值

        prompt += f"{standard} ({weight_value * 100:.0f}%), "

    return prompt.rstrip(", ")


def get_default_requirements():
    """Return default requirements data from the paper"""
    return {
        'key_requirements': [
            'Modular expandable design',
            'Privacy protection',
            'Accessible for all ages',
            'Environmental adaptation'
        ],
        'emotional_descriptors': [
            'Professional', 'Trustworthy', 'Friendly', 'Modern'
        ]
    }


def get_default_evaluation_data():
    """Return default evaluation data from the paper"""
    # Based on the example matrix in image 2
    standard_matrix = {
        'Functionality': {
            'Functionality': 1,
            'Privacy': 2,
            'Human-friendly': 3,
            'Environmental Adaptability': 5
        },
        'Privacy': {
            'Functionality': '1/2',
            'Privacy': 1,
            'Human-friendly': 2,
            'Environmental Adaptability': 4
        },
        'Human-friendly': {
            'Functionality': '1/3',
            'Privacy': '1/2',
            'Human-friendly': 1,
            'Environmental Adaptability': 2
        },
        'Environmental Adaptability': {
            'Functionality': '1/5',
            'Privacy': '1/4',
            'Human-friendly': '1/2',
            'Environmental Adaptability': 1
        }
    }

    # Example indicator matrices (simplified)
    indicator_matrices = {
        'Functionality': {
            'Modular Design': {'Modular Design': 1, 'Information Integration': 3, 'Equipment Functionality': 5,
                               'Expansion Capability': 2},
            'Information Integration': {'Modular Design': '1/3', 'Information Integration': 1,
                                        'Equipment Functionality': 2, 'Expansion Capability': '1/2'},
            'Equipment Functionality': {'Modular Design': '1/5', 'Information Integration': '1/2',
                                        'Equipment Functionality': 1, 'Expansion Capability': '1/3'},
            'Expansion Capability': {'Modular Design': '1/2', 'Information Integration': 2,
                                     'Equipment Functionality': 3, 'Expansion Capability': 1}
        },
        'Privacy': {
            'Space Separation': {'Space Separation': 1, 'Information Security': '1/3',
                                 'Personal Data Protection': '1/4', 'Queue Management': 2},
            'Information Security': {'Space Separation': 3, 'Information Security': 1,
                                     'Personal Data Protection': '1/2', 'Queue Management': 4},
            'Personal Data Protection': {'Space Separation': 4, 'Information Security': 2,
                                         'Personal Data Protection': 1, 'Queue Management': 5},
            'Queue Management': {'Space Separation': '1/2', 'Information Security': '1/4',
                                 'Personal Data Protection': '1/5', 'Queue Management': 1}
        },
        'Human-friendly': {
            'Accessibility Design': {'Accessibility Design': 1, 'Interface Simplicity': 3, 'Comfort Level': 4,
                                     'Communication Friendliness': 2},
            'Interface Simplicity': {'Accessibility Design': '1/3', 'Interface Simplicity': 1, 'Comfort Level': 2,
                                     'Communication Friendliness': '1/2'},
            'Comfort Level': {'Accessibility Design': '1/4', 'Interface Simplicity': '1/2', 'Comfort Level': 1,
                              'Communication Friendliness': '1/3'},
            'Communication Friendliness': {'Accessibility Design': '1/2', 'Interface Simplicity': 2, 'Comfort Level': 3,
                                           'Communication Friendliness': 1}
        },
        'Environmental Adaptability': {
            'All-terrain Capability': {'All-terrain Capability': 1, 'Weather Resistance': 3, 'Urban Integration': 3,
                                       'Noise Control': 2},
            'Weather Resistance': {'All-terrain Capability': '1/3', 'Weather Resistance': 1, 'Urban Integration': 1,
                                   'Noise Control': '1/2'},
            'Urban Integration': {'All-terrain Capability': '1/3', 'Weather Resistance': 1, 'Urban Integration': 1,
                                  'Noise Control': '1/2'},
            'Noise Control': {'All-terrain Capability': '1/2', 'Weather Resistance': 2, 'Urban Integration': 2,
                              'Noise Control': 1}
        }
    }

    return {
        'standard_matrix': standard_matrix,
        'indicator_matrices': indicator_matrices
    }


if __name__ == '__main__':
    app.run(debug=True)