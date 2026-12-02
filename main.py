import os
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import (Message,CallbackQuery,ReplyKeyboardMarkup, KeyboardButton,InlineKeyboardMarkup,InlineKeyboardButton,)
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from db import (connect,create_tables,add_vacancy_db,get_vacancies,get_vacancy_info,
                add_application_db,get_my_applications,delete_application_db,)

load_dotenv()

token = os.getenv("token")
admin_id = int(os.getenv("admin_id"))


class AddVacancy(StatesGroup):
    title = State()
    company = State()
    salary = State()


class ApplyVacancy(StatesGroup):
    full_name = State()
    phone = State()


def main_menu(user_id):
    if user_id == admin_id:
        buttons = ReplyKeyboardMarkup(
        keyboard = [
         [KeyboardButton(text="💼 Vacancies"), KeyboardButton(text="📄 My applications")],
         [KeyboardButton(text="➕ Add vacancy")]], resize_keyboard = True)
        return buttons
    
    else:
        buttons = ReplyKeyboardMarkup(
        keyboard = [
         [KeyboardButton(text="💼 Vacancies"), KeyboardButton(text="📄 My applications")],
         ], resize_keyboard = True)
        return buttons



def cancel_menu():
    buttons = ReplyKeyboardMarkup(
        keyboard = [
            [KeyboardButton(text = '❌ Cancel')]], resize_keyboard = True)
    return buttons
    


bot = Bot(token=token)
dp = Dispatcher()


@dp.message(F.text == "/start")
async def start_bot(message: Message):
    user = message.from_user
    await message.answer(f'Welocme {message.from_user.first_name}', reply_markup=main_menu(user.id))


@dp.message(F.text == "❌ Cancel")
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    await message.answer('canceled the operation', reply_markup=main_menu(user.id))




@dp.message(F.text == "➕ Add vacancy", F.from_user.id == admin_id)
async def add_vacancy_start(message: Message, state: FSMContext):
    await message.answer("enter title of the vacancy", reply_markup=cancel_menu())
    await state.set_state(AddVacancy.title)



@dp.message(AddVacancy.title)
async def add_vacancy_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer("enter name of the company")
    await state.set_state(AddVacancy.company)


@dp.message(AddVacancy.company)
async def add_vacancy_company(message: Message, state: FSMContext):
    await state.update_data(company=message.text.strip())
    await message.answer("enter the salary(the salary must be an integer)")
    await state.set_state(AddVacancy.salary)


@dp.message(AddVacancy.salary)
async def add_vacancy_salary(message: Message, state: FSMContext):
    if not (message.text).isdigit():
        await message.answer("u cant pay people with words")
        return

    data = await state.get_data()
    saved = await add_vacancy_db(
        title=data["title"],
        company=data["company"],
        salary=int(message.text.strip()),
    )
    await state.clear()

    if saved:
        await message.answer("vacancy is added", reply_markup=main_menu(message.from_user.id))
    else:
        await message.answer("smth went wrong", reply_markup=main_menu(message.from_user.id))




@dp.message(F.text == "💼 Vacancies")
async def show_vacancies(message: Message):
    vacancies = await get_vacancies()
    if not vacancies:
        await message.answer("there is no available vacancy")
        return

    buttons = []
    for v in vacancies:
       button = InlineKeyboardButton(
        text=f"{v['title']} - {v['salary']}",
        callback_data=f"vacancy:{v['id']}",)
       buttons.append([button])

    await message.answer(
        "available jobs", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),)


@dp.callback_query(F.data.startswith("vacancy:"))
async def show_vacancy_details(call: CallbackQuery):
    vacancy_id = int(call.data.split(":")[-1])
    vacancy = await get_vacancy_info(vacancy_id)

    if not vacancy:
        await call.answer("vacancy not found", show_alert=True)
        return

    try:
        await call.message.delete()
    except Exception:
        pass

    apply_markup = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✅ Apply", callback_data=f"apply:{vacancy['id']}")]])

    await call.message.answer(
        f"💼 <b>{vacancy['title']}</b>\n"
        f"🏢 Company: {vacancy['company']}\n"
        f"💰 Salary: {vacancy['salary']}",
        parse_mode="HTML",
        reply_markup=apply_markup,
    )
    await call.answer()


@dp.callback_query(F.data.startswith("apply:"))
async def apply_start(call: CallbackQuery, state: FSMContext):
    vacancy_id = int(call.data.split(":")[-1])
    await state.update_data(vacancy_id=vacancy_id)

    try:
        await call.message.delete()
    except Exception:
        pass

    await call.message.answer("enter ur full name plz", reply_markup=cancel_menu())
    await state.set_state(ApplyVacancy.full_name)
    await call.answer()


@dp.message(ApplyVacancy.full_name)
async def apply_full_name(message: Message, state: FSMContext):
    await state.update_data(full_name=message.text.strip())
    await message.answer("plz enter ur phone number for the registration")
    await state.set_state(ApplyVacancy.phone)


@dp.message(ApplyVacancy.phone)
async def apply_phone(message: Message, state: FSMContext):
    data = await state.get_data()
    created = await add_application_db(
        tg_id=message.from_user.id,
        vacancy_id=data["vacancy_id"],
        full_name=data["full_name"],
        phone=message.text.strip(),
    )
    await state.clear()

    if created:
        await message.answer(
            "ur application has been submitted!",
            reply_markup=main_menu(message.from_user.id),
        )
    else:
        await message.answer(
            "smth went wrong",
            reply_markup=main_menu(message.from_user.id),
        )




@dp.message(F.text == "📄 My applications")
async def my_applications(message: Message):
    apps = await get_my_applications(message.from_user.id)
    if not apps:
        await message.answer("no applications yet")
        return

    for app in apps:
        cancel_markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="❌ Cancel", callback_data=f"cancel_app:{app['id']}")]
            ]
        )
        await message.answer(
            f"💼 <b>{app['title']}</b> ({app['company']}) — {app['salary']}\n"
            f"👤 Name: {app['full_name']}\n"
            f"📞 Phone: {app['phone']}",
            parse_mode="HTML",
            reply_markup=cancel_markup,
        )


@dp.callback_query(F.data.startswith("cancel_app:"))
async def cancel_application(call: CallbackQuery):
    application_id = int(call.data.split(":")[-1])
    deleted = await delete_application_db(application_id, call.from_user.id)

    if deleted:
        await call.message.edit_text("canceled")
        await call.answer()
    else:
        await call.answer("smth went wrong", show_alert=True)


async def main():
    print("bot started")
    await connect()
    await create_tables()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

