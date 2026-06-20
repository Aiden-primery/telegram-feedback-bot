import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import aiosqlite


TOKEN = os.getenv("BOT_TOKEN")

ADMIN_ID = 1234  # your Telegram user ID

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
        await db.execute(
            "CREATE TABLE IF NOT EXISTS users (username TEXT, password TEXT)"
        )

        await db.execute(
            "INSERT OR IGNORE INTO users VALUES (?, ?)",
            ("username", "pass")
        )
        await db.commit()


@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await message.answer("Please enter your username:")
    await state.set_state(FeedbackForm.waiting_for_username)


@dp.message(FeedbackForm.waiting_for_username)
async def process_username(message: types.Message, state: FSMContext):
    await state.update_data(username=message.text)
    await message.answer("Please enter your password:")
    await state.set_state(FeedbackForm.waiting_for_password)


@dp.message(FeedbackForm.waiting_for_password)
async def process_password(message: types.Message, state: FSMContext):
    data = await state.get_data()

    async with aiosqlite.connect("bot_data.db") as db:
        async with db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (data['username'], message.text)
        ) as cursor:
            user = await cursor.fetchone()

    if user:
        await message.answer(
            "✅ Login successful! Now tell me: What tasks did you complete today? (You can also send a photo)"
        )
        await state.set_state(FeedbackForm.today_tasks)
    else:
        await message.answer(
            "❌ Invalid username or password. Please send /start to try again."
        )
        await state.clear()


@dp.message(FeedbackForm.today_tasks)
async def handle_tasks(message: types.Message, state: FSMContext):
    media_id = message.photo[-1].file_id if message.photo else None

    await state.update_data(
        tasks=message.text or "File received",
        media=media_id
    )

    await message.answer("What problems did you face today?")
    await state.set_state(FeedbackForm.problems)


@dp.message(FeedbackForm.problems)
async def handle_problems(message: types.Message, state: FSMContext):
    await state.update_data(problems=message.text)
    await message.answer("What is your next step or plan for tomorrow?")
    await state.set_state(FeedbackForm.next_plan)


@dp.message(FeedbackForm.next_plan)
async def handle_final(message: types.Message, state: FSMContext):
    data = await state.get_data()

    user_data = (
        "📝 New Feedback Report\n\n"
        f"Today's Tasks: {data['tasks']}\n"
        f"Issues: {data['problems']}\n"
        f"Next Plan: {message.text}"
    )

    try:
        await bot.send_message(chat_id=ADMIN_ID, text=user_data)

        if data.get('media'):
            await bot.send_photo(chat_id=ADMIN_ID, photo=data['media'])

    except Exception as e:
        print(f"Error while sending to admin: {e}")

    await message.answer("✅ Your feedback has been successfully submitted and sent to the manager.")
    await state.clear()


async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
