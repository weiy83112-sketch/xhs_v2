"""
pytest 公共准备

在导入 app 模块之前提供占位环境变量：部分服务会在模块导入时读取配置并初始化客户端，
这里只做导入所需的最小设置，测试不会发起真实的 LLM / 图片 API 调用。
"""
import os

os.environ.setdefault("IMAGE_API_KEY", "test-image-api-key")
os.environ.setdefault("LLM_API_KEY", "test-llm-api-key")
os.environ.setdefault("LOG_CONSOLE", "false")
