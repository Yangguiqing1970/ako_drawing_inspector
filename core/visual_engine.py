"""
视觉引擎：Qwen-VL API调用模块
职责：图纸 → 结构化建筑描述
API: 阿里云百炼 qwen-vl-max
"""

import os
import json
import logging
import base64
from pathlib import Path
from typing import Dict, Optional
import yaml
from openai import OpenAI

logger = logging.getLogger(__name__)


class VisualEngine:
    """视觉引擎：图纸结构化识别"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        """初始化视觉引擎
        
        Args:
            config_path: 配置文件路径
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        api_config = self.config['api']['visual']
        self.client = OpenAI(
            api_key=api_config['key'],
            base_url=api_config['base_url']
        )
        self.model = api_config['model']
        self.timeout = api_config['timeout']
        self.max_retries = api_config['max_retries']
        
        # 加载Prompt模板
        prompt_path = Path(self.config['paths']['root']) / "prompts" / "visual_v1.txt"
        if prompt_path.exists():
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.prompt_template = f.read()
        else:
            self.prompt_template = self._get_default_prompt()
        
        logger.info(f"VisualEngine initialized with model: {self.model}")
    
    def analyze(self, image_path: str) -> Dict:
        """分析图纸图像，返回结构化描述
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            Dict: 视觉层结构化数据（VisualLayer）
        """
        image_path = Path(image_path)
        
        if not image_path.exists():
            raise FileNotFoundError(f"图像文件不存在: {image_path}")
        
        # 编码图像
        base64_image = self._encode_image(image_path)
        
        # 构建payload
        payload = self._build_payload(base64_image)
        
        # 调用API
        response_text = self._call_api(payload)
        
        # 解析响应
        visual_data = self._parse_response(response_text)
        
        logger.info("Visual analysis completed successfully")
        return visual_data
    
    def _encode_image(self, image_path: Path) -> str:
        """将图像编码为base64字符串
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            str: base64编码的字符串
        """
        with open(image_path, 'rb') as f:
            image_data = f.read()
        return base64.b64encode(image_data).decode('utf-8')
    
    def _build_payload(self, base64_image: str) -> dict:
        """构建API请求payload
        
        Args:
            base64_image: base64编码的图像
            
        Returns:
            dict: API请求payload
        """
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": self.prompt_template
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            }
        ]
        return {
            'model': self.model,
            'messages': messages,
            'timeout': self.timeout,
            'temperature': 0.1
        }
    
    def _call_api(self, payload: dict) -> str:
        """调用Qwen-VL API
        
        Args:
            payload: API请求payload
            
        Returns:
            str: API响应文本
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Calling Qwen-VL API (attempt {attempt + 1}/{self.max_retries})")
                
                response = self.client.chat.completions.create(
                    model=payload['model'],
                    messages=payload['messages'],
                    timeout=payload['timeout'],
                    temperature=payload['temperature']
                )
                
                return response.choices[0].message.content
                
            except Exception as e:
                logger.error(f"API call failed (attempt {attempt + 1}): {str(e)}")
                
                if attempt == self.max_retries - 1:
                    raise RuntimeError(f"视觉引擎API调用失败（已重试{self.max_retries}次）: {str(e)}")
                
                import time
                time.sleep(2 ** attempt)  # 指数退避
    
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
        return """你是一位建筑图纸识别专家，具有20年施工图审查经验。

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
}"""
