import random

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from database import get_user_results, save_result
from questions import QUESTIONS

router = Router()

class QuizState(StatesGroup):
    answering = State()

def get_main_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="Начать игру")
    builder.button(text="Мой результат")
    builder.button(text="Помощь")
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)

def get_question_keyboard(question: dict, q_index: int):
    builder = InlineKeyboardBuilder()
    options = question["options"]

    for i in range(len(options)):
        builder.button(
            text=options[i],
            callback_data=f"answer:{q_index}:{i}",
        )

    builder.adjust(2)
    return builder.as_markup()

def get_restart_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Пройти игру заново", callback_data="restart_game")
    return builder.as_markup()

async def start_new_game(message: Message, state: FSMContext):
    selected_questions = random.sample(QUESTIONS, 10)
    await state.clear()
    await state.set_state(QuizState.answering)
    await state.update_data(questions=selected_questions, q_index=0, score=0)

    first_question = selected_questions[0]
    await message.answer(
        f"Вопрос 1 из 10:\n{first_question['text']}",
        reply_markup=get_question_keyboard(first_question, 0),
    )

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Добро пожаловать в TG Бот «Викторина».\n"
        "Нажмите кнопку «Начать игру», чтобы ответить на 10 случайных вопросов.",
        reply_markup=get_main_menu(),
    )

@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нет активной игры.", reply_markup=get_main_menu())
        return

    await state.clear()
    await message.answer(
        "Игра остановлена.",
        reply_markup=get_main_menu(),
    )

@router.message(F.text == "Помощь")
async def show_help(message: Message):
    await message.answer(
        "Правила викторины:\n"
        "— Бот задаёт 10 случайных вопросов по 4 варианта ответа.\n"
        "— За каждый правильный ответ начисляется 1 балл.\n"
        "— В конце результат сохраняется в базу данных.\n"
        "— Команда /cancel останавливает текущую игру."
    )

@router.message(F.text == "Мой результат")
async def show_my_results(message: Message):
    rows = await get_user_results(message.from_user.id)

    if not rows:
        await message.answer("У вас пока нет сохранённых результатов. Нажмите «Начать игру»!")
        return

    lines = ["Ваши последние результаты:"]
    for score, total, created_at in rows:
        lines.append(f"— {score} из {total} баллов ({created_at})")

    await message.answer("\n".join(lines))

@router.message(F.text == "Начать игру")
async def handle_start_game(message: Message, state: FSMContext):
    await start_new_game(message, state)

@router.callback_query(QuizState.answering, F.data.startswith("answer:"))
async def handle_answer(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split(":")
    q_index = int(parts[1])
    opt_index = int(parts[2])

    data = await state.get_data()
    questions = data.get("questions", [])
    current_index = data.get("q_index", 0)
    score = data.get("score", 0)

    if q_index != current_index:
        await callback.answer("На этот вопрос вы уже ответили.")
        return

    question = questions[q_index]
    correct_index = question["correct"]
    correct_text = question["options"][correct_index]

    if opt_index == correct_index:
        score += 1
        result_text = "Правильно! +1 балл."
        await callback.answer("Правильно!")
    else:
        result_text = f"Неправильно! Верный ответ: {correct_text}."
        await callback.answer("Неправильно!")

    next_index = current_index + 1

    if next_index < len(questions):
        await state.update_data(q_index=next_index, score=score)
        next_question = questions[next_index]
        await callback.message.edit_text(
            f"{result_text}\n\n"
            f"Вопрос {next_index + 1} из {len(questions)}:\n{next_question['text']}",
            reply_markup=get_question_keyboard(next_question, next_index),
        )
    else:
        await save_result(
            user_id=callback.from_user.id,
            username=callback.from_user.username or callback.from_user.full_name,
            score=score,
            total=len(questions),
        )
        await state.clear()
        await callback.message.edit_text(
            f"{result_text}\n\n"
            f"Игра окончена!\n"
            f"Правильных ответов: {score} из {len(questions)}.\n"
            f"Набрано баллов: {score}.",
            reply_markup=get_restart_keyboard(),
        )

@router.callback_query(F.data == "restart_game")
async def handle_restart(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await start_new_game(callback.message, state)
