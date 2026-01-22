"""
DeepSeek API 客户端模块

提供统一的DeepSeek API调用接口，封装API密钥管理、请求发送、响应解析等功能。
"""

import json
import os
import requests
from typing import Dict, Any, Optional

# 尝试从config模块导入API密钥（如果存在）
try:
    from config import DEEPSEEK_API_KEY as DEFAULT_API_KEY
except ImportError:
    DEFAULT_API_KEY = ""


class DeepSeekClient:
    """DeepSeek API客户端类"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "deepseek-chat"):
        """
        初始化DeepSeek客户端
        
        Args:
            api_key: API密钥，如果为None则从环境变量DEEPSEEK_API_KEY读取
            model: 使用的模型名称，默认为"deepseek-chat"
        """
        # 优先级：参数传入 > 环境变量 > config模块默认值
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY", "") or DEFAULT_API_KEY
        if not self.api_key:
            raise ValueError(
                "API密钥未设置！请通过以下方式之一设置：\n"
                "1. 设置环境变量 DEEPSEEK_API_KEY\n"
                "2. 在 config.py 中设置 DEEPSEEK_API_KEY\n"
                "3. 在创建 DeepSeekClient 时传入 api_key 参数"
            )
        
        self.model = model
        self.api_url = "https://api.deepseek.com/v1/chat/completions"
        self.default_timeout = 30
    
    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """
        解析API返回的JSON内容，处理可能包含的markdown代码块
        
        Args:
            content: API返回的原始内容
        
        Returns:
            解析后的JSON字典
        """
        content = content.strip()
        
        # 尝试解析JSON（可能包含markdown代码块）
        if '```json' in content:
            content = content.split('```json')[1].split('```')[0].strip()
        elif '```' in content:
            content = content.split('```')[1].split('```')[0].strip()
        
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON解析失败: {e}, 原始内容: {content[:200]}")
    
    def chat(
        self,
        prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 1000,
        timeout: Optional[int] = None,
        return_json: bool = True
    ) -> Dict[str, Any]:
        """
        发送聊天请求到DeepSeek API
        
        Args:
            prompt: 用户提示词
            temperature: 温度参数，控制输出的随机性，默认0.3
            max_tokens: 最大生成token数，默认1000
            timeout: 请求超时时间（秒），默认使用self.default_timeout
            return_json: 是否尝试解析返回内容为JSON，默认True
        
        Returns:
            如果return_json=True，返回解析后的JSON字典
            如果return_json=False，返回原始响应内容
            如果API调用失败，返回包含error字段的字典
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=timeout or self.default_timeout
            )
            response.raise_for_status()
            result = response.json()
            
            # 提取回复内容
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0]['message']['content'].strip()
                
                if return_json:
                    try:
                        return self._parse_json_response(content)
                    except ValueError as e:
                        return {"error": str(e), "raw_content": content}
                else:
                    return {"content": content}
            else:
                return {"error": "API返回格式异常：未找到choices字段"}
                
        except requests.exceptions.RequestException as e:
            return {"error": f"API调用失败: {str(e)}"}
        except json.JSONDecodeError as e:
            return {"error": f"响应JSON解析失败: {str(e)}"}
    
    def chat_with_retry(
        self,
        prompt: str,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        **kwargs
    ) -> Dict[str, Any]:
        """
        带重试机制的聊天请求
        
        Args:
            prompt: 用户提示词
            max_retries: 最大重试次数，默认3
            retry_delay: 重试延迟（秒），默认1.0
            **kwargs: 传递给chat()方法的其他参数
        
        Returns:
            同chat()方法的返回值
        """
        import time
        
        for attempt in range(max_retries):
            result = self.chat(prompt, **kwargs)
            
            # 如果没有错误，直接返回
            if "error" not in result:
                return result
            
            # 如果是最后一次尝试，返回错误结果
            if attempt == max_retries - 1:
                return result
            
            # 等待后重试
            time.sleep(retry_delay * (attempt + 1))
        
        return result


# 全局客户端实例（延迟初始化）
_global_client: Optional[DeepSeekClient] = None


def get_client(api_key: Optional[str] = None, model: str = "deepseek-chat") -> DeepSeekClient:
    """
    获取全局DeepSeek客户端实例（单例模式）
    
    Args:
        api_key: API密钥，如果为None则从环境变量读取
        model: 模型名称，默认"deepseek-chat"
    
    Returns:
        DeepSeekClient实例
    """
    global _global_client
    if _global_client is None:
        _global_client = DeepSeekClient(api_key=api_key, model=model)
    return _global_client


def reset_client():
    """重置全局客户端实例（用于测试或更换API密钥）"""
    global _global_client
    _global_client = None
