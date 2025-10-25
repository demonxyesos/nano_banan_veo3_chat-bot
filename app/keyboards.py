from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from database.uow import UnitOfWork

profile_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Пополнить баланс", callback_data="replenish_balance")
    ],
    [
        InlineKeyboardButton(text="Вернуться назад", callback_data="back_menu")
    ]
])

def get_generation_keyboard_with_prices():
    """Возвращает клавиатуру генерации с актуальными ценами"""
    with UnitOfWork() as uow:
        settings = uow.settings.get_or_create()
        image_price = f"{settings.image_price_usd:.2f}"
        video_price = f"{settings.video_price_usd:.2f}"
        
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"🖼️ Изображение (${image_price})", callback_data="generate_image"),
            InlineKeyboardButton(text=f"🎬 Видео (${video_price})", callback_data="generate_video")
        ],
        [
            InlineKeyboardButton(text = "Очистить диалог", callback_data="clear_dialog"),
            InlineKeyboardButton(text="Вернуться назад", callback_data="back_menu")
        ]
    ])

# Старая клавиатура для обратной совместимости
generation_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Сгенерировать изображение", callback_data="generate_image"),
        InlineKeyboardButton(text="Сгенерировать видео", callback_data="generate_video")
    ],
    [
        InlineKeyboardButton(text = "Очистить диалог", callback_data="clear_dialog"),
        InlineKeyboardButton(text="Вернуться назад", callback_data="back_menu")
    ]
])

menu_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Профиль", callback_data="profile"),
        InlineKeyboardButton(text="Генерация", callback_data="generate")
    ],
    [
        InlineKeyboardButton(text="Информация", callback_data="information")
    ]
])

back_menu_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Вернуться в меню", callback_data="back_menu")
    ]
])

rules_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Принять правила", callback_data="accept_rules")
    ]
])

admin_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Показать цены", callback_data="admin_show_prices")
    ],
    [
        InlineKeyboardButton(text="Изменить цену изображения", callback_data="admin_set_img_price"),
        InlineKeyboardButton(text="Изменить цену видео", callback_data="admin_set_vid_price"),
    ],
    [
        InlineKeyboardButton(text="Вернуться в меню", callback_data="back_menu")
    ]
])

generated_footer_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🧹 Очистить диалог", callback_data="clear_and_menu")
    ]
])

insufficient_balance_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="Пополнить баланс", callback_data="replenish_balance"),
        InlineKeyboardButton(text="Вернуться в меню", callback_data="back_menu")
    ]
])