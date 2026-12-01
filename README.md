<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:0ea5e9,100:ef4444&height=220&section=header&text=CyberAlert&fontSize=80&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Detect.%20Analyze.%20Alert.%20Stay%20Protected.&descAlignY=60&descSize=20" alt="CyberAlert banner" />

<a href="https://github.com/bheesham057/CyberAlert">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=3000&pause=800&color=0EA5E9&center=true&vCenter=true&width=700&lines=Scan+suspicious+websites+%F0%9F%8C%90;Expose+scam+messages+%F0%9F%92%AC;Check+shady+phone+numbers+%F0%9F%93%9E;Inspect+QR+codes+before+you+scan+%F0%9F%93%B7;Get+physical+alerts+via+ESP32+%F0%9F%9A%A8" alt="Typing animation" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=for-the-badge&logo=flask&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-Frontend-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-Hardware-E7352C?style=for-the-badge&logo=espressif&logoColor=white)
![Kivy](https://img.shields.io/badge/Kivy-Android-4CAF50?style=for-the-badge&logo=android&logoColor=white)

![Status](https://img.shields.io/badge/status-in%20development-orange?style=flat-square)
![Purpose](https://img.shields.io/badge/purpose-educational-blueviolet?style=flat-square)
![License](https://img.shields.io/badge/license-not%20selected-lightgrey?style=flat-square)
![PRs](https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat-square)

**A multi-module cybersecurity awareness and threat detection platform.**
Paste a link, message, number, or QR code, and get a clear risk verdict with explanations.

[🚀 Quick Start](#-quick-start) • [🧩 Modules](#-scanner-modules) • [🏗️ Architecture](#%EF%B8%8F-architecture) • [🔌 Hardware](#-esp32-hardware-alerts) • [🧪 Testing](#-testing) • [👥 Team](#-the-team)

</div>

---

## 📖 What is CyberAlert?

We all get weird links, "you won a prize!" texts, unknown callers, and QR codes stuck on random walls. **CyberAlert** puts all of those checks in one place and explains *why* something looks risky, in plain language.

It combines:

- 🐍 a **Flask backend** with dedicated scanner modules
- 🖥️ a **web dashboard** with scan history and alerts
- 📱 an **Android app** built with Kivy / KivyMD
- 🔌 an **ESP32 hardware alert box** with LCD, LEDs, and a buzzer

> 🎯 **Mission:** make cybersecurity awareness accessible, understandable, and practical.

---

## ✨ Key Features

| | Feature | What it does |
|---|---|---|
| 🌐 | **Website Scanner** | Checks URLs for HTTPS, domain traits, and suspicious patterns |
| 💬 | **Message Scanner** | Spots scam wording, phishing language, and shady links |
| 📞 | **Phone Scanner** | Looks up available info and warning indicators for a number |
| 📷 | **QR Scanner** | Decodes QR content and examines any URL inside |
| 🚦 | **Risk Assessment** | Categorized results with reasons and safety tips |
| 📊 | **Dashboard** | Central overview of system activity |
| 🕘 | **Scan History** | Keeps records of previous scans |
| 🚨 | **Alert System** | Warnings for potentially suspicious content |
| 🔌 | **ESP32 Integration** | Physical alerts via display, LEDs, and buzzer |
| 📱 | **Android App** | Mobile access to CyberAlert |

<sub>*Feature availability depends on the current implementation and configuration of each module.*</sub>

---

## 🧩 Scanner Modules

<details open>
<summary><b>🌐 Website Scanner</b></summary>

<br/>

Analyzes submitted URLs using available security indicators:

- 🔒 HTTPS availability
- 🏷️ Domain-related characteristics
- 🕵️ Suspicious URL patterns
- 🗃️ Threat intelligence / database indicators
- 🎭 Potentially misleading addresses

> ⚠️ **Heads up:** HTTPS alone does **not** mean a website is trustworthy.

</details>

<details>
<summary><b>💬 Message Scanner</b></summary>

<br/>

Looks for indicators such as:

- 🎁 Suspicious promotional messages
- 🪪 Unusual requests for personal information
- 🎣 Phishing language
- 🔗 Suspicious links
- 🤥 Misleading offers and claims

Returns a risk assessment, the reasons behind it, and safety suggestions.

</details>

<details>
<summary><b>📞 Phone Scanner</b></summary>

<br/>

Examines submitted phone numbers using available information and indicators to help users recognize suspicious activity.

> ℹ️ Phone ownership data is not guaranteed to be available. CyberAlert does not claim to identify every number's owner.

</details>

<details>
<summary><b>📷 QR Scanner</b></summary>

<br/>

Extracts what's encoded in a QR code and tells you whether it contains:

- 🌐 a website URL
- 📝 plain text
- 📦 other encoded content

Where supported, extracted URLs are checked for suspicious indicators.

> 🛑 Always verify a destination before opening it.

</details>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U([👤 User]) --> W[🖥️ Web Frontend]
    U --> A[📱 Android App]
    W --> B{{🐍 Flask Backend}}
    A --> B
    B --> S1[🌐 Website Scanner]
    B --> S2[💬 Message Scanner]
    B --> S3[📞 Phone Scanner]
    B --> S4[📷 QR Scanner]
    B --> D[(🗄️ SQLite DB)]
    B -- USB Serial --> E[🔌 ESP32 Alert Box]
    E --> L[📟 LCD]
    E --> LED[🔴🔵🟢 LEDs]
    E --> BZ[🔔 Buzzer]
```

| Layer | Responsibility |
|---|---|
| **Frontend** | Scanner pages, dashboard, history, alert presentation |
| **Backend** | Flask app, scanner modules, API, database operations, alert management |
| **Database** | Scan history and supported application records |
| **Android** | Mobile access to CyberAlert functionality |
| **Hardware** | ESP32 + LCD + LEDs + buzzer, fed over serial |

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| 🐍 Python | Backend and scanning logic |
| 🌶️ Flask | Backend web framework |
| 🧱 HTML + ⚡ JavaScript | Frontend structure and behavior |
| 🎨 Tailwind CSS | Frontend styling |
| 🗄️ SQLite | Local database |
| 🔌 ESP32 + Arduino IDE + C++ | Hardware controller and firmware |
| 📱 Kivy / KivyMD | Android app |
| 📦 Buildozer | Android packaging |
| 🐙 Git & GitHub | Version control and hosting |

---

## 📂 Project Structure

> Intended high-level layout. Actual files may vary as development progresses.

```text
CyberAlert/
│
├── backend/
│   ├── app.py
│   ├── database/
│   │   └── db.py
│   ├── scanners/
│   │   ├── website_scanner.py
│   │   ├── message_scanner.py
│   │   ├── phone_scanner.py
│   │   └── qr_scanner.py
│   └── tests/
│       ├── test_alerts.py
│       ├── test_dashboard.py
│       ├── test_history.py
│       ├── test_message.py
│       ├── test_phone.py
│       ├── test_qr.py
│       └── test_website.py
│
├── frontend/
│   └── assets/css/
│
├── CyberAlert_App/
│   └── buildozer.spec
│
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### ✅ Prerequisites

- Python 3 + pip
- Git
- A modern web browser
- Node.js + npm (frontend assets)
- Arduino IDE + ESP32 board (hardware, optional)
- Kivy / KivyMD + Buildozer environment (Android, optional)

### 1️⃣ Clone & enter

```bash
git clone https://github.com/bheesham057/CyberAlert.git
cd CyberAlert
```

### 2️⃣ Create a virtual environment

<table>
<tr>
<td><b>🪟 Windows</b></td>
<td><b>🐧 Linux / 🍎 macOS</b></td>
</tr>
<tr>
<td>

```bash
python -m venv venv
venv\Scripts\activate
```

</td>
<td>

```bash
python3 -m venv venv
source venv/bin/activate
```

</td>
</tr>
</table>

### 3️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Configure environment variables *(if a module needs API keys)*

Create a local `.env` file using the variable names documented by that module.

> 🔐 **Never** commit API keys, passwords, or private credentials to GitHub.

### 5️⃣ Launch the backend

```bash
cd backend
python app.py
```

Then open 👉 **http://127.0.0.1:5000**

### 6️⃣ Build the frontend *(separate terminal)*

```bash
cd frontend
npm install
npm run build
```

<sub>Exact commands depend on the scripts defined in `package.json`.</sub>

---

## ⚙️ Configuration Notes

- The dev server runs on port **`5000`** by default.
- To reach it from another device on the same network (e.g. the Android app), use your machine's local network IP and make sure the firewall allows it.
- 🚫 Do **not** expose the development server directly to the public internet without proper security controls.

### 🖥️ Frontend sections

`Dashboard` • `Website Scanner` • `Message Scanner` • `Phone Scanner` • `QR Scanner` • `Scan History` • `Security Learning` • `About`

---

## 📱 Android App

A separate Android component built with **Kivy**, **KivyMD**, and **Buildozer**, intended to bring CyberAlert features to mobile.

Functionality depends on implemented modules, Android permissions, and app configuration. Packaging and install instructions will be added alongside the source code.

---

## 🔌 ESP32 Hardware Alerts

Turn scan results into something you can **see and hear**. The ESP32 DevKit V1 receives alert info from the CyberAlert software over **USB serial** and updates the display, LEDs, and buzzer.

### 🧰 Parts list

| Component | Purpose |
|---|---|
| ESP32 DevKit V1 | Main controller |
| LCD Display | Shows status and notifications |
| 🔴 Red LED | Warning indicator |
| 🔵 Blue LED | Status indicator |
| 🟢 Green LED | Normal / safe status |
| 🔔 Buzzer | Audible alert |
| Breadboard, jumper wires, resistors | Assembly and LED current limiting |

### 📌 Pin map

| Component | ESP32 GPIO |
|---|---:|
| LCD RS | 21 |
| LCD E | 22 |
| LCD D4 | 18 |
| LCD D5 | 19 |
| LCD D6 | 23 |
| LCD D7 | 25 |
| 🔴 Red LED | 26 |
| 🔵 Blue LED | 27 |
| 🟢 Green LED | 32 |
| 🔔 Buzzer | 33 |

> ⚡ **Hardware safety:** check voltage requirements, pin assignments, and component specs before wiring anything. Behavior depends on firmware version and communication setup.

---

## 🧪 Testing

Tests cover alerts, dashboard, history, and all four scanners.

```bash
pip install pytest
python -m pytest backend/tests/
```

Results may vary depending on database configuration, network availability, and external services.

---

## 🔐 Security & Privacy

- 🔑 Never commit API keys or passwords
- 🙈 Avoid uploading personal information
- 🗄️ Don't expose private databases
- ✅ Validate submitted URLs and messages
- 🔒 Use HTTPS for production deployments
- 🔄 Keep dependencies updated
- 🛡️ Restrict access to administrative functions
- 🔍 Review external service permissions
- ⚖️ Don't treat scanner results as guaranteed verdicts

---

## ⚠️ Limitations

- No scanner can catch every scam or malicious resource
- Website analysis depends on available indicators and data sources
- Message analysis can produce false positives and false negatives
- Phone ownership info may not be publicly available
- QR analysis depends on the type of encoded content
- External services may be unavailable
- Hardware alerts depend on correct connectivity and firmware
- Android features depend on permissions and implementation

> 🟢 A low-risk result does **not** mean content is completely safe.

---

## 🗺️ Roadmap

- [ ] Improved threat intelligence integration
- [ ] More advanced phishing detection
- [ ] Enhanced website analysis
- [ ] Better message classification
- [ ] Expanded phone-number analysis
- [ ] Richer dashboard analytics
- [ ] Deeper Android integration
- [ ] Improved hardware connectivity
- [ ] More detailed scan reports
- [ ] Additional security awareness resources
- [ ] Improved automated testing

<sub>These are development goals, not completed features.</sub>

---

## 👥 The Team

<div align="center">

| 👤 Contributor | 🎯 Role |
|---|---|
| **Bheesham Shastri** | 👑 Project Lead & Developer |
| **Shoukat Bajeer** | 🧪 Testing & Presentation |
| **Beesham Valasai** | 🔬 Testing & Research |
| **Dhanveer Kumar** | 🏗️ Physical Structure Development |

</div>

---

## 📜 Disclaimer

CyberAlert is an **educational** cybersecurity project built for learning, awareness, and demonstration. Its results are based on available analysis methods and indicators and are **not** definitive proof that a website, message, phone number, or QR code is safe or malicious. It should not replace professional cybersecurity solutions.

Users are responsible for independently verifying important information. The developers are not responsible for losses or damages resulting from decisions made solely on the basis of CyberAlert scan results.

## 📄 License

A license has not yet been selected. Until one is added, the project remains subject to applicable copyright laws. Please contact the repository owner before redistributing or reusing the source code.

---

<div align="center">

**⭐ If CyberAlert helped you learn something, drop a star on the repo! ⭐**

[![GitHub](https://img.shields.io/badge/GitHub-bheesham057%2FCyberAlert-181717?style=for-the-badge&logo=github)](https://github.com/bheesham057/CyberAlert)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:ef4444,50:0ea5e9,100:0f172a&height=120&section=footer" alt="footer" />

**CyberAlert: Detect. Analyze. Alert. Stay Protected.** 🛡️

</div>
