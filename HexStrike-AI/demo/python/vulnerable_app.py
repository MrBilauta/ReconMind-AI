import sqlite3
import os
import pickle
import requests
import hashlib

# Hardcoded API Key
API_KEY = "sk-live-55556666777788889999aaaabbbbcccc"

def process_login(username):
    # SQL Injection via f-string query in sqlite3
    db = sqlite3.connect("users.db")
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor = db.execute(query)
    return cursor.fetchall()

def execute_user_command(user_cmd):
    # Command Injection via os.system
    os.system(user_cmd)

def restore_session(session_bytes):
    # Unsafe Deserialization via pickle.loads
    return pickle.loads(session_bytes)

def fetch_external_resource(user_url):
    # SSRF via requests.get
    return requests.get(user_url)

def get_data_hash(data):
    # Weak Crypto via md5
    hasher = hashlib.md5(data.encode())
    return hasher.hexdigest()
