import requests
import re
import json
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from flask import Flask
import threading

BOT_TOKEN = os.environ.get("BOT_TOKEN")
UTKARSH_TOKEN = os.environ.get("UTKARSH_TOKEN")

HEADERS = {"Authorization": f"Bearer {UTKARSH_TOKEN}"}
BASE = "https://core.asmultiverse.app"

# Flask web server for Render
app_web = Flask(__name__)

@app_web.route('/')
def home():
    return "✅ Utkarsh Bot is running!"

def run_web():
    app_web.run(host='0.0.0.0', port=8080)

# ========== FORCE UNLOCK FUNCTION ==========
def force_unlock(data):
    if isinstance(data, dict):
        if "is_purchased" in data:
            data["is_purchased"] = True
        if "is_locked" in data:
            data["is_locked"] = False
        if "lock" in data:
            data["lock"] = False
        if "is_pro_purchased" in data:
            data["is_pro_purchased"] = "1"
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                force_unlock(item)
        for key, value in data.items():
            if isinstance(value, dict):
                force_unlock(value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        force_unlock(item)
    return data

def get_batches():
    r = requests.get(f"{BASE}/api/v1/utkarsh/batches?page=1&limit=100", headers=HEADERS)
    return force_unlock(r.json())

def get_batch_details(batch_id):
    r = requests.get(f"{BASE}/api/v1/utkarsh/batches/{batch_id}/parent/{batch_id}/details", headers=HEADERS)
    return force_unlock(r.json())

def extract_links(data, links=None):
    if links is None:
        links = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, str) and ("cloudfront.net" in v or ".m3u8" in v or ".ts" in v or ".mp4" in v):
                links.append(v)
            else:
                extract_links(v, links)
    elif isinstance(data, list):
        for item in data:
            extract_links(item, links)
    return links

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎓 *Utkarsh Bot Active! (Force Unlock ON)*\n\n"
        "✅ MOD jaisa behaviour! Sab batches unlocked.\n\n"
        "Commands:\n"
        "/batches - Saare batches dikhao\n"
        "/videos [batch_id] - Video links do",
        parse_mode="Markdown"
    )

async def batches(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Batches fetch kiye ja rahe hain...")
    data = get_batches()
    batches = data.get("data", [])
    if not batches:
        await update.message.reply_text("❌ Koi batch nahi mila!")
        return
    msg = "📚 *Available Batches*\n\n"
    for b in batches[:30]:
        name = b.get("name", "Unnamed")[:35]
        bid = b.get("id")
        msg += f"`{bid}` - {name}\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def videos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text("❌ Batch ID do! Example: `/videos 22173`", parse_mode="Markdown")
        return
    batch_id = args[0]
    await update.message.reply_text(f"⏳ Fetching videos for batch `{batch_id}`...", parse_mode="Markdown")
    data = get_batch_details(batch_id)
    links = extract_links(data)
    links = list(set(links))
    if not links:
        await update.message.reply_text("❌ No video links found! Try another batch ID.")
        return
    msg = f"🎬 *{len(links)} video links found*\n\n"
    for i, link in enumerate(links[:10]):
        msg += f"{i+1}. `{link[:80]}...`\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

def main():
    if not BOT_TOKEN or not UTKARSH_TOKEN:
        print("❌ Tokens not set!")
        return
    threading.Thread(target=run_web, daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("batches", batches))
    app.add_handler(CommandHandler("videos", videos))
    print("🤖 Bot is running with FORCE UNLOCK mode...")
    app.run_polling()

if __name__ == "__main__":
    main()    await update.message.reply_text(msg, parse_mode="Markdown")

async def extract_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Saare batches process ho rahe hain...")
    data = get_batches()
    batches = data.get("data", [])
    if not batches:
        await update.message.reply_text("❌ No batches found!")
        return
    all_links = {}
    for b in batches:
        bid = b.get("id")
        name = b.get("name", "Unnamed")[:30]
        await update.message.reply_text(f"⏳ Processing: {name}...")
        try:
            details = get_batch_details(bid)
            links = extract_links(details)
            links = list(set(links))
            all_links[bid] = {"name": name, "links": links}
        except Exception as e:
            all_links[bid] = {"name": name, "links": []}
    with open("all_batches_links.txt", "w") as f:
        for bid, info in all_links.items():
            f.write(f"\n{'='*60}\n")
            f.write(f"Batch ID: {bid} | Name: {info['name']}\n")
            f.write(f"{'='*60}\n")
            for link in info["links"]:
                f.write(f"{link}\n")
    await update.message.reply_document(document=open("all_batches_links.txt", "rb"))
    total = sum(len(info["links"]) for info in all_links.values())
    await update.message.reply_text(f"✅ Done! {total} total links extracted.")

def main():
    if not BOT_TOKEN or not UTKARSH_TOKEN:
        print("❌ Tokens not set!")
        return
    
    # Start web server in background
    threading.Thread(target=run_web, daemon=True).start()
    
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("batches", batches))
    app.add_handler(CommandHandler("videos", videos))
    app.add_handler(CommandHandler("extract", extract_all))
    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
