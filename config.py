import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')

ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg'}

MAX_CONTENT_LENGTH = 16 * 1024 * 1024

DB_PATH = os.path.join(BASE_DIR, 'files.db')
