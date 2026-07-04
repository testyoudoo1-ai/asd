import logging
import sqlite3
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

# --- НАСТРОЙКИ ---
BOT_TOKEN = "8507342702:AAF6mFeR25bxXUUS1qYbzF3H3G_7cp8UP_0"

CHANNEL_LINK = "https://t.me/+jsNubEq-f7U2ZjE0"
CHANNEL_ID = -1003545128797

# ID АДМИНИСТРАТОРОВ (ВСТАВЬ СВОЙ ID)
ADMIN_IDS = [5035408954]  # ЗАМЕНИ НА СВОЙ ID!

# Создаём папку для фото если нет
if not os.path.exists("photos"):
    os.makedirs("photos")

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

# --- БАЗА ДАННЫХ ---
def init_db():
    """Создаёт таблицу для хранения фото"""
    conn = sqlite3.connect('bot_database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bot_photo (
            id INTEGER PRIMARY KEY,
            file_id TEXT NOT NULL,
            file_unique_id TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_photo(file_id, file_unique_id):
    """Сохраняет file_id фото в базу"""
    conn = sqlite3.connect('bot_database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bot_photo")
    cursor.execute("INSERT INTO bot_photo (file_id, file_unique_id) VALUES (?, ?)", 
                   (file_id, file_unique_id))
    conn.commit()
    conn.close()

def get_photo():
    """Получает file_id сохранённого фото"""
    conn = sqlite3.connect('bot_database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT file_id FROM bot_photo LIMIT 1")
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

# --- ФУНКЦИИ БОТА ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        
        if member.status in ["member", "administrator", "creator"]:
            # Уже подписан
            await send_main_message(update, context)
        else:
            # Не подписан - показываем сообщение с кнопкой и ФОТО
            await show_subscription_with_photo(update, context, user_name)
            
    except Exception as e:
        logging.error(f"Ошибка проверки: {e}")
        await show_subscription_with_photo(update, context, user_name)


async def send_main_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправляет главное сообщение с сохранённым фото (для подписанных)"""
    user_name = update.effective_user.first_name
    photo_file_id = get_photo()
    
    if photo_file_id:
        await update.message.reply_photo(
            photo=photo_file_id,
            caption=f"✅ Привет, {user_name}! Доступ открыт!\n\nРад тебя видеть! 🎉"
        )
    else:
        await update.message.reply_text(f"✅ Привет, {user_name}! Доступ открыт!\n\nРад тебя видеть! 🎉")


async def show_subscription_with_photo(update: Update, context: ContextTypes.DEFAULT_TYPE, user_name: str):
    """Показывает сообщение с кнопкой подписки и ФОТО"""
    keyboard = [
        [InlineKeyboardButton("📢 КАНАЛ", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ Я ПОДПИСАЛСЯ", callback_data="check_sub")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    photo_file_id = get_photo()
    caption = (
        f"Привет, {user_name}!\n\n"
        f"Это я Квинка и мой бот, твои 2000РБ уже тут✅.\n\n"
        f"Для получения доступа тебе нужно подписаться на него.\n\n"
        f"👇👇👇"
    )
    
    if photo_file_id:
        # Отправляем с фото
        await update.message.reply_photo(
            photo=photo_file_id,
            caption=caption,
            reply_markup=reply_markup
        )
    else:
        # Если фото нет, отправляем без фото
        await update.message.reply_text(
            caption,
            reply_markup=reply_markup
        )


async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_name = query.from_user.first_name
    
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        
        if member.status in ["member", "administrator", "creator"]:
            # Подписался
            await query.message.delete()
            
            photo_file_id = get_photo()
            
            if photo_file_id:
                await query.message.reply_photo(
                    photo=photo_file_id,
                    caption=f"✅ {user_name}, ты подписался! Доступ получен."
                )
            else:
                await query.message.reply_text(f"✅ {user_name}, ты подписался! Доступ получен.")
        else:
            # Не подписался
            await query.answer("❌ Ты не подписался на канал! Подпишись и нажми снова.", show_alert=True)
            
    except Exception as e:
        logging.error(f"Ошибка при проверке: {e}")
        await query.answer("⚠️ Ошибка! Попробуй ещё раз.", show_alert=True)


async def setphoto_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /setphoto - устанавливает фото для сообщений бота"""
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ У тебя нет прав на эту команду! Только администратор может менять фото.")
        return
    
    await update.message.reply_text(
        "📸 Отправь мне фотографию, которую я буду использовать в сообщениях.\n\n"
        "Просто отправь фото в этот чат."
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик получения фото от админа"""
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ Ты не админ, не пытайся!")
        return
    
    photo = update.message.photo[-1]
    file_id = photo.file_id
    file_unique_id = photo.file_unique_id
    
    save_photo(file_id, file_unique_id)
    
    await update.message.reply_photo(
        photo=file_id,
        caption="✅ Фото успешно сохранено!\n\nТеперь бот будет отправлять это фото во всех сообщениях (и до подписки, и после)."
    )
    logging.info(f"Админ {user_id} обновил фото")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    user_id = update.effective_user.id
    
    help_text = (
        "🤖 *Команды бота:*\n\n"
        "/start - Начать работу\n"
        "/help - Показать это сообщение\n"
    )
    
    if user_id in ADMIN_IDS:
        help_text += "\n👑 *Команды админа:*\n/setphoto - Установить фото для сообщений"
    
    await update.message.reply_text(help_text, parse_mode="Markdown")


def main():
    init_db()
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("setphoto", setphoto_command))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(check_subscription, pattern="check_sub"))
    
    print("🚀 Бот запущен!")
    print(f"📢 Канал: {CHANNEL_LINK}")
    print(f"👑 ID админа для /setphoto: {ADMIN_IDS[0]}")
    
    app.run_polling()


if __name__ == "__main__":
    main()
