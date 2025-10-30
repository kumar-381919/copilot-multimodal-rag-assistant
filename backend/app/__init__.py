from flask import Flask
from dotenv import load_dotenv
import os

# Explicitly load environment files from the backend package root so behavior is
# deterministic regardless of the process current working directory. This will
# first try `.env` then fall back to `.env.example` if `.env` is not present.
pkg_dir = os.path.dirname(__file__)
backend_root = os.path.abspath(os.path.join(pkg_dir, '..'))
dotenv_path = os.path.join(backend_root, '.env')
dotenv_example = os.path.join(backend_root, '.env.example')

# Try loading .env (do not override existing environment variables)
try:
    loaded = False
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path, override=False)
        loaded = True
    # If there was no .env, try the example file as a convenience for local dev.
    if not loaded and os.path.exists(dotenv_example):
        load_dotenv(dotenv_example, override=False)
        loaded = True
except Exception:
    # If dotenv isn't available or loading fails, proceed without crashing;
    # environment will be whatever the process already has.
    pass

import warnings

# Quiet known LangChain / community deprecation/user warnings to keep test output
# readable for developers. These originate from third-party libs; silencing them
# here reduces noise in CI/dev runs. If you prefer to see them, remove these lines.
warnings.filterwarnings('ignore', message='.*deprecated.*', category=UserWarning)
warnings.filterwarnings('ignore', module='langchain.*')
warnings.filterwarnings('ignore', module='langchain_community.*')

from .routes import auth_routes, chat_routes, ingest_routes


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev')

    # Try to initialize LLMService to surface a helpful startup log of which
    # provider will be used (helps debugging missing env vars).
    try:
        from app.services.llm_service import LLMService
        ls = LLMService()
        app.logger.info(f"LLM service initialized in mode='{getattr(ls,'_mode', 'unknown')}'")
    except Exception as e:
        # don't fail app startup on LLM import errors; log for diagnostics
        try:
            app.logger.warning(f"LLM service init failed: {e}")
        except Exception:
            pass

    # Register blueprints
    app.register_blueprint(auth_routes.bp, url_prefix='/api/auth')
    app.register_blueprint(chat_routes.bp, url_prefix='/api/chat')
    app.register_blueprint(ingest_routes.bp, url_prefix='/api/ingest')

    return app
