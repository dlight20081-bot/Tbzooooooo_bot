import os
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

# Public football data source, no API key required
DATA_URL = "https://raw.githubusercontent.com/openfootball/football.json/master/2024-25/en.1.json"

def fetch_matches():
    """Fetch match data from openfootball public JSON"""
    try:
        resp = requests.get(DATA_URL, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        matches = data.get("matches", [])

        if not matches:
            return "No match data available at the moment."

        lines = ["📋 Recent/Upcoming Matches (Premier League):\n"]
        for m in matches[:10]:
            date = m.get("date", "TBD")
            team1 = m.get("team1", "?")
            team2 = m.get("team2", "?")
            score = m.get("score", {})
            ft = score.get("ft", [None, None]) if score else [None, None]

            if ft[0] is not None and ft[1] is not None:
                lines.append(f"{date} | {team1} {ft[0]}-{ft[1]} {team2}")
            else:
                lines.append(f"{date} | {team1} vs {team2}")

        return "\n".join(lines)
    except Exception:
        return "Data fetch failed. Please try again later."

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Football Info Bot!\n\n"
        "Available commands:\n"
        "/scores - View recent/upcoming match scores\n"
        "/help - Show help information\n\n"
        "This bot provides football match information."
    )

async def scores(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Fetching match data...")
    result = fetch_matches()
    await update.message.reply_text(result)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Football Info Bot Help\n\n"
        "/start - Show main menu\n"
        "/scores - View match scores/schedule\n"
        "/help - Show this help message\n\n"
        "Data source: openfootball public dataset"
    )

if __name__ == '__main__':
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("scores", scores))
    app.add_handler(CommandHandler("help", help_command))
    app.run_polling()
