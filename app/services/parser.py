# 网页解析服务
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import re


class PageParser:
    """网页解析器"""
    
    def __init__(self, url):
        self.url = url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        })
    
    def fetch(self):
        """获取页面"""
        response = self.session.get(self.url, timeout=30)
        response.encoding = response.apparent_encoding or 'utf-8'
        return response.text
    
    def parse(self, container_selector='', title_selector='', link_selector='',
              date_selector='', date_format='', keyword=''):
        """
        解析页面提取招标信息
        
        Args:
            container_selector: 列表容器选择器，如 'div.list', 'ul.news-list'
            title_selector: 标题选择器，如 'a.title', 'h3'
            link_selector: 链接选择器，如 'a'
            date_selector: 日期选择器，如 '.date', 'span.time'
            date_format: 日期格式，如 '%Y-%m-%d'
            keyword: 关键词过滤
        
        Returns:
            list: 招标信息列表
        """
        html = self.fetch()
        soup = BeautifulSoup(html, 'lxml')
        
        items = []
        
        # 确定容器选择器
        if container_selector:
            containers = soup.select(container_selector)
        else:
            # 尝试自动检测
            containers = self._detect_containers(soup)
        
        for container in containers:
            # 提取标题
            title_elem = container.select_one(title_selector) if title_selector else \
                        container.find('a') or container.find(['h2', 'h3', 'h4'])
            
            if not title_elem:
                continue
            
            title = title_elem.get_text(strip=True)
            
            # 关键词过滤
            if keyword and not any(k in title for k in keyword.split(',')):
                continue
            
            # 提取链接
            if link_selector:
                link_elem = container.select_one(link_selector)
            else:
                link_elem = title_elem if title_elem.name == 'a' else container.find('a')
            
            link = ''
            if link_elem and link_elem.get('href'):
                link = link_elem['href']
                # 处理相对链接
                if link.startswith('/'):
                    from urllib.parse import urljoin
                    link = urljoin(self.url, link)
            
            # 提取日期
            date_str = ''
            if date_selector:
                date_elem = container.select_one(date_selector)
                if date_elem:
                    date_str = date_elem.get_text(strip=True)
            else:
                # 尝试自动检测日期
                date_str = self._extract_date(container)
            
            # 解析日期
            pub_date = None
            if date_str:
                pub_date = self._parse_date(date_str)
            
            if title and (link or pub_date):
                items.append({
                    'title': title,
                    'url': link,
                    'publish_date': pub_date.strftime('%Y-%m-%d') if pub_date else '',
                    'date_text': date_str
                })
        
        return items
    
    def _detect_containers(self, soup):
        """自动检测列表容器"""
        # 查找包含多个链接的div/ul
        for tag in ['div', 'ul', 'table']:
            for el in soup.find_all(tag):
                links = el.find_all('a', href=True)
                if 3 <= len(links) <= 100:
                    return [el]
        return [soup.body] if soup.body else [soup]
    
    def _extract_date(self, container):
        """从容器中提取日期文本"""
        # 常见日期模式
        date_patterns = [
            r'\d{4}-\d{1,2}-\d{1,2}',
            r'\d{4}/\d{1,2}/\d{1,2}',
            r'\d{4}\.\d{1,2}\.\d{1,2}',
            r'\d{4}年\d{1,2}月\d{1,2}日',
        ]
        
        text = container.get_text()
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group()
        
        return ''
    
    def _parse_date(self, date_str):
        """解析日期字符串"""
        # 常见格式
        formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%Y.%m.%d',
            '%Y年%m月%d日',
            '%Y-%m-%d %H:%M',
            '%Y/%m/%d %H:%M',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        return None
