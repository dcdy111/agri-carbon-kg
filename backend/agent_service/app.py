"""
碳汇智能对话系统 - Flask 应用入口
中国国际大学生创新大赛（2026）
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from api.routes import api_bp
from api.chat import chat_bp
from api.doc_import import doc_bp
from celery_app import celery_init
from config.settings import Settings

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")
load_dotenv(Path(__file__).resolve().parent / ".env")

settings = Settings()


def create_app():
    """创建 Flask 应用实例"""
    app = Flask(__name__)

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    app.config.from_object(settings)

    celery_init(app)

    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(chat_bp, url_prefix='/api/chat')
    app.register_blueprint(doc_bp, url_prefix='/api/doc')

    @app.route('/health')
    def health_check():
        """健康检查接口"""
        return jsonify({
            'status': 'healthy',
            'service': 'carbon-sink-agent',
            'version': '1.0.0'
        })

    @app.route('/')
    def index():
        """前端页面入口"""
        frontend_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend')
        return send_from_directory(frontend_dir, 'index.html')

    @app.route('/frontend/<path:filename>')
    def serve_frontend(filename):
        """提供前端静态文件"""
        frontend_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend')
        return send_from_directory(frontend_dir, filename)

    logger.info("Flask 应用初始化完成")

    return app


app = create_app()

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)
