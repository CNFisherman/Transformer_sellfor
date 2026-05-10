# 数据库模型
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


class BidInfo(db.Model):
    """招标信息表"""
    __tablename__ = 'bid_info'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(500), nullable=False, index=True)       # 招标标题
    project_name = db.Column(db.String(300))                            # 项目名称
    region = db.Column(db.String(100), index=True)                      # 地区
    bid_amount = db.Column(db.Numeric(15, 2))                           # 预算金额(万元)
    publish_date = db.Column(db.Date)                                  # 发布日期
    deadline_date = db.Column(db.Date)                                  # 报名截止日期
    bid_date = db.Column(db.Date)                                       # 开标日期
    buyer = db.Column(db.String(200))                                   # 采购单位
    agent = db.Column(db.String(200))                                   # 招标代理机构
    contact_name = db.Column(db.String(50))                             # 联系人
    contact_phone = db.Column(db.String(50))                            # 联系电话
    contact_email = db.Column(db.String(100))                           # 联系邮箱
    source_url = db.Column(db.String(500))                              # 原始链接
    source_name = db.Column(db.String(100), index=True)                 # 来源平台
    key_words = db.Column(db.String(200))                               # 匹配关键词
    bid_type = db.Column(db.String(50))                                 # 招标类型
    status = db.Column(db.String(20), default='new', index=True)        # new/followed/archived
    is_valid = db.Column(db.Integer, default=1)                          # 是否有效
    raw_content = db.Column(db.Text)                                    # 原始页面备份
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'project_name': self.project_name,
            'region': self.region,
            'bid_amount': float(self.bid_amount) if self.bid_amount else None,
            'publish_date': self.publish_date.isoformat() if self.publish_date else None,
            'deadline_date': self.deadline_date.isoformat() if self.deadline_date else None,
            'bid_date': self.bid_date.isoformat() if self.bid_date else None,
            'buyer': self.buyer,
            'agent': self.agent,
            'contact_name': self.contact_name,
            'contact_phone': self.contact_phone,
            'contact_email': self.contact_email,
            'source_url': self.source_url,
            'source_name': self.source_name,
            'key_words': self.key_words,
            'bid_type': self.bid_type,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class KeyWord(db.Model):
    """关键词配置表"""
    __tablename__ = 'key_words'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    word = db.Column(db.String(100), nullable=False, unique=True)
    word_type = db.Column(db.String(20), default='include')   # include/exclude
    priority = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Integer, default=1)
    remark = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.now)


class DataSource(db.Model):
    """数据源配置表"""
    __tablename__ = 'data_sources'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    base_url = db.Column(db.String(300))
    search_url = db.Column(db.String(500))
    page_type = db.Column(db.String(20), default='html')        # html/json/ajax
    headers = db.Column(db.Text)                               # JSON格式请求头
    # 解析选择器
    container_selector = db.Column(db.String(100))             # 列表容器选择器
    title_selector = db.Column(db.String(100))                  # 标题选择器
    link_selector = db.Column(db.String(100))                   # 链接选择器
    date_selector = db.Column(db.String(100))                   # 日期选择器
    keyword = db.Column(db.String(200))                         # 关键词过滤
    update_interval = db.Column(db.Integer, default=60)        # 分钟
    last_run = db.Column(db.DateTime)
    is_active = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.now)


class User(db.Model, UserMixin):
    """用户表"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password = db.Column(db.String(128), nullable=False)        # 加密存储
    real_name = db.Column(db.String(50))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    role = db.Column(db.String(20), default='sales')           # admin/sales/manager
    is_active = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.now)


class BidFollow(db.Model):
    """关注跟踪表"""
    __tablename__ = 'bid_follow'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bid_id = db.Column(db.Integer, db.ForeignKey('bid_info.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    note = db.Column(db.String(200))                            # 备注
    remind_date = db.Column(db.Date)                           # 提醒日期
    is_reminded = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)

    bid = db.relationship('BidInfo', backref=db.backref('follows', lazy='dynamic'))
    user = db.relationship('User', backref=db.backref('follows', lazy='dynamic'))


class OperateLog(db.Model):
    """操作日志表"""
    __tablename__ = 'operate_log'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(50))                           # 操作类型
    target_type = db.Column(db.String(50))                     # 操作对象类型
    target_id = db.Column(db.Integer)                          # 操作对象ID
    detail = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref=db.backref('logs', lazy='dynamic'))


# 初始化默认数据
def init_default_data():
    """初始化默认关键词数据"""
    default_keywords = [
        ('变压器', 'include', 1, '核心产品'),
        ('干式变压器', 'include', 1, '干式变'),
        ('油浸式变压器', 'include', 1, '油浸式'),
        ('箱式变电站', 'include', 2, '箱变'),
        ('高低压开关柜', 'include', 2, '配电设备'),
        ('配电变压器', 'include', 2, '配电变'),
        ('10kV', 'include', 2, '电压等级'),
        ('35kV', 'include', 2, '电压等级'),
        ('110kV', 'include', 3, '电压等级'),
        ('电力变压器', 'include', 2, '电力变'),
        ('空调', 'exclude', 1, '非电力设备'),
        ('仪表', 'exclude', 1, '排除干扰'),
    ]

    for word, word_type, priority, remark in default_keywords:
        exists = KeyWord.query.filter_by(word=word).first()
        if not exists:
            kw = KeyWord(word=word, word_type=word_type, priority=priority, remark=remark)
            db.session.add(kw)

    # 初始化默认管理员账号 admin/admin123
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        from werkzeug.security import generate_password_hash
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            real_name='系统管理员',
            role='admin'
        )
        db.session.add(admin)

    db.session.commit()