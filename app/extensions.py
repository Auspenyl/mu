from flask_caching import Cache
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

# SocketIO 延迟初始化（在 init_extensions 中按需创建），避免导入失败影响启动
socketio = None


db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
cache = Cache()
mail = Mail()
limiter = Limiter(key_func=get_remote_address)


def init_extensions(app):
    global socketio
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    cache.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)
    # 延迟初始化 SocketIO：若已安装且配置了 REDIS_URL，则使用消息队列
    try:
        from flask_socketio import SocketIO
        msg_q = app.config.get('REDIS_URL')
        if msg_q:
            socketio = SocketIO(app, cors_allowed_origins="*", message_queue=msg_q)
        else:
            socketio = SocketIO(app, cors_allowed_origins="*")
    except Exception:
        socketio = None
    # 若成功创建 socketio，则注册基础事件处理（加入/离开房间）
    if socketio is not None:
        try:
            from flask_socketio import join_room, leave_room

            @socketio.on('join')
            def _on_join(data):
                room = data.get('room')
                if room:
                    join_room(room)

            @socketio.on('leave')
            def _on_leave(data):
                room = data.get('room')
                if room:
                    leave_room(room)
        except Exception:
            # 如果 socketio 可用但事件注册失败，忽略以避免阻塞启动
            pass
