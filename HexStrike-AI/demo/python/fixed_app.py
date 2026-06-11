import sqlite3
import subprocess
import json
import urllib.parse
import hashlib
import os

# Secrets loaded from environment variables
API_KEY = os.getenv("HEXSTRIKE_API_KEY")

def process_login(username):
    # Fixed: Use parameterized queries to prevent SQL Injection
    db = sqlite3.connect("users.db")
    query = "SELECT * FROM users WHERE username = ?"
    cursor = db.execute(query, (username,))
    return cursor.fetchall()

def execute_user_command(user_cmd):
    # Fixed: Use subprocess.run with arguments list and shell=False to prevent Command Injection
    # We strictly enforce only executing predefined safe commands
    if user_cmd not in ["status", "version"]:
        raise ValueError("Unauthorized command")
    subprocess.run(["systemctl", user_cmd], shell=False)

def restore_session(session_json_str):
    # Fixed: Use secure JSON parsing instead of pickle
    return json.loads(session_json_str)

def fetch_external_resource(user_url):
    # Fixed: Validate URL protocol, domain, and restrict local loopback requests to prevent SSRF
    parsed_url = urllib.parse.urlparse(user_url)
    if parsed_url.scheme not in ["http", "https"]:
        raise ValueError("Invalid scheme")
    if parsed_url.hostname in ["localhost", "127.0.0.1", "169.254.169.254"]:
        raise ValueError("Forbidden hostname")
    return requests.get(user_url)

def get_data_hash(data):
    # Fixed: Use strong SHA-256 hashing instead of MD5
    hasher = hashlib.sha256(data.encode())
    return hasher.hexdigest()
