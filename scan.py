#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中药饮片配伍禁忌扫描工具
"""

import argparse
import sys
import os
import csv
from typing import List, Tuple, Set, Dict


def read_prescription(file_path: str) -> List[Tuple[str, str]]:
    if not os.path.exists(file_path):
        print(f"错误：处方文件不存在 - {file_path}", file=sys.stderr)
        sys.exit(1)

    if os.path.getsize(file_path) == 0:
        print(f"错误：处方文件为空 - {file_path}", file=sys.stderr)
        sys.exit(1)

    items = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        for line_num, row in enumerate(reader, 1):
            if not any(col.strip() for col in row):
                continue
            row = [col.strip() for col in row]
            if len(row) < 2:
                print(
                    f"错误：处方文件第 {line_num} 行格式错误，缺少列。"
                    f"期望格式：序号\t饮片名称，实际内容：{row}",
                    file=sys.stderr
                )
                sys.exit(1)
            serial, name = row[0], row[1]
            if not serial or not name:
                print(
                    f"错误：处方文件第 {line_num} 行存在空值。"
                    f"序号：'{serial}'，饮片名称：'{name}'",
                    file=sys.stderr
                )
                sys.exit(1)
            items.append((serial, name))

    if not items:
        print(f"错误：处方文件无有效数据 - {file_path}", file=sys.stderr)
        sys.exit(1)

    return items


def read_rules(file_path: str) -> List[Tuple[str, str, str]]:
    if not os.path.exists(file_path):
        print(f"错误：禁忌规则文件不存在 - {file_path}", file=sys.stderr)
        sys.exit(1)

    if os.path.getsize(file_path) == 0:
        print(f"错误：禁忌规则文件为空 - {file_path}", file=sys.stderr)
        sys.exit(1)

    rules = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        for line_num, row in enumerate(reader, 1):
            if not any(col.strip() for col in row):
                continue
            row = [col.strip() for col in row]
            if len(row) < 3:
                print(
                    f"错误：禁忌规则文件第 {line_num} 行格式错误，缺少列。"
                    f"期望格式：饮片甲\t饮片乙\t禁忌类型，实际内容：{row}",
                    file=sys.stderr
                )
                sys.exit(1)
            herb_a, herb_b, rule_type = row[0], row[1], row[2]
            if not herb_a or not herb_b or not rule_type:
                print(
                    f"错误：禁忌规则文件第 {line_num} 行存在空值。"
                    f"饮片甲：'{herb_a}'，饮片乙：'{herb_b}'，禁忌类型：'{rule_type}'",
                    file=sys.stderr
                )
                sys.exit(1)
            rules.append((herb_a, herb_b, rule_type))

    if not rules:
        print(f"错误：禁忌规则文件无有效数据 - {file_path}", file=sys.stderr)
        sys.exit(1)

    return rules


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


def generate_report(
    prescription: List[Tuple[str, str]],
    rules: List[Tuple[str, str, str]],
    violations: List[Tuple[str, str, str, str, str]],
    output_path: str
) -> None:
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

    report_content = "\n".join(lines) + "\n"

    if output_path:
        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        print(f"报告已生成：{output_path}")
    else:
        print(report_content)


def main():
    parser = argparse.ArgumentParser(
        description='中药饮片配伍禁忌扫描工具',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '-p', '--prescription',
        required=True,
        help='处方清单文件路径（UTF-8，每行：序号\\t饮片名称）'
    )
    parser.add_argument(
        '-r', '--rules',
        required=True,
        help='禁忌规则表文件路径（UTF-8，每行：饮片甲\\t饮片乙\\t禁忌类型）'
    )
    parser.add_argument(
        '-o', '--output',
        default='',
        help='扫描报告输出路径（如不指定则输出到标准输出）'
    )

    args = parser.parse_args()

    prescription = read_prescription(args.prescription)
    rules = read_rules(args.rules)
    violations = scan_violations(prescription, rules)
    generate_report(prescription, rules, violations, args.output)


if __name__ == '__main__':
    main()
