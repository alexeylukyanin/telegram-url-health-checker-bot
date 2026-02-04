import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuration class for loading environment variables"""
    
    # Telegram Bot Token
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN environment variable is required")
    
    # MariaDB/MySQL Database Configuration
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    
    if not all([DB_NAME, DB_USER, DB_PASSWORD]):
        raise ValueError("DB_NAME, DB_USER, and DB_PASSWORD environment variables are required")
    
    @property
    def database_url(self) -> str:
        """Construct MariaDB/MySQL async connection URL"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
