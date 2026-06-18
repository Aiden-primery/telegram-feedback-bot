import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import aiosqlite


TOKEN = "8823348089:AAHTWBwRr9qcsfcgqcHkD7-QuyuehZNDmg4"
ADMIN_USER = "@P0lym0rphism"
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())


class FeedbackForm(StatesGroup):
    waiting_for_username = State()
    waiting_for_password = State()
    today_tasks = State()
    problems = State()
    next_plan = State()


async def init_db():
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (username TEXT, password TEXT)")
        
        await db.execute("INSERT OR IGNORE INTO users VALUES (?, ?)", ("hossein", "1234"))
        await db.commit()


@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await message.answer("لطفاً نام کاربری خود را وارد کنید:")
    await state.set_state(FeedbackForm.waiting_for_username)


@dp.message(FeedbackForm.waiting_for_username)
async def process_username(message: types.Message, state: FSMContext):
    await state.update_data(username=message.text)
    await message.answer("رمز عبور را وارد کنید:")
    await state.set_state(FeedbackForm.waiting_for_password)

@dp.message(FeedbackForm.waiting_for_password)
async def process_password(message: types.Message, state: FSMContext):
    data = await state.get_data()
    async with aiosqlite.connect("bot_data.db") as db:
        async with db.execute("SELECT * FROM users WHERE username=? AND password=?", 
                             (data['username'], message.text)) as cursor:
            user = await cursor.fetchone()
            
    if user:
        await message.answer("✅ ورود موفق! حالا بگو: امروز چه کارهایی کردی؟ (می‌توانی عکس هم بفرستی)")
        await state.set_state(FeedbackForm.today_tasks)
    else:
        await message.answer("❌ نام کاربری یا رمز اشتباه است. دوباره /start را بزن.")
        await state.clear()


@dp.message(FeedbackForm.today_tasks)
async def handle_tasks(message: types.Message, state: FSMContext):
    
    media_id = message.photo[-1].file_id if message.photo else None
    await state.update_data(tasks=message.text or "فایل ارسال شد", media=media_id)
    await message.answer("مشکلات امروز چه بود؟")
    await state.set_state(FeedbackForm.problems)

@dp.message(FeedbackForm.problems)
async def handle_problems(message: types.Message, state: FSMContext):
    await state.update_data(problems=message.text)
    await message.answer("مرحله بعدی یا کار فردا چیست؟")
    await state.set_state(FeedbackForm.next_plan)

@dp.message(FeedbackForm.next_plan)
async def handle_final(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = f"📝 فیدبک جدید از حسین\n\nکارهای امروز: {data['tasks']}\nمشکلات: {data['problems']}\nبرنامه بعدی: {message.text}"
    
    
    try:
        await bot.send_message(chat_id=ADMIN_USER, text=user_data)
        if data.get('media'):
            await bot.send_photo(chat_id=ADMIN_USER, photo=data['media'])
    except Exception as e:
        print(f"خطا در ارسال به ادمین: {e}")

    await message.answer("فیدبک شما با موفقیت ثبت و برای مدیر ارسال شد.")
    await state.clear()

async def main():
    await init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())


