# 爬虫控制路由
from flask import Blueprint, render_template, jsonify, flash, request, Response, session
from flask_login import login_required
from app import create_app  # 添加这行
from app.models import db, DataSource, BidInfo
from app.spider.crawler import SpiderEngine
from datetime import datetime
import threading
import time
import json
import uuid

spider_bp = Blueprint('spider', __name__)

# 全局存储（线程安全）
_spider_logs = {}  # task_id -> logs
_spider_tasks = {}  # task_id -> status
_global_lock = threading.Lock()
_current_task_id = None
_log_buffer = []  # 临时日志缓冲区（任务ID未设置时使用）


def add_log(message, level='info'):
    """添加日志到当前任务"""
    global _current_task_id, _spider_logs, _log_buffer
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    log_entry = {
        'time': timestamp,
        'level': level,
        'message': message
    }
    
    with _global_lock:
        if _current_task_id:
            # 正常情况：使用任务ID存储
            if _current_task_id not in _spider_logs:
                _spider_logs[_current_task_id] = list(_log_buffer)  # 合并缓冲区的日志
                _log_buffer = []
            
            _spider_logs[_current_task_id].append(log_entry)
            
            # 保留最近200条
            if len(_spider_logs[_current_task_id]) > 200:
                _spider_logs[_current_task_id] = _spider_logs[_current_task_id][-200:]
        else:
            # 没有活动任务时，添加到缓冲区
            _log_buffer.append(log_entry)
            # 保留最近50条在缓冲区
            if len(_log_buffer) > 50:
                _log_buffer = _log_buffer[-50:]


def get_logs(count=50):
    """获取当前任务的日志"""
    global _spider_logs, _current_task_id, _log_buffer
    
    with _global_lock:
        if _current_task_id and _current_task_id in _spider_logs:
            return _spider_logs[_current_task_id][-count:]
        elif _log_buffer:
            return _log_buffer[-count:]
    return []


def set_task_status(task_id, **kwargs):
    """设置任务状态"""
    global _spider_tasks
    
    with _global_lock:
        if task_id not in _spider_tasks:
            _spider_tasks[task_id] = {
                'running': False,
                'progress': 0,
                'total': 0,
                'elapsed': 0,
                'error': None
            }
        _spider_tasks[task_id].update(kwargs)


def get_task_status(task_id):
    """获取任务状态"""
    global _spider_tasks
    
    with _global_lock:
        return _spider_tasks.get(task_id, {
            'running': False,
            'current_source': '',
            'progress': 0,
            'total': 0,
            'elapsed': 0,
            'error': None
        })


@spider_bp.route('/panel')
@login_required
def panel():
    """爬虫控制面板"""
    sources = DataSource.query.all()
    return render_template('spider/panel.html', sources=sources)


@spider_bp.route('/run/<int:source_id>', methods=['POST'])
@login_required
def run_spider(source_id):
    """运行指定数据源的爬虫"""
    global _current_task_id
    
    source = DataSource.query.get_or_404(source_id)

    if not source.is_active:
        return jsonify({'success': False, 'message': '数据源已禁用'})

    # 创建新任务ID
    task_id = str(uuid.uuid4())
    
    # 初始化任务状态
    set_task_status(task_id,
        running=True,
        current_source=source.name,
        progress=0,
        total=1,
        start_time=time.time(),
        error=None
    )
    
    # 设置当前任务
    with _global_lock:
        _current_task_id = task_id

    # 保存source信息到变量（避免线程问题）
    source_name = source.name
    source_id_val = source.id

    def run_in_background():
        global _current_task_id
        
        # 创建应用上下文（解决线程中db.session问题）
        app = create_app()
        
        with app.app_context():
            try:
                # 重新获取source（线程中需要重新查询）
                source_obj = DataSource.query.get(source_id_val)
                if not source_obj:
                    add_log(f"数据源不存在", 'error')
                    return
                    
                engine = SpiderEngine(log_callback=add_log)
                add_log(f"开始抓取: {source_name}", 'info')
                result = engine.run_source(source_obj)
                add_log(f"抓取完成！新增 {result} 条招标信息", 'success')
            except Exception as e:
                add_log(f"抓取出错: {str(e)}", 'error')
                set_task_status(task_id, error=str(e))
            finally:
                set_task_status(task_id, running=False)
                # 更新最后运行时间
                DataSource.query.filter_by(id=source_id_val).update({'last_run': datetime.now()})
                db.session.commit()
                with _global_lock:
                    _current_task_id = None

    thread = threading.Thread(target=run_in_background)
    thread.daemon = True
    thread.start()

    return jsonify({'success': True, 'message': f'已启动 {source_name} 的爬虫任务', 'task_id': task_id})


@spider_bp.route('/run-all', methods=['POST'])
@login_required
def run_all_spiders():
    """运行所有数据源的爬虫"""
    global _current_task_id
    
    sources = DataSource.query.filter_by(is_active=1).all()

    if not sources:
        return jsonify({'success': False, 'message': '没有启用的数据源'})

    # 创建新任务ID
    task_id = str(uuid.uuid4())
    
    # 初始化任务状态
    set_task_status(task_id,
        running=True,
        current_source=f'0/{len(sources)}',
        progress=0,
        total=len(sources),
        start_time=time.time(),
        error=None
    )
    
    # 设置当前任务
    with _global_lock:
        _current_task_id = task_id

    # 保存source信息列表
    source_ids = [s.id for s in sources]
    source_names = [s.name for s in sources]
    source_count = len(sources)

    def run_in_background():
        global _current_task_id
        
        # 创建应用上下文
        app = create_app()
        
        with app.app_context():
            try:
                engine = SpiderEngine(log_callback=add_log)
                total_new = 0

                for i in range(source_count):
                    source_obj = DataSource.query.get(source_ids[i])
                    if not source_obj:
                        add_log(f"数据源[{i+1}]不存在，跳过", 'warning')
                        continue
                    
                    set_task_status(task_id, current_source=f'{i+1}/{source_count}', progress=i)
                    
                    add_log(f"开始抓取 [{i+1}/{source_count}]: {source_names[i]}", 'info')
                    try:
                        new_count = engine.run_source(source_obj)
                        total_new += new_count
                        add_log(f"  -> 完成，新增 {new_count} 条", 'success')
                    except Exception as e:
                        add_log(f"  -> 出错: {str(e)}", 'error')

                add_log(f"全部抓取完成！共新增 {total_new} 条招标信息", 'success')
            except Exception as e:
                add_log(f"抓取出错: {str(e)}", 'error')
                set_task_status(task_id, error=str(e))
            finally:
                set_task_status(task_id, running=False)
                # 更新所有数据源的最后运行时间
                for sid in source_ids:
                    DataSource.query.filter_by(id=sid).update({'last_run': datetime.now()})
                db.session.commit()
                with _global_lock:
                    _current_task_id = None

    thread = threading.Thread(target=run_in_background)
    thread.daemon = True
    thread.start()

    return jsonify({'success': True, 'message': f'已启动 {source_count} 个爬虫任务', 'task_id': task_id})


@spider_bp.route('/status')
@login_required
def status():
    """获取爬虫状态"""
    global _current_task_id
    
    with _global_lock:
        task_id = _current_task_id
    
    task_status = get_task_status(task_id) if task_id else {}
    
    elapsed = 0
    if task_status.get('start_time'):
        elapsed = int(time.time() - task_status['start_time'])
    
    logs = get_logs(30)
    
    return jsonify({
        'running': task_status.get('running', False),
        'current_source': task_status.get('current_source', ''),
        'progress': task_status.get('progress', 0),
        'total': task_status.get('total', 0),
        'logs': logs,
        'elapsed': elapsed,
        'error': task_status.get('error')
    })


@spider_bp.route('/logs')
@login_required
def get_logs_stream():
    """获取完整日志（SSE流式推送）"""
    global _current_task_id
    
    def generate():
        with _global_lock:
            task_id = _current_task_id
        
        for _ in range(60):  # 最多30秒
            logs = get_logs(100)
            task_status = get_task_status(task_id) if task_id else {}
            
            running = task_status.get('running', False)
            
            data = json.dumps({
                'logs': logs, 
                'running': running,
                'current_source': task_status.get('current_source', '')
            }, ensure_ascii=False)
            yield f"data: {data}\n\n"
            
            if not running:
                break
            
            time.sleep(0.5)
        
        # 发送最终状态
        final_data = json.dumps({'logs': get_logs(100), 'running': False, 'done': True}, ensure_ascii=False)
        yield f"data: {final_data}\n\n"

    return Response(generate(), mimetype='text/event-stream')


@spider_bp.route('/stop', methods=['POST'])
@login_required
def stop_spider():
    """停止爬虫"""
    global _current_task_id
    
    with _global_lock:
        task_id = _current_task_id
    
    if task_id:
        set_task_status(task_id, running=False)
    
    with _global_lock:
        _current_task_id = None
    
    return jsonify({'success': True, 'message': '已发送停止信号'})


@spider_bp.route('/test-parse', methods=['POST'])
@login_required
def test_parse():
    """测试解析规则"""
    url = request.form.get('url', '')
    if not url:
        return jsonify({'success': False, 'message': '请提供URL'})

    try:
        engine = SpiderEngine()
        result = engine.test_parse(url)
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})