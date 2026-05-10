# 初始化数据源
from app import create_app
from app.models import db, DataSource

def init_sources():
    app = create_app()
    with app.app_context():
        # 清空旧数据源
        DataSource.query.delete()
        db.session.commit()

        # 添加数据源
        sources = [
            {
                'name': '中国政府采购网',
                'base_url': 'http://www.ccgp.gov.cn',
                'search_url': 'http://search.ccgp.gov.cn/bxsearch?searchtext=%E5%8F%98%E5%8E%8B%E5%99%A8&bidSort=0&buyerName=&projectId=&pinMu=0&bidType=0&dbselect=bidx&kw_type=1&page=1',
                'page_type': 'html',
                'update_interval': 60,
                'is_active': 1,
            },
            {
                'name': '全国公共资源交易平台',
                'base_url': 'http://www.ggzy.gov.cn',
                'search_url': 'http://www.ggzy.gov.cn/information/html/more.html?category=B07',
                'page_type': 'html',
                'update_interval': 60,
                'is_active': 1,
            },
        ]

        for s in sources:
            ds = DataSource(**s)
            db.session.add(ds)

        db.session.commit()
        print(f'已添加 {len(sources)} 个数据源')

if __name__ == '__main__':
    init_sources()