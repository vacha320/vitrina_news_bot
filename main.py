import feedparser
import os
import asyncio
import logging
from dotenv import load_dotenv
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# 1. Загружаем переменные из .env
load_dotenv()

# 2. Получаем данные (в коде больше нет открытых токенов!)
API_TOKEN = os.getenv("API_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))  # Превращаем в число
CHANNEL_ID = os.getenv("CHANNEL_ID")

# 3. Настройка логирования (только ошибки в файл)
logging.basicConfig(
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='bot_errors.log',
    filemode='a'
)
 

class EditNews(StatesGroup):
    waiting_for_text = State()
class EditNews(StatesGroup):
    waiting_for_text = State()

bot = Bot(token=API_TOKEN)

from aiogram.fsm.storage.memory import MemoryStorage

# Это нужно, чтобы бот не «забывал», что ты сейчас правишь текст
dp = Dispatcher(storage=MemoryStorage())

RSS_FEEDS = [
    "https://rozetked.me/rss",
    "https://rssexport.rbc.ru/rbcnews/v10/trends/rss.xml",
    "https://hightech.fm/rss",
    "https://lifehacker.ru/feed/"
]

sent_links = set() 
news_storage = {} # Хранилище для ссылок: {id: link}
news_counter = 0

# --- МЕНЮ ---
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎁 Бесплатная база"), KeyboardButton(text="🤖 Оплатить ИИ в РФ")],
        [KeyboardButton(text="🤖 Агрегаторы ИИ в РФ"), KeyboardButton(text="👤 Обо мне / Услуги")]
    ],
    resize_keyboard=True
)

# --- ОБРАБОТЧИКИ КНОПОК АДМИНКИ ---
# --- АДМИНКА И РЕДАКТИРОВАНИЕ ---

# --- АДМИНКА И РЕДАКТИРОВАНИЕ (ЗАМЕНИ ЭТИМ СВОИ CALLBACK_QUERY) ---

# 1. Нажатие кнопки "Редактировать"
@dp.callback_query(F.data.startswith("edit_"))
async def start_edit(callback: types.CallbackQuery, state: FSMContext):
    news_id = callback.data.split("_")[1]
    await state.update_data(current_news_id=news_id)
    await state.set_state(EditNews.waiting_for_text)
    await callback.message.answer("📝 <b>Режим редактирования</b>\n\nПришли мне новый текст для этого поста. Можешь добавить интригу и смайлы:")
    await callback.answer()

# 2. Ловим твой новый текст
@dp.message(EditNews.waiting_for_text)
async def process_edit(message: types.Message, state: FSMContext):
    data = await state.get_data()
    news_id = data.get("current_news_id")
    news_storage[f"edited_{news_id}"] = message.text 
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Опубликовать ПРАВКИ", callback_data=f"pub_edited_{news_id}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="skip")]
    ])
    await message.answer(f"👀 <b>Превью твоего поста:</b>\n\n{message.text}", reply_markup=kb, parse_mode="HTML")
    await state.clear()

# 3. Публикация ОТРЕДАКТИРОВАННОГО текста
@dp.callback_query(F.data.startswith("pub_edited_"))
async def pub_edit(callback: types.CallbackQuery):
    news_id = callback.data.split("_")[2]
    url = news_storage.get(news_id)
    text = news_storage.get(f"edited_{news_id}")
    
    # ТВОЯ ПОДПИСЬ
    footer = "\n\n---\n🚀 @svyzistai | 🤖 @vitrinaai_bot"
    
    if text and url:
        await bot.send_message(CHANNEL_ID, f"{text}\n\n🔗 Источник: {url}{footer}", parse_mode="HTML")
        await callback.message.edit_text("✅ Опубликовано с твоими правками!")
    await callback.answer()

# 4. Публикация ОРИГИНАЛА (без правок)
@dp.callback_query(F.data.startswith("pub_"))
async def pub_orig(callback: types.CallbackQuery):
    if "edited" in callback.data: return
    news_id = callback.data.split("_")[1]
    url = news_storage.get(news_id)
    
    # Достаем заголовок из сообщения (он после 📢 НОВАЯ НОВОСТЬ!)
    title = callback.message.text.split("\n\n")[1]
    footer = "\n\n---\n🚀 @svyzistai | 🤖 @vitrinaai_bot"
    
    if url:
        await bot.send_message(CHANNEL_ID, f"📢 <b>{title}</b>\n\n🔗 Источник: {url}{footer}", parse_mode="HTML")
        await callback.message.edit_text("✅ Опубликован оригинал!")
    await callback.answer()

# 5. Кнопка "Пропустить"
@dp.callback_query(F.data == "skip")
async def skip(callback: types.CallbackQuery):
    await callback.message.delete()
    await callback.answer("Удалено")

# --- ОСТАЛЬНЫЕ КОМАНДЫ (БАЗА) ---


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n\n"
        "Я твой ИИ-помощник от канала «Связист в сети».\n"
        "Выбирай нужный раздел в меню ниже 👇",
        reply_markup=main_menu
    )

@dp.message(F.text.contains("Бесплатная база"))
async def free_base(message: types.Message):
    print(f"Пользователь {message.from_user.id} открыл базу нейросетей")
    try:
        text = (
            "🎁 <b>Твой стартовый набор ИИ-инструментов</b>\n\n"
            "Я отобрал 5 сервисов, которые заменяют десятки платных программ:\n\n"
            "1️⃣ <a href='https://www.perplexity.ai/'>Perplexity AI</a> — Поиск с мозгами. "
            "Дает четкие ответы со ссылками на источники. Забудь про Google.\n\n"
            "2️⃣ <a href='https://chatgpt.com/'>ChatGPT</a> / <a href='https://gemini.google.com/'>Gemini</a> — "
            "Универсальные помощники для текстов, планов и идей.\n\n"
            "3️⃣ <a href='https://suno.com/'>Suno AI</a> — Создание песен и музыки. "
            "Просто напиши текст и выбери жанр.\n\n"
            "4️⃣ <a href='https://clck.ru/3RA89B'>Gamma AI</a> — Презентации за 1 минуту. "
            "Ввел тему — получил готовые слайды.\n\n"
            "5️⃣ <b>Nano Banana</b> — Генерация крутых картинок (найди через поиск в ТГ).\n\n"
            "💡 <i>Совет: Чтобы ИИ выдал лучший результат, пиши запрос максимально подробно, как будто ставишь задачу стажеру.</i>\n\n"
            "<b>Нужна помощь в настройке? Пиши мне: @ТВОЙ_НИК_В_ТГ</b>"
        )
        
        # disable_web_page_preview=True скроет огромные превью ссылок, чтобы сообщение было компактным
        await message.answer(text, parse_mode="HTML", disable_web_page_preview=True)
        
    except Exception as e:
        print(f"Ошибка в free_base: {e}")

@dp.message(F.text == "🤖 Оплатить ИИ в РФ")
async def pay_ai(message: types.Message):
    await message.answer(
        "💳 **Как оплатить ChatGPT и Midjourney из РФ?**\n\n"
        "Я использую проверенный сервис Plati.Market.\n\n"
        "👉 https://clck.ru/3R8why\n\n"
        "Это быстро и безопасно.",
        parse_mode="Markdown"
    )

@dp.message(F.text == "🤖 Агрегаторы ИИ в РФ")
async def aggregators_ru(message: types.Message):
    # Создаем инлайн-кнопки с твоими реф-ссылками
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Попробовать SYNTX AI", url="https://clck.ru/3RBHiT")],
        [InlineKeyboardButton(text="🔥 Попробовать GoGPT", url="https://clck.ru/3RBF56")]
    ])
    
    text = (
        "🤖 <b>Агрегаторы ИИ — это единое окно в мир нейросетей</b>\n\n"
        "Это сервисы, которые объединяют ChatGPT, Claude, Midjourney и другие модели в одном интерфейсе. "
        "Вам не нужно регистрировать десятки аккаунтов, достаточно одного профиля здесь.\n\n"
        "🌟 <b>Почему это удобно в РФ:</b>\n"
        "✅ <b>Без VPN</b> — стабильный доступ из любой точки страны.\n"
        "✅ <b>Оплата картой РФ</b> — пополнение баланса обычным способом (МИР, СБП).\n"
        "✅ <b>Везде под рукой</b> — работайте через <b>веб-сайт</b> на компьютере или через удобный <b>Telegram-бот</b>.\n\n"
        "<i>Выбирайте сервис и забудьте про технические сложности:</i>"
    )
    
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

@dp.message(F.text.contains("Обо мне"))
async def about_me(message: types.Message):
    print(f"Нажата кнопка Обо мне пользователем {message.from_user.id}")
    try:
        # Текст теперь в формате HTML (<b> - жирный, <i> - курсив)
        text = (
            "<b>🛠 Автор канала: От связиста до ИИ-архитектора</b>\n\n"
            "Я знаю, как устроены сети физические, и теперь строю нейронные. "
            "Помогаю простым людям и бизнесу внедрять ИИ в рутину.\n\n"
            "<b>Чем я могу быть вам полезен:</b>\n"
            "✅ Создание презентаций и брошюр с ИИ-графикой.\n"
            "✅ Написание уникальных текстов и статей для блогов.\n"
            "✅ Сборка Telegram-ботов под ваши задачи.\n"
            "✅ Консультации по автоматизации бытовых задач.\n\n"
            "Пиши мне лично: @svyznoiai" # Просто впиши свой ник без лишних знаков
        )
        
        await message.answer(text, parse_mode="HTML") # Указали parse_mode="HTML"
        print("Ответ успешно отправлен!")
        
    except Exception as e:
        print(f"Ошибка при отправке: {e}")


# --- ЛОГИКА РАЗВЕДЧИКА ---

async def check_rss():
    global news_counter
    print("🚀 [СИСТЕМА] Разведчик запущен!")
    while True:
        try:
            for url in RSS_FEEDS:
                feed = feedparser.parse(url)
                for entry in feed.entries[:3]:  
                    if entry.link not in sent_links:
                        news_counter += 1
                        news_id = str(news_counter)
                        news_storage[news_id] = entry.link # Сохраняем ссылку в память
                        
                        print(f"🆕 Нашел новость: {entry.title}")
                        text = f"📢 <b>НОВАЯ НОВОСТЬ!</b>\n\n{entry.title}\n\n{entry.link}"
                        
                        # В callback_data теперь только короткий ID
                        keyboard = InlineKeyboardMarkup(inline_keyboard=[
                            [InlineKeyboardButton(text="✅ Опубликовать", callback_data=f"pub_{news_id}")],
                            [InlineKeyboardButton(text="📝 Редактировать (скоро)", callback_data=f"edit_{news_id}")],
                            [InlineKeyboardButton(text="❌ Пропустить", callback_data="skip")]
                        ])
                        
                        await bot.send_message(ADMIN_ID, text, reply_markup=keyboard, parse_mode="HTML")
                        sent_links.add(entry.link)
        except Exception as e:
            print(f"❌ ОШИБКА ПАРСИНГА: {e}")
            
        await asyncio.sleep(120)

async def main():
    try:
        await bot.send_message(ADMIN_ID, "🛠 Бот запущен! Ищу новости...")
    except: pass
    asyncio.create_task(check_rss()) 
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
