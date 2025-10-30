from flask import Blueprint, request, jsonify
from app.services.ingest_service import IngestService
from app.utils.auth_utils import get_user_from_request
import os
from app.utils.file_utils import allowed_file, ensure_user_upload_dir, save_uploaded_file, is_file_size_allowed, virus_scan_placeholder


UPLOAD_BASE = os.getenv('UPLOAD_BASE', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

bp = Blueprint('ingest', __name__)
ingester = IngestService()


def _namespaced_collection(user_payload, collection):
    user_id = user_payload.get('user_id') if user_payload else 'anon'
    return f"user_{user_id}_{collection}"


@bp.route('/ingest/file', methods=['POST'])
def ingest_file():
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401

    data = request.json or {}
    path = data.get('path')
    collection = data.get('collection', 'default')
    if not path or not os.path.exists(path):
        return jsonify({'ok': False, 'error': 'path missing or not found'}), 400
    ns = _namespaced_collection(user, collection)
    count = ingester.ingest_file(path, ns)
    return jsonify({'ok': True, 'count': count})


@bp.route('/upload', methods=['POST'])
def upload_and_ingest():
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401

    if 'file' not in request.files:
        return jsonify({'ok': False, 'error': 'no file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'ok': False, 'error': 'no selected file'}), 400
    if not allowed_file(file.filename):
        return jsonify({'ok': False, 'error': 'file type not allowed'}), 400
    if not is_file_size_allowed(file):
        return jsonify({'ok': False, 'error': 'file too large'}), 400

    upload_dir = ensure_user_upload_dir(UPLOAD_BASE, user.get('user_id'))
    path = save_uploaded_file(file, upload_dir)
    # virus scan placeholder
    if not virus_scan_placeholder(path):
        return jsonify({'ok': False, 'error': 'file failed virus scan'}), 400

    collection = _namespaced_collection(user, 'default')
    count = ingester.ingest_file(path, collection)
    return jsonify({'ok': True, 'path': path, 'count': count})


@bp.route('/ingest/knowledge_base', methods=['POST'])
def ingest_knowledge_base():
    user = get_user_from_request()
    if not user:
        return jsonify({'ok': False, 'error': 'unauthorized'}), 401

    data = request.json or {}
    kb_dir = data.get('dir', 'knowledge_base')
    collection = data.get('collection', 'default')
    if not os.path.exists(kb_dir):
        return jsonify({'ok': False, 'error': 'dir not found'}), 400
    total = 0
    ns = _namespaced_collection(user, collection)
    for root, _, files in os.walk(kb_dir):
        for f in files:
            path = os.path.join(root, f)
            total += ingester.ingest_file(path, ns)
    return jsonify({'ok': True, 'count': total})
