# 主路由
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.models import db, BidInfo, DataSource
from app.services.keyword_filter import KeywordFilter
from datetime import datetime

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@login_required
def index():
    """首页仪表盘"""
    # 统计数据
    total_count = BidInfo.query.count()
    new_count = BidInfo.query.filter_by(status='new').count()
    followed_count = BidInfo.query.filter_by(status='followed').count()

    # 最近一周新增
    from datetime import timedelta
    week_ago = datetime.now() - timedelta(days=7)
    week_new = BidInfo.query.filter(BidInfo.created_at >= week_ago).count()

    # 数据源统计
    source_stats = db.session.query(
        BidInfo.source_name,
        db.func.count(BidInfo.id).label('count')
    ).filter(BidInfo.source_name.isnot(None)).group_by(BidInfo.source_name).all()

    # 最近招标
    recent_bids = BidInfo.query.filter_by(status='new').order_by(
        BidInfo.publish_date.desc()
    ).limit(5).all()

    return render_template('index.html',
                           total_count=total_count,
                           new_count=new_count,
                           followed_count=followed_count,
                           week_new=week_new,
                           source_stats=source_stats,
                           recent_bids=recent_bids)


@main_bp.route('/search')
@login_required
def search():
    """搜索页面"""
    keyword = request.args.get('keyword', '')
    region = request.args.get('region', '')
    source = request.args.get('source', '')
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)

    # 构建查询
    query = BidInfo.query.filter_by(is_valid=1)

    if keyword:
        query = query.filter(BidInfo.title.contains(keyword))
    if region:
        query = query.filter(BidInfo.region.contains(region))
    if source:
        query = query.filter(BidInfo.source_name == source)
    if status:
        query = query.filter(BidInfo.status == status)

    # 分页
    per_page = 20
    pagination = query.order_by(BidInfo.publish_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return render_template('search.html',
                           pagination=pagination,
                           keyword=keyword,
                           region=region,
                           source=source,
                           status=status)


@main_bp.route('/api/stats')
@login_required
def api_stats():
    """获取统计数据API"""
    total = BidInfo.query.count()
    new_today = BidInfo.query.filter(
        db.func.date(BidInfo.created_at) == datetime.now().date()
    ).count()

    return jsonify({
        'total': total,
        'new_today': new_today
    })


@main_bp.route('/about')
@login_required
def about():
    """关于页面"""
    return render_template('about.html')