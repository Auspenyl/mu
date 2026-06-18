import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

from app import create_app
import app.extensions as extensions

app = create_app()

if __name__ == "__main__":
    # 默认关闭 reloader，避免开发模式下父/子进程重复启动引起的噪声与误判
    use_reloader = os.getenv("FLASK_USE_RELOADER", "0") == "1"
    if extensions.socketio is not None:
        # 使用 SocketIO 运行，支持 WebSocket（如果已初始化）
        extensions.socketio.run(app, host="0.0.0.0", port=5000, use_reloader=use_reloader)
    else:
        app.run(host="0.0.0.0", port=5000, use_reloader=use_reloader)
