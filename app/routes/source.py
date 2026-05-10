# 数据源管理路由
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required
from app.models import db, DataSource

source_bp = Blueprint('source', __name__)


@source_bp.route('/list')
@login_required
def list_sources():
    """数据源列表"""
    sources = DataSource.query.order_by(DataSource.is_active.desc()).all()
    return render_template('source/list.html', sources=sources)


@source_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_source():
    """添加数据源"""
    if request.method == 'POST':
        source = DataSource(
            name=request.form.get('name', ''),
            base_url=request.form.get('base_url', ''),
            search_url=request.form.get('search_url', ''),
            page_type=request.form.get('page_type', 'html'),
            headers=request.form.get('headers', '{}'),
            update_interval=request.form.get('update_interval', 60, type=int)
        )
        db.session.add(source)
        db.session.commit()

        flash('添加成功', 'success')
        return jsonify({'success': True})

    return render_template('source/add.html')


@source_bp.route('/edit/<int:source_id>', methods=['GET', 'POST'])
@login_required
def edit_source(source_id):
    """编辑数据源"""
    source = DataSource.query.get_or_404(source_id)

    if request.method == 'POST':
        source.name = request.form.get('name', '')
        source.base_url = request.form.get('base_url', '')
        source.search_url = request.form.get('search_url', '')
        source.page_type = request.form.get('page_type', 'html')
        source.headers = request.form.get('headers', '{}')
        source.update_interval = request.form.get('update_interval', 60, type=int)
        db.session.commit()

        flash('修改成功', 'success')
        return jsonify({'success': True})

    return render_template('source/edit.html', source=source)


@source_bp.route('/delete/<int:source_id>', methods=['POST'])
@login_required
def delete_source(source_id):
    """删除数据源"""
    source = DataSource.query.get_or_404(source_id)
    db.session.delete(source)
    db.session.commit()

    flash('已删除', 'success')
    return jsonify({'success': True})


@source_bp.route('/toggle/<int:source_id>', methods=['POST'])
@login_required
def toggle_source(source_id):
    """启用/禁用数据源"""
    source = DataSource.query.get_or_404(source_id)
    source.is_active = 0 if source.is_active else 1
    db.session.commit()

    return jsonify({'success': True, 'is_active': source.is_active})


@source_bp.route('/api/add', methods=['POST'])
@login_required
def api_add_source():
    """API添加数据源（用于网站解析工具）"""
    try:
        source = DataSource(
            name=request.form.get('name', ''),
            base_url=request.form.get('base_url', ''),
            search_url=request.form.get('search_url', ''),
            page_type=request.form.get('page_type', 'html'),
            headers=request.form.get('headers', '{}'),
            container_selector=request.form.get('container_selector', ''),
            title_selector=request.form.get('title_selector', ''),
            link_selector=request.form.get('link_selector', ''),
            date_selector=request.form.get('date_selector', ''),
            keyword=request.form.get('keyword', ''),
            update_interval=request.form.get('update_interval', 60, type=int)
        )
        db.session.add(source)
        db.session.commit()

        return jsonify({'success': True, 'id': source.id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})