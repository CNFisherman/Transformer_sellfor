# 工具函数
from datetime import datetime


def format_date(date, format='%Y-%m-%d'):
    """格式化日期"""
    if not date:
        return ''
    if isinstance(date, str):
        return date
    return date.strftime(format)


def truncate(text, length=50):
    """截断文本"""
    if not text:
        return ''
    if len(text) <= length:
        return text
    return text[:length] + '...'


def parse_date_range(date_str):
    """解析日期范围字符串"""
    if not date_str:
        return None, None

    parts = date_str.split('-')
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return date_str.strip(), None