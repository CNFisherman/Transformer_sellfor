# 爬虫引擎
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from app.models import db, BidInfo, DataSource
from app.services.keyword_filter import get_filter
from config.settings import SPIDER_CONFIG
import time
import json
import re


class SpiderEngine:
    """爬虫引擎"""

    def __init__(self, log_callback=None):
        """
        初始化爬虫引擎
        log_callback: 日志回调函数，接收 (message, level) 参数
        """
        import random
        user_agents = SPIDER_CONFIG['user_agents']
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': random.choice(user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Cache-Control': 'max-age=0',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.filter = get_filter()
        self.log_callback = log_callback or (lambda msg, level: print(f"[{level}] {msg}"))

    def _log(self, message, level='info'):
        """记录日志"""
        self.log_callback(message, level)

    def _get_page(self, url, encoding=None, retries=None):
        """获取页面内容"""
        if retries is None:
            retries = SPIDER_CONFIG['max_retries']
        
        for attempt in range(retries):
            try:
                self._log(f"正在请求: {url[:80]}... (尝试 {attempt+1}/{retries})", 'info')
                response = self.session.get(url, timeout=SPIDER_CONFIG['timeout'])
                response.encoding = encoding or response.apparent_encoding or 'utf-8'
                
                # 检查是否被拦截
                if '频繁' in response.text or '请稍后' in response.text or '访问过于' in response.text:
                    self._log(f"网站拦截请求，尝试等待60秒后重试...", 'warning')
                    import time
                    time.sleep(60)
                    continue
                
                self._log(f"请求成功，页面大小: {len(response.text)} 字节", 'success')
                return response.text
                
            except Exception as e:
                self._log(f"获取页面失败: {str(e)}", 'error')
                if attempt < retries - 1:
                    import time
                    time.sleep(5)
                    continue
        return None

    def _parse_ccgp_list(self, html, source_name):
        """
        解析中国政府采购网列表页
        页面结构: <a href="...">标题</a> 后面跟着日期
        """
        soup = BeautifulSoup(html, 'lxml')
        items = []

        # 查找所有链接，分析父容器
        for a in soup.find_all('a', href=True):
            text = a.get_text(strip=True)
            href = a.get('href', '')

            # 跳过导航链接和无效链接
            if not text or len(text) < 15:
                continue
            if any(x in href for x in ['javascript', '#', '/static/', '/css/', '/js/']):
                continue
            # 必须是完整的URL
            if not href.startswith('http'):
                continue

            # 提取日期 - 在链接后面找
            publish_date = None
            next_sibling = a.find_next_sibling()
            if next_sibling:
                # 尝试从下一个兄弟节点提取日期
                date_text = next_sibling.get_text(strip=True)
                date_match = re.search(r'(\d{4})-(\d{2})-(\d{2})', date_text)
                if date_match:
                    try:
                        publish_date = datetime.strptime(
                            f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}",
                            '%Y-%m-%d'
                        ).date()
                    except:
                        pass

            # 关键词匹配
            matched, keywords = self.filter.match(text)
            if not matched:
                continue

            items.append({
                'title': text,
                'source_url': href,
                'source_name': source_name,
                'publish_date': publish_date,
                'region': self._extract_region(text),
                'key_words': ','.join(keywords),
            })

        return items

    def _parse_bid_list(self, html, source_name):
        """解析招标列表页（通用）"""
        soup = BeautifulSoup(html, 'lxml')
        items = []

        # 尝试多种解析方式
        # 方式1: 政府采购网格式
        if 'ccgp.gov.cn' in source_name or '采购' in source_name:
            items = self._parse_ccgp_list(html, source_name)
            if items:
                return items

        # 方式2: 表格格式
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 2:
                    # 第一个单元格包含链接
                    a = cells[0].find('a')
                    if a:
                        text = a.get_text(strip=True)
                        href = a.get('href', '')
                        if text and href.startswith('http') and len(text) > 10:
                            matched, keywords = self.filter.match(text)
                            if matched:
                                items.append({
                                    'title': text,
                                    'source_url': href,
                                    'source_name': source_name,
                                    'publish_date': self._parse_date_from_cell(cells),
                                    'region': '',
                                })

        # 方式3: 列表格式
        selectors = [
            ('.bid-item', '.title a, h3 a'),
            ('.article-list li', 'a'),
            ('.news-list .item', 'a'),
            ('.list li', 'a'),
        ]

        for container_sel, item_sel in selectors:
            container = soup.select_one(container_sel)
            if container:
                for el in soup.select(container_sel):
                    a = el.select_one(item_sel)
                    if a:
                        text = a.get_text(strip=True)
                        href = a.get('href', '')
                        if text and href.startswith('http') and len(text) > 10:
                            matched, keywords = self.filter.match(text)
                            if matched:
                                items.append({
                                    'title': text,
                                    'source_url': href,
                                    'source_name': source_name,
                                    'publish_date': None,
                                    'region': '',
                                })

        # 去重
        seen = set()
        unique_items = []
        for item in items:
            if item['source_url'] not in seen:
                seen.add(item['source_url'])
                unique_items.append(item)

        return unique_items

    def _parse_date_from_cell(self, cells):
        """从表格单元格提取日期"""
        for cell in cells:
            text = cell.get_text()
            date_match = re.search(r'(\d{4})-(\d{2})-(\d{2})', text)
            if date_match:
                try:
                    return datetime.strptime(
                        f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}",
                        '%Y-%m-%d'
                    ).date()
                except:
                    pass
        return None

    def _extract_region(self, text):
        """从标题提取地区"""
        # 常见省份/城市
        regions = ['北京', '上海', '天津', '重庆', '河北', '山西', '辽宁', '吉林', '黑龙江',
                   '江苏', '浙江', '安徽', '福建', '江西', '山东', '河南', '湖北', '湖南',
                   '广东', '海南', '四川', '贵州', '云南', '陕西', '甘肃', '青海', '台湾',
                   '内蒙古', '广西', '西藏', '宁夏', '新疆', '香港', '澳门', '哈尔滨', '长春',
                   '沈阳', '石家庄', '西安', '成都', '武汉', '郑州', '济南', '南京', '杭州',
                   '长沙', '福州', '南昌', '合肥', '昆明', '兰州', '乌鲁木齐']
        for region in regions:
            if region in text:
                return region
        return ''

    def _parse_bid_detail(self, html):
        """解析招标详情页"""
        soup = BeautifulSoup(html, 'lxml')
        data = {}

        # 提取项目名称
        name_el = soup.select_one('.project-name, .bid-name, h1, .article-title')
        if name_el:
            data['project_name'] = name_el.get_text(strip=True)

        # 提取采购单位
        buyer_els = soup.select('.buyer, .purchaser, .采购单位, .buyer-name')
        for el in buyer_els:
            text = el.get_text()
            if '单位' in text or '公司' in text or '局' in text or '院' in text:
                parts = text.split('：')
                if len(parts) > 1:
                    data['buyer'] = parts[-1].strip()
                    break
                else:
                    data['buyer'] = text.strip()
                    break

        # 提取联系人信息
        content_text = soup.get_text()
        data['contact_name'], data['contact_phone'] = self._extract_contact(content_text)

        # 提取预算金额
        amount_el = soup.select_one('.amount, .budget, .预算, .price, .money')
        if amount_el:
            amount_str = amount_el.get_text()
            data['bid_amount'] = self._extract_amount(amount_str)

        # 提取截止日期
        deadline_el = soup.select_one('.deadline, .截止时间, .报名截止')
        if deadline_el:
            data['deadline_date'] = self._parse_date(deadline_el.get_text())

        return data

    def _extract_contact(self, text):
        """提取联系人信息"""
        contact_name = ''
        contact_phone = ''

        # 电话号码正则
        phone_pattern = r'1[3-9]\d{9}|(?:0\d{2,3}-)?\d{7,8}'
        phones = re.findall(phone_pattern, text)

        # 联系人正则
        name_patterns = [
            r'联系人[：:]\s*([^\s\d\u4e00-\u9fa5]+)',
            r'联系[人]?\s*([\u4e00-\u9fa5]{2,4})',
        ]
        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                contact_name = match.group(1)
                break

        if phones:
            contact_phone = phones[0]

        return contact_name, contact_phone

    def _extract_amount(self, text):
        """提取金额"""
        match = re.search(r'(\d+(?:\.\d+)?)\s*(?:万|元)', text)
        if match:
            value = float(match.group(1))
            if '万' in text:
                return value
            return value / 10000  # 转换为万元
        return None

    def _parse_date(self, date_str):
        """解析日期字符串"""
        if not date_str:
            return None

        formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%Y.%m.%d',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip()[:10], fmt).date()
            except ValueError:
                continue

        return None

    def save_bid(self, bid_data):
        """保存招标信息到数据库"""
        # 检查是否已存在
        existing = BidInfo.query.filter_by(source_url=bid_data.get('source_url')).first()
        if existing:
            return None

        bid = BidInfo(**bid_data)
        db.session.add(bid)
        db.session.commit()
        return bid

    def run_source(self, source):
        """
        运行指定数据源的爬虫
        返回: 新增的招标数量
        """
        if not source.is_active:
            return 0

        new_count = 0

        # 获取列表页
        html = self._get_page(source.search_url)
        if not html:
            self._log(f"无法获取页面: {source.name}", 'error')
            return 0

        # 检查是否被拦截
        if '频繁' in html or '请稍后' in html:
            self._log(f"网站拦截频繁访问，请稍后再试", 'error')
            return 0

        # 解析列表 - 使用自定义选择器或通用解析
        if source.container_selector:
            items = self._parse_custom(html, source)
        else:
            items = self._parse_bid_list(html, source.name)
        
        self._log(f"解析到 {len(items)} 条招标信息", 'info')

        if not items:
            self._log(f"未找到匹配的招标信息，可能关键词不匹配或页面结构变化", 'warning')
            return 0

        # 逐条处理（限制数量避免太慢）
        max_items = min(len(items), 20)
        fetch_detail = SPIDER_CONFIG.get('fetch_detail', False)
        detail_limit = SPIDER_CONFIG.get('detail_limit', 0)
        
        for i, item in enumerate(items[:max_items]):
            try:
                # 获取详情页（可选，默认关闭避免被封禁）
                if fetch_detail and detail_limit > 0 and item.get('source_url') and i < detail_limit:
                    detail_html = self._get_page(item['source_url'])
                    if detail_html and '频繁' not in detail_html:
                        detail_data = self._parse_bid_detail(detail_html)
                        item.update(detail_data)

                # 保存
                saved = self.save_bid(item)
                if saved:
                    new_count += 1
                    self._log(f"  [{i+1}/{max_items}] 新增: {item.get('title', '')[:30]}...", 'success')

                # 请求间隔（避免被拦截）
                time.sleep(SPIDER_CONFIG['request_delay'])

            except Exception as e:
                self._log(f"  [{i+1}/{max_items}] 处理失败: {str(e)}", 'error')
                continue

        return new_count
    
    def _parse_custom(self, html, source):
        """使用自定义选择器解析"""
        soup = BeautifulSoup(html, 'lxml')
        items = []
        
        container_sel = source.container_selector
        title_sel = source.title_selector or 'a'
        date_sel = source.date_selector
        
        # 查找容器
        containers = soup.select(container_sel) if container_sel else [soup.body]
        
        for container in containers:
            # 查找标题
            title_elem = container.select_one(title_sel)
            if not title_elem:
                continue
            
            title = title_elem.get_text(strip=True)
            
            # 过滤短标题
            if len(title) < 10:
                continue
            
            # 关键词过滤
            if source.keyword:
                keywords = [k.strip() for k in source.keyword.split(',')]
                if not any(k in title for k in keywords):
                    continue
            
            # 提取链接
            link_elem = title_elem if title_elem.name == 'a' else container.find('a')
            href = ''
            if link_elem and link_elem.get('href'):
                href = link_elem['href']
                if href.startswith('/'):
                    from urllib.parse import urljoin
                    href = urljoin(source.base_url or source.search_url, href)
            
            # 提取日期
            pub_date = None
            if date_sel:
                date_elem = container.select_one(date_sel)
                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    pub_date = self._parse_date_string(date_text)
            
            if title:
                items.append({
                    'title': title,
                    'source_url': href,
                    'source_name': source.name,
                    'publish_date': pub_date,
                    'region': self._extract_region(title),
                })
        
        return items
    
    def _parse_date_string(self, text):
        """解析日期字符串"""
        import re
        from datetime import datetime
        
        # 常见日期格式
        patterns = [
            r'(\d{4})-(\d{1,2})-(\d{1,2})',
            r'(\d{4})/(\d{1,2})/(\d{1,2})',
            r'(\d{4})\.(\d{1,2})\.(\d{1,2})',
            r'(\d{4})年(\d{1,2})月(\d{1,2})日',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    if '年' in pattern:
                        return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3))).date()
                    else:
                        return datetime.strptime(f"{match.group(1)}-{match.group(2)}-{match.group(3)}", '%Y-%m-%d').date()
                except:
                    pass
        return None

    def test_parse(self, url):
        """测试解析URL"""
        html = self._get_page(url)
        if not html:
            return {'error': '无法获取页面'}

        if '频繁' in html or '请稍后' in html:
            return {'error': '网站拦截频繁访问'}

        soup = BeautifulSoup(html, 'lxml')

        # 尝试解析
        items = self._parse_bid_list(html, '测试')
        return {
            'title': soup.title.string if soup.title else '',
            'item_count': len(items),
            'sample_items': [i.get('title', '')[:50] for i in items[:5]],
        }