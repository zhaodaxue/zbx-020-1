# 中药饮片配伍禁忌扫描工具

## 功能简介

本工具用于中药房调剂组对处方饮片进行配伍禁忌扫描，自动检测处方中是否存在「十八反」「十九畏」等禁忌配伍组合。

## 功能特性

- 扫描处方中触犯的禁忌对（含禁忌类型）
- 列出处方中未出现在规则表的饮片
- 列出规则表中未在处方出现的饮片
- 支持参数指定输入与报告输出路径
- 空文件或缺列时给出明确错误提示
- UTF-8 编码支持

## 输入文件格式

### 处方清单（prescription.txt）
每行格式：`序号\t饮片名称`（Tab 分隔）

示例：
```
1	甘草
2	甘遂
3	人参
4	藜芦
```

### 禁忌规则表（rules.txt）
每行格式：`饮片甲\t饮片乙\t禁忌类型`（Tab 分隔）

示例：
```
甘草	甘遂	十八反
甘草	大戟	十八反
藜芦	人参	十八反
人参	五灵脂	十九畏
```

## 本地使用

### 环境要求
- Python 3.8+

### 命令行参数

```bash
python scan.py [OPTIONS]

选项:
  -p, --prescription PATH  处方清单文件路径（必填）
  -r, --rules PATH         禁忌规则表文件路径（必填）
  -o, --output PATH        扫描报告输出路径（可选，不指定则输出到控制台）
  --help                   显示帮助信息
```

### 使用示例

#### 1. 直接输出到控制台
```bash
python scan.py \
  -p examples/prescription.txt \
  -r examples/rules.txt
```

#### 2. 输出报告到文件
```bash
python scan.py \
  -p examples/prescription.txt \
  -r examples/rules.txt \
  -o output/report.txt
```

## Docker 使用

### 构建镜像
```bash
docker build -t tcm-herb-scan:latest .
```

### 容器内调用示例

#### 方式一：直接运行（显示帮助）
```bash
docker run --rm tcm-herb-scan:latest
```

#### 方式二：挂载数据目录，输出到控制台
```bash
docker run --rm \
  -v /path/to/your/data:/data \
  tcm-herb-scan:latest \
  -p /data/prescription.txt \
  -r /data/rules.txt
```

#### 方式三：挂载数据与输出目录，生成报告文件
```bash
docker run --rm \
  -v /path/to/your/data:/data \
  -v /path/to/your/output:/output \
  tcm-herb-scan:latest \
  -p /data/prescription.txt \
  -r /data/rules.txt \
  -o /output/report.txt
```

#### Windows PowerShell 示例：
```powershell
docker run --rm `
  -v "C:\tcm\data:/data" `
  -v "C:\tcm\output:/output" `
  tcm-herb-scan:latest `
  -p /data/prescription.txt `
  -r /data/rules.txt `
  -o /output/report.txt
```

### 使用内置示例数据测试
```bash
# 先将 examples 目录复制到你的数据目录
docker run --rm \
  -v $(pwd)/examples:/data \
  tcm-herb-scan:latest \
  -p /data/prescription.txt \
  -r /data/rules.txt
```

## 输出报告示例

```
============================================================
中药饮片配伍禁忌扫描报告
============================================================

处方饮片总数：18
禁忌规则总数：29

------------------------------------------------------------
一、触犯的配伍禁忌
------------------------------------------------------------
共发现 9 处禁忌：

序号A     饮片A            序号B     饮片B            禁忌类型
------------------------------------------------------------
1       甘草             2       甘遂             十八反
4       藜芦             3       人参             十八反
...

------------------------------------------------------------
二、处方中未出现在规则表的饮片
------------------------------------------------------------
共 6 味：
  [5] 当归
  [6] 熟地
...

------------------------------------------------------------
三、规则表中未在处方出现的饮片
------------------------------------------------------------
共 27 味：
  丁香
  三棱
...

============================================================
报告结束
============================================================
```

## 错误提示说明

| 错误场景 | 错误提示 |
|---------|---------|
| 文件不存在 | `错误：处方文件不存在 - xxx` |
| 文件为空 | `错误：处方文件为空 - xxx` |
| 缺少列 | `错误：处方文件第 N 行格式错误，缺少列...` |
| 空值字段 | `错误：处方文件第 N 行存在空值...` |
| 无有效数据 | `错误：处方文件无有效数据 - xxx` |

## 项目结构

```
.
├── Dockerfile              # Docker 镜像构建文件
├── .dockerignore           # Docker 构建忽略文件
├── requirements.txt        # Python 依赖（空文件，无第三方依赖）
├── scan.py                 # 主程序脚本
├── README.md               # 本说明文档
└── examples/               # 示例数据目录
    ├── prescription.txt    # 示例处方
    ├── rules.txt           # 示例禁忌规则表
    └── expected_report.txt # 期望的报告输出
```

## 附录：配伍禁忌参考

### 十八反
本草明言十八反，半蒌贝蔹芨攻乌，
藻戟遂芫俱战草，诸参辛芍叛藜芦。

### 十九畏
硫磺原是火中精，朴硝一见便相争，
水银莫与砒霜见，狼毒最怕密陀僧，
巴豆性烈最为上，偏与牵牛不顺情，
丁香莫与郁金见，牙硝难合京三棱，
川乌草乌不顺犀，人参最怕五灵脂，
官桂善能调冷气，若逢石脂便相欺，
大凡修合看顺逆，炮爁炙煿莫相依。
