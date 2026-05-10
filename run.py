# Flask应用入口
from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False  # 禁用debug避免watchdog问题
    )