import os
from datetime import datetime

from flask import Flask, request, jsonify

from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, MAX_CONTENT_LENGTH
from models import init_db, insert_file, get_all_files

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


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
    filepath = os.path.join(date_dir, filename)

    base, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(filepath):
        filename = f'{base}_{counter}{ext}'
        filepath = os.path.join(date_dir, filename)
        counter += 1

    file.save(filepath)
    file_size = os.path.getsize(filepath)

    file_id, saved_name = insert_file(filename, filepath, file_size)

    return jsonify({
        'id': file_id,
        'filename': saved_name
    }), 200


@app.route('/files', methods=['GET'])
def list_files():
    files = get_all_files()
    return jsonify(files), 200


@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': '文件超过大小限制，最大 16MB'}), 413


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
