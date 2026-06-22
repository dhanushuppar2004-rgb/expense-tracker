# FamilyFin 💰 - Family Expense Tracker

A beautiful, dark-themed Flask web app for tracking family expenses with AI-powered suggestions.

## Features
- 👨‍👩‍👧 Multi-member family tracking
- 📊 Dashboard with charts & analytics
- 💸 Full expense management (add/delete/filter)
- 🎯 Monthly budget setting per category
- ✨ AI suggestions (Claude API or demo mode)
- 📱 Clean dark UI

## Quick Start

### Windows
Double-click `run_windows.bat`

### Mac / Linux
```bash
chmod +x run_mac_linux.sh
./run_mac_linux.sh
```

### Manual
```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5050** in your browser.

## First Time Setup
1. Run the app → opens setup page
2. Add family members (name + role)
3. Default expense categories are created automatically
4. Start adding expenses!

## AI Suggestions
- Click **✨ AI Suggestions** in the sidebar
- Works in **demo mode** without any API key
- For real Claude AI advice, enter your Anthropic API key (get one at console.anthropic.com)

## For VPS Deployment
```bash
# Install gunicorn
pip install gunicorn

# Run
gunicorn --bind 0.0.0.0:3021 app:app
```
