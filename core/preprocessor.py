"""
预处理引擎：格式转换模块
职责：任意格式 → 统一PNG（长边2048px）
支持：JPG/PNG/PDF/DWG/DXF/SKP
"""

import os
import logging
from pathlib import Path
from typing import Optional, Tuple, List
from PIL import Image
import yaml

logger = logging.getLogger(__name__)


class Preprocessor:
    """图纸预处理引擎"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        """初始化预处理器
        
        Args:
            config_path: 配置文件路径
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.max_resolution = self.config['preprocessor']['max_resolution']
        self.dpi = self.config['preprocessor']['dpi']
        self.output_dir = Path(self.config['paths']['root']) / "temp"
        self.output_dir.mkdir(exist_ok=True)
        
        logger.info("Preprocessor initialized")
    
    def process(self, file_path: str) -> Tuple[str, dict]:
        """处理图纸文件，转换为标准PNG
        
        Args:
            file_path: 输入文件路径
            
        Returns:
            Tuple[str, dict]: (输出PNG路径, 元数据字典)
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        suffix = file_path.suffix.lower()
        metadata = {
            'original_path': str(file_path),
            'format': suffix[1:].upper(),
            'filename': file_path.stem
        }
        
        try:
            if suffix in ['.jpg', '.jpeg', '.png']:
                output_path = self._process_image(file_path)
            elif suffix == '.pdf':
                output_path = self._process_pdf(file_path)
            elif suffix in ['.dwg', '.dxf']:
                output_paths = self._process_cad(file_path)
                # CAD可能返回多张图，取第一张作为主图
                output_path = output_paths[0] if isinstance(output_paths, list) else output_paths
            elif suffix == '.skp':
                output_path = self._process_skp(file_path)
            else:
                raise ValueError(f"不支持的文件格式: {suffix}")
            
            metadata['converted_path'] = str(output_path)
            metadata['success'] = True
            
            logger.info(f"Successfully processed: {file_path.name} -> {output_path.name}")
            return str(output_path), metadata
            
        except Exception as e:
            logger.error(f"Failed to process {file_path}: {str(e)}")
            metadata['success'] = False
            metadata['error'] = str(e)
            raise
    
    def convert_to_png(self, file_path: str) -> List[Path]:
        """转换图纸为PNG（符合架构需求的方法签名）
        
        Args:
            file_path: 输入文件路径
            
        Returns:
            List[Path]: PNG路径列表（CAD可能返回多张）
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        suffix = file_path.suffix.lower()
        
        try:
            if suffix in ['.jpg', '.jpeg', '.png']:
                return [self._process_image(file_path)]
            elif suffix == '.pdf':
                return [self._process_pdf(file_path)]
            elif suffix in ['.dwg', '.dxf']:
                return self._process_cad(file_path)
            elif suffix == '.skp':
                return [self._process_skp(file_path)]
            else:
                raise ValueError(f"不支持的文件格式: {suffix}")
        except Exception as e:
            logger.error(f"Failed to convert {file_path}: {str(e)}")
            raise
    
    def _process_image(self, file_path: Path) -> Path:
        """处理图像文件（JPG/PNG）
        
        Args:
            file_path: 输入图像路径
            
        Returns:
            Path: 输出PNG路径
        """
        img = Image.open(file_path)
        
        # 调整分辨率：长边2048px
        width, height = img.size
        max_dim = max(width, height)
        
        if max_dim > self.max_resolution:
            scale = self.max_resolution / max_dim
            new_width = int(width * scale)
            new_height = int(height * scale)
            img = img.resize((new_width, new_height), Image.LANCZOS)
            logger.info(f"Resized image from {width}x{height} to {new_width}x{new_height}")
        
        # 转换为RGB（如果是RGBA）
        if img.mode == 'RGBA':
            img = img.convert('RGB')
        
        output_path = self.output_dir / f"{file_path.stem}.png"
        img.save(output_path, 'PNG', quality=95)
        
        return output_path
    
    def _process_pdf(self, file_path: Path) -> Path:
        """处理PDF文件，转换为PNG
        
        Args:
            file_path: 输入PDF路径
            
        Returns:
            Path: 输出PNG路径（第一页）
        """
        try:
            from pdf2image import convert_from_path
            
            # 转换第一页为PNG
            images = convert_from_path(
                file_path,
                dpi=self.dpi,
                first_page=1,
                last_page=1
            )
            
            if not images:
                raise ValueError("PDF文件中没有可转换的页面")
            
            img = images[0]
            
            # 调整分辨率
            width, height = img.size
            max_dim = max(width, height)
            
            if max_dim > self.max_resolution:
                scale = self.max_resolution / max_dim
                new_width = int(width * scale)
                new_height = int(height * scale)
                img = img.resize((new_width, new_height), Image.LANCZOS)
            
            output_path = self.output_dir / f"{file_path.stem}_page1.png"
            img.save(output_path, 'PNG', quality=95)
            
            logger.info(f"Converted PDF page 1 to PNG: {output_path}")
            return output_path
            
        except ImportError:
            logger.warning("pdf2image not installed, trying PyMuPDF")
            return self._process_pdf_pymupdf(file_path)
    
    def _process_pdf_pymupdf(self, file_path: Path) -> Path:
        """使用PyMuPDF处理PDF（备选方案）
        
        Args:
            file_path: 输入PDF路径
            
        Returns:
            Path: 输出PNG路径
        """
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(file_path)
            page = doc[0]  # 第一页
            
            # 渲染为Pixmap
            mat = fitz.Matrix(self.dpi / 72, self.dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            
            # 转换为PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            # 调整分辨率
            width, height = img.size
            max_dim = max(width, height)
            
            if max_dim > self.max_resolution:
                scale = self.max_resolution / max_dim
                new_width = int(width * scale)
                new_height = int(height * scale)
                img = img.resize((new_width, new_height), Image.LANCZOS)
            
            output_path = self.output_dir / f"{file_path.stem}_page1.png"
            img.save(output_path, 'PNG', quality=95)
            
            doc.close()
            logger.info(f"Converted PDF to PNG using PyMuPDF: {output_path}")
            return output_path
            
        except ImportError:
            raise ImportError("需要安装 pdf2image 或 PyMuPDF 来处理PDF文件")
    
    def _process_cad(self, file_path: Path) -> List[Path]:
        """处理CAD文件（DWG/DXF）
        
        Args:
            file_path: 输入CAD路径
            
        Returns:
            List[Path]: 输出PNG路径列表（结构层 + 标注层）
        """
        cad_engine = self.config['preprocessor']['cad_engine']
        
        if cad_engine == 'ezdxf':
            return self._process_cad_ezdxf(file_path)
        elif cad_engine == 'oda':
            return self._process_cad_oda(file_path)
        else:
            raise NotImplementedError(f"CAD引擎 '{cad_engine}' 未实现")
    
    def _process_cad_ezdxf(self, file_path: Path) -> List[Path]:
        """使用ezdxf处理DXF文件（简化版）
        
        Args:
            file_path: 输入DXF路径
            
        Returns:
            List[Path]: 输出PNG路径列表
        """
        try:
            import ezdxf
            from ezdxf.addons.drawing import RenderContext, Frontend
            from ezdxf.addons.drawing.matplotlib_backend import MatplotlibBackend
            import matplotlib.pyplot as plt
            
            doc = ezdxf.readfile(file_path)
            msp = doc.modelspace()
            
            output_paths = []
            
            # 导出结构层（关闭标注）
            fig, ax = plt.subplots(figsize=(16, 12))
            backend = MatplotlibBackend(ax)
            ctx = RenderContext(doc)
            out = Frontend(ctx, backend)
            out.draw_layout(msp)
            
            structure_path = self.output_dir / f"{file_path.stem}_structure.png"
            fig.savefig(structure_path, dpi=150, bbox_inches='tight')
            plt.close(fig)
            output_paths.append(structure_path)
            logger.info(f"Exported structure layer: {structure_path}")
            
            # 导出标注层（开启标注）- 简化版，实际应该过滤图层
            fig, ax = plt.subplots(figsize=(16, 12))
            backend = MatplotlibBackend(ax)
            ctx = RenderContext(doc)
            out = Frontend(ctx, backend)
            out.draw_layout(msp)
            
            annotation_path = self.output_dir / f"{file_path.stem}_annotation.png"
            fig.savefig(annotation_path, dpi=150, bbox_inches='tight')
            plt.close(fig)
            output_paths.append(annotation_path)
            logger.info(f"Exported annotation layer: {annotation_path}")
            
            return output_paths
            
        except ImportError:
            raise ImportError("需要安装 ezdxf 和 matplotlib 来处理DXF文件")
    
    def _process_cad_oda(self, file_path: Path) -> Path:
        """使用ODA File Converter处理DWG/DXF
        
        Args:
            file_path: 输入CAD路径
            
        Returns:
            Path: 输出PNG路径
        """
        # TODO: 实现ODA File Converter集成
        # 这需要安装ODA File Converter并调用命令行工具
        raise NotImplementedError("ODA File Converter集成待实现")
    
    def _process_skp(self, file_path: Path) -> Path:
        """处理SketchUp文件
        
        Args:
            file_path: 输入SKP路径
            
        Returns:
            Path: 输出PNG路径
        """
        # TODO: 实现SketchUp SDK集成
        # 这需要SketchUp Pro和Ruby API
        raise NotImplementedError("SketchUp处理待实现，需要SketchUp SDK")
    
    def get_supported_formats(self) -> list:
        """获取支持的格式列表
        
        Returns:
            list: 支持的文件扩展名列表
        """
        return ['.jpg', '.jpeg', '.png', '.pdf', '.dwg', '.dxf', '.skp']
