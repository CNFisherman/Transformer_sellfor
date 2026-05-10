# Flask应用配置
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent.parent

# 安全密钥（生产环境请修改）
SECRET_KEY = os.environ.get('SECRET_KEY') or 'sellfor-secret-key-change-me'

# 数据库配置
# 使用SQLite，生产环境可改为MySQL
SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
    f'sqlite:///{BASE_DIR / "data" / "sellfor.db"}'
SQLALCHEMY_TRACK_MODIFICATIONS = False

# 爬虫配置
SPIDER_CONFIG = {
    'request_delay': 10,       # 请求间隔（秒）- 政府网站建议10秒以上
    'max_retries': 3,          # 最大重试次数
    'timeout': 30,             # 请求超时（秒）
    'fetch_detail': False,     # 是否抓取详情页（开启可能被封禁）
    'detail_limit': 0,         # 详情页抓取数量限制（0=禁用）
    'user_agents': [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]
}

# 任务调度配置
SCHEDULER_CONFIG = {
    'data_update_interval': 60,  # 数据更新间隔（分钟）
}

# 分页配置
ITEMS_PER_PAGE = 20

# 日志配置
LOG_DIR = BASE_DIR / 'logs'
LOG_FILE = LOG_DIR / 'app.log'