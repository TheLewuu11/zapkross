import os, re, logging
from telegram import Update
from telegram.ext import (Application, CommandHandler, MessageHandler,
                          ConversationHandler, ContextTypes, filters, PicklePersistence)

TOKEN = os.environ["BOT_TOKEN"]
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")

DB = [
 {"oem":"90915-YZZD2","name":"Фильтр масляный","app":"Toyota Camry, Corolla, RAV4, Auris, Avensis 1.6-2.4",
  "analogs":[{"b":"MANN-FILTER","n":"W 712/83"},{"b":"MAHLE / Knecht","n":"OC 478"},{"b":"Bosch","n":"0 986 452 044 (P 2044)"},{"b":"Fram","n":"PH4967"}]},
 {"oem":"90915-YZZJ3","name":"Фильтр масляный","app":"Toyota Camry XV50 2.5, RAV4 III/IV, Highlander",
  "analogs":[{"b":"MANN-FILTER","n":"W 712/83"},{"b":"MAHLE / Knecht","n":"OC 478"},{"b":"Bosch","n":"0 986 452 044"}]},
 {"oem":"2108-1012005","name":"Фильтр масляный","app":"ВАЗ 2108-2115, 1117-1119 Kalina, 2170-2172 Priora, 2190 Granta, Niva 4x4, Vesta",
  "analogs":[{"b":"Filtron","n":"OP 520/1"},{"b":"БИГ","n":"GB-102М"},{"b":"LADA (оригинал)","n":"2108-1012005-84"}]},
 {"oem":"2112-1000100","name":"Фильтр масляный (16V)","app":"ВАЗ 2112, 2170 Priora, 2190 Granta 16-кл.",
  "analogs":[{"b":"Filtron","n":"OP 520/1"},{"b":"БИГ","n":"GB-102М"}]},
 {"oem":"90915-10001","name":"Фильтр масляный","app":"Toyota Land Cruiser 100/200, Lexus LX/GX",
  "analogs":[{"b":"MANN-FILTER","n":"W 68/3"},{"b":"Fram","n":"PH4967"}]},
]

def norm(s): return re.sub(r"[^A-Z0-9А-Я]", "", (s or "").upper())

def find(q):
    q = norm(q)
    return [r for r in DB if q and (q in norm(r["oem"]) or any(q in norm(a["n"]) or q in norm(a["b"]) for a in r["analogs"]) or q in norm(r["name"]))]

def fmt(r):
    lines = [f"🔧 *{r['name']}*", f"🏷 OEM: `{r['oem']}`", f"🚗 {r['app']}", "", "*Аналоги:*"]
    for i, a in enumerate(r["analogs"], 1):
        lines.append(f"{i}. *{a['b']}* — `{a['n']}`")
    return "\n".join(lines)

START_TEXT = (
    "👋 Привет! Я *ZapKross* — помогу найти аналоги (кроссы) автозапчастей.\n\n"
    "🔍 Просто пришли мне номер детали, например:\n"
    "`90915-YZZD2` или `W 712/83`\n\n"
    "Команды:\n"
    "/add — добавить кросс в базу\n"
    "/stats — статистика базы\n"
    "/help — помощь"
)

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(START_TEXT, parse_mode="Markdown")

async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Пришли OEM-номер или номер аналога — я найду замену.\n"
        "Поиск без дефисов и регистра: `90915YZZD2` = `90915-YZZD2`\n\n"
        "⚠️ Данные справочные — всегда сверяй аналог по размерам и каталогу производителя!",
        parse_mode="Markdown")

async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"📊 В базе: *{len(DB)}* позиций, *{sum(len(r['analogs']) for r in DB)}* аналогов.", parse_mode="Markdown")

async def search(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    res = find(update.message.text.strip())
    if not res:
        await update.message.reply_text("😕 Ничего не нашёл. Проверь номер или добавь кросс командой /add.")
        return
    for r in res[:5]:
        await update.message.reply_text(fmt(r), parse_mode="Markdown")
    if len(res) > 5:
        await update.message.reply_text(f"…и ещё {len(res)-5} позиций. Уточни запрос.")

(OEM, NAME, APP, BRAND, NUM) = range(5)

async def add_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Шаг 1/5: введи OEM-номер (напр. `90915-YZZD2`):", parse_mode="Markdown")
    return OEM

async def got_oem(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["oem"] = update.message.text.strip()
    await update.message.reply_text("Шаг 2/5: название детали (напр. «Фильтр масляный»):")
    return NAME

async def got_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["name"] = update.message.text.strip()
    await update.message.reply_text("Шаг 3/5: применимость (модели авто) или «-»:")
    return APP

async def got_app(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["app"] = update.message.text.strip()
    await update.message.reply_text("Шаг 4/5: бренд аналога (напр. MANN-FILTER):")
    return BRAND

async def got_brand(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["brand"] = update.message.text.strip()
    await update.message.reply_text("Шаг 5/5: номер аналога (напр. W 712/83):")
    return NUM

async def got_num(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["num"] = update.message.text.strip()
    d = ctx.user_data
    ex = next((r for r in DB if norm(r["oem"]) == norm(d["oem"])), None)
    if ex:
        if not any(norm(a["n"]) == norm(d["num"]) for a in ex["analogs"]):
            ex["analogs"].append({"b": d["brand"], "n": d["num"]})
    else:
        DB.append({"oem": d["oem"], "name": d["name"],
                   "app": d["app"] if d["app"] != "-" else "—",
                   "analogs": [{"b": d["brand"], "n": d["num"]}]})
    await update.message.reply_text("✅ Кросс добавлен! Спасибо за вклад 🙌")
    return ConversationHandler.END

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Отменено.")
    return ConversationHandler.END

def main():
    persistence = PicklePersistence(filepath="zk_data.pkl")
    app = (Application.builder().token(TOKEN)
           .persistence(persistence).build())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("add", add_start)],
        states={
            OEM:   [MessageHandler(filters.TEXT & ~filters.COMMAND, got_oem)],
            NAME:  [MessageHandler(filters.TEXT & ~filters.COMMAND, got_name)],
            APP:   [MessageHandler(filters.TEXT & ~filters.COMMAND, got_app)],
            BRAND: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_brand)],
            NUM:   [MessageHandler(filters.TEXT & ~filters.COMMAND, got_num)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    ))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search))
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
