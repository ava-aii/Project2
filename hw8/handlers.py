from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from questions import QUESTIONS

router = Router()


class QuizState(StatesGroup):
    answering = State()


def get_question_keyboard(q_index: int):
    builder = InlineKeyboardBuilder()
    options = QUESTIONS[q_index]["options"]

    for i in range(len(options)):
        builder.button(
            text=options[i],
            callback_data=f"answer:{q_index}:{i}",
        )

    builder.adjust(2)
    return builder.as_markup()


def get_restart_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="Начать заново", callback_data="restart_quiz")
    return builder.as_markup()


async def start_quiz(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(QuizState.answering)
    await state.update_data(q_index=0, score=0)

    await message.answer(
        QUESTIONS[0]["text"],
        reply_markup=get_question_keyboard(0),
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await message.answer(
        "Привет! Это тест из 10 вопросов по Python.\n"
        "Чтобы прервать тест в любой момент, отправьте /cancel."
    )
    await start_quiz(message, state)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Тест сейчас не запущен. Нажмите /start, чтобы начать.")
        return

    await state.clear()
    await message.answer(
        "Тест прерван.",
        reply_markup=get_restart_keyboard(),
    )


@router.callback_query(QuizState.answering, F.data.startswith("answer:"))
async def handle_answer(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split(":")
    q_index = int(parts[1])
    opt_index = int(parts[2])

    data = await state.get_data()
    current_index = data.get("q_index", 0)
    score = data.get("score", 0)

    if q_index != current_index:
        await callback.answer("Этот вопрос уже пройден.")
        return

    correct_index = QUESTIONS[q_index]["correct"]
    if opt_index == correct_index:
        score += 1
        await callback.answer("Верно!")
    else:
        await callback.answer("Неверно!")

    next_index = current_index + 1

    if next_index < len(QUESTIONS):
        await state.update_data(q_index=next_index, score=score)
        await callback.message.edit_text(
            QUESTIONS[next_index]["text"],
            reply_markup=get_question_keyboard(next_index),
        )
    else:
        await state.clear()
        await callback.message.edit_text(
            f"Тест завершён!\nПравильных ответов: {score} из {len(QUESTIONS)}.",
            reply_markup=get_restart_keyboard(),
        )


@router.callback_query(F.data == "restart_quiz")
async def handle_restart(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await start_quiz(callback.message, state)
