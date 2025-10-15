# Hexa Anime v3.0 - Render-ready (python-telegram-bot v20+)
# BOT TOKEN is embedded directly in this file (user requested). **Do not share this file publicly.**

import os
import json
import random
import asyncio
from threading import Thread

import aiohttp
from flask import Flask
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

# ----------------------
# Config & storage
# ----------------------
BOT_TOKEN = "7789726966:AAGEyekJN8crA0iFO419rDGI5vlBolt2h5Y"
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN not set.")

WATCHLIST_FILE = "watchlists.json"
GUESS_FILE = "guess_state.json"

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

watchlists = load_json(WATCHLIST_FILE, {})
guess_state = load_json(GUESS_FILE, {})

# ----------------------
# Helpers: AniList GraphQL (async)
# ----------------------
ANILIST_URL = "https://graphql.anilist.co"

async def anilist_search_media(session, name):
    query = """
    query ($search: String) {
      Media(search: $search, type: ANIME) {
        id
        title { romaji english native }
        episodes
        status
        averageScore
        description(asHtml: false)
        genres
        coverImage { large medium }
        siteUrl
      }
    }
    """
    try:
        async with session.post(ANILIST_URL, json={"query": query, "variables": {"search": name}}, timeout=10) as resp:
            if resp.status == 200:
                j = await resp.json()
                return j.get("data", {}).get("Media")
    except Exception as e:
        print("AniList error:", e)
    return None

async def anilist_search_character(session, name):
    query = """
    query ($search: String) {
      Character(search: $search) {
        id
        name { full native }
        age
        gender
        description(asHtml: false)
        image { large medium }
        siteUrl
      }
    }
    """
    try:
        async with session.post(ANILIST_URL, json={"query": query, "variables": {"search": name}}, timeout=10) as resp:
            if resp.status == 200:
                j = await resp.json()
                return j.get("data", {}).get("Character")
    except Exception as e:
        print("AniList char error:", e)
    return None

# ----------------------
# Command handlers (async)
# ----------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "✨ Welcome to *Hexa Anime v3.0*! ✨\n\n"
        "Type /help to see all commands. Example: /anime Naruto\n\n"
        "Quick commands: /randomanime /trending /waifu /quote /guessanime",
        parse_mode="Markdown"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "*Hexa Anime - Commands*\n\n"
        "/anime <name> - Search anime info (image + caption)\n"
        "/character <name> - Search character info (image + caption)\n"
        "/randomanime - Random anime suggestion\n"
        "/trending - Trending anime (sample)\n"
        "/upcoming - Upcoming anime (sample)\n"
        "/airing - Currently airing (sample)\n"
        "/animegif - Random anime GIF link\n"
        "/waifu - Random waifu image\n"
        "/husbando - Random husbando image\n"
        "/wallpaper - Random anime wallpaper\n"
        "/quote - Random anime quote\n"
        "/quotechar <name> - Quote by character\n"
        "/animefact - Random anime fact\n"
        "/guessanime - Start guess-the-anime game\n"
        "/giveup - Give up the guess game\n"
        "/addwatch <name> - Add anime to your watchlist\n"
        "/watchlist - View your watchlist\n"
        "/removewatch <name> - Remove from watchlist\n"
        "/about - About this bot\n"
        "/ping - Check bot status\n"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🏓 Pong! Hexa Anime is online.")

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hexa Anime v3.0 — Made for anime lovers. Bot provides quick info and images.")

# ---- /anime <name>
async def anime_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("🔍 Use: /anime <anime name>\nExample: /anime Naruto")
        return
    name = " ".join(context.args)
    await update.message.reply_text(f"🔎 Searching AniList for *{name}* ...", parse_mode="Markdown")
    async with aiohttp.ClientSession() as session:
        data = await anilist_search_media(session, name)
        if not data:
            await update.message.reply_text("❌ No results found or AniList error.")
            return

        title = data["title"].get("english") or data["title"].get("romaji") or data["title"].get("native")
        episodes = data.get("episodes", "Unknown")
        score = data.get("averageScore", "N/A")
        status = data.get("status", "Unknown")
        genres = ", ".join(data.get("genres", [])) or "N/A"
        desc = data.get("description") or "No description."
        site = data.get("siteUrl", "")
        cover = data.get("coverImage", {}).get("large")

        text = f"*{title}*\\nEpisodes: `{episodes}`  |  Score: `{score}`\\nStatus: `{status}`\\nGenres: {genres}\\n\\n"
        text += (desc[:800] + ("..." if len(desc) > 800 else "")) + f"\\n\\nMore: {site}"

        try:
            if cover:
                await update.message.reply_photo(photo=cover, caption=text, parse_mode="Markdown")
            else:
                await update.message.reply_text(text, parse_mode="Markdown")
        except Exception:
            await update.message.reply_text(text, parse_mode="Markdown")

# ---- /character <name>
async def character_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("👤 Use: /character <name>\\nExample: /character Naruto Uzumaki")
        return
    name = " ".join(context.args)
    await update.message.reply_text(f"🔎 Searching AniList for character *{name}* ...", parse_mode="Markdown")
    async with aiohttp.ClientSession() as session:
        data = await anilist_search_character(session, name)
        if not data:
            await update.message.reply_text("❌ Character not found or AniList error.")
            return

        fullname = data.get("name", {}).get("full") or "Unknown"
        age = data.get("age") or "Unknown"
        gender = data.get("gender") or "Unknown"
        desc = data.get("description") or "No description."
        img = data.get("image", {}).get("large")
        site = data.get("siteUrl", "")

        text = f"*{fullname}*\\nAge: `{age}`  |  Gender: `{gender}`\\n\\n" + (desc[:800] + ("..." if len(desc) > 800 else "")) + f"\\n\\nMore: {site}"
        try:
            if img:
                await update.message.reply_photo(photo=img, caption=text, parse_mode="Markdown")
            else:
                await update.message.reply_text(text, parse_mode="Markdown")
        except Exception:
            await update.message.reply_text(text, parse_mode="Markdown")

# ---- Random / Trending / Upcoming / Airing (simple)
async def randomanime(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sample = ["Naruto", "One Piece", "Jujutsu Kaisen", "Demon Slayer", "Spy x Family", "Attack on Titan", "My Hero Academia"]
    pick = random.choice(sample)
    await update.message.reply_text(f"🎲 Random suggestion: *{pick}*", parse_mode="Markdown")

async def trending_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔥 Trending this week:\\n1. Attack on Titan\\n2. Demon Slayer\\n3. Jujutsu Kaisen\\n4. One Piece", parse_mode="Markdown")

async def upcoming_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📅 Upcoming releases (sample):\\n- Chainsaw Man S2\\n- Solo Leveling\\n- New OVA releases", parse_mode="Markdown")

async def airing_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📺 Currently airing (sample):\\n- One Piece\\n- Jujutsu Kaisen\\n- Spy x Family", parse_mode="Markdown")

# ---- Images: animegif, waifu, husbando, wallpaper (use waifu.pics)
async def animegif_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        async with aiohttp.ClientSession() as session:
            res = await session.get("https://api.waifu.pics/sfw/megumin", timeout=8)
            if res.status == 200:
                j = await res.json()
                url = j.get("url")
                await update.message.reply_text(f"🎬 Anime GIF: {url}")
                return
    except:
        pass
    await update.message.reply_text("Couldn't fetch GIF. Try again later.")

async def waifu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        async with aiohttp.ClientSession() as session:
            res = await session.get("https://api.waifu.pics/sfw/waifu", timeout=8)
            if res.status == 200:
                j = await res.json()
                await update.message.reply_photo(photo=j.get("url"))
                return
    except:
        pass
    await update.message.reply_text("Couldn't fetch waifu image now.")

async def husbando_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        async with aiohttp.ClientSession() as session:
            res = await session.get("https://api.waifu.pics/sfw/megumin", timeout=8)
            if res.status == 200:
                j = await res.json()
                await update.message.reply_photo(photo=j.get("url"))
                return
    except:
        pass
    await update.message.reply_text("Couldn't fetch husbando image now.")

async def wallpaper_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        async with aiohttp.ClientSession() as session:
            res = await session.get("https://api.waifu.pics/sfw/wallpaper", timeout=8)
            if res.status == 200:
                j = await res.json()
                await update.message.reply_photo(photo=j.get("url"))
                return
    except:
        pass
    await update.message.reply_text("Couldn't fetch wallpaper now.")

# ---- Quotes: animechan
async def quote_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        async with aiohttp.ClientSession() as session:
            res = await session.get("https://animechan.vercel.app/api/random", timeout=8)
            if res.status == 200:
                j = await res.json()
                await update.message.reply_text(f"💬 \"{j.get('quote')}\"\\n— *{j.get('character')}* from _{j.get('anime')}_", parse_mode="Markdown")
                return
    except:
        pass
    await update.message.reply_text("Couldn't fetch quote right now.")

async def quotechar_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: /quotechar <character name>\\nExample: /quotechar Naruto")
        return
    name = " ".join(context.args)
    try:
        async with aiohttp.ClientSession() as session:
            url = f"https://animechan.vercel.app/api/quotes/character?name={aiohttp.helpers.quote(name)}"
            res = await session.get(url, timeout=8)
            if res.status == 200:
                arr = await res.json()
                if isinstance(arr, list) and arr:
                    pick = random.choice(arr)
                    await update.message.reply_text(f"💬 \"{pick.get('quote')}\"\\n— *{pick.get('character')}* from _{pick.get('anime')}_", parse_mode="Markdown")
                    return
    except:
        pass
    await update.message.reply_text("No quotes found for that character.")

# ---- animefact (simple static facts)
FACTS = [
    "The first anime was made in 1917 (short animations).",
    "Astro Boy (1963) is considered the first popular TV anime.",
    "Studio Ghibli was co-founded by Hayao Miyazaki.",
]
async def animefact_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📘 Anime Fact: " + random.choice(FACTS))

# ---- guessanime game
async def guessanime_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sample = ["Naruto", "One Piece", "Death Note", "Demon Slayer", "Attack on Titan", "Fullmetal Alchemist"]
    pick = random.choice(sample)
    user = str(update.effective_user.id)
    guess_state[user] = {"answer": pick.lower(), "tries": 0}
    save_json(GUESS_FILE, guess_state)
    await update.message.reply_text("🎮 Guess the Anime! I'll give a hint: It's popular. Type your guess in chat (just send the name).")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = str(update.effective_user.id)
    text = update.message.text.strip()
    if user in guess_state:
        state = guess_state[user]
        state["tries"] += 1
        if text.lower() == state["answer"]:
            await update.message.reply_text(f"✅ Correct! The anime was *{state['answer'].title()}* (tries: {state['tries']})", parse_mode="Markdown")
            del guess_state[user]
            save_json(GUESS_FILE, guess_state)
        else:
            await update.message.reply_text("❌ Wrong guess. Try again or type /giveup to stop.")
            guess_state[user] = state
            save_json(GUESS_FILE, guess_state)
        return
    # ignore other free-text messages

# ---- giveup/watchlist etc (omitted for brevity in template)
# ----------------------
# Flask keep-alive (so Render has a web port)
# ----------------------
app = Flask("HexaAnimeKeepAlive")

@app.route("/")
def home():
    return "Hexa Anime v3.0 is alive"

def run_flask():
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)

# ----------------------
# Main (start bot)
# ----------------------
async def run_bot():
    application = ApplicationBuilder().token(BOT_TOKEN).concurrent_updates(True).build()

# Register handlers (minimal set for template)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_cmd))
    application.add_handler(CommandHandler("ping", ping))
    application.add_handler(CommandHandler("anime", anime_cmd))
    application.add_handler(CommandHandler("character", character_cmd))
    application.add_handler(CommandHandler("waifu", waifu_cmd))
    application.add_handler(CommandHandler("quote", quote_cmd))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_text))

    # Start the bot
    print("Starting Hexa Anime v3.0 bot (polling)...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    print("Bot started. Polling...")

    await application.updater.wait_until_closed()

def main():
    t = Thread(target=run_flask)
    t.start()
    asyncio.run(run_bot())

if __name__ == "__main__":
    main()
from keep_alive import keep_alive
keep_alive()

bot.polling(non_stop=True)
