# Telegram Listener Service

This service listens to specified Telegram channels, extracts deal information using regex, modifies affiliate links, and stores the data in Supabase.

## Setup

1. Copy `.env.example` to `.env` and fill in your credentials.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the script: `python main.py`

Ideal for deployment on services like PythonAnywhere or a cheap VPS.
