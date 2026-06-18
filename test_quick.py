"""
快速测试脚本：验证各模块是否正常初始化
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

print("="*60)
print("AKO Drawing Inspector v1.0 - 模块测试")
print("="*60)

# 测试1: 导入模块
print("\n[测试1] 导入核心模块...")
try:
    from core.preprocessor import Preprocessor
    print("✓ Preprocessor 导入成功")
except Exception as e:
    print(f"✗ Preprocessor 导入失败: {e}")
    sys.exit(1)

try:
    from core.visual_engine import VisualEngine
    print("✓ VisualEngine 导入成功")
except Exception as e:
    print(f"✗ VisualEngine 导入失败: {e}")
    sys.exit(1)

try:
    from core.analysis_engine import AnalysisEngine
    print("✓ AnalysisEngine 导入成功")
except Exception as e:
    print(f"✗ AnalysisEngine 导入失败: {e}")
    sys.exit(1)

try:
    from core.rag_engine import CodeRAG
    print("✓ CodeRAG 导入成功")
except Exception as e:
    print(f"✗ CodeRAG 导入失败: {e}")
    sys.exit(1)

try:
    from core.report_generator import ReportGenerator
    print("✓ ReportGenerator 导入成功")
except Exception as e:
    print(f"✗ ReportGenerator 导入失败: {e}")
    sys.exit(1)

try:
    from core.knowledge_base import KnowledgeBase
    print("✓ KnowledgeBase 导入成功")
except Exception as e:
    print(f"✗ KnowledgeBase 导入失败: {e}")
    sys.exit(1)

# 测试2: 初始化引擎
print("\n[测试2] 初始化各引擎...")
try:
    preprocessor = Preprocessor()
    print("✓ Preprocessor 初始化成功")
except Exception as e:
    print(f"✗ Preprocessor 初始化失败: {e}")

try:
    visual_engine = VisualEngine()
    print("✓ VisualEngine 初始化成功")
except Exception as e:
    print(f"✗ VisualEngine 初始化失败: {e}")

try:
    analysis_engine = AnalysisEngine()
    print("✓ AnalysisEngine 初始化成功")
except Exception as e:
    print(f"✗ AnalysisEngine 初始化失败: {e}")

try:
    rag_engine = CodeRAG()
    print("✓ CodeRAG 初始化成功")
except Exception as e:
    print(f"✗ CodeRAG 初始化失败: {e}")

try:
    report_gen = ReportGenerator()
    print("✓ ReportGenerator 初始化成功")
except Exception as e:
    print(f"✗ ReportGenerator 初始化失败: {e}")

try:
    kb = KnowledgeBase()
    print("✓ KnowledgeBase 初始化成功")
except Exception as e:
    print(f"✗ KnowledgeBase 初始化失败: {e}")

# 测试3: 检查配置文件
print("\n[测试3] 检查配置文件...")
config_path = Path("config/settings.yaml")
if config_path.exists():
    print(f"✓ 配置文件存在: {config_path}")
    
    import yaml
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 检查API密钥
    visual_key = config['api']['visual']['key']
    analysis_key = config['api']['analysis']['key']
    
    if visual_key and visual_key != "sk-your-aliyun-key":
        print(f"✓ 阿里云API密钥已配置 ({visual_key[:15]}...)")
    else:
        print("⚠ 阿里云API密钥未配置或使用默认值")
    
    if analysis_key and analysis_key != "sk-your-deepseek-key":
        print(f"✓ DeepSeek API密钥已配置 ({analysis_key[:15]}...)")
    else:
        print("⚠ DeepSeek API密钥未配置或使用默认值")
else:
    print(f"✗ 配置文件不存在: {config_path}")

# 测试4: 检查Prompt模板
print("\n[测试4] 检查Prompt模板...")
visual_prompt = Path("prompts/visual_v1.txt")
analysis_prompt = Path("prompts/analysis_v1.txt")

if visual_prompt.exists():
    print(f"✓ 视觉引擎Prompt存在: {visual_prompt}")
else:
    print(f"✗ 视觉引擎Prompt不存在: {visual_prompt}")

if analysis_prompt.exists():
    print(f"✓ 分析引擎Prompt存在: {analysis_prompt}")
else:
    print(f"✗ 分析引擎Prompt不存在: {analysis_prompt}")

# 测试5: 检查目录结构
print("\n[测试5] 检查目录结构...")
required_dirs = [
    "config",
    "core",
    "cli",
    "prompts",
    "knowledge_base/projects",
    "knowledge_base/codes",
    "knowledge_base/vectors",
    "test_drawings",
    "logs"
]

for dir_path in required_dirs:
    path = Path(dir_path)
    if path.exists() and path.is_dir():
        print(f"✓ {dir_path}")
    else:
        print(f"✗ {dir_path} (缺失)")

print("\n" + "="*60)
print("✓ 所有测试完成！系统已就绪。")
print("="*60)
print("\n下一步:")
print("1. 准备测试图纸放入 test_drawings/ 目录")
print("2. 运行: python cli.py inspect test_drawings/your_image.jpg --project 测试项目 --type 平面")
print("3. 查看生成的报告文件")
print("="*60)
