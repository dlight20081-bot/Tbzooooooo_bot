import json
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
if not TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable is not set")

CACHE_DIR = "cache"
NEWS_FILE = os.path.join(CACHE_DIR, "news.json")
MATCHES_FILE = os.path.join(CACHE_DIR, "matches.json")
LANG_FILE = "user_lang.json"
TRANS_FILE = "translations.json"


def load_translations():
    with open(TRANS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_user_langs():
    if not os.path.exists(LANG_FILE):
        return {}
    try:
        with open(LANG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_user_langs(langs):
    with open(LANG_FILE, "w", encoding="utf-8") as f:
        json.dump(langs, f, ensure_ascii=False, indent=2)


def get_lang(user_id):
    langs = load_user_langs()
    return langs.get(str(user_id), "en")


def set_lang(user_id, lang):
    langs = load_user_langs()
    langs[str(user_id)] = lang
    save_user_langs(langs)


def t(key, user_id):
    """Translate key based on user language."""
    lang = get_lang(user_id)
    trans = load_translations()
    return trans.get(key, {}).get(lang, key)


def load_cache(filepath):
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def main_menu_keyboard(user_id):
    """Build main menu keyboard in user's language."""
    lang = get_lang(user_id)
    trans = load_translations()

    matches_text = trans["menu_matches"][lang]
    news_text = trans["menu_news"][lang]
    lang_text = trans["menu_lang"][lang]

    keyboard = [
        [InlineKeyboardButton(matches_text, callback_data="menu_matches")],
        [InlineKeyboardButton(news_text, callback_data="menu_news")],
        [InlineKeyboardButton(lang_text, callback_data="menu_lang")],
    ]
    return InlineKeyboardMarkup(keyboard)


def back_keyboard(user_id):
    lang = get_lang(user_id)
    trans = load_translations()
    back_text = trans["back"][lang]
    keyboard = [[InlineKeyboardButton(back_text, callback_data="back_menu")]]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    welcome = t("welcome", user_id)
    await update.message.reply_text(
        welcome,
        reply_markup=main_menu_keyboard(user_id)
    )


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    welcome = t("welcome", user_id)
    await query.edit_message_text(
        welcome,
        reply_markup=main_menu_keyboard(user_id)
    )


async def show_matches(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = get_lang(user_id)
    trans = load_translations()

    matches = load_cache(MATCHES_FILE)

    if not matches:
        text = trans["no_data"][lang]
        await query.edit_message_text(text, reply_markup=back_keyboard(user_id))
        return

    header = trans["matches_header"][lang]
    source = trans["source_note"][lang]
    lines = [header, ""]

    for i, item in enumerate(matches[:8], 1):
        title = item.get("title", "No title")
        lines.append(f"{i}. {title}")

    lines.append("")
    lines.append(source)

    text = "\n".join(lines)
    # Telegram message limit is 4096 chars
    if len(text) > 4000:
        text = text[:3997] + "..."

    await query.edit_message_text(text, reply_markup=back_keyboard(user_id))


async def show_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = get_lang(user_id)
    trans = load_translations()

    news = load_cache(NEWS_FILE)

    if not news:
        text = trans["no_data"][lang]
        await query.edit_message_text(text, reply_markup=back_keyboard(user_id))
        return

    header = trans["news_header"][lang]
    source = trans["source_note"][lang]
    lines = [header, ""]

    for i, item in enumerate(news[:10], 1):
        title = item.get("title", "No title")
        lines.append(f"{i}. {title}")

    lines.append("")
    lines.append(source)

    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:3997] + "..."

    await query.edit_message_text(text, reply_markup=back_keyboard(user_id))


async def show_lang_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = get_lang(user_id)
    trans = load_translations()

    text = "Choose language / Elige idioma:"
    keyboard = [
        [
            InlineKeyboardButton("English", callback_data="set_lang_en"),
            InlineKeyboardButton("Español", callback_data="set_lang_es"),
        ],
        [InlineKeyboardButton(trans["back"][lang], callback_data="back_menu")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    data = query.data
    if data == "set_lang_en":
        set_lang(user_id, "en")
    elif data == "set_lang_es":
        set_lang(user_id, "es")

    lang = get_lang(user_id)
    trans = load_translations()
    confirm = trans["lang_set"][lang]
    welcome = trans["welcome"][lang]

    await query.edit_message_text(
        f"{confirm}\n\n{welcome}",
        reply_markup=main_menu_keyboard(user_id)
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data

    if data == "menu_matches":
        await show_matches(update, context)
    elif data == "menu_news":
        await show_news(update, context)
    elif data == "menu_lang":
        await show_lang_menu(update, context)
    elif data == "back_menu":
        await show_menu(update, context)
    elif data in ("set_lang_en", "set_lang_es"):
        await set_language(update, context)


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))

    logger.info("Bot starting with long polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
