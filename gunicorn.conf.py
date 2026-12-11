import multiprocessing
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# Multi-process + threaded workers to bypass Python GIL for 500+ concurrent users
workers = int(os.environ.get('WEB_CONCURRENCY', min(8, max(4, multiprocessing.cpu_count() * 2 + 1))))
worker_class = "gthread"
threads = int(os.environ.get('GUNICORN_THREADS', 16))

# Connection queue & keep-alive tuning
backlog = 2048
keepalive = 5
timeout = 60
graceful_timeout = 30

# Recycle workers periodically to prevent memory bloat
max_requests = 2000
max_requests_jitter = 200

accesslog = "-"
errorlog = "-"
loglevel = "info"
