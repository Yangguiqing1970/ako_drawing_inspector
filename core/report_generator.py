"""
报告生成器：双格式输出模块
职责：JSON（机器可读）+ Markdown（人可读）
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict
from datetime import datetime
import yaml

logger = logging.getLogger(__name__)


class ReportGenerator:
    """审图报告生成器"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        """初始化报告生成器
        
        Args:
            config_path: 配置文件路径
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.output_formats = self.config['output']['format']
        self.language = self.config['output']['language']
        
        logger.info(f"ReportGenerator initialized with formats: {self.output_formats}")
    
    def generate(
        self,
        inspection_result: Dict,
        output_dir: str = None
    ) -> Dict[str, str]:
        """生成审图报告
        
        Args:
            inspection_result: 完整的审图结果（InspectionResult）
            output_dir: 输出目录（可选，默认使用项目根目录）
            
        Returns:
            Dict[str, str]: 生成的文件路径字典 {"json": path, "markdown": path}
        """
        if output_dir is None:
            output_dir = self.config['paths']['root']
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        project_name = inspection_result.get('project_name', 'unknown')
        base_filename = f"{project_name}_{timestamp}"
        
        generated_files = {}
        
        # 生成JSON报告
        if 'json' in self.output_formats:
            json_path = output_dir / f"{base_filename}.json"
            json_content = self.to_json(inspection_result)
            self.save(json_content, json_path)
            generated_files['json'] = str(json_path)
            logger.info(f"Generated JSON report: {json_path}")
        
        # 生成Markdown报告
        if 'markdown' in self.output_formats:
            md_path = output_dir / f"{base_filename}.md"
            md_content = self.to_markdown(inspection_result)
            self.save(md_content, md_path)
            generated_files['markdown'] = str(md_path)
            logger.info(f"Generated Markdown report: {md_path}")
        
        return generated_files
    
    def to_json(self, inspection_result: Dict) -> str:
        """生成JSON格式报告字符串
        
        Args:
            inspection_result: 审图结果
            
        Returns:
            str: JSON字符串
        """
        return json.dumps(inspection_result, ensure_ascii=False, indent=2)
    
    def to_markdown(self, inspection_result: Dict) -> str:
        """生成Markdown格式报告字符串
        
        Args:
            inspection_result: 审图结果
            
        Returns:
            str: Markdown字符串
        """
        md_content = []
        
        # 标题
        md_content.append(f"# 建筑图纸审查报告\n")
        md_content.append(f"**项目名称**: {inspection_result.get('project_name', '未知')}\n")
        md_content.append(f"**审查时间**: {inspection_result.get('timestamp', '')}\n")
        md_content.append(f"**图纸文件**: {inspection_result.get('file_info', {}).get('original_path', '')}\n")
        md_content.append("---\n")
        
        # 图纸基本信息
        visual = inspection_result.get('visual_layer', {})
        md_content.append("## 一、图纸基本信息\n")
        md_content.append(f"- **图纸类型**: {visual.get('drawing_type', '未知')}")
        md_content.append(f"- **建筑类型**: {visual.get('building_type', '未知')}")
        md_content.append(f"- **楼层**: {visual.get('floors', '未知')}")
        
        overall = visual.get('overall', {})
        if overall:
            md_content.append(f"- **总尺寸**: {overall.get('width', '?')} × {overall.get('depth', '?')}")
            md_content.append(f"- **估算面积**: {overall.get('area_estimate', '?')}")
        
        md_content.append("")
        
        # 柱网信息
        column_grid = visual.get('column_grid', {})
        if column_grid:
            md_content.append("## 二、柱网结构\n")
            md_content.append(f"- **柱网形式**: {column_grid.get('pattern', '未知')}")
            md_content.append(f"- **开间数**: {column_grid.get('bay_count', '未知')}")
            
            spans_x = column_grid.get('spans_x', [])
            spans_y = column_grid.get('spans_y', [])
            if spans_x:
                md_content.append(f"- **横向跨度**: {', '.join(spans_x)}")
            if spans_y:
                md_content.append(f"- **纵向跨度**: {', '.join(spans_y)}")
            
            md_content.append("")
        
        # 交通流线分析
        analysis = inspection_result.get('analysis_layer', {})
        traffic = analysis.get('traffic_flow', {})
        if traffic:
            md_content.append("## 三、交通流线分析\n")
            md_content.append(f"**评分**: {traffic.get('score', '未知')}\n")
            
            findings = traffic.get('findings', [])
            if findings:
                md_content.append("**优点**:")
                for finding in findings:
                    md_content.append(f"- {finding}")
                md_content.append("")
            
            issues = traffic.get('issues', [])
            if issues:
                md_content.append("**问题**:")
                for issue in issues:
                    md_content.append(f"- {issue}")
                md_content.append("")
        
        # 功能布局分析
        function = analysis.get('function_layout', {})
        if function:
            md_content.append("## 四、功能布局分析\n")
            md_content.append(f"**评分**: {function.get('score', '未知')}\n")
            
            findings = function.get('findings', [])
            if findings:
                md_content.append("**优点**:")
                for finding in findings:
                    md_content.append(f"- {finding}")
                md_content.append("")
            
            issues = function.get('issues', [])
            if issues:
                md_content.append("**问题**:")
                for issue in issues:
                    md_content.append(f"- {issue}")
                md_content.append("")
        
        # 结构推断
        structure = analysis.get('structure_inference', {})
        if structure:
            md_content.append("## 五、结构形式推断\n")
            md_content.append(f"- **结构体系**: {structure.get('system', '未知')}")
            md_content.append(f"- **置信度**: {structure.get('confidence', '未知')}")
            md_content.append(f"- **推断依据**: {structure.get('rationale', '未知')}")
            md_content.append("")
        
        # 规范合规性
        code_compliance = analysis.get('code_compliance', {})
        if code_compliance:
            md_content.append("## 六、规范合规检查\n")
            md_content.append(f"**状态**: {code_compliance.get('status', '未知')}\n")
            
            references = code_compliance.get('references', [])
            if references:
                md_content.append("**引用规范**:")
                for ref in references:
                    md_content.append(f"- {ref}")
                md_content.append("")
            
            uncertain = code_compliance.get('uncertain_items', [])
            if uncertain:
                md_content.append("**待核实项**:")
                for item in uncertain:
                    md_content.append(f"- {item}")
                md_content.append("")
        
        # 综合结论
        conclusion = inspection_result.get('conclusion', {})
        if conclusion:
            md_content.append("## 七、综合结论\n")
            
            strengths = conclusion.get('strengths', [])
            if strengths:
                md_content.append("### 优点\n")
                for strength in strengths:
                    md_content.append(f"- {strength}")
                md_content.append("")
            
            problems = conclusion.get('problems', [])
            if problems:
                md_content.append("### 问题\n")
                for problem in problems:
                    md_content.append(f"- {problem}")
                md_content.append("")
            
            suggestions = conclusion.get('suggestions', [])
            if suggestions:
                md_content.append("### 建议\n")
                for suggestion in suggestions:
                    md_content.append(f"- {suggestion}")
                md_content.append("")
            
            assessment = conclusion.get('overall_assessment', '')
            if assessment:
                md_content.append("### 总体评价\n")
                md_content.append(assessment)
                md_content.append("")
            
            confidence = conclusion.get('confidence', '')
            if confidence:
                md_content.append(f"**审查置信度**: {confidence}\n")
        
        # 标签
        tags = inspection_result.get('tags', [])
        if tags:
            md_content.append("---\n")
            md_content.append(f"**标签**: {', '.join(tags)}\n")
        
        return '\n'.join(md_content)
    
    def save(self, report: str, output_path: Path):
        """保存报告到文件
        
        Args:
            report: 报告内容
            output_path: 输出文件路径
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
