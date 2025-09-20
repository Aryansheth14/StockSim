# StockSim – MVP (Flask + Bootstrap + SQLite)

A simple stock trading simulation platform where users can register, trade with virtual money, and track their portfolio.

## Quickstart

1. Configure environment (optional):

```powershell
copy .env.example .env  # or create a new .env
```

Set at least:
```ini
SECRET_KEY=dev-change-me
STARTING_BALANCE=100000
# Optional: change DB file path
SQLITE_PATH=stocksim.db
```

2. Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Run the app:

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

## Features
- User registration and login with hashed passwords
- Virtual wallet with starting balance
- Stock lookup (Yahoo Finance with fallback dummy prices)
- Buy/Sell trades stored in SQLite DB file
- Portfolio dashboard with current P/L
- Transaction history with pagination
- Responsive UI with Bootstrap

## Notes
- The app automatically creates `stocksim.db` (or `SQLITE_PATH`) and the necessary tables on first run.
- If Yahoo Finance rate limits or fails, a static price fallback is used to keep the demo working.
