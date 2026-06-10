#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中药饮片配伍禁忌扫描工具
"""

import argparse
import sys
from scan_core import (
    read_prescription,
    read_rules,
    scan_violations,
    generate_report_text,
    generate_report_file,
    ScanError,
)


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

    try:
        prescription = read_prescription(args.prescription)
        rules = read_rules(args.rules)
    except ScanError as e:
        print(f"错误：{e.message}", file=sys.stderr)
        sys.exit(1)

    violations = scan_violations(prescription, rules)

    if args.output:
        try:
            generate_report_file(prescription, rules, violations, args.output)
            print(f"报告已生成：{args.output}")
        except OSError as e:
            print(f"错误：写入报告文件失败 - {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(generate_report_text(prescription, rules, violations))


if __name__ == '__main__':
    main()
