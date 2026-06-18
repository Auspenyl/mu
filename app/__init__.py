import os

from flask import Flask, render_template, send_from_directory

from config import config_map
from .extensions import init_extensions


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    app.config['JSON_AS_ASCII'] = False
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(config_map.get(env_name, config_map["development"]))

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    init_extensions(app)
    
    from app.utils.logger import setup_logger
    setup_logger(app)
    
    # 配置 login_manager
    from .extensions import login_manager
    login_manager.login_view = 'views.login_page'  # type: ignore[assignment]
    login_manager.login_message = '请先登录'
    login_manager.login_message_category = 'warning'
    
    # 强制导入一次模型，以便 SQLAlchemy 知道它们的存在，从而能被 flask-migrate 感知到
    import app.models as _models  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return User.query.get(int(user_id))
        
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
        
    # 注册蓝图
    from app.errors import errors
    from app.listings import listings
    from app.search import search
    from app.views import views
    from app.services import services
    from app.auth import auth
    from app.appointments import appointments
    from app.contracts import contracts
    from app.payments import payments
    from app.wallet import wallet
    from app.community import community_bp
    from app.notifications import notifications_bp
    from app.ai import ai_bp

    app.register_blueprint(errors)
    app.register_blueprint(listings)
    app.register_blueprint(search)
    app.register_blueprint(views)
    app.register_blueprint(services)
    app.register_blueprint(auth)
    app.register_blueprint(appointments)
    app.register_blueprint(contracts)
    app.register_blueprint(payments)
    app.register_blueprint(wallet)
    app.register_blueprint(community_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(ai_bp)

    @app.route("/", methods=['GET'])
    def home():
        from app.models import Listing, Post
        # 获取推荐房源（最新发布的3个可用房源）
        featured_listings = Listing.query.filter_by(status='available').order_by(Listing.created_at.desc()).limit(3).all()
        # 获取最新社区动态（最新发布的3个帖子）
        recent_posts = Post.query.order_by(Post.created_at.desc()).limit(3).all()
        return render_template("dashboard/index.html", featured_listings=featured_listings, recent_posts=recent_posts)

    @app.route("/health", methods=['GET'])
    def health_check():
        return {"status": "ok", "service": "smart-rental"}
    
    # 直接在主应用里写测试路由，完全绕过蓝图！
    @app.route("/test-services-direct", methods=['GET'])
    def test_services_direct():
        from flask_login import current_user
        from app.models.leasing import MaintenanceRequest, Complaint, Listing, Contract
        from flask import render_template
        
        if not current_user.is_authenticated:
            return "请先登录"
        
        print("=== DIRECT TEST ===")
        print(f"用户: {current_user.username}, ID: {current_user.id}, 角色: {current_user.role}")
        
        listing = None
        maintenance_requests = []
        complaints = []
        
        class FakeReq:
            def __init__(self, category, description, status, created_at):
                self.category = category
                self.description = description
                self.status = status
                self.created_at = created_at
        
        class FakeComp:
            def __init__(self, complaint_type, description, status, created_at):
                self.complaint_type = complaint_type
                self.description = description
                self.status = status
                self.created_at = created_at
        
        maintenance_requests = [
            FakeReq("水电维修", "测试假数据-水龙头漏水", "pending", "2026-05-31 01:00:00"),
            FakeReq("家电故障", "测试假数据-空调不制冷", "in_progress", "2026-05-31 02:00:00")
        ]
        complaints = [
            FakeComp("landlord", "测试假数据-房东反应慢", "pending", "2026-05-31 03:00:00")
        ]
        print(f"硬编码: 报修 {len(maintenance_requests)}, 投诉 {len(complaints)}")
        
        try:
            if current_user.role == 'tenant':
                contract = Contract.query.filter_by(tenant_id=current_user.id, status='active').first()
                if contract:
                    listing = Listing.query.get(contract.listing_id)
                db_maintenance = MaintenanceRequest.query.filter_by(tenant_id=current_user.id).order_by(MaintenanceRequest.created_at.desc()).all()
                db_complaints = Complaint.query.filter_by(tenant_id=current_user.id).order_by(Complaint.created_at.desc()).all()
                print(f"数据库: 报修 {len(db_maintenance)}, 投诉 {len(db_complaints)}")
                if db_maintenance:
                    maintenance_requests = db_maintenance
                if db_complaints:
                    complaints = db_complaints
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
        
        print(f"最终: 报修 {len(maintenance_requests)}, 投诉 {len(complaints)}")
        print("=== END DIRECT TEST ===")
        return render_template('services.html',
                             listing=listing,
                             maintenance_requests=maintenance_requests,
                             complaints=complaints)

    return app
