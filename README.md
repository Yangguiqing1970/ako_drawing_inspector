# AKO Drawing Inspector v1.0

**建筑图纸专业审查系统**

> 用AI技术赋能建筑设计审查，让审图更高效、更专业

---

## 📋 项目简介

AKO Drawing Inspector 是一个基于双引擎架构的建筑图纸智能审查系统，能够自动分析建筑平面、立面、剖面图纸，提供专业化的审查意见。

### 核心特性

- ✅ **多格式支持**: JPG/PNG/PDF/DWG/DXF/SKP
- ✅ **双引擎协作**: Qwen-VL（视觉识别）+ DeepSeek（专业推理）
- ✅ **规范RAG检索**: 自动匹配相关建筑规范条款
- ✅ **结构化输出**: JSON（机器可读）+ Markdown（人可读）
- ✅ **知识库管理**: 项目级索引，历史审查记录可追溯
- ✅ **命令行工具**: 8个核心命令，支持单图和批量审查

### 架构定位

```
AKO_image_analyzer (眼睛) → 通用图像理解
AKO_drawing_inspector (审图员) → 专业图纸审查 ← 当前项目
AKO_architect (大脑) → 设计方案生成（未来）
```

---

## 🚀 快速开始

### 1. 环境准备

**Python版本**: 3.8+

```bash
# 克隆或下载项目
cd E:\AKO_drawing_inspector

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置API密钥

编辑 `config/settings.yaml`，填入您的API密钥：

```yaml
api:
  visual:
    key: "sk-your-aliyun-key"  # 阿里云百炼密钥
  analysis:
    key: "sk-your-deepseek-key"  # DeepSeek密钥
```

**已配置密钥**：本项目已预配置测试密钥，可直接使用。

### 3. 运行示例

```bash
# 单图审查
python cli.py inspect test_drawings/example.jpg --project 某办公楼 --type 平面

# 批量审查
python cli.py batch ./项目图纸/ --project 某办公楼

# 规范查询
python cli.py code "疏散距离"

# 查看项目报告
python cli.py report 某办公楼

# 知识检索
python cli.py search "8.4m柱网 办公"

# 统计概览
python cli.py stats
```

---

## 📁 项目结构

```
E:/AKO_drawing_inspector/
│
├── config/
│   └── settings.yaml                  # 配置文件
│
├── core/
│   ├── __init__.py
│   ├── preprocessor.py                # 预处理引擎
│   ├── visual_engine.py               # 视觉引擎（Qwen-VL）
│   ├── analysis_engine.py             # 分析引擎（DeepSeek）
│   ├── rag_engine.py                  # 规范RAG引擎
│   ├── report_generator.py            # 报告生成器
│   └── knowledge_base.py              # 知识库管理器
│
├── cli/
│   └── cli.py                         # CLI命令行入口
│
├── prompts/
│   ├── visual_v1.txt                  # 视觉引擎Prompt
│   └── analysis_v1.txt                # 分析引擎Prompt
│
├── knowledge_base/
│   ├── projects/                      # 项目数据
│   ├── codes/                         # 规范文本
│   └── vectors/                       # 向量索引
│
├── test_drawings/                     # 测试图纸
├── logs/                              # 日志文件
├── temp/                              # 临时文件
│
└── README.md
```

---

## 🔧 核心模块说明

### 1. 预处理引擎 (Preprocessor)

**职责**: 任意格式 → 统一PNG（长边2048px）

**支持格式**:
- 图像: JPG, PNG（直接调整分辨率）
- PDF: 使用pdf2image或PyMuPDF转换
- CAD: DXF使用ezdxf渲染（DWG需ODA File Converter）
- SKP: 待实现（需要SketchUp SDK）

### 2. 视觉引擎 (VisualEngine)

**API**: 阿里云百炼 `qwen-vl-max`

**功能**:
- 图纸类型判断（平面/立面/剖面/总图）
- 建筑元素识别（轴网、柱、墙、门窗、楼梯）
- 尺寸OCR提取（开间、进深、柱网跨度）
- 空间关系描述（房间邻接、流线走向）

**输出**: VisualLayer JSON结构

### 3. 分析引擎 (AnalysisEngine)

**API**: DeepSeek `deepseek-chat` (temperature=0.3)

**功能**:
- 交通流线分析（疏散距离、袋形走道）
- 功能布局分析（动静分区、面积合规）
- 尺寸合规分析（柱网经济性、模数协调）
- 结构形式推断（框架/框剪/剪力墙）
- 规范合规检查（引用GB规范条款）

**输出**: AnalysisLayer + Conclusion JSON结构

### 4. 规范RAG引擎 (CodeRAG)

**职责**: 建筑规范向量检索

**初始规范库**:
- 《民用建筑设计统一标准》GB 50352-2019
- 《建筑设计防火规范》GB 50016-2022
- 《办公建筑设计标准》JGJ/T 67-2019
- 《中小学校设计规范》GB 50099-2011

**当前状态**: 关键词搜索（向量化待实现）

### 5. 报告生成器 (ReportGenerator)

**输出格式**:
- **JSON**: 完整结构化数据，供BIM/其他系统调用
- **Markdown**: 人可读报告，含表格、结论、建议

### 6. 知识库管理器 (KnowledgeBase)

**功能**:
- 项目级索引组织（按项目-楼层-专业）
- 审图记录保存与检索
- 数据统计（总量、类型分布）
- 多图关联（平面+立面+剖面）

---

## 💰 成本估算

```
Step 1: 预处理 → PNG（本地，无API成本）
Step 2: Qwen-VL → 图纸结构化描述（约0.5-2元/张）
Step 3: RAG检索 → 相关规范条款（本地/低成本）
Step 4: DeepSeek → 专业分析结论（约0.1-0.3元/张）
Step 5: 报告生成 → JSON + Markdown（本地）

单次审图总成本：约0.6-2.3元/张
```

---

## 📊 输出示例

### JSON输出结构

```json
{
  "id": "AKO_20260608_001",
  "timestamp": "2026-06-08T07:22:00",
  "project_name": "某办公楼",
  "file_info": {
    "original_path": "office_floor2.dwg",
    "converted_path": "office_floor2.png",
    "format": "DWG",
    "drawing_name": "二层平面图"
  },
  "visual_layer": { /* VisualLayer对象 */ },
  "analysis_layer": { /* AnalysisLayer对象 */ },
  "conclusion": { /* Conclusion对象 */ },
  "tags": ["办公建筑", "框架结构", "8.4m柱网"],
  "summary": "某办公建筑二层标准层平面图...",
  "kb_path": "knowledge_base/projects/某办公楼/floor2.json"
}
```

### Markdown报告预览

```markdown
# 建筑图纸审查报告

**项目名称**: 某办公楼
**审查时间**: 2026-06-08T07:22:00
**图纸文件**: office_floor2.dwg

---

## 一、图纸基本信息
- **图纸类型**: 平面图
- **建筑类型**: 办公建筑
- **楼层**: 标准层
- **总尺寸**: 42.0m × 18.0m
- **估算面积**: 756㎡

## 二、柱网结构
- **柱网形式**: 矩形柱网
- **开间数**: 5×3
- **横向跨度**: 8.4m, 8.4m, 8.4m, 8.4m, 8.4m
- **纵向跨度**: 6.0m, 6.0m, 6.0m

## 三、交通流线分析
**评分**: 中等

**优点**:
- 内走廊2.4m宽满足最小净宽要求
- 疏散楼梯位于两端，服务半径合理

**问题**:
- 东西向单内廊导致采光不足
- 走廊为袋形走道，最远房间距楼梯约35m

...
```

---

## 🛠️ 开发指南

### 添加新规范

将规范文本保存为 `.txt` 文件到 `knowledge_base/codes/` 目录：

```bash
# 示例：添加GB 50352-2019
echo "规范内容..." > knowledge_base/codes/GB_50352_2019.txt
```

### 扩展CAD支持

修改 `core/preprocessor.py` 中的 `_process_cad()` 方法，集成新的CAD引擎。

### 自定义Prompt

编辑 `prompts/visual_v1.txt` 或 `prompts/analysis_v1.txt`，调整AI的分析和输出格式。

---

## ⚠️ 注意事项

1. **API密钥安全**: 请勿将包含真实密钥的配置文件提交到公开仓库
2. **CAD格式限制**: DWG需要安装ODA File Converter，DXF可直接处理
3. **图像质量**: 建议使用清晰、高分辨率的图纸扫描件
4. **网络要求**: 需要访问阿里云和DeepSeek API
5. **成本监控**: 批量处理时注意API调用成本

---

## 📝 待办事项

- [ ] 实现真正的向量检索（FAISS/Milvus）
- [ ] 集成ODA File Converter处理DWG
- [ ] 集成SketchUp SDK处理SKP
- [ ] WebUI界面（v1.1.0计划）
- [ ] Excel/CSV导出功能（v1.2.0计划）
- [ ] 多模型切换支持（v1.3.0计划）

---

## 📄 许可证

本项目由贵州阿格建筑科技有限公司开发。

**AKObuild | 用创造和爱确认自己还在生长**

---

## 📞 联系方式

- 作者: 杨贵清 + 阿K
- 公司: 贵州阿格建筑科技有限公司
- 版本: v1.0.0
- 日期: 2026-06-08
