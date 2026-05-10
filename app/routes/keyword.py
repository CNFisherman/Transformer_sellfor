# 关键词管理路由
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required, current_user
from app.models import db, KeyWord, OperateLog

keyword_bp = Blueprint('keyword', __name__)


@keyword_bp.route('/list')
@login_required
def list_keywords():
    """关键词列表"""
    word_type = request.args.get('type', '')

    query = KeyWord.query
    if word_type:
        query = query.filter_by(word_type=word_type)

    keywords = query.order_by(KeyWord.priority.desc(), KeyWord.word).all()

    return render_template('keyword/list.html', keywords=keywords, word_type=word_type)


@keyword_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_keyword():
    """添加关键词"""
    if request.method == 'POST':
        word = request.form.get('word', '').strip()
        word_type = request.form.get('word_type', 'include')
        priority = request.form.get('priority', 1, type=int)
        remark = request.form.get('remark', '')

        if not word:
            flash('关键词不能为空', 'danger')
            return render_template('keyword/add.html')

        # 检查是否已存在
        if KeyWord.query.filter_by(word=word).first():
            flash('关键词已存在', 'warning')
            return render_template('keyword/add.html')

        keyword = KeyWord(
            word=word,
            word_type=word_type,
            priority=priority,
            remark=remark
        )
        db.session.add(keyword)
        db.session.commit()

        flash('添加成功', 'success')
        return jsonify({'success': True})

    return render_template('keyword/add.html')


@keyword_bp.route('/edit/<int:kw_id>', methods=['GET', 'POST'])
@login_required
def edit_keyword(kw_id):
    """编辑关键词"""
    keyword = KeyWord.query.get_or_404(kw_id)

    if request.method == 'POST':
        keyword.word = request.form.get('word', '').strip()
        keyword.word_type = request.form.get('word_type', 'include')
        keyword.priority = request.form.get('priority', 1, type=int)
        keyword.remark = request.form.get('remark', '')

        db.session.commit()
        flash('修改成功', 'success')
        return jsonify({'success': True})

    return render_template('keyword/edit.html', keyword=keyword)


@keyword_bp.route('/delete/<int:kw_id>', methods=['POST'])
@login_required
def delete_keyword(kw_id):
    """删除关键词"""
    keyword = KeyWord.query.get_or_404(kw_id)
    db.session.delete(keyword)
    db.session.commit()

    flash('已删除', 'success')
    return jsonify({'success': True})


@keyword_bp.route('/toggle/<int:kw_id>', methods=['POST'])
@login_required
def toggle_keyword(kw_id):
    """启用/禁用关键词"""
    keyword = KeyWord.query.get_or_404(kw_id)
    keyword.is_active = 0 if keyword.is_active else 1
    db.session.commit()

    return jsonify({'success': True, 'is_active': keyword.is_active})


@keyword_bp.route('/batch-import', methods=['GET', 'POST'])
@login_required
def batch_import():
    """批量导入关键词"""
    if request.method == 'POST':
        words_text = request.form.get('words', '')
        word_type = request.form.get('word_type', 'include')
        priority = request.form.get('priority', 1, type=int)

        words = [w.strip() for w in words_text.split('\n') if w.strip()]
        added = 0

        for word in words:
            if not KeyWord.query.filter_by(word=word).first():
                kw = KeyWord(word=word, word_type=word_type, priority=priority)
                db.session.add(kw)
                added += 1

        db.session.commit()
        flash(f'成功导入 {added} 个关键词', 'success')
        return jsonify({'success': True, 'added': added})

    return render_template('keyword/import.html')