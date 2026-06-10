#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中药饮片配伍禁忌扫描 - 核心逻辑模块
供 CLI 和 Web 共用，保证同输入同输出。
"""

import os
import csv
from typing import List, Tuple, Set


class ScanError(Exception):
    """扫描过程中的业务错误，包含行号定位信息"""

    def __init__(self, message: str, line_num: int = None, file_type: str = None):
        super().__init__(message)
        self.message = message
        self.line_num = line_num
        self.file_type = file_type  # 'prescription' 或 'rules'


def parse_prescription_content(content: str) -> List[Tuple[str, str]]:
    """从文本内容解析处方清单（TSV 格式）

    每行：序号\t饮片名称
    错误场景与 CLI 完全一致：空列、空值、缺列、无有效数据，均定位到行号。
    """
    items = []
    lines = content.splitlines()
    for line_num, raw_line in enumerate(lines, 1):
        if not raw_line.strip():
            continue
        row = [col.strip() for col in raw_line.split('\t')]
        if not any(col for col in row):
            continue
        if len(row) < 2:
            raise ScanError(
                f"处方文件第 {line_num} 行格式错误，缺少列。"
                f"期望格式：序号\t饮片名称，实际内容：{row}",
                line_num=line_num,
                file_type='prescription'
            )
        serial, name = row[0], row[1]
        if not serial or not name:
            raise ScanError(
                f"处方文件第 {line_num} 行存在空值。"
                f"序号：'{serial}'，饮片名称：'{name}'",
                line_num=line_num,
                file_type='prescription'
            )
        items.append((serial, name))

    if not items:
        raise ScanError("处方文件无有效数据", file_type='prescription')

    return items


def parse_rules_content(content: str) -> List[Tuple[str, str, str]]:
    """从文本内容解析禁忌规则表（TSV 格式）

    每行：饮片甲\t饮片乙\t禁忌类型
    错误场景与 CLI 完全一致。
    """
    rules = []
    lines = content.splitlines()
    for line_num, raw_line in enumerate(lines, 1):
        if not raw_line.strip():
            continue
        row = [col.strip() for col in raw_line.split('\t')]
        if not any(col for col in row):
            continue
        if len(row) < 3:
            raise ScanError(
                f"禁忌规则文件第 {line_num} 行格式错误，缺少列。"
                f"期望格式：饮片甲\t饮片乙\t禁忌类型，实际内容：{row}",
                line_num=line_num,
                file_type='rules'
            )
        herb_a, herb_b, rule_type = row[0], row[1], row[2]
        if not herb_a or not herb_b or not rule_type:
            raise ScanError(
                f"禁忌规则文件第 {line_num} 行存在空值。"
                f"饮片甲：'{herb_a}'，饮片乙：'{herb_b}'，禁忌类型：'{rule_type}'",
                line_num=line_num,
                file_type='rules'
            )
        rules.append((herb_a, herb_b, rule_type))

    if not rules:
        raise ScanError("禁忌规则文件无有效数据", file_type='rules')

    return rules


def read_prescription(file_path: str) -> List[Tuple[str, str]]:
    if not os.path.exists(file_path):
        raise ScanError(f"处方文件不存在 - {file_path}", file_type='prescription')

    if os.path.getsize(file_path) == 0:
        raise ScanError(f"处方文件为空 - {file_path}", file_type='prescription')

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    return parse_prescription_content(content)


def read_rules(file_path: str) -> List[Tuple[str, str, str]]:
    if not os.path.exists(file_path):
        raise ScanError(f"禁忌规则文件不存在 - {file_path}", file_type='rules')

    if os.path.getsize(file_path) == 0:
        raise ScanError(f"禁忌规则文件为空 - {file_path}", file_type='rules')

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    return parse_rules_content(content)


def scan_violations(
    prescription: List[Tuple[str, str]],
    rules: List[Tuple[str, str, str]]
) -> List[Tuple[str, str, str, str, str]]:
    herb_names = {name for _, name in prescription}
    serial_map = {name: serial for serial, name in prescription}

    violations = []
    for herb_a, herb_b, rule_type in rules:
        if herb_a in herb_names and herb_b in herb_names:
            violations.append((
                serial_map[herb_a], herb_a,
                serial_map[herb_b], herb_b,
                rule_type
            ))
    return violations


def generate_report_text(
    prescription: List[Tuple[str, str]],
    rules: List[Tuple[str, str, str]],
    violations: List[Tuple[str, str, str, str, str]],
) -> str:
    """生成与 CLI 完全一致格式的报告文本（含统计行、表头、空行规则）"""
    prescription_herbs: Set[str] = {name for _, name in prescription}
    rule_herbs: Set[str] = set()
    for herb_a, herb_b, _ in rules:
        rule_herbs.add(herb_a)
        rule_herbs.add(herb_b)

    only_in_prescription = sorted(prescription_herbs - rule_herbs)
    only_in_rules = sorted(rule_herbs - prescription_herbs)

    lines = []
    lines.append("=" * 60)
    lines.append("中药饮片配伍禁忌扫描报告")
    lines.append("=" * 60)
    lines.append("")

    lines.append(f"处方饮片总数：{len(prescription)}")
    lines.append(f"禁忌规则总数：{len(rules)}")
    lines.append("")

    lines.append("-" * 60)
    lines.append("一、触犯的配伍禁忌")
    lines.append("-" * 60)
    if violations:
        lines.append(f"共发现 {len(violations)} 处禁忌：")
        lines.append("")
        lines.append(f"{'序号A':<8}{'饮片A':<15}{'序号B':<8}{'饮片B':<15}{'禁忌类型'}")
        lines.append("-" * 60)
        for serial_a, herb_a, serial_b, herb_b, rule_type in violations:
            lines.append(f"{serial_a:<8}{herb_a:<15}{serial_b:<8}{herb_b:<15}{rule_type}")
    else:
        lines.append("未发现配伍禁忌。")
    lines.append("")

    lines.append("-" * 60)
    lines.append("二、处方中未出现在规则表的饮片")
    lines.append("-" * 60)
    if only_in_prescription:
        lines.append(f"共 {len(only_in_prescription)} 味：")
        for herb in only_in_prescription:
            serial = next(s for s, n in prescription if n == herb)
            lines.append(f"  [{serial}] {herb}")
    else:
        lines.append("处方中所有饮片均已在规则表中收录。")
    lines.append("")

    lines.append("-" * 60)
    lines.append("三、规则表中未在处方出现的饮片")
    lines.append("-" * 60)
    if only_in_rules:
        lines.append(f"共 {len(only_in_rules)} 味：")
        for herb in only_in_rules:
            lines.append(f"  {herb}")
    else:
        lines.append("规则表中所有饮片均已在处方中出现。")
    lines.append("")

    lines.append("=" * 60)
    lines.append("报告结束")
    lines.append("=" * 60)

    return "\n".join(lines) + "\n"


def generate_report_file(
    prescription: List[Tuple[str, str]],
    rules: List[Tuple[str, str, str]],
    violations: List[Tuple[str, str, str, str, str]],
    output_path: str
) -> None:
    report_content = generate_report_text(prescription, rules, violations)

    if output_path:
        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
