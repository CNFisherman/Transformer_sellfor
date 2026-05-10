# 网站解析器路由
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from app.services.parser import PageParser
import requests
from bs4 import BeautifulSoup
import traceback

parser_bp = Blueprint('parser', __name__)


@parser_bp.route('/analyze')
@login_required
def analyze():
    """网站解析分析页面"""
    url = request.args.get('url', '')
    return render_template('parser/analyze.html', url=url)


@parser_bp.route('/api/analyze', methods=['POST'])
@login_required
def analyze_api():
    """分析网页结构"""
    url = request.form.get('url', '')
    
    if not url:
        return jsonify({'success': False, 'message': '请提供URL'})
    
    try:
        # 获取网页内容
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.encoding = response.apparent_encoding or 'utf-8'
        
        html = response.text
        soup = BeautifulSoup(html, 'lxml')
        
        result = {
            'success': True,
            'url': url,
            'status_code': response.status_code,
            'page_size': len(html),
            'title': soup.title.string if soup.title else '',
            'encoding': response.encoding,
        }
        
        # 分析页面结构
        structures = analyze_structure(soup)
        result['structures'] = structures
        
        # 尝试自动检测列表容器
        list_containers = detect_list_containers(soup)
        result['list_containers'] = list_containers
        
        # 尝试检测标题、链接、日期等元素
        items = detect_items(soup)
        result['detected_items'] = items
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取页面失败: {str(e)}',
            'error': traceback.format_exc()
        })


@parser_bp.route('/api/parse', methods=['POST'])
@login_required
def parse_api():
    """使用指定规则解析页面"""
    url = request.form.get('url', '')
    container_selector = request.form.get('container_selector', '')
    title_selector = request.form.get('title_selector', '')
    link_selector = request.form.get('link_selector', '')
    date_selector = request.form.get('date_selector', '')
    date_format = request.form.get('date_format', '')
    keyword = request.form.get('keyword', '')
    
    if not url:
        return jsonify({'success': False, 'message': '请提供URL'})
    
    try:
        parser = PageParser(url)
        
        items = parser.parse(
            container_selector=container_selector,
            title_selector=title_selector,
            link_selector=link_selector,
            date_selector=date_selector,
            date_format=date_format,
            keyword=keyword
        )
        
        return jsonify({
            'success': True,
            'items': items,
            'count': len(items)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'解析失败: {str(e)}'
        })


def analyze_structure(soup):
    """分析页面结构"""
    structures = []
    
    # 分析常见的列表容器
    list_tags = ['ul', 'ol', 'table', 'div']
    for tag in list_tags:
        elements = soup.find_all(tag)
        if elements:
            # 按class分组
            by_class = {}
            for el in elements:
                cls = tuple(el.get('class', []) or ['no-class'])
                if cls not in by_class:
                    by_class[cls] = []
                by_class[cls].append(el)
            
            for cls, els in by_class.items():
                if len(els) >= 2:  # 至少有2个相同class的元素
                    sample = els[0]
                    structures.append({
                        'tag': tag,
                        'class': ' '.join(cls),
                        'count': len(els),
                        'has_anchor': bool(sample.find('a')),
                        'has_text': bool(sample.get_text(strip=True))
                    })
    
    return structures


def detect_list_containers(soup):
    """检测可能的列表容器"""
    containers = []
    
    # 查找包含多个链接的容器
    for container in soup.find_all(['div', 'ul', 'table']):
        links = container.find_all('a', href=True)
        if 3 <= len(links) <= 50:  # 3-50个链接比较可能是列表
            first_link = links[0]
            containers.append({
                'selector': get_selector(container),
                'tag': container.name,
                'class': ' '.join(container.get('class', [])),
                'link_count': len(links),
                'sample_text': first_link.get_text(strip=True)[:50]
            })
    
    # 按链接数量排序
    containers.sort(key=lambda x: x['link_count'], reverse=True)
    return containers[:10]  # 返回前10个


def detect_items(soup):
    """检测招标信息相关元素"""
    items = []
    
    # 查找包含关键词的元素
    keywords = ['招标', '采购', '公告', '中标', '投标', '项目']
    
    for kw in keywords:
        elements = soup.find_all(string=lambda s: s and kw in s if s else False)
        for el in elements[:3]:  # 每个关键词最多取3个
            parent = el.parent
            if parent:
                items.append({
                    'keyword': kw,
                    'parent_tag': parent.name,
                    'parent_class': ' '.join(parent.get('class', [])),
                    'text': el.strip()[:50]
                })
    
    return items


def get_selector(element):
    """生成元素的CSS选择器"""
    if element.get('id'):
        return f"#{element['id']}"
    
    cls = element.get('class', [])
    if cls:
        return f"{element.name}.{'.'.join(cls)}"
    
    return element.name


@parser_bp.route('/api/test-selector', methods=['POST'])
@login_required
def test_selector():
    """测试选择器"""
    url = request.form.get('url', '')
    selector = request.form.get('selector', '')
    elem_type = request.form.get('type', 'container')
    
    if not url or not selector:
        return jsonify({'success': False, 'message': '缺少参数'})
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.encoding = response.apparent_encoding or 'utf-8'
        
        soup = BeautifulSoup(response.text, 'lxml')
        elements = soup.select(selector)
        
        return jsonify({
            'success': True,
            'count': len(elements),
            'samples': [
                elem.get_text(strip=True)[:100] 
                for elem in elements[:5]
            ]
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
