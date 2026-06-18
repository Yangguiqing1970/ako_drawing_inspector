"""
知识库管理器：建筑项目索引管理
职责：项目级索引、历史记录、多图关联
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import yaml

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """知识库管理器"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        """初始化知识库
        
        Args:
            config_path: 配置文件路径
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.kb_root = Path(self.config['paths']['knowledge_base'])
        self.projects_dir = self.kb_root / "projects"
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("KnowledgeBase initialized")
    
    def save_inspection(
        self,
        inspection_result: Dict,
        project_name: str,
        drawing_name: str = None
    ) -> str:
        """保存审图记录到知识库
        
        Args:
            inspection_result: 完整的审图结果
            project_name: 项目名称
            drawing_name: 图纸名称（可选）
            
        Returns:
            str: 保存的文件路径
        """
        # 创建项目目录
        project_dir = self.projects_dir / project_name
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        if drawing_name is None:
            drawing_name = inspection_result.get('file_info', {}).get('drawing_name', 'unknown')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{drawing_name}_{timestamp}.json"
        file_path = project_dir / filename
        
        # 添加知识库路径
        inspection_result['kb_path'] = str(file_path)
        
        # 保存文件
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(inspection_result, f, ensure_ascii=False, indent=2)
        
        # 更新项目元数据
        self._update_project_metadata(project_name, inspection_result)
        
        logger.info(f"Saved inspection to: {file_path}")
        return str(file_path)
    
    def _update_project_metadata(self, project_name: str, inspection_result: Dict):
        """更新项目元数据
        
        Args:
            project_name: 项目名称
            inspection_result: 审图结果
        """
        project_dir = self.projects_dir / project_name
        metadata_path = project_dir / "metadata.json"
        
        # 读取现有元数据
        if metadata_path.exists():
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        else:
            metadata = {
                'project_name': project_name,
                'created_at': datetime.now().isoformat(),
                'inspections': [],
                'tags': set(),
                'statistics': {
                    'total': 0,
                    'by_type': {},
                    'by_floor': {}
                }
            }
        
        # 更新统计信息
        metadata['statistics']['total'] += 1
        
        # 按图纸类型统计
        drawing_type = inspection_result.get('visual_layer', {}).get('drawing_type', '未知')
        if drawing_type not in metadata['statistics']['by_type']:
            metadata['statistics']['by_type'][drawing_type] = 0
        metadata['statistics']['by_type'][drawing_type] += 1
        
        # 按楼层统计
        floors = inspection_result.get('visual_layer', {}).get('floors', '未知')
        if floors not in metadata['statistics']['by_floor']:
            metadata['statistics']['by_floor'][floors] = 0
        metadata['statistics']['by_floor'][floors] += 1
        
        # 添加审图记录索引
        metadata['inspections'].append({
            'filename': inspection_result.get('file_info', {}).get('original_path', ''),
            'timestamp': inspection_result.get('timestamp', ''),
            'drawing_type': drawing_type,
            'floors': floors
        })
        
        # 收集标签
        tags = inspection_result.get('tags', [])
        if isinstance(metadata['tags'], list):
            metadata['tags'] = set(metadata['tags'])
        metadata['tags'].update(tags)
        metadata['tags'] = list(metadata['tags'])
        
        # 保存元数据
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    def load_inspection(self, kb_path: str) -> Optional[Dict]:
        """加载审图记录
        
        Args:
            kb_path: 知识库文件路径
            
        Returns:
            Optional[Dict]: 审图结果，失败返回None
        """
        try:
            with open(kb_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data
        except Exception as e:
            logger.error(f"Failed to load inspection from {kb_path}: {str(e)}")
            return None
    
    def search_inspections(
        self,
        project_name: str = None,
        keywords: List[str] = None,
        drawing_type: str = None
    ) -> List[Dict]:
        """搜索审图记录
        
        Args:
            project_name: 项目名称（可选）
            keywords: 关键词列表（可选）
            drawing_type: 图纸类型（可选）
            
        Returns:
            List[Dict]: 匹配的审图记录列表
        """
        results = []
        
        # 确定搜索范围
        if project_name:
            search_dirs = [self.projects_dir / project_name]
        else:
            search_dirs = list(self.projects_dir.iterdir())
        
        # 遍历搜索
        for project_dir in search_dirs:
            if not project_dir.is_dir():
                continue
            
            for json_file in project_dir.glob("*.json"):
                if json_file.name == "metadata.json":
                    continue
                
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    # 过滤条件
                    match = True
                    
                    if drawing_type:
                        actual_type = data.get('visual_layer', {}).get('drawing_type', '')
                        if drawing_type.lower() not in actual_type.lower():
                            match = False
                    
                    if keywords and match:
                        text = json.dumps(data, ensure_ascii=False).lower()
                        for keyword in keywords:
                            if keyword.lower() not in text:
                                match = False
                                break
                    
                    if match:
                        results.append(data)
                        
                except Exception as e:
                    logger.warning(f"Failed to read {json_file}: {str(e)}")
        
        logger.info(f"Search completed, found {len(results)} results")
        return results
    
    def get_project_summary(self, project_name: str) -> Optional[Dict]:
        """获取项目摘要
        
        Args:
            project_name: 项目名称
            
        Returns:
            Optional[Dict]: 项目元数据
        """
        metadata_path = self.projects_dir / project_name / "metadata.json"
        
        if not metadata_path.exists():
            logger.warning(f"Project metadata not found: {project_name}")
            return None
        
        try:
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            return metadata
        except Exception as e:
            logger.error(f"Failed to load project metadata: {str(e)}")
            return None
    
    def list_projects(self) -> List[str]:
        """列出所有项目
        
        Returns:
            List[str]: 项目名称列表
        """
        projects = []
        for project_dir in self.projects_dir.iterdir():
            if project_dir.is_dir():
                projects.append(project_dir.name)
        
        return sorted(projects)
    
    def add_project(self, project_name: str):
        """创建项目目录
        
        Args:
            project_name: 项目名称
        """
        project_dir = self.projects_dir / project_name
        project_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Created project directory: {project_dir}")
    
    def get_project(self, project_name: str) -> List[Dict]:
        """获取项目下所有审图记录
        
        Args:
            project_name: 项目名称
            
        Returns:
            List[Dict]: 审图记录列表
        """
        project_dir = self.projects_dir / project_name
        
        if not project_dir.exists():
            logger.warning(f"Project directory not found: {project_name}")
            return []
        
        results = []
        for json_file in project_dir.glob("*.json"):
            if json_file.name == "metadata.json":
                continue
            
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                results.append(data)
            except Exception as e:
                logger.warning(f"Failed to read {json_file}: {str(e)}")
        
        return results
    
    def stats(self) -> Dict:
        """全局统计
        
        Returns:
            Dict: 统计信息
        """
        all_projects = self.list_projects()
        total_inspections = 0
        by_project = {}
        
        for proj in all_projects:
            records = self.get_project(proj)
            by_project[proj] = len(records)
            total_inspections += len(records)
        
        return {
            'total_projects': len(all_projects),
            'total_inspections': total_inspections,
            'by_project': by_project
        }
    
    def generate_summary(self, inspection_result: Dict) -> str:
        """生成审图记录摘要
        
        Args:
            inspection_result: 审图结果
            
        Returns:
            str: 摘要文本
        """
        project_name = inspection_result.get('project_name', '未知')
        visual = inspection_result.get('visual_layer', {})
        drawing_type = visual.get('drawing_type', '未知')
        building_type = visual.get('building_type', '未知')
        floors = visual.get('floors', '未知')
        
        # 提取关键信息
        column_grid = visual.get('column_grid', {})
        bay_count = column_grid.get('bay_count', '')
        
        conclusion = inspection_result.get('conclusion', {})
        assessment = conclusion.get('overall_assessment', '')
        
        # 生成摘要
        summary = f"{project_name}{floors}{drawing_type}"
        if bay_count:
            summary += f"，{bay_count}柱网"
        if building_type:
            summary += f"，{building_type}"
        
        # 截取前100字符
        if len(summary) > 100:
            summary = summary[:100] + "..."
        
        return summary
