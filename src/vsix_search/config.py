import os
from dotenv import load_dotenv
from typing import Optional

class Config:
    def __init__(self):
        self.environment: str = "development"
        self.github_token: Optional[str] = None
        self.debug: bool = True
        self._load_environment()
    
    def _load_environment(self):
        """根据环境变量加载对应的.env文件"""
        # 首先检查是否设置了ENVIRONMENT环境变量
        env = os.getenv("ENVIRONMENT", "development").lower()
        
        # 根据环境选择对应的.env文件
        env_file = f".env.{env}"
        
        # 加载对应的.env文件
        if os.path.exists(env_file):
            load_dotenv(env_file)
            print(f"已加载环境配置文件: {env_file}")
        else:
            # 如果找不到对应环境的文件，尝试加载默认的.env文件
            if os.path.exists(".env"):
                load_dotenv(".env")
                print("已加载默认环境配置文件: .env")
            else:
                print("警告: 未找到环境配置文件")
        
        # 重新获取环境变量（因为load_dotenv会更新环境变量）
        self.environment = os.getenv("ENVIRONMENT", "development").lower()
        self.github_token = os.getenv("GITHUB_TOKEN")
        self.debug = os.getenv("DEBUG", "true").lower() == "true"
        
        print(f"当前环境: {self.environment}")
        print(f"调试模式: {self.debug}")
    
    def get_github_token(self) -> Optional[str]:
        """获取GitHub Token"""
        return self.github_token
    
    def is_development(self) -> bool:
        """判断是否为开发环境"""
        return self.environment == "development"
    
    def is_production(self) -> bool:
        """判断是否为生产环境"""
        return self.environment == "production"

# 创建全局配置实例
config = Config()