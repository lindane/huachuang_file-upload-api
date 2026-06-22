import os
from datetime import datetime

from flask import Flask, request, jsonify, send_from_directory

from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, MAX_CONTENT_LENGTH
from models import init_db, insert_file, get_all_files, get_files_by_type, get_file_by_id, delete_file

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


MIME_TYPES = {
    'txt': 'text/plain',
    'pdf': 'application/pdf',
    'png': 'image/png',
    'jpg': 'image/jpeg'
}


def get_content_type(filename):
    ext = filename.rsplit('.', 1)[1].lower()
    return MIME_TYPES.get(ext, 'application/octet-stream')


def generate_unique_filename(date_dir, filename):
    base, ext = os.path.splitext(filename)
    candidate = filename
    counter = 1
    while os.path.exists(os.path.join(date_dir, candidate)):
        candidate = f'{base}_{counter}{ext}'
        counter += 1
    return candidate


def format_size(size_bytes):
    if size_bytes >= 1024 * 1024:
        return f'{round(size_bytes / (1024 * 1024), 1)} MB'
    else:
        return f'{round(size_bytes / 1024, 1)} KB'


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': '未找到文件字段'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的文件类型，仅允许 .txt .pdf .png .jpg'}), 400

    date_str = datetime.now().strftime('%Y-%m-%d')
    date_dir = os.path.join(UPLOAD_FOLDER, date_str)
    os.makedirs(date_dir, exist_ok=True)

    filename = file.filename

    unique_filename = generate_unique_filename(date_dir, filename)
    filepath = os.path.join(date_dir, unique_filename)

    file.save(filepath)
    file_size = os.path.getsize(filepath)

    file_id, saved_name = insert_file(unique_filename, filepath, file_size)

    return jsonify({
        'id': file_id,
        'filename': saved_name
    }), 200


@app.route('/upload/batch', methods=['POST'])
def upload_batch():
    files = request.files.getlist('files')

    if not files:
        return jsonify({'error': '未找到文件字段'}), 400

    date_str = datetime.now().strftime('%Y-%m-%d')
    date_dir = os.path.join(UPLOAD_FOLDER, date_str)
    os.makedirs(date_dir, exist_ok=True)

    success = []
    failed = []

    for file in files:
        if file.filename == '':
            failed.append({'filename': '', 'reason': '未选择文件'})
            continue

        if not allowed_file(file.filename):
            failed.append({'filename': file.filename, 'reason': '不支持的文件类型，仅允许 .txt .pdf .png .jpg'})
            continue

        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)

        if file_size > MAX_CONTENT_LENGTH:
            failed.append({'filename': file.filename, 'reason': '文件超过大小限制，最大 16MB'})
            continue

        unique_filename = generate_unique_filename(date_dir, file.filename)
        filepath = os.path.join(date_dir, unique_filename)

        file.save(filepath)
        saved_size = os.path.getsize(filepath)

        file_id, saved_name = insert_file(unique_filename, filepath, saved_size)
        success.append({'id': file_id, 'filename': saved_name})

    return jsonify({
        'success': success,
        'failed': failed
    }), 200


@app.route('/files', methods=['GET'])
def list_files():
    file_type = request.args.get('type')
    if file_type:
        files = get_files_by_type(file_type)
    else:
        files = get_all_files()
    for f in files:
        f['size'] = format_size(f['size'])
    return jsonify(files), 200


@app.route('/files/<file_id>', methods=['GET'])
def download_file(file_id):
    file_info = get_file_by_id(file_id)
    if not file_info:
        return jsonify({'error': '文件不存在'}), 404

    directory = os.path.dirname(file_info['filepath'])
    filename = os.path.basename(file_info['filepath'])
    mimetype = get_content_type(file_info['filename'])

    return send_from_directory(
        directory,
        filename,
        as_attachment=True,
        download_name=file_info['filename'],
        mimetype=mimetype
    )


@app.route('/files/<file_id>', methods=['DELETE'])
def delete_file_route(file_id):
    file_info = get_file_by_id(file_id)
    if not file_info:
        return jsonify({'error': '文件不存在'}), 404

    if os.path.exists(file_info['filepath']):
        os.remove(file_info['filepath'])

    delete_file(file_id)

    return jsonify({
        'message': '删除成功',
        'id': file_id,
        'filename': file_info['filename']
    }), 200


@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': '文件超过大小限制，最大 16MB'}), 413


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
