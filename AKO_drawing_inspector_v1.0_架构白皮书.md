# AKO_drawing_inspector v1.0 架构白皮书

**版本**: v1.0.0
**日期**: 2026-06-08
**作者**: 杨贵清 + 阿K
**架构定位**: 建筑平立面图纸专业审查 Agent 基础实现
**关联产品**: AKO_image_analyzer v1.0（通用图像分析）

---

## 一、拓扑定位：图纸审图员

| 层级 | 职责 | 载体 | 核心原则 |
|------|------|------|---------|
| **预处理层** | 格式转换：CAD/SKP/PDF → 统一PNG | 本地引擎 | 任意格式进，标准图像出 |
| **视觉引擎层** | 图纸理解：元素识别、尺寸提取、空间描述 | Qwen-VL API | 所有图纸专业判断在此完成 |
| **分析引擎层** | 专业审查：流线、功能、结构、规范 | DeepSeek API | 从描述到结论的推理 |
| **知识库层** | 规范检索、历史记录、项目索引 | 本地+向量库 | 审查有据，经验可复用 |
| **输出层** | 审图报告：JSON + Markdown | 格式化引擎 | 机器可读，人可审 |

**与AKO_image_analyzer关系**：
- image_analyzer 是"眼睛"——通用图像理解（效果图、现场照片、材料）
- drawing_inspector 是"审图员"——建筑图纸专业审查（平面、立面、剖面）
- 两者独立运行，可共存于AKO体系

---

## 二、核心流程：双引擎顺序工作流

```
用户上传图纸（CAD/SKP/PDF/JPG/PNG）
    ↓
【预处理引擎】格式统一转换 → 高清PNG（2048px）
    ↓
【视觉引擎】Qwen-VL API（阿里云百炼）
    ├─ 图纸类型判断（平面/立面/剖面/总图）
    ├─ 建筑元素识别（轴网、柱、墙、门窗、楼梯、标注）
    ├─ 尺寸OCR提取（开间、进深、柱网跨度、走廊宽度）
    └─ 空间关系描述（房间邻接、流线走向、结构暗示）
    ↓
【分析引擎】DeepSeek API（推理层）
    ├─ 输入：视觉引擎结构化描述 + 规范RAG检索结果
    ├─ 分析：交通流线 / 功能布局 / 尺寸合规 / 结构推断 / 规范引用
    └─ 输出：专业结论（优点/问题/建议）
    ↓
【报告生成】JSON（机器可读）+ Markdown（人可读）
    ↓
知识入库（建筑项目索引）
```

**工作流特点**：
- 线性顺序执行，无并行节点
- 各模块间通过结构化数据传递
- 无条件分支，异常时降级输出

---

## 三、支持格式与预处理

| 格式 | 处理方式 | 工具/库 |
|-----|---------|---------|
| **JPG/PNG** | 分辨率调整（长边2048px） | Pillow |
| **PDF** | 逐页转PNG，300dpi | pdf2image / PyMuPDF |
| **DWG/DXF** | 矢量化渲染为PNG | ODA File Converter / ezdxf + matplotlib |
| **SKP** | 导出2D俯视图/立面图PNG | SketchUp SDK / Ruby API |

**预处理要点**：
- CAD图纸：导出两张——关闭标注层（看结构）+ 开启标注层（看尺寸）
- SketchUp：设置平行投影、标准视角、关闭阴影
- PDF：识别图纸类型，分离平立剖面
- 统一分辨率：长边2048px，保证识别精度且控制token数

---

## 四、v1.0.0 核心模块

### 4.1 预处理引擎（Preprocessor）

**职责**：任意格式 → 统一PNG
**核心功能**：
- 文件格式识别与分类
- CAD/SKP/PDF本地转换
- 图像压缩与分辨率标准化（max 2048px）
- 多图层分离（结构层/标注层）
- 异常处理：转换失败时降级为原始图像或报错

**架构角色**：格式转换器。将任意图纸格式转为API可识别图像。

### 4.2 视觉引擎（VisualEngine）

**职责**：图纸 → 结构化建筑描述
**API**：阿里云百炼 `qwen-vl-max`
**核心功能**：
- 图纸类型判断：平面/立面/剖面/总图
- 建筑元素识别：轴网、柱、墙、门窗、楼梯、电梯
- 尺寸OCR：开间、进深、柱网跨度、走廊宽度
- 空间拓扑：房间邻接关系、流线走向
- 结构暗示：柱截面、墙厚、梁高暗示

**架构角色**：图纸阅读器。将视觉信息转为结构化数据。

**Prompt模板**：见第七章

### 4.3 分析引擎（AnalysisEngine）

**职责**：结构化描述 → 专业审查结论
**API**：DeepSeek `deepseek-chat`（temperature=0.3）
**核心功能**：
- **交通流线分析**：水平/垂直交通组织、疏散距离、袋形走道、流线交叉
- **功能布局分析**：动静分区、公私分区、面积合规、朝向采光
- **尺寸合规分析**：柱网经济性、房间尺度合理性、模数协调
- **结构形式推断**：根据柱网跨度判断框架/框剪/剪力墙/砖混
- **规范合规检查**：引用GB 50352、GB 50016等具体条款

**架构角色**：审图推理器。从描述推导专业结论。

**Prompt模板**：见第七章

### 4.4 规范RAG引擎（CodeRAG）

**职责**：建筑规范向量检索
**核心功能**：
- 规范文本切分（按章节/条款）
- 向量化存储（阿里云text-embedding-v2）
- 语义检索：根据图纸类型自动匹配相关规范
- 检索结果注入分析引擎Prompt

**初始规范库**：
- 《民用建筑设计统一标准》GB 50352-2019
- 《建筑设计防火规范》GB 50016-2022
- 《办公建筑设计标准》JGJ/T 67-2019
- 《中小学校设计规范》GB 50099-2011
- 《医院建筑设计规范》JGJ 49-1988

**架构角色**：规范助手。为审查提供依据。

### 4.5 报告生成器（ReportGenerator）

**职责**：双格式输出
- **JSON**：机器可读，供BIM/其他系统调用
- **Markdown**：人可读，含表格、结论、建议

**架构角色**：格式化输出。统一报告标准。

### 4.6 知识库管理器（KnowledgeBase）

**职责**：建筑项目索引管理
**核心功能**：
- 项目级索引组织（按项目-楼层-专业）
- 分析记录追加与更新
- 文本摘要生成（基于analysis字段）
- 关键词检索（基于tags和summary）
- 多图关联（平面+立面+剖面）
- 数据统计（总量、类型分布、项目分布）

**架构角色**：记忆管理员。管理所有审查记录。

---

## 五、双模型协作机制

### 5.1 为什么需要两个模型？

| 能力 | Qwen-VL | DeepSeek | 分工理由 |
|------|---------|----------|---------|
| 图纸视觉理解 | ⭐⭐⭐⭐⭐ | ⭐ | VL专精多模态，识图准 |
| 建筑规范知识 | ⭐⭐ | ⭐⭐⭐⭐⭐ | DeepSeek逻辑推理强 |
| 空间关系推理 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 需从描述推导结论 |
| 中文建筑术语 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 两者均优 |
| 成本 | 较高 | 极低 | 视觉贵、推理便宜 |

### 5.2 协作流程与成本

```
Step 1: 预处理 → PNG（本地，无API成本）
Step 2: Qwen-VL → 图纸结构化描述（约0.5-2元/张）
Step 3: RAG检索 → 相关规范条款（本地/低成本）
Step 4: DeepSeek → 专业分析结论（约0.1-0.3元/张）
Step 5: 报告生成 → JSON + Markdown（本地）

单次审图总成本：约0.6-2.3元/张
```

---

## 六、State 数据结构

### 6.1 VisualLayer（视觉引擎输出）

```json
{
  "drawing_type": "平面图",
  "building_type": "办公建筑",
  "floors": "标准层",
  "overall": {
    "width": "42.0m",
    "depth": "18.0m",
    "area_estimate": "756㎡"
  },
  "column_grid": {
    "spans_x": ["8.4m", "8.4m", "8.4m", "8.4m", "8.4m"],
    "spans_y": ["6.0m", "6.0m", "6.0m"],
    "pattern": "矩形柱网",
    "bay_count": "5×3"
  },
  "spaces": [
    {
      "name": "办公开间",
      "position": "南侧",
      "dimensions": "8.4m×6.0m",
      "area_estimate": "50.4㎡",
      "adjacent": ["走廊", "另一办公开间"],
      "orientation": "南"
    }
  ],
  "circulation": {
    "horizontal": [
      {"type": "内走廊", "width": "2.4m", "position": "中部", "direction": "东西向"}
    ],
    "vertical": [
      {"type": "楼梯", "id": "ST-1", "position": "东侧", "width": "2.7m"},
      {"type": "楼梯", "id": "ST-2", "position": "西侧", "width": "2.7m"}
    ],
    "entrances": [
      {"type": "主入口", "position": "南侧中部"}
    ]
  },
  "structure_hints": {
    "column_size": "500mm×500mm",
    "wall_thickness": "200mm",
    "beam_height_hint": "约600mm",
    "suggested_system": "框架结构"
  },
  "annotations": ["42.000", "8.400", "6.000", "2.400", "3.600"],
  "confidence": "高"
}
```

### 6.2 AnalysisLayer（分析引擎输出）

```json
{
  "traffic_flow": {
    "score": "中等",
    "findings": [
      "内走廊2.4m宽满足最小净宽要求",
      "疏散楼梯位于两端，服务半径合理"
    ],
    "issues": [
      "东西向单内廊导致采光不足",
      "走廊为袋形走道，最远房间距楼梯约35m"
    ],
    "evacuation_distance": "约35m"
  },
  "function_layout": {
    "score": "良好",
    "findings": [
      "动静分区明确，办公区与交通核分离",
      "主要办公房间朝南，采光良好"
    ],
    "issues": [
      "卫生间距主入口较远，使用不便",
      "未设无障碍卫生间"
    ]
  },
  "dimension_compliance": {
    "score": "优秀",
    "findings": [
      "8.4m×6.0m柱网经济合理，符合3M模数",
      "办公开间50.4㎡满足JGJ/T 67要求"
    ],
    "issues": []
  },
  "structure_inference": {
    "system": "钢筋混凝土框架结构",
    "confidence": "高",
    "rationale": "8.4m×6.0m柱网，柱截面500×500，符合框架结构典型特征。未现剪力墙暗示。"
  },
  "code_compliance": {
    "references": [
      "GB 50016-2022 第5.5.17条：疏散距离",
      "GB 50352-2019 第6.3.2条：走廊宽度",
      "JGJ/T 67-2019 第4.2.3条：办公面积标准"
    ],
    "status": "基本合规",
    "uncertain_items": ["防火分区划分需结合总面积确认"]
  }
}
```

### 6.3 Conclusion（最终结论）

```json
{
  "strengths": [
    "柱网规整（8.4m×6.0m），便于施工和后期改造",
    "功能分区清晰，办公区与交通核分离",
    "主要功能房间朝南，采光条件良好"
  ],
  "problems": [
    "单内廊设计导致走廊采光不足，能耗增加",
    "卫生间位置偏远，使用效率低",
    "未设置无障碍设施，不符合无障碍规范要求"
  ],
  "suggestions": [
    "建议走廊中部增设天窗或高窗，改善自然采光",
    "考虑将卫生间移至交通核附近，缩短服务半径",
    "增设无障碍卫生间和无障碍坡道",
    "如条件允许，考虑中庭或边廊设计，提升空间品质"
  ],
  "overall_assessment": "该办公建筑标准层平面布局基本合理，柱网经济，功能分区清晰。主要问题集中在交通空间品质和无障碍设计方面，建议优化。",
  "confidence": "高"
}
```

### 6.4 InspectionResult（完整审图记录）

```json
{
  "id": "AKO_20260608_001",
  "timestamp": "2026-06-08T07:22:00",
  "project_name": "某办公楼",
  "file_info": {
    "original_path": "office_floor2.dwg",
    "converted_path": "office_floor2.png",
    "format": "DWG",
    "scale": "1:100",
    "drawing_name": "二层平面图"
  },
  "visual_layer": { /* VisualLayer对象 */ },
  "analysis_layer": { /* AnalysisLayer对象 */ },
  "conclusion": { /* Conclusion对象 */ },
  "tags": ["办公建筑", "框架结构", "8.4m柱网", "内走廊", "标准层"],
  "summary": "某办公建筑二层标准层平面图，8.4m×6.0m框架柱网，内走廊组织，功能分区清晰，存在采光和无障碍问题。",
  "kb_path": "knowledge_base/projects/某办公楼/floor2.json"
}
```

---

## 七、Prompt设计

### 7.1 视觉引擎Prompt（Qwen-VL）

```
你是一位建筑图纸识别专家，具有20年施工图审查经验。

请分析以下建筑图纸，严格按JSON格式输出，不要任何解释文字。

分析步骤：
1. 判断图纸类型：平面图 / 立面图 / 剖面图 / 总平面图
2. 若是平面图：
   - 提取所有轴号、柱网尺寸、房间名称
   - 描述交通组织：走廊位置、宽度、楼梯/电梯位置
   - 估算各房间面积（长×宽）
   - 识别结构构件：柱截面、墙厚、梁高暗示
3. 若是立面图：
   - 描述层数、层高暗示、开窗形式、材料、比例
   - 识别立面构件：雨棚、阳台、幕墙分格
4. 若是剖面图：
   - 描述层高、结构层关系、空间高度变化

只输出JSON，无其他文字。JSON字段：
{
  "drawing_type": "平面图",
  "building_type": "办公/住宅/商业/教育/医疗/工业/其他",
  "floors": "标准层/首层/顶层/其他",
  "overall": {
    "width": "总宽度（m）",
    "depth": "总进深（m）",
    "area_estimate": "估算面积（㎡）"
  },
  "column_grid": {
    "spans_x": ["横向跨度1", "横向跨度2"],
    "spans_y": ["纵向跨度1", "纵向跨度2"],
    "pattern": "柱网形式",
    "bay_count": "开间数×进深数"
  },
  "spaces": [
    {
      "name": "房间名称",
      "position": "方位",
      "dimensions": "长×宽",
      "area_estimate": "估算面积",
      "adjacent": ["相邻房间1", "相邻房间2"],
      "orientation": "朝向"
    }
  ],
  "circulation": {
    "horizontal": [
      {"type": "走廊", "width": "宽度", "position": "位置", "direction": "走向"}
    ],
    "vertical": [
      {"type": "楼梯/电梯", "id": "编号", "position": "位置", "width": "宽度"}
    ],
    "entrances": [
      {"type": "主入口/次入口", "position": "位置"}
    ]
  },
  "structure_hints": {
    "column_size": "柱截面",
    "wall_thickness": "墙厚",
    "beam_height_hint": "梁高暗示",
    "suggested_system": "推断结构体系"
  },
  "annotations": ["所有可见尺寸标注"],
  "confidence": "高/中/低"
}
```

### 7.2 分析引擎Prompt（DeepSeek）

```
你是一位国家一级注册建筑师，具有30年施工图审查经验。

基于以下图纸信息进行专业审查：

【图纸信息】
{visual_layer_json}

【相关规范条款】
{rag_retrieved_codes}

请严格按以下维度分析，并引用具体规范条款：

1. 交通流线分析
   - 水平交通：走廊宽度、走向、是否贯通
   - 垂直交通：楼梯/电梯位置、数量、服务半径
   - 疏散分析：疏散距离、袋形走道、出口数量
   - 流线交叉：公私流线、洁污流线是否分离

2. 功能布局分析
   - 功能分区：动静、公私、洁污分区
   - 房间尺度：开间、进深、面积是否符合该类建筑标准
   - 朝向采光：主要功能房间朝向判断
   - 无障碍：是否考虑无障碍设计

3. 结构形式推断
   - 根据柱网跨度判断结构体系
   - 评价柱网经济性和模数协调性
   - 判断结构合理性

4. 规范合规检查
   - 引用GB 50016、GB 50352等具体条款
   - 标注[待核实]若不确定
   - 标注[推测]若基于间接信息

输出JSON格式：
{
  "traffic_flow": {"score": "优秀/良好/中等/较差", "findings": [...], "issues": [...]},
  "function_layout": {"score": "...", "findings": [...], "issues": [...]},
  "dimension_compliance": {"score": "...", "findings": [...], "issues": [...]},
  "structure_inference": {"system": "...", "confidence": "...", "rationale": "..."},
  "code_compliance": {"references": [...], "status": "合规/基本合规/存在问题", "uncertain_items": [...]},
  "conclusion": {
    "strengths": [...],
    "problems": [...],
    "suggestions": [...],
    "overall_assessment": "...",
    "confidence": "..."
  }
}
```

---

## 八、文件夹结构

```
E:/AKO_drawing_inspector/
│
├── config/
│   └── settings.yaml                  # 双API配置 + 预处理配置
│
├── core/
│   ├── __init__.py
│   ├── preprocessor.py              # 预处理引擎：格式转换
│   ├── visual_engine.py              # 视觉引擎：Qwen-VL调用
│   ├── analysis_engine.py            # 分析引擎：DeepSeek调用
│   ├── rag_engine.py                 # 规范RAG：向量检索
│   ├── report_generator.py           # 报告生成：JSON+Markdown
│   └── knowledge_base.py             # 知识库：项目级索引
│
├── cli/
│   └── cli.py                         # 命令行入口
│
├── prompts/
│   ├── visual_v1.txt                  # 视觉引擎Prompt
│   └── analysis_v1.txt                # 分析引擎Prompt
│
├── knowledge_base/
│   ├── projects/                      # 按项目组织
│   │   └── {project_name}/
│   │       ├── metadata.json
│   │       └── *.json
│   ├── codes/                         # 规范原文
│   │   ├── GB_50352_2019.txt
│   │   ├── GB_50016_2022.txt
│   │   ├── JGJ_T_67_2019.txt
│   │   └── GB_50099_2011.txt
│   └── vectors/                       # 向量索引
│       └── code_embeddings.index
│
├── test_drawings/                     # 测试图纸
│   └── .gitkeep
│
├── logs/
│   └── .gitkeep
│
└── README.md
```

---

## 九、配置说明（settings.yaml）

```yaml
api:
  # 视觉层：阿里云百炼
  visual:
    key: "sk-xxxxxxxx"
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
    model: "qwen-vl-max"              # 最强视觉模型
    timeout: 45
    max_retries: 3

  # 分析层：DeepSeek
  analysis:
    key: "sk-xxxxxxxx"
    base_url: "https://api.deepseek.com/v1"
    model: "deepseek-chat"
    temperature: 0.3                  # 降低幻觉
    timeout: 30

  # 备选：统一阿里云（若需单一平台）
  # analysis:
  #   key: "sk-xxxxxxxx"
  #   base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
  #   model: "qwen-max"

paths:
  root: "E:\AKO_drawing_inspector"
  knowledge_base: "E:\AKO_drawing_inspector\knowledge_base"
  codes: "E:\AKO_drawing_inspector\knowledge_base\codes"
  vectors: "E:\AKO_drawing_inspector\knowledge_base\vectors"
  test_drawings: "E:\AKO_drawing_inspector\test_drawings"
  logs: "E:\AKO_drawing_inspector\logs"

preprocessor:
  max_resolution: 2048                # 长边最大像素
  dpi: 300                            # PDF转换分辨率
  cad_engine: "oda"                   # oda / autocad / ezdxf
  skp_engine: "sdk"                   # sdk / ruby
  output_layers: ["structure", "annotation"]  # CAD导出图层

rag:
  enabled: true
  embedding_model: "text-embedding-v2"  # 阿里云
  embedding_dim: 1536
  top_k: 3                            # 检索返回条数
  chunk_size: 512                     # 文本切分长度
  chunk_overlap: 128

output:
  format: ["json", "markdown"]         # 双格式输出
  language: "zh"
  include_raw_visual: false           # 是否包含原始视觉输出

logging:
  level: "INFO"
  file: "E:\AKO_drawing_inspector\logs\inspector.log"
```

---

## 十、CLI命令设计

| 命令 | 用法 | 说明 |
|------|------|------|
| **单图审查** | `python cli.py inspect 图.dwg --project 某办公楼 --type 平面` | 单张图纸完整审查 |
| **批量审查** | `python cli.py batch ./项目图纸/ --project 某办公楼` | 整个项目批量处理 |
| **专项审查** | `python cli.py inspect 图.dwg --focus 交通` | 只审查交通流线 |
| **规范查询** | `python cli.py code "疏散距离"` | 查询相关规范条款 |
| **项目报告** | `python cli.py report 某办公楼` | 生成项目完整审查报告 |
| **图纸对比** | `python cli.py compare 平面A.jpg 平面B.jpg` | 两张图纸差异分析 |
| **知识检索** | `python cli.py search "8.4m柱网 办公"` | 检索历史审查记录 |
| **统计概览** | `python cli.py stats --project` | 项目审查统计 |

---

## 十一、版本演进路线

| 版本 | 目标 | 关键动作 | 状态 |
|------|------|---------|------|
| **v1.0.0** | **基础骨架** | **双引擎工作流，规范RAG，多格式支持，命令行交互** | **当前开发** |
| v1.1.0 | WebUI接入 | 简单Web界面，拖拽上传，结果可视化 | 未来规划 |
| v1.2.0 | 批量导出 | Excel/CSV导出，报告生成 | 未来规划 |
| v1.3.0 | 多模型切换 | 支持qwen-vl-max、qwen2.5-vl切换 | 未来规划 |
| v2.0.0 | 与architect集成 | 读取审查结果作为设计条件输入 | 远期目标 |

---

## 十二、开发检查清单

- [ ] settings.yaml配置正确，路径为Windows双反斜杠
- [ ] 预处理引擎：DWG→PNG（ODA/eZDXF）、SKP→PNG（SDK/Ruby）、PDF→PNG
- [ ] 视觉引擎：Qwen-VL-max调用，建筑专用Prompt，VisualLayer Schema解析
- [ ] 分析引擎：DeepSeek API调用，建筑推理Prompt，AnalysisLayer Schema解析
- [ ] RAG引擎：规范文本切分、向量化、检索、注入Prompt
- [ ] 报告生成：JSON（机器可读）+ Markdown（人可读）双格式
- [ ] 知识库：项目级索引，支持多图关联（平面+立面+剖面）
- [ ] CLI：inspect/batch/report/compare/search/stats命令
- [ ] 错误处理：CAD转换失败、API超时、RAG无结果等降级策略
- [ ] 日志记录：完整记录审查流程，便于排查
- [ ] 成本监控：单次审图成本估算，批量任务预算控制
- [ ] 代码注释：清晰，符合PEP8

---

## 十三、架构理念

**v1.0核心理念**：不做"万能识别"，而是**建筑图纸的专业审图员**——
- 看懂轴网、读懂尺寸
- 判断流线、评价功能
- 引用规范、给出结论

**与AKO体系关系**：
- `AKO_image_analyzer` = 眼睛（通用视觉）
- `AKO_drawing_inspector` = 审图员（专业图纸）
- `AKO_architect`（未来）= 大脑（设计方案）

三者形成闭环：看懂 → 审查 → 设计 → 生成 → 再看懂

---

AKObuild | 用创造和爱确认自己还在生长
贵州阿格建筑科技有限公司 | Guizhou AKO Architecture Technology Co., Ltd.
