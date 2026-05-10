# Flask应用工厂
import os
from flask import Flask
from flask_login import LoginManager
from config.settings import BASE_DIR

# 确保目录存在
os.makedirs(BASE_DIR / 'data', exist_ok=True)
os.makedirs(BASE_DIR / 'logs', exist_ok=True)


def create_app():
    app = Flask(__name__,
                template_folder='../templates',
                static_folder='../static')

    # 加载配置
    app.config.from_object('config.settings')

    # 初始化扩展
    from app.models import db
    db.init_app(app)

    # 登录管理
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return User.query.get(int(user_id))

    # 注册蓝图
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.bid import bid_bp
    from app.routes.keyword import keyword_bp
    from app.routes.source import source_bp
    from app.routes.spider import spider_bp
    from app.routes.parser import parser_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(bid_bp, url_prefix='/bid')
    app.register_blueprint(keyword_bp, url_prefix='/keyword')
    app.register_blueprint(source_bp, url_prefix='/source')
    app.register_blueprint(spider_bp, url_prefix='/spider')
    app.register_blueprint(parser_bp, url_prefix='/parser')

    # 创建数据库
    with app.app_context():
        db.create_all()
        from app.models import init_default_data
        init_default_data()

    return app