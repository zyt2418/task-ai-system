import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    # 基础配置
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-me')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # 数据库配置
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'tasks.db')
    
    # AI模型配置（你的ChatGLM3-6B模型路径）
    # 注意：Windows路径使用双反斜杠或正斜杠
    MODEL_PATH = os.getenv('MODEL_PATH', r'E:/task-ai-system/models/ZhipuAI/chatglm3-6b')
    
    # 服务器配置
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    
    # 模型配置参数
    MODEL_DEVICE = os.getenv('MODEL_DEVICE', 'cpu')  # cpu 或 cuda
    MODEL_TEMPERATURE = float(os.getenv('MODEL_TEMPERATURE', '0.7'))
    MODEL_MAX_LENGTH = int(os.getenv('MODEL_MAX_LENGTH', '512'))
    
    # AI功能开关
    AI_ENABLED = os.getenv('AI_ENABLED', 'True').lower() == 'true'
    MOCK_AI_MODE = os.getenv('MOCK_AI_MODE', 'False').lower() == 'true'
    
    @classmethod
    def validate(cls):
        """验证配置"""
        errors = []
        
        # 检查模型路径
        if cls.AI_ENABLED and not os.path.exists(cls.MODEL_PATH):
            errors.append(f"模型路径不存在: {cls.MODEL_PATH}")
            print(f"警告: 模型路径不存在，将使用模拟AI模式")
            cls.MOCK_AI_MODE = True
        
        return errors


# 创建配置实例
config = Config()

# 验证配置
if __name__ == "__main__":
    errors = config.validate()
    if errors:
        print("配置错误:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("配置验证通过")
        print(f"数据库路径: {config.DATABASE_PATH}")
        print(f"模型路径: {config.MODEL_PATH}")
        print(f"AI启用: {config.AI_ENABLED}")
        print(f"模拟模式: {config.MOCK_AI_MODE}")