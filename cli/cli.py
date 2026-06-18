"""
CLI命令行入口：建筑图纸审查系统
支持命令：inspect, batch, code, report, search, stats
"""

import sys
import os
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.preprocessor import Preprocessor
from core.visual_engine import VisualEngine
from core.analysis_engine import AnalysisEngine
from core.rag_engine import CodeRAG
from core.report_generator import ReportGenerator
from core.knowledge_base import KnowledgeBase

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/inspector.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def cmd_inspect(args):
    """单图审查命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 单图审查")
    print(f"{'='*60}\n")
    
    try:
        # 初始化各引擎
        print("[1/5] 初始化预处理引擎...")
        preprocessor = Preprocessor()
        
        print("[2/5] 初始化视觉引擎...")
        visual_engine = VisualEngine()
        
        print("[3/5] 初始化分析引擎...")
        analysis_engine = AnalysisEngine()
        
        print("[4/5] 初始化RAG引擎...")
        rag_engine = CodeRAG()
        
        print("[5/5] 初始化报告生成器...")
        report_gen = ReportGenerator()
        
        kb = KnowledgeBase()
        
        # Step 1: 预处理
        print(f"\n{'─'*60}")
        print(f"Step 1: 预处理 - {args.file}")
        print(f"{'─'*60}")
        converted_path, metadata = preprocessor.process(args.file)
        print(f"✓ 转换完成: {converted_path}")
        
        # Step 2: 视觉分析
        print(f"\n{'─'*60}")
        print("Step 2: 视觉引擎分析（Qwen-VL）")
        print(f"{'─'*60}")
        visual_data = visual_engine.analyze(converted_path)
        print(f"✓ 图纸类型: {visual_data.get('drawing_type', '未知')}")
        print(f"✓ 建筑类型: {visual_data.get('building_type', '未知')}")
        print(f"✓ 柱网: {visual_data.get('column_grid', {}).get('bay_count', '未知')}")
        
        # Step 3: RAG检索
        print(f"\n{'─'*60}")
        print("Step 3: 规范检索（RAG）")
        print(f"{'─'*60}")
        drawing_type = visual_data.get('drawing_type', '')
        rag_results = rag_engine.search(drawing_type, drawing_type)
        print(f"✓ 检索到 {len(rag_results)} 条相关规范")
        
        # Step 4: 专业分析
        print(f"\n{'─'*60}")
        print("Step 4: 分析引擎推理（DeepSeek）")
        print(f"{'─'*60}")
        analysis_data = analysis_engine.analyze(visual_data, rag_results)
        print(f"✓ 交通流线评分: {analysis_data.get('traffic_flow', {}).get('score', '未知')}")
        print(f"✓ 功能布局评分: {analysis_data.get('function_layout', {}).get('score', '未知')}")
        print(f"✓ 结构体系: {analysis_data.get('structure_inference', {}).get('system', '未知')}")
        
        # Step 5: 生成完整结果
        print(f"\n{'─'*60}")
        print("Step 5: 生成审图报告")
        print(f"{'─'*60}")
        
        inspection_result = {
            'id': f"AKO_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'timestamp': datetime.now().isoformat(),
            'project_name': args.project,
            'file_info': {
                'original_path': args.file,
                'converted_path': converted_path,
                'format': metadata.get('format', ''),
                'drawing_name': args.type or '未知'
            },
            'visual_layer': visual_data,
            'analysis_layer': analysis_data,
            'conclusion': analysis_data.get('conclusion', {}),
            'tags': [
                args.project,
                visual_data.get('building_type', ''),
                visual_data.get('column_grid', {}).get('pattern', ''),
                drawing_type
            ],
            'summary': kb.generate_summary({
                'project_name': args.project,
                'visual_layer': visual_data,
                'conclusion': analysis_data.get('conclusion', {})
            })
        }
        
        # 保存知识库
        kb.save_inspection(inspection_result, args.project, args.type)
        
        # 生成报告
        output_files = report_gen.generate(inspection_result)
        
        print(f"\n✓ JSON报告: {output_files.get('json', 'N/A')}")
        print(f"✓ Markdown报告: {output_files.get('markdown', 'N/A')}")
        
        # 显示结论摘要
        conclusion = inspection_result.get('conclusion', {})
        if conclusion:
            print(f"\n{'='*60}")
            print("审查结论摘要")
            print(f"{'='*60}")
            
            strengths = conclusion.get('strengths', [])
            if strengths:
                print(f"\n优点 ({len(strengths)}项):")
                for i, s in enumerate(strengths[:3], 1):
                    print(f"  {i}. {s}")
            
            problems = conclusion.get('problems', [])
            if problems:
                print(f"\n问题 ({len(problems)}项):")
                for i, p in enumerate(problems[:3], 1):
                    print(f"  {i}. {p}")
            
            suggestions = conclusion.get('suggestions', [])
            if suggestions:
                print(f"\n建议 ({len(suggestions)}项):")
                for i, sg in enumerate(suggestions[:3], 1):
                    print(f"  {i}. {sg}")
            
            assessment = conclusion.get('overall_assessment', '')
            if assessment:
                print(f"\n总体评价:")
                print(f"  {assessment}")
        
        print(f"\n{'='*60}")
        print("✓ 审查完成！")
        print(f"{'='*60}\n")
        
    except Exception as e:
        logger.error(f"审查失败: {str(e)}", exc_info=True)
        print(f"\n✗ 错误: {str(e)}")
        sys.exit(1)


def cmd_batch(args):
    """批量审查命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 批量审查")
    print(f"{'='*60}\n")
    
    input_dir = Path(args.directory)
    
    if not input_dir.exists():
        print(f"✗ 目录不存在: {input_dir}")
        sys.exit(1)
    
    # 获取所有图纸文件
    supported_ext = ['.jpg', '.jpeg', '.png', '.pdf', '.dwg', '.dxf']
    files = [f for f in input_dir.iterdir() if f.suffix.lower() in supported_ext]
    
    if not files:
        print(f"✗ 未找到支持的图纸文件")
        sys.exit(1)
    
    print(f"找到 {len(files)} 个图纸文件\n")
    
    # 逐个处理
    success_count = 0
    fail_count = 0
    
    for i, file_path in enumerate(files, 1):
        print(f"\n[{i}/{len(files)}] 处理: {file_path.name}")
        
        try:
            # 模拟inspect命令的参数
            class Args:
                def __init__(self):
                    self.file = str(file_path)
                    self.project = args.project
                    self.type = None
            
            cmd_inspect(Args())
            success_count += 1
            
        except Exception as e:
            print(f"✗ 处理失败: {str(e)}")
            fail_count += 1
    
    print(f"\n{'='*60}")
    print(f"批量审查完成")
    print(f"成功: {success_count}, 失败: {fail_count}")
    print(f"{'='*60}\n")


def cmd_code(args):
    """规范查询命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 规范查询")
    print(f"{'='*60}\n")
    
    rag_engine = CodeRAG()
    
    query = args.query
    print(f"查询: {query}\n")
    
    results = rag_engine.search(query)
    
    if not results:
        print("未找到相关规范条款")
    else:
        print(f"找到 {len(results)} 条相关规范:\n")
        for i, result in enumerate(results, 1):
            print(f"{i}. 【{result['source']}】")
            print(f"   {result['content'][:200]}...\n")


def cmd_report(args):
    """项目报告命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 项目报告")
    print(f"{'='*60}\n")
    
    kb = KnowledgeBase()
    project_name = args.project
    
    summary = kb.get_project_summary(project_name)
    
    if not summary:
        print(f"✗ 项目不存在: {project_name}")
        sys.exit(1)
    
    print(f"项目名称: {summary['project_name']}")
    print(f"创建时间: {summary['created_at']}")
    print(f"\n统计信息:")
    stats = summary['statistics']
    print(f"  总审图数: {stats['total']}")
    print(f"  按类型:")
    for dtype, count in stats['by_type'].items():
        print(f"    - {dtype}: {count}")
    print(f"  按楼层:")
    for floor, count in stats['by_floor'].items():
        print(f"    - {floor}: {count}")
    
    print(f"\n标签: {', '.join(summary.get('tags', []))}")
    
    print(f"\n审图记录:")
    for insp in summary['inspections']:
        print(f"  - {insp['filename']} ({insp['drawing_type']}, {insp['floors']})")


def cmd_search(args):
    """知识检索命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 知识检索")
    print(f"{'='*60}\n")
    
    kb = KnowledgeBase()
    
    keywords = args.keywords.split(',') if args.keywords else []
    project = args.project if hasattr(args, 'project') and args.project else None
    drawing_type = args.type if hasattr(args, 'type') and args.type else None
    
    results = kb.search_inspections(
        project_name=project,
        keywords=keywords,
        drawing_type=drawing_type
    )
    
    if not results:
        print("未找到匹配的审图记录")
    else:
        print(f"找到 {len(results)} 条记录:\n")
        for i, result in enumerate(results, 1):
            print(f"{i}. {result.get('project_name', '未知')}")
            print(f"   图纸: {result.get('file_info', {}).get('original_path', '')}")
            print(f"   类型: {result.get('visual_layer', {}).get('drawing_type', '')}")
            print(f"   时间: {result.get('timestamp', '')}")
            print()


def cmd_stats(args):
    """统计概览命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 统计概览")
    print(f"{'='*60}\n")
    
    kb = KnowledgeBase()
    
    projects = kb.list_projects()
    
    if not projects:
        print("暂无项目数据")
        return
    
    print(f"项目总数: {len(projects)}\n")
    
    for project_name in projects:
        summary = kb.get_project_summary(project_name)
        if summary:
            stats = summary['statistics']
            print(f"项目: {project_name}")
            print(f"  审图数: {stats['total']}")
            print(f"  类型分布: {stats['by_type']}")
            print()


def cmd_compare(args):
    """图纸对比命令"""
    print(f"\n{'='*60}")
    print("AKO Drawing Inspector v1.0 - 图纸对比")
    print(f"{'='*60}\n")
    
    print(f"对比图纸:")
    print(f"  图纸1: {args.file1}")
    print(f"  图纸2: {args.file2}")
    print()
    
    try:
        # 初始化引擎
        preprocessor = Preprocessor()
        visual_engine = VisualEngine()
        analysis_engine = AnalysisEngine()
        rag_engine = CodeRAG()
        report_gen = ReportGenerator()
        
        # 分别审查两张图纸
        print("[1/2] 审查第一张图纸...")
        converted1, _ = preprocessor.process(args.file1)
        visual1 = visual_engine.analyze(converted1)
        rag1 = rag_engine.search(visual1.get('drawing_type', ''))
        analysis1 = analysis_engine.analyze(visual1, rag1)
        
        print("[2/2] 审查第二张图纸...")
        converted2, _ = preprocessor.process(args.file2)
        visual2 = visual_engine.analyze(converted2)
        rag2 = rag_engine.search(visual2.get('drawing_type', ''))
        analysis2 = analysis_engine.analyze(visual2, rag2)
        
        # 比较差异
        print(f"\n{'─'*60}")
        print("对比结果")
        print(f"{'─'*60}")
        
        # 图纸类型比较
        print(f"\n图纸类型:")
        print(f"  图纸1: {visual1.get('drawing_type', '未知')}")
        print(f"  图纸2: {visual2.get('drawing_type', '未知')}")
        
        # 建筑类型比较
        print(f"\n建筑类型:")
        print(f"  图纸1: {visual1.get('building_type', '未知')}")
        print(f"  图纸2: {visual2.get('building_type', '未知')}")
        
        # 柱网比较
        grid1 = visual1.get('column_grid', {})
        grid2 = visual2.get('column_grid', {})
        print(f"\n柱网结构:")
        print(f"  图纸1: {grid1.get('bay_count', '未知')}, {grid1.get('pattern', '')}")
        print(f"  图纸2: {grid2.get('bay_count', '未知')}, {grid2.get('pattern', '')}")
        
        # 分析结论比较
        concl1 = analysis1.get('conclusion', {})
        concl2 = analysis2.get('conclusion', {})
        
        print(f"\n优点数量:")
        print(f"  图纸1: {len(concl1.get('strengths', []))}项")
        print(f"  图纸2: {len(concl2.get('strengths', []))}项")
        
        print(f"\n问题数量:")
        print(f"  图纸1: {len(concl1.get('problems', []))}项")
        print(f"  图纸2: {len(concl2.get('problems', []))}项")
        
        print(f"\n建议数量:")
        print(f"  图纸1: {len(concl1.get('suggestions', []))}项")
        print(f"  图纸2: {len(concl2.get('suggestions', []))}项")
        
        print(f"\n{'='*60}")
        print("✓ 对比完成！")
        print(f"{'='*60}\n")
        
    except Exception as e:
        logger.error(f"对比失败: {str(e)}", exc_info=True)
        print(f"\n✗ 错误: {str(e)}")
        sys.exit(1)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='AKO Drawing Inspector v1.0 - 建筑图纸专业审查系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python cli.py inspect 图纸.dwg --project 某办公楼 --type 平面
  python cli.py batch ./项目图纸/ --project 某办公楼
  python cli.py code "疏散距离"
  python cli.py report 某办公楼
  python cli.py search "8.4m柱网 办公"
  python cli.py stats
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='命令')
    
    # inspect命令
    inspect_parser = subparsers.add_parser('inspect', help='单图审查')
    inspect_parser.add_argument('file', help='图纸文件路径')
    inspect_parser.add_argument('--project', required=True, help='项目名称')
    inspect_parser.add_argument('--type', help='图纸类型（平面/立面/剖面）')
    inspect_parser.set_defaults(func=cmd_inspect)
    
    # batch命令
    batch_parser = subparsers.add_parser('batch', help='批量审查')
    batch_parser.add_argument('directory', help='图纸目录')
    batch_parser.add_argument('--project', required=True, help='项目名称')
    batch_parser.set_defaults(func=cmd_batch)
    
    # code命令
    code_parser = subparsers.add_parser('code', help='规范查询')
    code_parser.add_argument('query', help='查询关键词')
    code_parser.set_defaults(func=cmd_code)
    
    # report命令
    report_parser = subparsers.add_parser('report', help='项目报告')
    report_parser.add_argument('project', help='项目名称')
    report_parser.set_defaults(func=cmd_report)
    
    # search命令
    search_parser = subparsers.add_parser('search', help='知识检索')
    search_parser.add_argument('keywords', help='关键词（逗号分隔）')
    search_parser.add_argument('--project', help='项目名称（可选）')
    search_parser.add_argument('--type', help='图纸类型（可选）')
    search_parser.set_defaults(func=cmd_search)
    
    # stats命令
    stats_parser = subparsers.add_parser('stats', help='统计概览')
    stats_parser.set_defaults(func=cmd_stats)
    
    # compare命令
    compare_parser = subparsers.add_parser('compare', help='图纸对比')
    compare_parser.add_argument('file1', help='第一张图纸')
    compare_parser.add_argument('file2', help='第二张图纸')
    compare_parser.add_argument('--project', help='项目名称（可选）')
    compare_parser.set_defaults(func=cmd_compare)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        sys.exit(1)
    
    args.func(args)


if __name__ == '__main__':
    main()
