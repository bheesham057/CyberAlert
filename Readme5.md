# 📁 Project File Structure

=> ESP32 Devkit v1 wifi config:
Name: @bheesham057
password: CyberAlert057


```text
.
├── .vscode/
│   └── settings.json
├── ESP32 v1/
│   ├── config.h
│   └── CyberAlert_ESP32.ino
├── backend/
│   ├── APIs/ (empty)
│   ├── database/
│   │   ├── _pycache_/
│   │   │   └── db.cpython-311.pyc
│   │   ├── cyberalert.db
│   │   └── db.py
│   ├── scanners/
│   │   ├── _pycache_/
│   │   │   ├── message_scanner.cpython-311.pyc
│   │   │   ├── phone_scanner.cpython-311.pyc
│   │   │   ├── qr_scanner.cpython-311.pyc
│   │   │   └── website_scanner-311.pyc
│   │   ├── message_scanner.py
│   │   ├── phone_scanner.py
│   │   ├── qr_scanner.py
│   │   └── website_scanner.py
│   ├── services/ (empty)
│   ├── app.py
│   ├── test_alert_api.py
│   ├── test_dashboard_api.py
│   ├── test_history_api.py
│   ├── test_message_api.py
│   ├── test_phone_api.py
│   ├── test_phone_scanner.py
│   ├── test_qr_api.py
│   ├── test_qe_scanner.py
│   ├── test_website_api.py
│   └── test_website_scanner.py
├── frontend/
│   ├── assets/
│   │   ├── css/
│   │   │   ├── dashboard-extras.css
│   │   │   ├── hardware.css
│   │   │   ├── history.css
│   │   │   ├── input.css
│   │   │   ├── message.css
│   │   │   ├── phone.css
│   │   │   ├── qr.css
│   │   │   ├── securitylearning.css
│   │   │   ├── style.css
│   │   │   ├── tailwind-input.css
│   │   │   ├── tailwind.css
│   │   │   ├── website.css
│   │   ├── imaages/ (empty)
│   │   ├── js/
│   │   │   ├── common.js
│   │   │   ├── dashboard-widget.js
│   │   │   ├── hardware.js
│   │   │   ├── main.js
│   │   │   ├── message.js
│   │   │   ├── package.json
│   │   │   ├── phhoneChecker.js
│   │   │   ├── qrscan.js
│   │   │   └── website.js
│   │   ├── lib/ (empty)
│   │   └── scanners/ (FrontEnd Complete)
│   │   |   ├── history.html
│   │   |   ├── message.html
│   │   |   ├── phone.html
│   │   |   ├── qr.html
│   │   |   └── website.html
│   │── src/
|   │   |   ├── input.css
│   ├── hardware.html
│   ├── index.html
│   │── package.json
│   ├── package-lock.json
│   └── securitylearning.html
└── venv/...
```


cmds _ Commonds Lines:
for run code:                   python backend/app.py
                                python backend/serial_bridge.py for usb portal system

in poroject folder under:       
                        cd "C:\Users\ACS MITHI\Desktop\Cyber _ Alert"
for vertual envirement open:    
                        Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
                        .\venv\Scripts\Activate.ps1
for start flask server:         
                        python backend/app.py
SERVER LINK OR WEB LINK:
                        Running on: http://127.0.0.1:5000
                        Running on: http://cyberalert.local:5000/index.html main host
                        
Page	                URL
Main Dashboard	        http://127.0.0.1:5000/
Hardware Monitor	    http://127.0.0.1:5000/hardware.html
Backend Health Check	http://127.0.0.1:5000/api/health
Scan History API	    http://127.0.0.1:5000/api/history
for server Stop:                Ctrl+C
quick commond:                  cd "C:\Users\ACS MITHI\Desktop\Cyber _ Alert"
                                .\venv\Scripts\Activate.ps1
                                python backend/app.py


