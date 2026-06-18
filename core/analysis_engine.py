"""
分析引擎：DeepSeek API调用模块
职责：结构化描述 → 专业审查结论
API: DeepSeek deepseek-chat (temperature=0.3)
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Optional
import yaml
from openai import OpenAI

logger = logging.getLogger(__name__)


class AnalysisEngine:
    """分析引擎：专业审查推理"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        """初始化分析引擎
        
        Args:
            config_path: 配置文件路径
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        api_config = self.config['api']['analysis']
        self.client = OpenAI(
            api_key=api_config['key'],
            base_url=api_config['base_url']
        )
        self.model = api_config['model']
        self.temperature = api_config['temperature']
        self.timeout = api_config['timeout']
        
        # 加载Prompt模板
        prompt_path = Path(self.config['paths']['root']) / "prompts" / "analysis_v1.txt"
        if prompt_path.exists():
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.prompt_template = f.read()
        else:
            self.prompt_template = self._get_default_prompt()
        
        logger.info(f"AnalysisEngine initialized with model: {self.model}")
    
    def analyze(
        self, 
        visual_data: Dict, 
        rag_results: Optional[list] = None
    ) -> Dict:
        """基于视觉数据进行专业审查分析
        
        Args:
            visual_data: 视觉引擎输出的结构化数据
            rag_results: RAG检索到的规范条款（可选）
            
        Returns:
            Dict: 分析层数据（AnalysisLayer + Conclusion）
        """
        # 构建Prompt
        prompt = self._build_prompt(visual_data, rag_results)
        
        messages = [
            {"role": "system", "content": "你是一位国家一级注册建筑师，具有30年施工图审查经验。"},
            {"role": "user", "content": prompt}
        ]
        
        # 调用API
        try:
            logger.info("Calling DeepSeek API for analysis")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                timeout=self.timeout
            )
            
            result_text = response.choices[0].message.content
            
            # 解析JSON
            analysis_data = self._parse_response(result_text)
            
            logger.info("Analysis completed successfully")
            return analysis_data
            
        except Exception as e:
            logger.error(f"Analysis API call failed: {str(e)}")
            raise RuntimeError(f"分析引擎API调用失败: {str(e)}")
    
    def _build_prompt(self, visual_layer: Dict, code_refs: Optional[list]) -> str:
        """构建分析Prompt
        
        Args:
            visual_layer: 视觉层数据
            code_refs: RAG检索的规范条款
            
        Returns:
            str: 完整的Prompt文本
        """
        # 格式化RAG结果
        if code_refs:
            rag_text = "\n\n".join([
                f"【{item.get('source', '未知')}】\n{item.get('content', '')}"
                for item in code_refs
            ])
        else:
            rag_text = "暂无相关规范条款"
        
        # 构建Prompt
        prompt = self.prompt_template.format(
            visual_layer_json=json.dumps(visual_layer, ensure_ascii=False, indent=2),
            rag_retrieved_codes=rag_text
        )
        
        return prompt
    
    def _parse_response(self, response_text: str) -> Dict:
        """解析API返回的JSON响应
        
        Args:
            response_text: API返回的文本
            
        Returns:
            Dict: 解析后的JSON数据
        """
        try:
            # 尝试直接解析
            data = json.loads(response_text)
            return data
        except json.JSONDecodeError:
            pass
        
        # 尝试提取JSON代码块
        import re
        json_pattern = r'```json\s*(.*?)\s*```'
        match = re.search(json_pattern, response_text, re.DOTALL)
        
        if match:
            try:
                data = json.loads(match.group(1))
                return data
            except json.JSONDecodeError:
                pass
        
        # 尝试找到第一个{到最后一个}
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}')
        
        if start_idx != -1 and end_idx != -1:
            try:
                json_str = response_text[start_idx:end_idx + 1]
                data = json.loads(json_str)
                return data
            except json.JSONDecodeError:
                pass
        
        # 所有解析方法都失败
        logger.error(f"Failed to parse JSON from response: {response_text[:200]}...")
        raise ValueError("无法从API响应中解析JSON数据")
    
    def _get_default_prompt(self) -> str:
        """获取默认Prompt模板
        
        Returns:
            str: Prompt文本
        """
        return """你是一位国家一级注册建筑师，具有30年施工图审查经验。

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
{{
  "traffic_flow": {{"score": "优秀/良好/中等/较差", "findings": [...], "issues": [...]}},
  "function_layout": {{"score": "...", "findings": [...], "issues": [...]}},
  "dimension_compliance": {{"score": "...", "findings": [...], "issues": [...]}},
  "structure_inference": {{"system": "...", "confidence": "...", "rationale": "..."}},
  "code_compliance": {{"references": [...], "status": "合规/基本合规/存在问题", "uncertain_items": [...]}},
  "conclusion": {{
    "strengths": [...],
    "problems": [...],
    "suggestions": [...],
    "overall_assessment": "...",
    "confidence": "..."
  }}
}}"""
