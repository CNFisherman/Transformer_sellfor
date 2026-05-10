# 路由模块初始化
from app.routes.main import main_bp
from app.routes.auth import auth_bp
from app.routes.bid import bid_bp
from app.routes.keyword import keyword_bp
from app.routes.source import source_bp
from app.routes.spider import spider_bp

__all__ = ['main_bp', 'auth_bp', 'bid_bp', 'keyword_bp', 'source_bp', 'spider_bp']