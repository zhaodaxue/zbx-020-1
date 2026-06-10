#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中药饮片配伍禁忌扫描 - Web 复核台后端
复用 scan_core 保证与 CLI 同输入同输出。
"""

import os
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    send_file,
    abort,
)
from io import BytesIO
from scan_core import (
    parse_prescription_content,
    parse_rules_content,
    scan_violations,
    generate_report_text,
    ScanError,
)

app = Flask(__name__, template_folder='templates', static_folder='static')

EXAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'examples')


def _build_scan_result(prescription, rules, violations):
    """构造前端展示所需的数据结构"""
    prescription_herbs = {name for _, name in prescription}
    rule_herbs = set()
    for herb_a, herb_b, _ in rules:
        rule_herbs.add(herb_a)
        rule_herbs.add(herb_b)

    only_in_prescription = sorted(prescription_herbs - rule_herbs)
    only_in_rules = sorted(rule_herbs - prescription_herbs)

    prescription_list = [
        {'serial': s, 'name': n} for s, n in prescription
    ]

    only_in_prescription_list = []
    for herb in only_in_prescription:
        serial = next(s for s, n in prescription if n == herb)
        only_in_prescription_list.append({'serial': serial, 'name': herb})

    violations_list = []
    for serial_a, herb_a, serial_b, herb_b, rule_type in violations:
        violations_list.append({
            'serial_a': serial_a,
            'herb_a': herb_a,
            'serial_b': serial_b,
            'herb_b': herb_b,
            'rule_type': rule_type,
        })

    herbs_in_violations = set()
    for v in violations_list:
        herbs_in_violations.add(v['herb_a'])
        herbs_in_violations.add(v['herb_b'])

    herb_violations_map = {}
    for v in violations_list:
        key = (v['serial_a'], v['herb_a'])
        if key not in herb_violations_map:
            herb_violations_map[key] = []
        herb_violations_map[key].append(v)
        key = (v['serial_b'], v['herb_b'])
        if key not in herb_violations_map:
            herb_violations_map[key] = []
        herb_violations_map[key].append(v)

    return {
        'prescription': prescription_list,
        'rules_total': len(rules),
        'violations': violations_list,
        'only_in_prescription': only_in_prescription_list,
        'only_in_rules': [{'name': h} for h in only_in_rules],
        'herbs_in_violations': sorted(herbs_in_violations),
        'herb_violations_map': {
            f"{s}|{n}": vs for (s, n), vs in herb_violations_map.items()
        },
        'prescription_total': len(prescription),
        'violations_total': len(violations),
        'only_in_prescription_total': len(only_in_prescription),
        'only_in_rules_total': len(only_in_rules),
    }


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/examples')
def list_examples():
    """返回可用的内置示例列表"""
    try:
        files = os.listdir(EXAMPLES_DIR)
    except OSError:
        return jsonify({'examples': []})

    prescription_files = sorted([f for f in files if f.startswith('prescription') and f.endswith('.txt')])
    rules_files = sorted([f for f in files if f.startswith('rules') and f.endswith('.txt')])

    return jsonify({
        'examples': [
            {'name': 'default', 'label': '内置示例'},
        ],
        'prescription_files': prescription_files,
        'rules_files': rules_files,
    })


@app.route('/api/example/<file_type>')
def get_example(file_type):
    """读取内置示例文件内容

    file_type: 'prescription' 或 'rules'
    """
    if file_type not in ('prescription', 'rules'):
        abort(400, description='无效的文件类型')

    filename = 'prescription.txt' if file_type == 'prescription' else 'rules.txt'
    path = os.path.join(EXAMPLES_DIR, filename)

    if not os.path.exists(path):
        abort(404, description=f'示例文件不存在: {filename}')

    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError as e:
        abort(500, description=f'读取示例文件失败: {e}')

    return jsonify({'filename': filename, 'content': content})


@app.route('/api/scan', methods=['POST'])
def do_scan():
    """核心扫描接口

    请求 JSON:
    {
      "prescription_content": "处方 TSV 文本",
      "rules_content": "规则 TSV 文本"
    }

    成功响应 JSON:
    { "ok": true, "data": { ... } }

    错误响应 JSON:
    { "ok": false, "error": { "message": "...", "line_num": 3, "file_type": "prescription"|"rules" } }
    """
    data = request.get_json(silent=True) or {}
    prescription_content = data.get('prescription_content', '')
    rules_content = data.get('rules_content', '')

    try:
        prescription = parse_prescription_content(prescription_content)
    except ScanError as e:
        return jsonify({
            'ok': False,
            'error': {
                'message': e.message,
                'line_num': e.line_num,
                'file_type': e.file_type,
            }
        }), 400

    try:
        rules = parse_rules_content(rules_content)
    except ScanError as e:
        return jsonify({
            'ok': False,
            'error': {
                'message': e.message,
                'line_num': e.line_num,
                'file_type': e.file_type,
            }
        }), 400

    violations = scan_violations(prescription, rules)
    result = _build_scan_result(prescription, rules, violations)

    return jsonify({'ok': True, 'data': result})


@app.route('/api/report', methods=['POST'])
def export_report():
    """导出报告，正文格式与 examples/expected_report.txt 完全一致

    请求 JSON 同 /api/scan
    响应: 文本文件下载
    """
    data = request.get_json(silent=True) or {}
    prescription_content = data.get('prescription_content', '')
    rules_content = data.get('rules_content', '')

    try:
        prescription = parse_prescription_content(prescription_content)
    except ScanError as e:
        return jsonify({
            'ok': False,
            'error': {
                'message': e.message,
                'line_num': e.line_num,
                'file_type': e.file_type,
            }
        }), 400

    try:
        rules = parse_rules_content(rules_content)
    except ScanError as e:
        return jsonify({
            'ok': False,
            'error': {
                'message': e.message,
                'line_num': e.line_num,
                'file_type': e.file_type,
            }
        }), 400

    violations = scan_violations(prescription, rules)
    report_text = generate_report_text(prescription, rules, violations)

    buf = BytesIO(report_text.encode('utf-8'))
    buf.seek(0)

    return send_file(
        buf,
        mimetype='text/plain; charset=utf-8',
        as_attachment=True,
        download_name='scan_report.txt',
    )


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(500)
def handle_error(e):
    return jsonify({
        'ok': False,
        'error': {'message': str(e.description) if hasattr(e, 'description') else str(e)}
    }), e.code


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
