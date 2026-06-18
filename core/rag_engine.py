"""
规范RAG引擎：建筑规范向量检索
职责：根据图纸类型自动匹配相关规范条款
使用本地numpy方案实现向量检索
"""

import os
import json
import logging
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


class CodeRAG:
    """规范RAG检索引擎"""
    
    def __init__(self, config_path: str = "config/settings.yaml"):
        """初始化RAG引擎
        
        Args:
            config_path: 配置文件路径
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.codes_dir = Path(self.config['paths']['codes'])
        self.vectors_dir = Path(self.config['paths']['vectors'])
        self.enabled = self.config['rag']['enabled']
        self.top_k = self.config['rag']['top_k']
        self.chunk_size = self.config['rag']['chunk_size']
        self.chunk_overlap = self.config['rag']['chunk_overlap']
        
        # 创建目录
        self.codes_dir.mkdir(parents=True, exist_ok=True)
        self.vectors_dir.mkdir(parents=True, exist_ok=True)
        
        # 向量化器
        self.vectorizer = TfidfVectorizer(
            max_features=10000,
            ngram_range=(1, 2),
            stop_words=None
        )
        
        # 加载或构建索引
        self.chunks = []
        self.embeddings = None
        self.chunk_sources = []
        
        # 尝试加载已有索引
        if not self._load_index():
            logger.info("No existing index found, building new index...")
            self.build_index()
        
        logger.info("CodeRAG initialized")
    
    def build_index(self):
        """构建向量索引"""
        logger.info("Building RAG index...")
        
        # 加载所有规范文本
        codes = self._load_codes()
        logger.info(f"Loaded {len(codes)} code documents")
        
        # 切分文本
        all_chunks = []
        all_sources = []
        
        for code_content, code_name in codes:
            chunks = self._chunk_text(code_content, self.chunk_size, self.chunk_overlap)
            all_chunks.extend(chunks)
            all_sources.extend([code_name] * len(chunks))
            logger.info(f"Chunked {code_name} into {len(chunks)} chunks")
        
        self.chunks = all_chunks
        self.chunk_sources = all_sources
        
        if not self.chunks:
            logger.warning("No chunks to index")
            return False
        
        # 向量化
        logger.info(f"Vectorizing {len(self.chunks)} chunks...")
        try:
            self.embeddings = self.vectorizer.fit_transform(self.chunks)
            logger.info(f"Embeddings shape: {self.embeddings.shape}")
        except Exception as e:
            logger.error(f"Failed to vectorize: {str(e)}")
            return False
        
        # 保存索引
        self._save_index()
        logger.info("Index built and saved successfully")
        return True
    
    def _load_codes(self) -> List[tuple]:
        """加载规范文本
        
        Returns:
            List[tuple]: (文本内容, 规范名称) 列表
        """
        codes = []
        
        for code_file in self.codes_dir.glob("*.txt"):
            try:
                with open(code_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                codes.append((content, code_file.stem))
                logger.debug(f"Loaded code: {code_file.stem}")
            except Exception as e:
                logger.warning(f"Failed to load {code_file}: {str(e)}")
        
        return codes
    
    def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        """文本切分
        
        Args:
            text: 原始文本
            chunk_size: 块大小
            overlap: 重叠大小
            
        Returns:
            List[str]: 文本块列表
        """
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = min(start + chunk_size, text_len)
            
            # 尝试在句子边界切分
            if end < text_len:
                # 查找最近的句号、换行等
                for sep_pos in range(end, max(start, end - 50), -1):
                    if text[sep_pos] in ['。', '！', '？', '\n', '.', '!', '?']:
                        end = sep_pos + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap if end < text_len else text_len
        
        return chunks
    
    def _save_index(self):
        """保存索引到磁盘"""
        try:
            index_data = {
                'chunks': self.chunks,
                'sources': self.chunk_sources,
                'embeddings_shape': self.embeddings.shape if self.embeddings is not None else None
            }
            
            # 保存chunks和sources
            index_path = self.vectors_dir / 'index.json'
            with open(index_path, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, ensure_ascii=False, indent=2)
            
            # 保存embeddings为numpy格式
            if self.embeddings is not None:
                embeddings_path = self.vectors_dir / 'embeddings.npz'
                np.savez(embeddings_path, embeddings=self.embeddings.toarray())
            
            logger.info(f"Index saved to {self.vectors_dir}")
        except Exception as e:
            logger.error(f"Failed to save index: {str(e)}")
    
    def _load_index(self) -> bool:
        """加载已有索引
        
        Returns:
            bool: 是否成功加载
        """
        index_path = self.vectors_dir / 'index.json'
        embeddings_path = self.vectors_dir / 'embeddings.npz'
        
        if not index_path.exists() or not embeddings_path.exists():
            return False
        
        try:
            # 加载chunks和sources
            with open(index_path, 'r', encoding='utf-8') as f:
                index_data = json.load(f)
            
            self.chunks = index_data['chunks']
            self.chunk_sources = index_data['sources']
            
            # 加载embeddings
            embeddings_file = np.load(embeddings_path)
            embeddings_array = embeddings_file['embeddings']
            
            # 重新拟合vectorizer并转换
            self.embeddings = self.vectorizer.fit_transform(self.chunks)
            
            logger.info(f"Loaded index with {len(self.chunks)} chunks")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load index: {str(e)}")
            return False
    
    def search(self, query: str, top_k: int = None) -> List[Dict]:
        """语义检索相关规范条款
        
        Args:
            query: 查询文本
            top_k: 返回条数（默认使用配置）
            
        Returns:
            List[Dict]: 相关规范条款列表
        """
        if not self.enabled:
            logger.info("RAG is disabled, returning empty results")
            return []
        
        if top_k is None:
            top_k = self.top_k
        
        if self.embeddings is None or len(self.chunks) == 0:
            logger.warning("Index not built, returning empty results")
            return []
        
        try:
            # 向量化查询
            query_embedding = self.vectorizer.transform([query])
            
            # 计算余弦相似度
            similarities = cosine_similarity(query_embedding, self.embeddings).flatten()
            
            # 获取top_k个最相似的索引
            top_indices = np.argsort(similarities)[-top_k:][::-1]
            
            # 构建结果
            results = []
            for idx in top_indices:
                if similarities[idx] > 0:  # 只返回有相似度的结果
                    results.append({
                        'source': self.chunk_sources[idx],
                        'content': self.chunks[idx],
                        'similarity': float(similarities[idx])
                    })
            
            logger.info(f"RAG search completed, found {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"RAG search failed: {str(e)}")
            return []
    
    def add_code(self, code_name: str, code_content: str):
        """添加规范文本
        
        Args:
            code_name: 规范名称（如GB_50352_2019）
            code_content: 规范文本内容
        """
        code_path = self.codes_dir / f"{code_name}.txt"
        
        with open(code_path, 'w', encoding='utf-8') as f:
            f.write(code_content)
        
        logger.info(f"Added code: {code_name}")
    
    def index_codes(self):
        """建立向量索引（TODO: 实现真正的向量化）
        
        当前版本：仅记录日志
        """
        logger.info("Vector indexing not yet implemented (placeholder)")
        # TODO: 使用阿里云text-embedding-v2进行向量化
        # TODO: 存储到向量数据库（如FAISS、Milvus等）
    
    def get_available_codes(self) -> List[str]:
        """获取已加载的规范列表
        
        Returns:
            List[str]: 规范名称列表
        """
        codes = []
        for code_file in self.codes_dir.glob("*.txt"):
            codes.append(code_file.stem)
        
        return codes
