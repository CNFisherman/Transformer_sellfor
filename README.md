# 招标信息抓取系统

## 项目简介

变压器行业招标信息智能抓取与管理平台

## 技术栈

- 后端：Flask + SQLAlchemy
- 数据库：SQLite（可迁移到MySQL）
- 前端：Jinja2模板 + Bootstrap5
- 爬虫：Requests + BeautifulSoup + Playwright

## 快速部署

### 方式一：Docker部署（推荐）

```bash
docker-compose up -d
```

### 方式二：Python直运行

```bash
pip install -r requirements.txt
python run.py
```

访问地址：http://localhost:5000

## 目录结构

```
Sellfor/
├── app/                # 应用核心代码
│   ├── __init__.py     # Flask应用工厂
│   ├── models.py       # 数据库模型
│   ├── routes/         # 路由模块
│   ├── spider/         # 爬虫模块
│   ├── services/       # 业务逻辑
│   └── utils/          # 工具函数
├── data/               # SQLite数据库目录
├── config/             # 配置文件
├── static/             # 静态资源
├── templates/          # 前端模板
├── run.py              # 启动入口
└── requirements.txt    # 依赖清单
```

## 主要功能

- [ ] 多数据源招标信息抓取
- [ ] 关键词智能过滤
- [ ] 招标信息搜索与管理
- [ ] 关注跟踪与提醒
- [ ] 数据导出