import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(BASE_DIR)
sys.path.insert(0, PARENT_DIR)

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'retail_billing.settings')
django.setup()

from django.test import Client

client = Client()

# 1. Landing Page
res_home = client.get('/')
assert res_home.status_code == 200, f"Home returned {res_home.status_code}"
content_home = res_home.content.decode('utf-8')
assert 'orange' not in content_home.lower(), "Found 'orange' in home page!"
assert 'f97316' not in content_home.lower(), "Found '#f97316' in home page!"
assert 'from-red-600' in content_home or 'from-red-500' in content_home, "Missing red gradient in home page!"
print("PASS: Home page HTTP 200, zero orange, rich red gradients active.")

# 2. Login Page
res_login = client.get('/accounts/login/')
assert res_login.status_code == 200, f"Login returned {res_login.status_code}"
content_login = res_login.content.decode('utf-8')
assert 'orange' not in content_login.lower(), "Found 'orange' in login page!"
assert 'f97316' not in content_login.lower(), "Found '#f97316' in login page!"
assert 'brand-gradient-bg' in content_login, "Missing brand gradient in login page!"
print("PASS: Login page HTTP 200, zero orange, rich red gradients active.")

print("--- ALL TESTS PASSED! ---")
