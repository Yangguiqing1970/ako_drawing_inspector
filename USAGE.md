# AKO Drawing Inspector 使用指南

## 📖 目录

1. [快速开始](#快速开始)
2. [命令详解](#命令详解)
3. [输出说明](#输出说明)
4. [常见问题](#常见问题)

---

## 快速开始

### 1. 准备测试图纸

将您的建筑图纸（JPG/PNG/PDF/DXF格式）放入 `test_drawings/` 目录。

**建议**：
- 图像清晰度：至少300dpi
- 分辨率：长边不超过4000px（系统会自动调整为2048px）
- 格式：优先使用PNG或高质量JPG

### 2. 运行单图审查

```bash
python cli.py inspect test_drawings/your_drawing.jpg --project 某办公楼 --type 平面
```

**参数说明**：
- `test_drawings/your_drawing.jpg`: 图纸文件路径
- `--project 某办公楼`: 项目名称（用于知识库索引）
- `--type 平面`: 图纸类型提示（可选，帮助AI更好识别）

### 3. 查看结果

审查完成后，会在项目根目录生成两个文件：
- `某办公楼_20260608_072200.json` - 结构化数据
- `某办公楼_20260608_072200.md` - 可读报告

同时，审图记录会保存到：
- `knowledge_base/projects/某办公楼/`

---

## 命令详解

### 1. inspect - 单图审查

**用法**：
```bash
python cli.py inspect <图纸文件> --project <项目名称> [--type <图纸类型>]
```

**示例**：
```bash
# 审查平面图
python cli.py inspect floor_plan.png --project 住宅A栋 --type 平面

# 审查立面图
python cli.py inspect elevation.jpg --project 住宅A栋 --type 立面

# 审查剖面图
python cli.py inspect section.pdf --project 商业综合体 --type 剖面
```

**输出**：
- JSON报告（机器可读）
- Markdown报告（人可读）
- 知识库记录

---

### 2. batch - 批量审查

**用法**：
```bash
python cli.py batch <图纸目录> --project <项目名称>
```

**示例**：
```bash
# 批量审查整个项目的图纸
python cli.py batch ./项目图纸/ --project 某办公楼
```

**说明**：
- 自动扫描目录下所有支持的图纸文件
- 逐个处理，显示进度
- 每个图纸生成独立的报告

---

### 3. code - 规范查询

**用法**：
```bash
python cli.py code "<查询关键词>"
```

**示例**：
```bash
# 查询疏散距离相关规范
python cli.py code "疏散距离"

# 查询走廊宽度要求
python cli.py code "走廊宽度"

# 查询办公面积标准
python cli.py code "办公面积"
```

**说明**：
- 当前版本使用关键词搜索
- 未来版本将支持向量语义检索

---

### 4. report - 项目报告

**用法**：
```bash
python cli.py report <项目名称>
```

**示例**：
```bash
python cli.py report 某办公楼
```

**输出**：
- 项目基本信息
- 审图统计（总数、类型分布、楼层分布）
- 标签列表
- 审图记录清单

---

### 5. search - 知识检索

**用法**：
```bash
python cli.py search "<关键词1,关键词2,...>" [--project <项目名称>] [--type <图纸类型>]
```

**示例**：
```bash
# 全局搜索
python cli.py search "8.4m柱网,办公"

# 在特定项目中搜索
python cli.py search "框架结构" --project 某办公楼

# 按图纸类型过滤
python cli.py search "内走廊" --type 平面
```

**说明**：
- 支持多关键词组合搜索
- 可限定项目范围
- 可按图纸类型过滤

---

### 6. stats - 统计概览

**用法**：
```bash
python cli.py stats
```

**输出**：
- 项目总数
- 每个项目的审图数量
- 类型分布统计

---

## 输出说明

### JSON报告结构

```json
{
  "id": "AKO_20260608_001",              // 唯一ID
  "timestamp": "2026-06-08T07:22:00",    // 时间戳
  "project_name": "某办公楼",             // 项目名称
  "file_info": {                          // 文件信息
    "original_path": "floor.dwg",
    "converted_path": "temp/floor.png",
    "format": "DWG",
    "drawing_name": "二层平面图"
  },
  "visual_layer": {                       // 视觉引擎输出
    "drawing_type": "平面图",
    "building_type": "办公建筑",
    "column_grid": {...},
    "spaces": [...],
    "circulation": {...}
  },
  "analysis_layer": {                     // 分析引擎输出
    "traffic_flow": {...},
    "function_layout": {...},
    "structure_inference": {...},
    "code_compliance": {...}
  },
  "conclusion": {                         // 综合结论
    "strengths": [...],                   // 优点
    "problems": [...],                    // 问题
    "suggestions": [...],                 // 建议
    "overall_assessment": "...",          // 总体评价
    "confidence": "高"                    // 置信度
  },
  "tags": ["办公建筑", "框架结构"],       // 标签
  "summary": "...",                       // 摘要
  "kb_path": "knowledge_base/..."         // 知识库路径
}
```

### Markdown报告预览

Markdown报告包含以下章节：

1. **图纸基本信息** - 类型、尺寸、面积
2. **柱网结构** - 跨度、开间数
3. **交通流线分析** - 评分、优点、问题
4. **功能布局分析** - 分区、尺度、朝向
5. **结构形式推断** - 结构体系、置信度
6. **规范合规检查** - 引用条款、状态
7. **综合结论** - 优点、问题、建议、总体评价

---

## 常见问题

### Q1: API调用失败怎么办？

**A**: 检查以下几点：
1. 网络连接是否正常
2. API密钥是否正确配置（`config/settings.yaml`）
3. API账户余额是否充足
4. 查看日志文件 `logs/inspector.log` 获取详细错误信息

### Q2: CAD文件（DWG）无法处理？

**A**: 当前版本支持DXF格式直接处理。DWG需要：
- 安装ODA File Converter
- 或在配置文件中设置 `cad_engine: "ezdxf"` 并转换为DXF格式

**临时方案**：将DWG导出为PNG/JPG后再审查。

### Q3: 如何提高识别准确率？

**A**: 
1. 使用高分辨率、清晰的图纸扫描件
2. 确保图纸标注清晰可读
3. 在命令中提供 `--type` 参数提示图纸类型
4. 对于复杂图纸，可以考虑分区域审查

### Q4: 如何添加新的建筑规范？

**A**: 
1. 将规范文本保存为 `.txt` 文件
2. 放入 `knowledge_base/codes/` 目录
3. 文件名格式：`GB_XXXX_YYYY.txt`

**示例**：
```bash
echo "规范内容..." > knowledge_base/codes/GB_50016_2022.txt
```

### Q5: 批量处理时如何控制成本？

**A**: 
1. 先用小样本测试，确认效果
2. 估算单次成本（约0.6-2.3元/张）
3. 分批处理，监控API用量
4. 考虑使用阿里云统一平台降低成本

### Q6: 如何自定义分析报告格式？

**A**: 
1. 修改 `core/report_generator.py` 中的 `_generate_markdown()` 方法
2. 调整Markdown模板结构
3. 添加或删除输出字段

### Q7: 审查结果不准确怎么办？

**A**: 
1. 检查图纸质量（清晰度、分辨率）
2. 尝试调整Prompt模板（`prompts/` 目录）
3. 对于特定建筑类型，可以定制专用Prompt
4. 联系开发团队优化模型

### Q8: 如何备份知识库？

**A**: 
直接复制整个 `knowledge_base/` 目录即可。

```bash
# Windows
xcopy /E /I knowledge_base knowledge_base_backup

# Linux/Mac
cp -r knowledge_base knowledge_base_backup
```

---

## 💡 最佳实践

### 1. 项目管理建议

- 为每个实际项目创建独立的项目名称
- 使用一致的命名规范（如：`某办公楼_平面_2F`）
- 定期使用 `stats` 命令查看项目进展

### 2. 图纸准备技巧

- 优先使用矢量导出的PNG（而非截图）
- 关闭不必要的图层，突出关键信息
- 对于大型图纸，可以裁剪为多个区域分别审查

### 3. 结果验证流程

1. AI生成初步审查意见
2. 人工复核关键结论
3. 标注不确定的项目（标记为[待核实]）
4. 结合其他专业意见综合判断

### 4. 成本控制策略

- 先用低分辨率图像快速筛查
- 对重点图纸使用高分辨率精细审查
- 批量处理前进行成本预估
- 定期查看API用量统计

---

## 📞 技术支持

如遇问题，请查看：
1. 日志文件：`logs/inspector.log`
2. README文档
3. 架构白皮书：`AKO_drawing_inspector_v1.0_架构白皮书.md`

---

**AKObuild | 用创造和爱确认自己还在生长**
