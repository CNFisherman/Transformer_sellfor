# 关键词过滤服务
from app.models import KeyWord


class KeywordFilter:
    """关键词过滤器"""

    def __init__(self):
        self._load_keywords()

    def _load_keywords(self):
        """加载关键词配置"""
        keywords = KeyWord.query.filter_by(is_active=1).all()
        self.include_words = [kw.word for kw in keywords if kw.word_type == 'include']
        self.exclude_words = [kw.word for kw in keywords if kw.word_type == 'exclude']

    def reload(self):
        """重新加载关键词"""
        self._load_keywords()

    def match(self, text):
        """
        判断文本是否匹配关键词
        返回: (是否匹配, 匹配的关键词列表)
        """
        if not text:
            return False, []

        matched_include = []
        for word in self.include_words:
            if word in text:
                matched_include.append(word)

        if not matched_include:
            return False, []

        # 检查排除词
        for word in self.exclude_words:
            if word in text:
                return False, []

        return True, matched_include

    def get_match_keywords(self, text):
        """获取文本中匹配的所有关键词"""
        matched = []
        for word in self.include_words + self.exclude_words:
            if word in text:
                matched.append(word)
        return matched


# 全局单例
_filter_instance = None


def get_filter():
    global _filter_instance
    if _filter_instance is None:
        _filter_instance = KeywordFilter()
    return _filter_instance