# Deploying StockSim to Render

## Files Added for Render Deployment

1. **render.yaml** - Render configuration file
2. **Procfile** - Process file for web service
3. **runtime.txt** - Python version specification
4. **requirements.txt** - Updated with gunicorn and peewee

## Deployment Steps

1. **Push to GitHub**:
   ```bash
   git add .
   git commit -m "Add Render deployment files"
   git push origin main
   ```

2. **Deploy on Render**:
   - Go to [render.com](https://render.com)
   - Connect your GitHub repository
   - Select "Web Service"
   - Choose your repository
   - Use these settings:
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `python app.py`
     - **Environment**: Python 3

3. **Environment Variables** (set in Render dashboard):
   - `SECRET_KEY`: Generate a random secret key
   - `STARTING_BALANCE`: 100000
   - `FINNHUB_API_KEY`: d2gtj31r01qon4e9hoqgd2gtj31r01qon4e9hor0
   - `USD_INR_RATE`: 84.0

## Changes Made

- Fixed port binding to use `0.0.0.0` and `PORT` environment variable
- Added gunicorn for production WSGI server
- Added peewee for database ORM
- Created deployment configuration files

## Notes

- The app will automatically create the SQLite database on first run
- All API calls will work with the provided Finnhub API key
- The app runs on the port specified by Render's PORT environment variable
