from app import app

if __name__ == '__main__':
    print("启动无 HTTPS 模式 (方便局域网访问)...")
    print("请访问: http://localhost:5000 或 http://<本机IP>:5000")
    # 去掉了 ssl_context='adhoc'，避免证书警告
    app.run(debug=True, host='0.0.0.0', port=5000)
