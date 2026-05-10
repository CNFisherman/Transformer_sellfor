# 招标信息路由
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import db, BidInfo, BidFollow, OperateLog
from datetime import datetime

bid_bp = Blueprint('bid', __name__)


@bid_bp.route('/list')
@login_required
def list_bids():
    """招标列表"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    source = request.args.get('source', '')

    query = BidInfo.query.filter_by(is_valid=1)

    if status:
        query = query.filter(BidInfo.status == status)
    if source:
        query = query.filter(BidInfo.source_name == source)

    pagination = query.order_by(BidInfo.publish_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    return render_template('bid/list.html', pagination=pagination)


@bid_bp.route('/detail/<int:bid_id>')
@login_required
def detail(bid_id):
    """招标详情"""
    bid = BidInfo.query.get_or_404(bid_id)

    # 检查是否已关注
    is_followed = BidFollow.query.filter_by(
        bid_id=bid_id, user_id=current_user.id
    ).first() is not None

    # 记录浏览日志
    log = OperateLog(
        user_id=current_user.id,
        action='view',
        target_type='bid',
        target_id=bid_id,
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()

    return render_template('bid/detail.html', bid=bid, is_followed=is_followed)


@bid_bp.route('/follow/<int:bid_id>', methods=['POST'])
@login_required
def follow(bid_id):
    """关注/取消关注招标"""
    bid = BidInfo.query.get_or_404(bid_id)

    existing = BidFollow.query.filter_by(bid_id=bid_id, user_id=current_user.id).first()

    if existing:
        db.session.delete(existing)
        flash('已取消关注', 'info')
    else:
        follow = BidFollow(
            bid_id=bid_id,
            user_id=current_user.id,
            note=request.form.get('note', '')
        )
        db.session.add(follow)

        # 更新招标状态
        bid.status = 'followed'
        flash('已添加关注', 'success')

    db.session.commit()
    return redirect(url_for('bid.detail', bid_id=bid_id))


@bid_bp.route('/my-follows')
@login_required
def my_follows():
    """我的关注列表"""
    page = request.args.get('page', 1, type=int)

    follows = BidFollow.query.filter_by(user_id=current_user.id).paginate(
        page=page, per_page=20, error_out=False
    )

    return render_template('bid/follows.html', follows=follows)


@bid_bp.route('/delete/<int:bid_id>', methods=['POST'])
@login_required
def delete(bid_id):
    """删除招标信息（软删除）"""
    bid = BidInfo.query.get_or_404(bid_id)
    bid.is_valid = 0

    log = OperateLog(
        user_id=current_user.id,
        action='delete',
        target_type='bid',
        target_id=bid_id,
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()

    flash('已删除', 'success')
    return redirect(url_for('bid.list_bids'))


@bid_bp.route('/export')
@login_required
def export():
    """导出数据"""
    import csv
    from io import StringIO
    from flask import Response

    keyword = request.args.get('keyword', '')
    query = BidInfo.query.filter_by(is_valid=1)

    if keyword:
        query = query.filter(BidInfo.title.contains(keyword))

    bids = query.order_by(BidInfo.publish_date.desc()).limit(1000).all()

    output = StringIO()
    writer = csv.writer(output)

    # 表头
    writer.writerow(['标题', '项目名称', '地区', '预算(万元)', '发布日期',
                     '截止日期', '采购单位', '招标代理', '联系人', '电话', '来源'])

    # 数据
    for bid in bids:
        writer.writerow([
            bid.title, bid.project_name, bid.region, bid.bid_amount,
            bid.publish_date, bid.deadline_date, bid.buyer, bid.agent,
            bid.contact_name, bid.contact_phone, bid.source_name
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment;filename=bids.csv'}
    )