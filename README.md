# 📦 InvenCloud – Inventory Management System

A cloud-based inventory management system built with **Python Flask**, **SQLite/PostgreSQL**, and **Docker**, deployable on **Railway.app**.

## ✨ Features
- 🔐 User Authentication (Login/Register)
- 📦 Product Management (CRUD)
- 📝 Stock IN/OUT Orders
- 🔔 Low Stock & Out-of-Stock Alerts
- 📊 Dashboard with Charts & Reports
- 🌙 Dark/Light Theme
- 🛡️ CSRF Protection
- 🐳 Docker Support
- 📡 REST API Endpoint

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Docker (optional)

### Local Setup

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/inventory-management-system.git
cd inventory-management-system

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py

# 5. Open browser at http://localhost:5000