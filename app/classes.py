from aiogram.fsm.state import State, StatesGroup

class Profile_payment(StatesGroup):
    waiting_for_amount = State()

class GenerationStates(StatesGroup):
    waiting_image_prompt = State()
    waiting_video_prompt = State()

class AdminStates(StatesGroup):
    waiting_new_image_price = State()
    waiting_new_video_price = State()