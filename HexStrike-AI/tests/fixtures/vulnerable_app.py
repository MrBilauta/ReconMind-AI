import hashlib
import marshal
import os
import pickle
import sqlite3
import urllib.request
from pathlib import Path

import requests
import yaml

# Hardcoded Secrets
API_KEY = "sk-live-12345678abcdefghijklmnopqrst"
AWS_SECRET = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
GITHUB_TOKEN = "ghp_1234567890abcdefghijklmnopqrstuvwxyz"
JWT_SECRET = "my-super-secret-jwt-key-that-is-too-long"

def login(user):
    # SQL Injection via f-string
    query = f"SELECT * FROM users WHERE name='{user}'"
    sqlite3.connect("db.sqlite").execute(query)

def login_concat(user):
    # SQL Injection via string concatenation
    query = "SELECT * FROM users WHERE name='" + user + "'"
    sqlite3.connect("db.sqlite").execute(query)

def login_format(user):
    # SQL Injection via format()
    query = f"SELECT * FROM users WHERE name='{user}'"
    sqlite3.connect("db.sqlite").execute(query)

def run_cmd(cmd):
    # Command Injection
    os.system(cmd)

def run_cmd_sub(cmd):
    # Command Injection via subprocess
    import subprocess
    subprocess.run(cmd, shell=True)

def load_pickle(blob):
    # Unsafe Deserialization
    return pickle.loads(blob)

def load_yaml(data):
    # Unsafe Deserialization via yaml.load
    return yaml.load(data)  # without SafeLoader

def load_marshal(data):
    # Unsafe Deserialization via marshal.loads
    return marshal.loads(data)

def read_file(user_input):
    # Path Traversal via open()
    with open(user_input) as f:
        return f.read()

def read_file_path(user_input):
    # Path Traversal via Path()
    p = Path(user_input)
    return p.read_text()

def fetch_url(user_input_url):
    # SSRF via requests.get
    return requests.get(user_input_url)

def fetch_url_urllib(user_input_url):
    # SSRF via urllib.request.urlopen
    return urllib.request.urlopen(user_input_url)

def hash_data(data):
    # Weak Crypto via md5
    h = hashlib.md5(data.encode())
    return h.hexdigest()

def hash_data_sha1(data):
    # Weak Crypto via sha1
    h = hashlib.sha1(data.encode())
    return h.hexdigest()
