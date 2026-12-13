import asyncio
import io
import json
import logging
import os
import re
import secrets
import sqlite3
import time
import aiohttp
from urllib.parse import urlparse
from datetime import datetime, timezone
from typing import Any
import qrcode
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    InputMediaVideo,
    MessageEntity,
    Update,
)
from telegram.constants import MessageEntityType, ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ==============================================================================
# 1. CENTRAL CONFIGURATION (EDIT EVERYTHING HERE WITHOUT TOUCHING BOT LOGIC)
# ==============================================================================

# Set BOT_TOKEN in your hosting provider's environment variables.
# The token previously present in the uploaded file should be revoked via BotFather.
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "9098658041:AAHzBcLpoRYOXvSTXocP0P7SYkPrSuSfUGA").strip()
ADMIN_IDS: list[int] = [
    int(value.strip())
    for value in os.getenv("ADMIN_IDS", "9291817425").split(",")
    if value.strip().isdigit()
]
if len(ADMIN_IDS) > 3:
    raise ValueError("A maximum of 3 admin Telegram user IDs is allowed.")

UPI_ID: str = "yourupi@okaxis"
UPI_PAYEE_NAME: str = "Premium Shop"

START_IMAGE: str = "https://ibb.co/7JhY9C8y"
START_CAPTION: str = (
    "𝙃𝙀𝙔 👋🏻\n\n"
"𝙒𝙀𝙇𝘾𝙊𝙈𝙀 𝙏𝙊 𝙊𝙐𝙍 𝙑𝙄𝙋 𝙈𝙈𝙎 𝙑𝙄𝘿𝙀𝙊 𝙃𝙐𝘽 🥵\n"
"𝙏𝙍𝙐𝙎𝙏𝙀𝘿 𝘽𝙊𝙏 𝙀𝙑𝙀𝙍 𝙒𝙄𝙏𝙃 𝙈𝙊𝙍𝙀 𝙏𝙃𝘼𝙉 70,000\n"
"𝙐𝙎𝙀𝙍𝙎 🫶🏻\n\n"
"𝙂𝙀𝙏 𝙋*𝙉 𝙈𝘼𝙏𝙀𝙍𝙄𝘼𝙇 𝙁𝙊𝙍 𝘾𝙃𝙀𝘼𝙋 𝙋𝙍𝙄𝘾𝙀 😍\n\n"
"🔥 𝙈0𝙈 𝘼𝙉𝘿 𝙎𝙊.𝙉 💦❤️‍🔥\n"
"🔥𝘽𝙃𝘼𝙄 𝘼𝙐𝙍 𝘽𝙀𝙃#𝘼𝙉 👅💦\n"
"🔥𝘽𝘼𝘼𝙋 𝘼𝙐𝙍 𝘽𝙀𝙏𝙄 ❤️🌚\n"
"🔥𝘽𝘼𝘾𝘾𝙃𝙊 𝙒𝘼𝙇𝙄 𝙑𝙄𝘿𝙀𝙊 ( 𝘾.𝙋 ) 🍑💦\n"
"🔥𝙄𝙉𝙎𝙏𝘼𝙂𝙍𝘼𝙈 𝙑𝙄𝙍𝘼𝙇 𝙇𝙀𝘼𝙆 🥵\n"
"🔥𝙂𝙄𝙍𝙇𝙎 𝙒𝙄𝙏𝙃 𝘼𝙉𝙄𝙈@𝙇𝙎 😍👉🏻👈🏻\n"
"🔥1 𝙇𝘼𝙆𝙃 𝙑𝙄𝘿𝙀𝙊 𝙋𝘼𝘾𝙆 💦🍑\n"
"🔥 𝘽𝙃𝘼𝘽𝙃𝙄 𝙆𝙄 𝙂@𝙉𝘿 🌚😍\n"
"🔥 𝙃𝙊𝙏 𝘿𝙀𝙎𝙄 𝙑𝙄𝘿𝙀𝙊𝙎 🫶🏻❤️‍🔥\n"
"🔥𝙄𝙉𝘿𝙄𝘼𝙉 𝘾#𝙋 😘❤️\n\n"
"𝙒𝘼𝙏𝘾𝙃 𝙁𝙍𝙀𝙀 𝘿𝙀𝙈𝙊 🥵 \n"
"𝙇𝙄𝙉𝙆 𝘼𝘾𝘾𝙀𝙎𝙎 𝙒𝙄𝙇𝙇 𝙄𝙉𝙎𝙏𝘼𝙉𝙏\n"
)

SUPPORT_URL: str = "https://t.me/aineeherex"
PROOF_URL: str = "https://t.me/proofbyainee"

COMMON_BENEFITS: str = (
    "• Save directly to gallery\n"
    "• Zero ads & high quality\n"
    "• Regular new uploads\n"
    "• Fast & reliable access"
)

DB_PATH: str = "premium_bot.db"
MAX_MEDIA_GROUP_SIZE: int = 10
PROMO_INTERVAL_SECONDS: int = 2 * 60 * 60  # Every 2 hours

# All provided Telegram Premium Custom Emoji IDs centralized in one dictionary
CUSTOM_EMOJIS: dict[str, str] = {
    # Money & Gems - Collection 1
    "card_1": "6107442434055086407",
    "bag_1": "6106928884815501813",
    "diamond_1": "6104942084483982100",
    "shopping_bag_1": "6105185226877574701",
    "money_bag_1": "6105113372074712069",
    "gem_1": "6104644116832853064",
    "money_wings_1": "6104654373214756740",
    "coin_1": "6107308383830810726",
    "card_2": "6105092867900840631",
    "diamond_2": "6104763190506169050",
    "chart_up_1": "6107003883534425579",
    "diamond_3": "6107198351063653837",
    # Money & Gems - Collection 2
    "diamond_4": "6105050953315000348",
    "diamond_5": "6104854029064479590",
    "trend_up_1": "6154290047534243641",
    "money_bag_2": "6298302830704860641",
    "money_bag_3": "6084695716024821348",
    "chart_1": "6086874613063624715",
    "trend_down_1": "6087132482900074858",
    "diamond_6": "6093831210247659531",
    "dollar_1": "6091277671801561697",
    "trend_up_2": "6091374171126768955",
    "trend_down_2": "6093714168093876225",
    "banknote_1": "5249483078425923131",
    # Money & Gems - Collection 3
    "euro_1": "5255723644432176803",
    "card_3": "5267300544094948794",
    "bag_2": "5269501182258205420",
    "money_bag_4": "5893473283696759404",
    "chart_2": "5895444149699612825",
    "coin_2": "6039802097916974085",
    "card_4": "5902056028513505203",
    "diamond_7": "5465206409392060644",
    "diamond_8": "5465380231013493263",
    "diamond_9": "5465399498236785845",
    "diamond_10": "5465177727600455371",
    "diamond_11": "5465281390931113531",
    # Money & Gems - Collection 4
    "diamond_12": "5465531491171726976",
    "diamond_13": "5465198579666675725",
    "diamond_14": "5463349398677254406",
    # Stars & Fire
    "star_1": "6104835156978180672",
    "boom_1": "6105140516268023382",
    "star_2": "6104819768110357970",
    "star_3": "6104724286692399966",
    "star_4": "6107091363428310235",
    "fire_1": "6106890041131277741",
    "fire_2": "6105168244576886196",
    "fire_3": "6106988331457846353",
    "glow_star_1": "6106975339181778959",
    "crown_1": "6107295619188007306",
    "fire_4": "6154579240567183937",
    "crown_2": "6154731449913188477",
}

# ImgBB gallery URLs for Plan 17 ("ALL VIP PACK")
VIP_IMAGES: list[str] = [
    "https://i.ibb.co/Fb6S1mYg/course1.jpg",
    "https://i.ibb.co/ZRqKVvRQ/course2.jpg",
    "https://i.ibb.co/21H7BGM2/course3.jpg",
    "https://i.ibb.co/QF2v05qK/course4.jpg",
    "https://i.ibb.co/5X0hc5dd/course5.jpg",
    "https://i.ibb.co/HLw36KQ4/course6.jpg",
    "https://i.ibb.co/9kKCd6ZF/course7.jpg",
    "https://i.ibb.co/C5KZBm7f/course8.jpg",
    "https://i.ibb.co/qFhKnzcH/course9.jpg",
    "https://i.ibb.co/Fb6S1mYg/course1.jpg",
    "https://i.ibb.co/ZRqKVvRQ/course2.jpg",
    "https://i.ibb.co/21H7BGM2/course3.jpg",
    "https://i.ibb.co/QF2v05qK/course4.jpg",
    "https://i.ibb.co/5X0hc5dd/course5.jpg",
    "https://i.ibb.co/HLw36KQ4/course6.jpg",
]

# All 17 plans configured centrally
PLANS: dict[int, dict[str, Any]] = {
    1: {
        "name": "𝙞𝙣𝙨𝙩𝙖𝙜𝙧𝙖𝙢 𝙫𝙞𝙧𝙖𝙡 🥵",
        "price": 60,
        "video_count": "50,000+",
        "image": "https://i.ibb.co/Fb6S1mYg/course1.jpg",
        "videos": [
            "https://videotourl.com/videos/1791607740001-dfef0130-88bb-4ca0-948d-b857ba8fc867.mp4",
            "https://videotourl.com/videos/1791607674607-203922d8-e261-4085-90fc-4be2fd62a6fb.mp4",
            "https://videotourl.com/videos/1797073375527-df676a48-e54b-409c-a2be-2f14ee57f9c4.mp4",
            "https://videotourl.com/videos/1797073823177-bbcfce7f-23ac-44a2-82d4-25fa2088c4b0.mp4",
            "https://videotourl.com/videos/1797079253672-26ca6d93-b667-4b88-815b-250572a2a605.mp4",
            "https://videotourl.com/videos/1791607553470-a87b7709-29e5-449b-89d2-49ce97c8e367.mp4",
            "https://videotourl.com/videos/1797073658336-0cb7b437-a060-4f85-9425-7e5b7ef8e47c.mp4",
            "https://videotourl.com/videos/1791607607288-b1cc3341-7d49-473e-8544-840992806dab.mp4",
            "https://videotourl.com/videos/1791607617748-9c8da0dd-313e-4a4d-862b-7ccf034383b7.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink1",
    },
    2: {
        "name": "𝙢𝙤𝙢 𝙖𝙣𝙙 𝙨𝙤𝙣 ❤️😘",
        "price": 60,
        "video_count": "45,000+",
        "image": "https://ibb.co/ZRqKVvRQ",
        "videos": [
            "https://videotourl.com/videos/1797065780157-a6edb91d-3bb8-4455-8138-eb7bb36b1849.mp4",
             "https://videotourl.com/videos/1791609530271-d1845e11-78bd-4465-a0e3-3e0dd57fb424.mp4",
            "https://videotourl.com/videos/1791610410648-c50ab2d2-b1b2-4998-8f5f-43a5f719b603.mp4",
            "https://videotourl.com/videos/1797069657321-7dacd4a7-de17-45d6-b023-f48cb568c318.mp4",
            "https://videotourl.com/videos/1797073443450-0989ec51-f4ee-4b08-94eb-38d80c74abf7.mp4",
            "https://videotourl.com/videos/1791609652325-1646ca32-e73f-4a5a-9874-a0f4e401c6bb.mp4",
            "https://videotourl.com/videos/1791609624603-358124e2-dbc4-43b2-9772-e18c1df57397.mp4",
            "https://videotourl.com/videos/1791609569957-a7ce2e8a-e185-4dc6-893c-298a2d9c1b4c.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink2",
    },
    3: {
        "name": "𝙘𝙝𝙞𝙡𝙙 𝙥𝙖𝙘𝙠 ( 𝙣𝙚𝙬 ) 💗🔥",
        "price": 75,
        "video_count": "70,000+",
        "image": "https://ibb.co/21H7BGM2",
        "videos": [
            "https://videotourl.com/videos/1797072886056-655fc9ad-3888-47b7-a51f-ed20bc7910cd.mp4",
            "https://videotourl.com/videos/1791598226633-9d219b40-bf0b-4774-b493-6449c47d5ef1.mp4",
            "https://videotourl.com/videos/1797073770132-96636ff1-5ca4-4a8d-8662-4d2b39fa96a8.mp4",
            "https://videotourl.com/videos/1791598035486-79178a34-a631-49d2-870e-ff3425f1c058.mp4",
            "https://videotourl.com/videos/1791611314862-1e0e5b81-0a04-436a-9749-4f5e9115404f.mp4",
            "https://videotourl.com/videos/1791598059935-f6722923-e315-4b97-aaeb-e7b0af379f2b.mp4",
            "https://videotourl.com/videos/1797074119418-57b72a68-2fc6-4b4d-8389-3a81618d3dde.mp4",
            "https://videotourl.com/videos/1791598126801-a117ace0-e399-46e6-b697-0d3da6efeedd.mp4",
            "https://videotourl.com/videos/1791598104865-7bca6c3f-db24-465d-9688-d153131af1e5.mp4",
            "https://videotourl.com/videos/1791598207010-15f8101c-d87e-4e83-bd6a-43a333204662.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink3",
    },
    4: {
        "name": "𝙝𝙤𝙩 𝙗𝙝𝙖𝙗𝙝𝙞 🥵💦",
        "price": 60,
        "video_count": "40,000+",
        "image": "https://ibb.co/N6wzXDHw",
        "videos": [
             "https://videotourl.com/videos/1791611037316-4db456f2-f82c-4468-9f48-381341ed6e55.mp4",
            "https://videotourl.com/videos/1797065278369-22f84b2b-88fa-4003-b65d-43f44c0f2619.mp4",
            "https://videotourl.com/videos/1791611085614-c863517b-d989-4d6f-b6ef-d23db0b73f5a.mp4",
            "https://videotourl.com/videos/1797079230347-02753ad4-d5f6-424b-9a8f-264e80025c7f.mp4",
            "https://videotourl.com/videos/1797079431027-528252c0-efce-4ced-86b5-dce58a441b80.mp4",
            "https://videotourl.com/videos/1791611220352-ba6538bc-4db1-401e-81f7-88c53824e27f.mp4",
            "https://videotourl.com/videos/1797065934680-91002cc5-9e58-4348-bb97-e00906273a18.mp4",
            "https://videotourl.com/videos/1791609479203-02acf86c-6132-4bc2-8041-9f43ab529748.mp4",
            "https://videotourl.com/videos/1791611168222-86d679dd-8a24-46fb-8b06-d59cc97e84c2.mp4",
            "https://videotourl.com/videos/1791611005214-c25159ac-d514-4eff-8061-a25465ff6eba.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink4",
    },
    5: {
        "name": "𝙗𝙖𝙖𝙥 𝙖𝙪𝙧 𝙗𝙚𝙩𝙞 🔥👀",
        "price": 45,
        "video_count": "30,000+",
        "image": "https://ibb.co/5X0hc5dd",
        "videos": [
            "https://videotourl.com/videos/1797073095312-bd67ecae-afe8-4d37-81e0-7c1630476751.mp4",
            "https://videotourl.com/videos/1797074021752-494bb199-6cd6-4066-8655-7f1904db63ec.mp4",
            "https://videotourl.com/videos/1797079130195-c98fb2b1-8cda-4b39-ac62-31b2063df41e.mp4",
           "https://videotourl.com/videos/1791609855846-9b6bac98-1fcf-4d60-b612-3e5abaf6be7e.mp4",
            "https://videotourl.com/videos/1791614058029-1220e2df-44c4-467d-bbd7-755af32ada0c.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink5",
    },
    6: {
        "name": "𝙗𝙝𝙖𝙞 𝙗𝙚𝙝𝙖𝙣🥵❤️",
        "price": 50,
        "video_count": "56,000+",
        "image": "https://ibb.co/9kKCd6ZF",
        "videos": [
             "https://videotourl.com/videos/1791611423923-36dbbbf3-84c1-4754-a7e4-dc05798eaa03.mp4",
            "https://videotourl.com/videos/1791611350514-052fe889-5ac7-4446-91ef-2f928070e131.mp4",
            "https://videotourl.com/videos/1791609591492-b5b0f616-27c5-436f-9aa9-e70720337677.mp4",
            "https://videotourl.com/videos/1797079576257-f27f5119-a1e0-43f0-b64d-31f670da4d4d.mp4",
            "https://videotourl.com/videos/1791609952353-7ee9382f-6db6-4c43-86ed-c8f418a3282c.mp4",
            "https://videotourl.com/videos/1791609450717-98fd3d4d-533c-46fc-a290-9f9f937b6721.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink6",
    },
    7: {
        "name": "𝙜𝙞𝙧𝙡𝙨 𝙬𝙞𝙩𝙝 𝙖𝙣𝙞𝙢𝙖𝙡𝙨 🔥❤️",
        "price": 60,
        "video_count": "67,000+",
        "image": "https://ibb.co/WNP6gCzD",
        "videos": [
             "https://videotourl.com/videos/1791611713436-2f106a4b-9ee1-4d9b-8e06-c30a0fe309e7.mp4",
            "https://videotourl.com/videos/1791611779829-f05b75a9-65c7-441d-ad89-5d5f15301b01.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink7",
    },
    8: {
        "name": "𝙧@𝙥𝙚 𝙫𝙞𝙙𝙚𝙤𝙨 ( 𝙣𝙚𝙬 ) 💗💦",
        "price": 75,
        "video_count": "18,000+",
        "image": "https://ibb.co/QF2v05qK",
        "videos": [
            "https://videotourl.com/videos/1791598317965-12b2368c-6035-4e43-b708-df28bcd246b6.mp4",
            "https://videotourl.com/videos/1791609986226-0b727823-bf05-42b7-80e8-c949f04b95ab.mp4",
            "https://videotourl.com/videos/1791598333066-6d6fc74f-945c-4641-99d1-d862e59790d4.mp4",
            "https://videotourl.com/videos/1797079642038-3b33a3c9-5e27-43c9-a15c-0e935057a700.mp4",
            "https://videotourl.com/videos/1797080447856-b51ae3cc-26b2-4e54-a761-6de29f6f95d9.mp4",
            "https://videotourl.com/videos/1791598348006-882fbe39-db59-4bb7-8636-1c2645fb93c0.mp4",
            "https://videotourl.com/videos/1791611260635-789f7a13-25cd-4204-8ffc-455168319040.mp4",
            "https://videotourl.com/videos/1791598360862-d0ddd962-c4e7-4c98-a860-d360bf6779f8.mp4",
            "https://videotourl.com/videos/1797080513202-f54a6064-4094-475f-a093-d589c2b6fd3d.mp4",
            "https://videotourl.com/videos/1791598382840-4245fa8e-38f8-4737-8bb9-a2b8641a3d0f.mp4",
            "https://videotourl.com/videos/1797080728602-322077a1-5bb0-4136-9a19-f80ecda34024.mp4"
        ],
        "channel_link": "https://t.me/+YourChannelLink8",
    },
    9: {
        "name": "2 𝙡𝙖𝙠𝙝 𝙢𝙞𝙭 𝙘𝙤𝙣𝙩𝙚𝙣𝙩 ❤️🥵",
        "price": 90,
        "video_count": "70,000+",
        "image": "https://ibb.co/zVvdkf09",
        "videos": [
           "https://videotourl.com/videos/1791611593469-187437c5-8f84-41c6-afa1-3d61feb9ff72.mp4",
            "https://videotourl.com/videos/1791611552865-c2cf6f7d-1544-4c34-9bdb-5e5fb2092584.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink9",
    },
    10: {
        "name": "𝙗𝙞𝙜 𝙖𝙨𝙨 𝙜𝙞𝙧𝙡 🥵💦",
        "price": 55,
        "video_count": "35,000+",
        "image": "https://ibb.co/mrgB6Xhm",
        "videos": [
            "https://videotourl.com/videos/1797072714618-307fd686-61d6-40df-b31d-fd134eefb1b7.mp4",
            "https://videotourl.com/videos/1797072796385-cb0ad6b2-d991-4e31-9e4d-f8ff9afe5ef5.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink10",
    },
    11: {
        "name": "𝙤𝙪𝙩𝙙𝙤𝙤𝙧 𝙞𝙣𝙙𝙞𝙖𝙣 ❤️😘",
        "price": 65,
        "video_count": "42,000+",
        "image": "https://ibb.co/RT2jfWR4",
        "videos": [
            "https://www.image2url.com/r2/default/videos/1796975684693-970eb17b-c86d-4902-918e-918dfe59b1b3.mp4",
            "https://www.image2url.com/r2/default/videos/1796975791305-7504df5d-1b74-4733-9853-bd42006c3d65.mp4",
            "https://videotourl.com/videos/1797079726204-febb0385-321c-48bb-ba27-2cc50d3bd5bc.mp4",
             "https://www.image2url.com/r2/default/videos/1796975898438-708da70c-c293-4a53-9d40-9541329d6e2c.mp4",
             "https://www.image2url.com/r2/default/videos/1796976037800-03df60f3-43a4-4e3f-a579-d63e104d2e8a.mp4",
             "https://www.image2url.com/r2/default/videos/1796976176219-3b2837eb-e0da-4ee7-b3b3-65aa3424fdf7.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink11",
    },
    12: {
        "name": "𝙥𝙪𝙧𝙚 𝙢𝙖𝙡𝙡𝙪 ❤️",
        "price": 55,
        "video_count": "28,000+",
        "image": "https://ibb.co/HTmyjRXH",
        "videos": [
            "https://videotourl.com/videos/1797073605120-0b35cb1d-14ee-45a8-a935-71716c8ad30f.mp4",
            "https://videotourl.com/videos/1797074088964-bff103dc-4bcf-43d1-8387-5b4f3daf12b2.mp4",
            "https://videotourl.com/videos/1797073697260-da8b9b44-616c-4f7d-84e6-dc7d9145b01b.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink12",
    },
    13: {
        "name": "𝙙𝙚𝙨𝙞 𝙢𝙢𝙨 𝙞𝙣𝙙𝙞𝙖𝙣 💗🔥",
        "price": 65,
        "video_count": "38,000+",
        "image": "https://ibb.co/xZSmNhw",
        "videos": [
            "https://videotourl.com/videos/1796974526154-77e8cbc2-3701-4aee-bcb2-a5d888b445a0.mp4",
            "https://videotourl.com/videos/1796975247581-6e34a579-dd8d-4f16-8640-4fe4fe0bba39.mp4",
            "https://videotourl.com/videos/1796975338083-d5f50770-23d4-4a40-9321-be0ddc3d4ee5.mp4",
            "https://videotourl.com/videos/1797073697260-da8b9b44-616c-4f7d-84e6-dc7d9145b01b.mp4",
            "https://videotourl.com/videos/1796975508535-00446156-5c6a-4169-9a44-abc67bff37dc.mp4",
            "https://www.image2url.com/r2/default/videos/1796975576372-986a6bbe-9afb-44f8-988b-6792cc02bc55.mp4",
            "https://videotourl.com/videos/1796975615145-bf4dc012-99dc-4678-832e-1ef9e05dd9c3.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink13",
    },
    14: {
        "name": "𝙨𝙡𝙚𝙚𝙥𝙞𝙣𝙜 𝙢𝙤𝙢 𝙨𝙞𝙨 🔥💦",
        "price": 60,
        "video_count": "31,000+",
        "image": "https://ibb.co/LzcfYkB3",
        "videos": [
            "https://www.image2url.com/r2/default/videos/1796976726168-98eb258c-0780-45c6-881f-f167ae543c6d.mp4",
            "https://www.image2url.com/r2/default/videos/1796976780297-bef1f3e6-a728-4a9e-9b4a-fa8439b57e50.mp4",
            "https://videotourl.com/videos/1796976794852-f12bf818-cfa8-4d48-86d5-f79a54fdd5d5.mp4",
            "https://www.image2url.com/r2/default/videos/1796976818731-82dcb427-9ad1-4a21-9eab-a0ec73ea5d31.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink14",
    },
    15: {
        "name": "𝙥𝙪𝙧𝙚 𝙧@𝙣𝙙𝙞 𝙘𝙤𝙡𝙡𝙚𝙘𝙩𝙞𝙤𝙣 🥵💗",
        "price": 65,
        "video_count": "60,000+",
        "image": "https://ibb.co/3YrYcymZ",
        "videos": [
            "https://videotourl.com/videos/1797072750903-883624a1-8003-4a34-b866-ef7797923e8c.mp4",
            "https://videotourl.com/videos/1797072823513-2360e56e-b7fd-4ac9-a3cf-247e5697bcaa.mp4",
            "https://videotourl.com/videos/1797073024549-5b25d97a-aaf8-4716-b467-fb4875c2607b.mp4",
        ],
        "channel_link": "https://t.me/+YourChannelLink15",
    },
    16: {
        "name": "𝘼𝙉𝙔 4 𝙋𝘼𝘾𝙆 𝙄𝙉 120 ❤️🔥",
        "price": 120,
        "video_count": "4 Selected Packs",
        "image": "https://i.ibb.co/9kKCd6ZF/course7.jpg",
        "videos": [],
        "channel_link": "https://t.me/+YourBundleChannelLink",
    },
    17: {
        "name": "𝙇𝙄𝙁𝙀𝙏𝙄𝙈𝙀 𝘼𝙇𝙇 𝙈𝙀𝙂𝘼 𝙋𝘼𝘾𝙆🔥",
        "price": 370,
        "video_count": "Full VIP Vault",
        "image": "https://i.ibb.co/qFhKnzcH/course9.jpg",
        "videos": [],
        "channel_link": "https://t.me/+YourVipChannelLink",
    },
}

# ==============================================================================
# 2. LOGGING & DATABASE LAYER (SQLITE PERSISTENCE)
# ==============================================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                username TEXT,
                registered_at TEXT NOT NULL,
                opted_in_broadcasts INTEGER NOT NULL DEFAULT 1,
                opted_in_announcements INTEGER NOT NULL DEFAULT 1,
                share_screenshot_publicly INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY,
                mode TEXT,
                active_trx_id TEXT,
                bundle_selected_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                trx_id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                plan_id INTEGER NOT NULL,
                selected_plans_json TEXT NOT NULL DEFAULT '[]',
                amount INTEGER NOT NULL,
                upi_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'CREATED',
                screenshot_file_id TEXT,
                created_at TEXT NOT NULL,
                submitted_at TEXT,
                processed_at TEXT,
                processed_by INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS purchased_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                plan_id INTEGER NOT NULL,
                trx_id TEXT NOT NULL,
                granted_at TEXT NOT NULL,
                UNIQUE(user_id, plan_id, trx_id),
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                FOREIGN KEY (trx_id) REFERENCES transactions (trx_id)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS bot_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS broadcasts (
                broadcast_id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER NOT NULL,
                source_chat_id INTEGER NOT NULL,
                source_message_id INTEGER NOT NULL,
                total_users INTEGER NOT NULL DEFAULT 0,
                delivered_count INTEGER NOT NULL DEFAULT 0,
                failed_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS broadcast_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                broadcast_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                error_detail TEXT,
                logged_at TEXT NOT NULL,
                UNIQUE(broadcast_id, user_id),
                FOREIGN KEY (broadcast_id) REFERENCES broadcasts (broadcast_id)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS promo_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                source_chat_id INTEGER,
                source_message_id INTEGER,
                is_running INTEGER NOT NULL DEFAULT 0,
                last_run_at TEXT,
                updated_at TEXT NOT NULL
            )
            """
        )

        cur.execute(
            "INSERT OR IGNORE INTO bot_settings (key, value) VALUES (?, ?)",
            ("upi_id", UPI_ID),
        )
        now_iso = datetime.now(timezone.utc).isoformat()
        cur.execute(
            """
            INSERT OR IGNORE INTO promo_config (id, source_chat_id, source_message_id, is_running, last_run_at, updated_at)
            VALUES (1, NULL, NULL, 0, NULL, ?)
            """,
            (now_iso,),
        )
        conn.commit()
    finally:
        conn.close()


def get_current_upi() -> str:
    conn = get_db_connection()
    try:
        row = conn.execute("SELECT value FROM bot_settings WHERE key = 'upi_id'").fetchone()
        return row["value"] if row and row["value"] else UPI_ID
    finally:
        conn.close()


def set_current_upi(new_upi: str) -> None:
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO bot_settings (key, value) VALUES ('upi_id', ?)",
            (new_upi.strip(),),
        )
        conn.commit()
    finally:
        conn.close()


def upsert_user(user: Any) -> None:
    if not user:
        return
    full_name = (user.full_name or user.first_name or f"User {user.id}").strip()
    username = user.username
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO users (user_id, full_name, username, registered_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                username = excluded.username
            """,
            (user.id, full_name, username, now_str),
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO user_states (user_id, mode, active_trx_id, bundle_selected_json, updated_at)
            VALUES (?, NULL, NULL, '[]', ?)
            """,
            (user.id, now_str),
        )
        conn.commit()
    finally:
        conn.close()


def get_user_state(user_id: int) -> dict[str, Any]:
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT user_id, mode, active_trx_id, bundle_selected_json FROM user_states WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return {"mode": None, "active_trx_id": None, "bundle_selected": []}
        try:
            selected = json.loads(row["bundle_selected_json"] or "[]")
            if not isinstance(selected, list):
                selected = []
        except json.JSONDecodeError:
            selected = []
        return {
            "mode": row["mode"],
            "active_trx_id": row["active_trx_id"],
            "bundle_selected": [int(x) for x in selected],
        }
    finally:
        conn.close()


def update_user_state(
    user_id: int,
    *,
    mode: str | None = ...,  # type: ignore[assignment]
    active_trx_id: str | None = ...,  # type: ignore[assignment]
    bundle_selected: list[int] | None = ...,  # type: ignore[assignment]
) -> None:
    current = get_user_state(user_id)
    next_mode = current["mode"] if mode is ... else mode
    next_trx = current["active_trx_id"] if active_trx_id is ... else active_trx_id
    next_bundle = current["bundle_selected"] if bundle_selected is ... else bundle_selected
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO user_states (user_id, mode, active_trx_id, bundle_selected_json, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                mode = excluded.mode,
                active_trx_id = excluded.active_trx_id,
                bundle_selected_json = excluded.bundle_selected_json,
                updated_at = excluded.updated_at
            """,
            (user_id, next_mode, next_trx, json.dumps(next_bundle), now_iso),
        )
        conn.commit()
    finally:
        conn.close()


def generate_unique_trx_id(conn: sqlite3.Connection) -> str:
    for _ in range(100):
        trx_id = f"{secrets.randbelow(9000000) + 1000000:07d}"
        exists = conn.execute(
            "SELECT 1 FROM transactions WHERE trx_id = ?", (trx_id,)
        ).fetchone()
        if not exists:
            return trx_id
    raise RuntimeError("Unable to generate a unique 7-digit TRX ID.")


def create_transaction(
    user_id: int,
    plan_id: int,
    amount: int,
    upi_id: str,
    selected_plans: list[int] | None = None,
) -> str:
    now_iso = datetime.now(timezone.utc).isoformat()
    selected_list = selected_plans or []
    conn = get_db_connection()
    try:
        trx_id = generate_unique_trx_id(conn)
        conn.execute(
            """
            INSERT INTO transactions (
                trx_id, user_id, plan_id, selected_plans_json, amount, upi_id, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'CREATED', ?)
            """,
            (trx_id, user_id, plan_id, json.dumps(selected_list), amount, upi_id, now_iso),
        )
        conn.commit()
        return trx_id
    finally:
        conn.close()


def attach_transaction_screenshot(trx_id: str, user_id: int, screenshot_file_id: str) -> tuple[bool, str]:
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT trx_id, user_id, status, screenshot_file_id FROM transactions WHERE trx_id = ?",
            (trx_id,),
        ).fetchone()
        if not row or row["user_id"] != user_id:
            return False, "Transaction not found for your account."
        if row["status"] in ("SUBMITTED", "APPROVED", "REJECTED"):
            return False, f"This transaction is already {row['status'].lower()}."
        conn.execute(
            """
            UPDATE transactions
            SET status = 'SUBMITTED', screenshot_file_id = ?, submitted_at = ?
            WHERE trx_id = ? AND user_id = ? AND status = 'CREATED'
            """,
            (screenshot_file_id, now_iso, trx_id, user_id),
        )
        conn.commit()
        return True, "Submitted"
    finally:
        conn.close()


def cancel_transaction(trx_id: str, user_id: int) -> None:
    conn = get_db_connection()
    try:
        conn.execute(
            """
            UPDATE transactions
            SET status = 'CANCELLED', processed_at = ?
            WHERE trx_id = ? AND user_id = ? AND status = 'CREATED'
            """,
            (datetime.now(timezone.utc).isoformat(), trx_id, user_id),
        )
        conn.commit()
    finally:
        conn.close()


# ==============================================================================
# 3. TYPOGRAPHY & TELEGRAM CUSTOM EMOJI HELPERS (UTF-16 SAFE)
# ==============================================================================

BOLD_SANS_MAP: dict[str, str] = {
    **{chr(ord("A") + i): chr(0x1D5D4 + i) for i in range(26)},
    **{chr(ord("a") + i): chr(0x1D5EE + i) for i in range(26)},
    **{str(i): chr(0x1D7EC + i) for i in range(10)},
}


def to_bold_sans(text: str) -> str:
    """Convert ASCII letters and digits into Unicode Mathematical Bold Sans-Serif."""
    return "".join(BOLD_SANS_MAP.get(ch, ch) for ch in text)


def utf16_len(text: str) -> int:
    """Return string length measured in UTF-16 code units as required by Telegram."""
    return len(text.encode("utf-16-le")) // 2


def build_custom_emoji_text(
    parts: list[tuple[str, str | None]],
) -> tuple[str, list[MessageEntity]]:
    """
    Build plain text + MessageEntity list for Telegram custom emojis.
    Each item in `parts` is `(segment_text, emoji_key_or_None)`.
    When `emoji_key` is provided and present in `CUSTOM_EMOJIS`, attaches a
    `CUSTOM_EMOJI` entity spanning `segment_text` in UTF-16 units.
    """
    chunks: list[str] = []
    raw_entities: list[MessageEntity] = []
    cursor_utf16 = 0

    for segment, emoji_key in parts:
        if not segment:
            continue
        seg_utf16_len = utf16_len(segment)
        if emoji_key and emoji_key in CUSTOM_EMOJIS:
            emoji_id = CUSTOM_EMOJIS[emoji_key].strip()
            if emoji_id and emoji_id.isdigit():
                raw_entities.append(
                    MessageEntity(
                        type=MessageEntityType.CUSTOM_EMOJI,
                        offset=cursor_utf16,
                        length=seg_utf16_len,
                        custom_emoji_id=emoji_id,
                    )
                )
        chunks.append(segment)
        cursor_utf16 += seg_utf16_len

    full_text = "".join(chunks)
    adjusted = MessageEntity.adjust_message_entities_to_utf_16(full_text, raw_entities)
    return full_text, list(adjusted)


async def send_rich_message(
    bot: Any,
    chat_id: int,
    parts: list[tuple[str, str | None]],
    reply_markup: InlineKeyboardMarkup | None = None,
) -> Any:
    """Send a text message with custom emojis; gracefully fall back if an emoji ID is rejected."""
    text, entities = build_custom_emoji_text(parts)
    try:
        return await bot.send_message(
            chat_id=chat_id,
            text=text,
            entities=entities if entities else None,
            reply_markup=reply_markup,
        )
    except BadRequest as exc:
        if "CUSTOM_EMOJI" in str(exc).upper() or "EMOJI" in str(exc).upper():
            logger.warning("Custom emoji rejected by Telegram, retrying without entities: %s", exc)
            return await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup)
        raise


async def send_rich_photo(
    bot: Any,
    chat_id: int,
    photo: str,
    parts: list[tuple[str, str | None]],
    reply_markup: InlineKeyboardMarkup | None = None,
    protect_content: bool = False,
) -> Any:
    """Send a photo; optionally disable forwarding/saving in supported Telegram clients."""
    caption, entities = build_custom_emoji_text(parts)
    try:
        return await bot.send_photo(
            chat_id=chat_id,
            photo=photo,
            caption=caption,
            caption_entities=entities if entities else None,
            reply_markup=reply_markup,
            protect_content=protect_content,
        )
    except BadRequest as exc:
        if "CUSTOM_EMOJI" in str(exc).upper() or "EMOJI" in str(exc).upper():
            logger.warning("Custom emoji rejected in caption, retrying without entities: %s", exc)
            return await bot.send_photo(
                chat_id=chat_id,
                photo=photo,
                caption=caption,
                reply_markup=reply_markup,
                protect_content=protect_content,
            )
        raise


def is_valid_upi(upi: str) -> bool:
    return bool(re.fullmatch(r"[a-zA-Z0-9._-]+@[a-zA-Z0-9.-]+", upi.strip()))


def generate_upi_qr_buffer(upi_id: str, payee_name: str, amount: int, trx_id: str) -> io.BytesIO:
    upi_uri = f"upi://pay?pa={upi_id}&pn={payee_name}&am={amount}&cu=INR&tn=TRX{trx_id}"
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(upi_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    buf.name = f"qr_{trx_id}.png"
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def format_elapsed_delivery(created_iso: str | None, processed_iso: str | None) -> str:
    if not created_iso or not processed_iso:
        return "Instant / Verified"
    try:
        t0 = datetime.fromisoformat(created_iso)
        t1 = datetime.fromisoformat(processed_iso)
        secs = max(1, int((t1 - t0).total_seconds()))
        if secs < 60:
            return f"{secs} sec"
        mins = secs // 60
        rem_secs = secs % 60
        if mins < 60:
            return f"{mins}m {rem_secs}s" if rem_secs else f"{mins} min"
        hours = mins // 60
        rem_mins = mins % 60
        return f"{hours}h {rem_mins}m"
    except ValueError:
        return "Verified"


# ==============================================================================
# 4. MENUS & KEYBOARD BUILDERS
# ==============================================================================


# ==============================================================================
# BUTTON STYLE + FONT HELPERS
# Requires python-telegram-bot >= 22.7 (style support).
# ==============================================================================

_FANCY_BUTTON_TRANSLATION = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
    "𝘼𝘽𝘾𝘿𝙀𝙁𝙂𝙃𝙄𝙅𝙆𝙇𝙈𝙉𝙊𝙋𝙌𝙍𝙎𝙏𝙐𝙑𝙒𝙓𝙔𝙕𝙖𝙗𝙘𝙙𝙚𝙛𝙜𝙝𝙞𝙟𝙠𝙡𝙢𝙣𝙤𝙥𝙦𝙧𝙨𝙩𝙪𝙫𝙬𝙭𝙮𝙯",
)


def fancy_button_text(value: Any) -> str:
    """Convert Latin button text to the requested sans-serif bold italic style."""
    return str(value).translate(_FANCY_BUTTON_TRANSLATION)


def make_button(*, text: str, callback_data: str | None = None,
                url: str | None = None, style: str | None = None) -> InlineKeyboardButton:
    """Create a styled button and keep callback/url payloads unchanged."""
    raw = str(text)
    route = (callback_data or "").lower()
    label = raw.lower()

    if style is None:
        # Back/Previous/Next buttons stay blue even when their callback opens a plan page.
        if any(x in label for x in ("back", "previous", "next")):
            style = "primary"
        elif route.startswith(("plan_open:", "p16_toggle:", "p16_locked", "demo_start:")) or "demo" in label or "check plans" in label:
            style = "danger"
        elif route.startswith(("pay_start:", "pay_verify:", "p16_continue", "adm_approve:")) or "buy" in label or "verify" in label or "approve" in label:
            style = "success"
        elif route.startswith("adm_reject:") or "reject" in label or "cancel" in label:
            style = "danger"
        elif route == "menu_proofs" or "proof" in label or "review" in label:
            style = "success"
        elif route in ("menu_support", "menu_profile", "menu_home") or any(x in label for x in ("support", "profile")):
            style = "primary"
        else:
            style = "primary"

    kwargs: dict[str, Any] = {"text": fancy_button_text(raw), "style": style}
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    return InlineKeyboardButton(**kwargs)


# Used only when a plan does not already have its own image URL in PLANS.
# Replace these sample URLs with your own pack images whenever ready.
PLAN_PLACEHOLDER_IMAGES = {
    pid: f"https://picsum.photos/seed/plan-pack-{pid}/900/1200"
    for pid in range(1, 18) if pid != 16
}


def get_plan_image(plan_id: int, plan: dict[str, Any]) -> str:
    configured = plan.get("image")
    return str(configured or PLAN_PLACEHOLDER_IMAGES.get(plan_id, ""))


def ensure_review_config_table() -> None:
    """Create the single-row review message configuration table if needed."""
    conn = get_db_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS review_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                source_chat_id INTEGER,
                source_message_id INTEGER,
                updated_at TEXT
            )
            """
        )
        conn.execute("INSERT OR IGNORE INTO review_config (id) VALUES (1)")
        conn.commit()
    finally:
        conn.close()


def build_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main menu with 17 plans and colourful navigation buttons."""

    rows: list[list[InlineKeyboardButton]] = []

    # All 17 plans with name, dot and price
    for plan_id in range(1, 18):
        plan = PLANS.get(plan_id)

        if plan:
            plan_name = str(plan.get("name", f"Plan {plan_id}"))
            plan_price = plan.get("price", 0)

            rows.append([
                make_button(
                    text=f"🔥 {plan_name}  •  ₹{plan_price}",
                    callback_data=f"plan_open:{plan_id}",
                    style="danger"
                )
            ])

    # Demo button
    rows.append([
        make_button(
            text="🎬 WATCH DEMO",
            callback_data="demo_menu",
            style="danger"
        )
    ])

    # Reviews button
    rows.append([
        make_button(
            text="⭐ CUSTOMER REVIEWS",
            callback_data="menu_reviews",
            style="success"
        )
    ])

    # Proofs and Support
    rows.append([
        make_button(
            text="✅ PAYMENT PROOFS",
            callback_data="menu_proofs",
            style="success"
        ),
        make_button(
            text="💬 SUPPORT",
            callback_data="menu_support",
            style="primary"
        )
    ])

    # Profile button
    rows.append([
        make_button(
            text="👤 MY PROFILE",
            callback_data="menu_profile",
            style="primary"
        )
    ])

    return InlineKeyboardMarkup(rows)


def build_check_plans_only_keyboard() -> InlineKeyboardMarkup:
    """CHECK PLANS menu with only 17 colourful plan buttons."""

    rows: list[list[InlineKeyboardButton]] = []

    for plan_id in range(1, 18):
        plan = PLANS.get(plan_id)

        if plan:
            plan_name = str(plan.get("name", f"Plan {plan_id}"))
            plan_price = plan.get("price", 0)

            rows.append([
                make_button(
                    text=f"🔥 {plan_name}  •  ₹{plan_price}",
                    callback_data=f"plan_open:{plan_id}",
                    style="danger"
                )
            ])

    return InlineKeyboardMarkup(rows)


def build_main_demo_menu_keyboard() -> InlineKeyboardMarkup:
    """Demo buttons for every plan except Plan 16, plus Back."""
    rows: list[list[InlineKeyboardButton]] = []
    for plan_id in range(1, 18):
        if plan_id == 16:
            continue
        plan = PLANS.get(plan_id)
        if plan:
            rows.append(
                [
                    make_button(
                        text=f"Demo 🎬 {plan['name']}",
                        callback_data=f"demo_start:{plan_id}",
                        style="danger",
                    )
                ]
            )
    rows.append([make_button(text="◀️ Back", callback_data="menu_home")])
    return InlineKeyboardMarkup(rows)


def build_admin_panel_keyboard() -> InlineKeyboardMarkup:
    """Admin controls for UPI, broadcast, promo and review message."""
    conn = get_db_connection()
    try:
        promo = conn.execute("SELECT is_running FROM promo_config WHERE id = 1").fetchone()
        is_running = bool(promo and promo["is_running"])
    finally:
        conn.close()

    rows = [
        [
            make_button(text="💳 Change UPI", callback_data="adm_change_upi"),
            make_button(text="📢 Broadcast", callback_data="adm_broadcast"),
        ],
        [
            make_button(
                text="⏹ Stop Promo" if is_running else "🚀 Run Promo",
                callback_data="adm_stop_promo" if is_running else "adm_run_promo",
            ),
            make_button(text="📝 Set Promo Message", callback_data="adm_set_promo"),
        ],
        [
            make_button(text="⭐ Set Review Message", callback_data="adm_set_review", style="success"),
        ],
    ]
    return InlineKeyboardMarkup(rows)


async def send_main_menu(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    parts: list[tuple[str, str | None]] = [
        ("💎", "diamond_1"),
        (f" {START_CAPTION}", None),
    ]
    await send_rich_photo(
        bot=context.bot,
        chat_id=chat_id,
        photo=START_IMAGE,
        parts=parts,
        reply_markup=build_main_menu_keyboard(),
        protect_content=True,
    )


async def send_demo_selection_menu(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    parts: list[tuple[str, str | None]] = [
        ("🎬 ", "fire_1"),
        ("Jis plan ka demo dekhna hai, woh plan select karo. 👇\nजिस प्लान का डेमो देखना है, वह प्लान चुनें। 👇", None),
    ]
    await send_rich_message(
        bot=context.bot,
        chat_id=chat_id,
        parts=parts,
        reply_markup=build_main_demo_menu_keyboard(),
    )


# ==============================================================================
# 5. PLAN PAGES (PLANS 1–15, PLAN 16 BUNDLE, PLAN 17 VIP GALLERY)
# ==============================================================================

async def open_plan_page(context: ContextTypes.DEFAULT_TYPE, chat_id: int, user_id: int, plan_id: int) -> None:
    plan = PLANS.get(plan_id)
    if not plan:
        await context.bot.send_message(chat_id=chat_id, text="Plan not found.")
        return

    if plan_id == 16:
        await open_plan_16_selector(context, chat_id, user_id)
        return

    if plan_id == 17:
        await open_plan_17_page(context, chat_id)
        return

    heading = to_bold_sans("PLAN DETAILS")
    parts: list[tuple[str, str | None]] = [
        ("💎 ", "diamond_2"),
        (f"{heading}\n\n", None),
        ("🛍 ", "bag_1"),
        (f"Plan Name: {plan['name']}\n", None),
        ("💰 ", "money_bag_1"),
        (f"Price: ₹{plan['price']}\n", None),
        ("🎬 ", "fire_2"),
        (f"Videos in Pack: {plan['video_count']}\n", None),
        ("⚡ ", "star_1"),
        ("Delivery Time: Instantly\n\n", None),
        ("⭐ ", "glow_star_1"),
        ("Benefits:\n", None),
        (f"{COMMON_BENEFITS}", None),
    ]

    keyboard = InlineKeyboardMarkup(
        [
            [
                make_button(
                    text=f"BUY NOW (₹{plan['price']})",
                    callback_data=f"pay_start:{plan_id}",
                )
            ],
            [make_button(text="🎬 DEMO", callback_data=f"demo_start:{plan_id}")],
            [make_button(text="◀️ BACK TO MENU", callback_data="menu_home")],
        ]
    )

    await send_rich_photo(
        bot=context.bot,
        chat_id=chat_id,
        photo=get_plan_image(plan_id, plan),
        parts=parts,
        reply_markup=keyboard,
    )



# --- SPECIAL 16TH PLAN: BUY ANY 4 PACKS FOR ₹120 ---

def eligible_bundle_plan_ids() -> list[int]:
    return [
        pid
        for pid, p in PLANS.items()
        if pid not in (16, 17) and int(p["price"]) <= 70
    ]


def build_plan_16_keyboard(selected: list[int]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []

    for pid in eligible_bundle_plan_ids():
        p = PLANS[pid]
        is_sel = pid in selected
        marker = "✅ " if is_sel else "➕ "

        rows.append(
            [
                make_button(
                    text=f"{marker}{p['name']} (₹{p['price']})",
                    callback_data=f"p16_toggle:{pid}",
                    style="success" if is_sel else "primary",
                )
            ]
        )

    if len(selected) == 4:
        rows.append(
            [
                make_button(
                    text="🔓 CONTINUE TO PAYMENT (₹120)",
                    callback_data="p16_continue",
                    style="success",
                )
            ]
        )
    else:
        rows.append(
            [
                make_button(
                    text=f"🔒 Select 4 Packs ({len(selected)}/4)",
                    callback_data="p16_locked",
                )
            ]
        )

    rows.append([
        make_button(
            text="◀️ BACK TO MENU",
            callback_data="menu_home",
        )
    ])

    return InlineKeyboardMarkup(rows)


async def open_plan_16_selector(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    user_id: int,
) -> None:
    update_user_state(user_id, bundle_selected=[])

    plan16 = PLANS[16]
    heading = to_bold_sans(str(plan16["name"]))

    parts: list[tuple[str, str | None]] = [
        ("👑 ", "crown_1"),
        (f"{heading}\n\n", None),
        ("💎 ", "diamond_3"),
        ("Choose any 4 different plans priced at ₹70 or below.\n", None),
        ("Current Selection Count: 0/4\n", None),
        ("CONTINUE TO PAYMENT will unlock once 4 packs are selected.", None),
    ]

    await send_rich_message(
        bot=context.bot,
        chat_id=chat_id,
        parts=parts,
        reply_markup=build_plan_16_keyboard([]),
    )


async def handle_plan_16_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    data: str,
) -> None:
    query = update.callback_query
    user_id = query.from_user.id
    chat_id = (
        query.message.chat_id
        if query.message
        else update.effective_chat.id
    )

    if data == "p16_locked":
        state = get_user_state(user_id)
        cnt = len(state["bundle_selected"])

        await query.answer(
            f"Select {4 - cnt} more eligible pack(s) to unlock.",
            show_alert=True,
        )
        return

    if data.startswith("p16_toggle:"):
        pid_str = data.split(":", 1)[1]

        if not pid_str.isdigit():
            await query.answer("Invalid selection.", show_alert=True)
            return

        pid = int(pid_str)

        if pid not in eligible_bundle_plan_ids():
            await query.answer(
                "This plan is not eligible (maximum price ₹70).",
                show_alert=True,
            )
            return

        state = get_user_state(user_id)
        selected = list(dict.fromkeys(state["bundle_selected"]))

        if pid in selected:
            selected.remove(pid)

            await query.answer(
                f"Removed {PLANS[pid]['name']} ({len(selected)}/4)"
            )

        else:
            if len(selected) >= 4:
                await query.answer(
                    "You can select at most 4 packs. Deselect one first.",
                    show_alert=True,
                )
                return

            selected.append(pid)

            await query.answer(
                f"Added {PLANS[pid]['name']} ({len(selected)}/4)"
            )

        update_user_state(user_id, bundle_selected=selected)

        heading = to_bold_sans(str(PLANS[16]["name"]))

        caption = (
            f"👑 {heading}\n\n"
            f"Select 4 different plans priced at ₹70 or below.\n"
            f"Current Selection Count: {len(selected)}/4"
        )

        if query.message:
            try:
                await query.message.edit_text(
                    text=caption,
                    reply_markup=build_plan_16_keyboard(selected),
                )
            except BadRequest:
                pass

        return

    if data == "p16_continue":
        state = get_user_state(user_id)
        selected = list(dict.fromkeys(state["bundle_selected"]))

        if len(selected) != 4:
            await query.answer(
                "Please select exactly 4 plans first.",
                show_alert=True,
            )
            return

        # Validate eligibility again before payment
        eligible_ids = eligible_bundle_plan_ids()

        if any(pid not in eligible_ids for pid in selected):
            await query.answer(
                "One or more selected plans are no longer eligible.",
                show_alert=True,
            )
            return

        await query.answer()

        names_list = "\n".join(
            f"• {PLANS[p]['name']}"
            for p in selected
        )

        summary_heading = to_bold_sans("SELECTED BUNDLE SUMMARY")

        await send_rich_message(
            bot=context.bot,
            chat_id=chat_id,
            parts=[
                ("💎 ", "diamond_4"),
                (f"{summary_heading}\n\n{names_list}\n\n", None),
                ("💰 ", "money_bag_2"),
                ("TOTAL AMOUNT: ₹120", None),
            ],
        )

        await start_qr_payment(
            context=context,
            chat_id=chat_id,
            user=query.from_user,
            plan_id=16,
            amount=int(PLANS[16]["price"]),
            selected_plans=selected,
        )



# --- SPECIAL 17TH PLAN: ALL VIP PACK (IMGBB GALLERY) ---

async def open_plan_17_page(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    plan17 = PLANS[17]
    heading = to_bold_sans(str(plan17["name"]))
    parts: list[tuple[str, str | None]] = [
        ("👑 ", "crown_2"),
        (f"{heading}\n\n", None),
        ("💰 ", "money_bag_3"),
        (f"Price: ₹{plan17['price']}\n", None),
        ("🖼 ", "diamond_5"),
        (f"Gallery Preview: {len(VIP_IMAGES)} VIP Images Available\n", None),
        ("⚡ ", "star_2"),
        ("Delivery Time: Instantly\n\n", None),
        ("⭐ ", "glow_star_1"),
        (f"Benefits:\n{COMMON_BENEFITS}", None),
    ]
    keyboard = InlineKeyboardMarkup(
        [
            [
                make_button(
                    text=f"BUY NOW (₹{plan17['price']})",
                    callback_data="pay_start:17",
                )
            ],
            [make_button(text="🖼 OPEN VIP GALLERY", callback_data="vip_gal:0")],
            [make_button(text="◀️ BACK TO MENU", callback_data="menu_home")],
        ]
    )
    await send_rich_photo(
        bot=context.bot,
        chat_id=chat_id,
        photo=get_plan_image(17, plan17),
        parts=parts,
        reply_markup=keyboard,
    )


async def show_vip_gallery_image(
    update: Update, context: ContextTypes.DEFAULT_TYPE, index: int
) -> None:
    query = update.callback_query
    chat_id = query.message.chat_id if query.message else update.effective_chat.id

    if not VIP_IMAGES:
        await query.answer("No VIP gallery images configured.", show_alert=True)
        return

    total = len(VIP_IMAGES)
    safe_idx = index % total
    img_url = VIP_IMAGES[safe_idx]
    heading = to_bold_sans("ALL VIP PACK GALLERY")
    caption = f"👑 {heading}\nImage {safe_idx + 1} of {total}"

    nav_row = [
        make_button(text="◀️ Previous", callback_data=f"vip_gal:{(safe_idx - 1) % total}"),
        make_button(text="Next ▶️", callback_data=f"vip_gal:{(safe_idx + 1) % total}"),
    ]
    keyboard = InlineKeyboardMarkup(
        [
            nav_row,
            [make_button(text=f"BUY NOW (₹{PLANS[17]['price']})", callback_data="pay_start:17", style="success")],
            [make_button(text="◀️ BACK TO VIP PACK", callback_data="plan_open:17")],
        ]
    )

    # Replace the previous gallery image with a protected one. Telegram cannot
    # add protect_content while editing an existing unprotected message.
    if query.message:
        try:
            await query.message.delete()
        except TelegramError:
            pass

    await context.bot.send_photo(
        chat_id=chat_id,
        photo=img_url,
        caption=caption,
        reply_markup=keyboard,
    )
    await query.answer()




# ==============================================================================
# 6. DEMO VIDEO SYSTEM (DIRECT URL + AUTO SKIP + NAVIGATION)
# ==============================================================================

async def send_demo_video_item(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    plan_id: int,
    demo_index: int,
    old_message_id: int | None = None,
) -> None:
    plan = PLANS.get(plan_id)
    if not plan:
        return

    demos: list[str] = list(plan.get("videos") or [])
    total = len(demos)

    if total == 0:
        return

    if demo_index < 0:
        demo_index = 0

    # NEXT clicked after last demo
    if demo_index >= total:
        if old_message_id is not None:
            try:
                await context.bot.delete_message(
                    chat_id=chat_id,
                    message_id=old_message_id,
                )
            except TelegramError:
                pass

        end_keyboard = InlineKeyboardMarkup([
            [
                make_button(
                    text=f"BUY NOW (₹{plan['price']})",
                    callback_data=f"pay_start:{plan_id}",
                    style="success",
                )
            ],
            [
                make_button(
                    text="◀️ BACK TO PLAN",
                    callback_data=f"plan_open:{plan_id}",
                )
            ],
        ])

        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                f"Oops! Demos are over for {plan['name']}.\n\n"
                "Please purchase this plan to see the complete content.\n"
                "Thank you for choosing our bot!"
            ),
            reply_markup=end_keyboard,
        )
        return

    # Try URLs directly, automatically skip failed ones
    for current_index in range(demo_index, total):

        video_url = demos[current_index]

        if not isinstance(video_url, str):
            continue

        video_url = video_url.strip()
        parsed = urlparse(video_url)

        if parsed.scheme not in ("https", "http") or not parsed.netloc:
            continue

        current_num = current_index + 1

        caption = (
            f"🎬 {plan['name']}\n"
            f"Demo {current_num} of {total}\n\n"
            "This is a preview. Select an option below to continue."
        )

        nav_row = []

        if current_index > 0:
            nav_row.append(
                make_button(
                    text="◀️ PREVIOUS",
                    callback_data=f"demo_step:{plan_id}:{current_index - 1}",
                )
            )

        nav_row.append(
            make_button(
                text="NEXT DEMO ▶️",
                callback_data=f"demo_step:{plan_id}:{current_index + 1}",
            )
        )

        keyboard_rows = [
            nav_row,
            [
                make_button(
                    text="◀️ BACK TO PLAN",
                    callback_data=f"plan_open:{plan_id}",
                )
            ],
        ]

        try:
            # Send video directly using URL
            sent_message = await context.bot.send_video(
                chat_id=chat_id,
                video=video_url,
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard_rows),
                protect_content=True,
                supports_streaming=True,
                read_timeout=120,
                write_timeout=120,
                connect_timeout=30,
                pool_timeout=30,
            )

            # Delete old demo only after new demo is sent successfully
            if old_message_id is not None:
                try:
                    await context.bot.delete_message(
                        chat_id=chat_id,
                        message_id=old_message_id,
                    )
                except TelegramError:
                    pass

            logger.info(
                "Direct demo sent: plan=%s demo=%s message=%s",
                plan_id,
                current_num,
                sent_message.message_id,
            )
            return

        except Exception as exc:
            logger.warning(
                "Direct demo URL failed; trying next URL: plan=%s demo=%s error=%s",
                plan_id,
                current_num,
                exc,
            )
            continue

    # No loading or error message if every URL fails
    if old_message_id is not None:
        try:
            await context.bot.delete_message(
                chat_id=chat_id,
                message_id=old_message_id,
            )
        except TelegramError:
            pass


async def handle_demo_step(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    plan_id: int,
    target_index: int,
) -> None:
    query = update.callback_query

    if not query:
        return

    try:
        await query.answer()
    except TelegramError:
        pass

    chat_id = (
        query.message.chat_id
        if query.message
        else update.effective_chat.id
    )

    plan = PLANS.get(plan_id)

    if not plan:
        return

    demos = list(plan.get("videos") or [])

    if target_index < 0:
        target_index = 0

    if target_index > len(demos):
        return

    await send_demo_video_item(
        context=context,
        chat_id=chat_id,
        plan_id=plan_id,
        demo_index=target_index,
        old_message_id=(
            query.message.message_id
            if query.message
            else None
        ),
    )



# ==============================================================================
# 7. QR PAYMENT & SCREENSHOT VERIFICATION SYSTEM
# ==============================================================================

async def start_qr_payment(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    user: Any,
    plan_id: int,
    amount: int,
    selected_plans: list[int] | None = None,
) -> None:
    upsert_user(user)

    user_display = user.full_name or user.first_name or f"User {user.id}"

    loading_msg = await context.bot.send_message(
        chat_id=chat_id,
        text=f"Generating QR (₹{amount}) for {user_display}...",
    )

    for frame in ("▰▱▱▱", "▰▰▱▱", "▰▰▰▱", "▰▰▰▰"):
        try:
            await loading_msg.edit_text(
                f"💳 Preparing your secure payment QR\n\n"
                f"👤 {user_display}\n"
                f"💰 Amount: ₹{amount}\n\n"
                f"{frame}"
            )
        except TelegramError:
            pass

        await asyncio.sleep(0.22)

    current_upi = get_current_upi()

    trx_id = create_transaction(
        user_id=user.id,
        plan_id=plan_id,
        amount=amount,
        upi_id=current_upi,
        selected_plans=selected_plans,
    )

    update_user_state(
        user.id,
        mode="awaiting_screenshot",
        active_trx_id=trx_id,
    )

    try:
        await loading_msg.delete()
    except TelegramError:
        pass

    plan_label = str(PLANS[plan_id]["name"])

    if plan_id == 16 and selected_plans:
        picked_names = ", ".join(
            PLANS[p]["name"] for p in selected_plans
        )
        plan_label = f"{plan_label} [{picked_names}]"

    qr_buf = generate_upi_qr_buffer(
        upi_id=current_upi,
        payee_name=UPI_PAYEE_NAME,
        amount=amount,
        trx_id=trx_id,
    )

    heading = to_bold_sans("PAYMENT PAGE")

    parts: list[tuple[str, str | None]] = [
        ("💳 ", "card_1"),
        (f"{heading}\n", None),
        ("💰 ", "money_bag_1"),
        (f"Amount - ₹{amount}\n", None),
        ("🛍 ", "bag_1"),
        (f"Plan Name - {plan_label}\n", None),
        ("🪙 ", "coin_1"),
        (f"UPI ID - {current_upi}\n", None),
        ("👤 ", "diamond_1"),
        (f"Payee Name - {UPI_PAYEE_NAME}\n", None),
        ("⭐ ", "star_1"),
        (f"TRX ID: {trx_id}\n\n", None),
        (
            "PAYMENT STEPS\n"
            "1. Scan this QR using any UPI app.\n"
            "2. Confirm the amount and pay.\n"
            "3. Tap Verify My Payment below.\n"
            "4. Upload the payment receipt screenshot.\n\n"
            "Keep your Transaction ID for reference.",
            None,
        ),
    ]


    keyboard = InlineKeyboardMarkup(
        [
            [make_button(text="✅ Verify My Payment", callback_data=f"pay_verify:{trx_id}", style="success")],
            [make_button(text="❌ Cancel Purchase", callback_data=f"pay_cancel:{trx_id}")],
        ]
    )

    await send_rich_photo(
        bot=context.bot,
        chat_id=chat_id,
        photo=qr_buf,
        parts=parts,
        reply_markup=keyboard,
    )


async def handle_verify_button(
    update: Update, context: ContextTypes.DEFAULT_TYPE, trx_id: str
) -> None:
    query = update.callback_query
    user_id = query.from_user.id
    chat_id = query.message.chat_id if query.message else update.effective_chat.id

    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT trx_id, user_id, status FROM transactions WHERE trx_id = ?",
            (trx_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row or row["user_id"] != user_id:
        await query.answer("Transaction not found.", show_alert=True)
        return

    if row["status"] in ("SUBMITTED", "APPROVED", "REJECTED"):
        await query.answer(f"Payment is already {row['status'].lower()}.", show_alert=True)
        return

    update_user_state(user_id, mode="awaiting_screenshot", active_trx_id=trx_id)
    await query.answer()
    await context.bot.send_message(
        chat_id=chat_id,
        text="Please upload your payment screenshot. Make sure the screenshot is clear and readable.",
    )


async def handle_cancel_purchase(
    update: Update, context: ContextTypes.DEFAULT_TYPE, trx_id: str
) -> None:
    query = update.callback_query
    user_id = query.from_user.id
    chat_id = query.message.chat_id if query.message else update.effective_chat.id

    cancel_transaction(trx_id, user_id)
    state = get_user_state(user_id)
    if state["active_trx_id"] == trx_id:
        update_user_state(user_id, mode=None, active_trx_id=None)

    await query.answer("Purchase cancelled.")
    await context.bot.send_message(
        chat_id=chat_id,
        text=f"Transaction {trx_id} has been cancelled.",
        reply_markup=InlineKeyboardMarkup(
            [[make_button(text="◀️ BACK TO MENU", callback_data="menu_home")]]
        ),
    )


async def handle_payment_screenshot_message(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message
    user = update.effective_user
    if not message or not user or not message.photo:
        return

    upsert_user(user)
    state = get_user_state(user.id)
    trx_id = state.get("active_trx_id")
    if not trx_id:
        await message.reply_text("Please click BUY NOW on a plan first to generate a QR code and TRX ID.")
        return

    photo_file_id = message.photo[-1].file_id
    ok, reason = attach_transaction_screenshot(trx_id, user.id, photo_file_id)
    if not ok:
        await message.reply_text(reason)
        return

    update_user_state(user.id, mode=None, active_trx_id=None)

    conn = get_db_connection()
    try:
        tx = conn.execute(
            "SELECT * FROM transactions WHERE trx_id = ?", (trx_id,)
        ).fetchone()
    finally:
        conn.close()

    if not tx:
        return

    plan_id = int(tx["plan_id"])
    plan_name = str(PLANS.get(plan_id, {}).get("name", f"Plan {plan_id}"))
    if plan_id == 16 and tx["selected_plans_json"]:
        try:
            sel_ids = json.loads(tx["selected_plans_json"])
            if sel_ids:
                plan_name = f"{plan_name} ({', '.join(PLANS[i]['name'] for i in sel_ids if i in PLANS)})"
        except json.JSONDecodeError:
            pass

    user_handle = f"@{user.username}" if user.username else "No username"
    user_details = f"{user.id} / {user_handle} ({user.full_name})"
    sub_time = tx["submitted_at"] or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    await message.reply_text(
        "Your screenshot has been received successfully❤️. Please wait 5–10 minutes while our admin checks your payment.✅"
    )

    heading = to_bold_sans("PAYMENT RECEIVED")
    admin_parts: list[tuple[str, str | None]] = [
        ("💳 ", "card_2"),
        (f"{heading}\n", None),
        ("💰 ", "money_bag_1"),
        (f"Amount - ₹{tx['amount']}\n", None),
        ("🛍 ", "bag_2"),
        (f"Plan Name - {plan_name}\n", None),
        ("👤 ", "diamond_2"),
        (f"User ID / Username - {user_details}\n", None),
        ("🕒 ", "star_2"),
        (f"Time of Submission - {sub_time}\n", None),
        ("🔢 ", "coin_2"),
        (f"TRX ID - {trx_id}", None),
    ]

    admin_kb = InlineKeyboardMarkup(
        [
            [
                make_button(text="✅ APPROVE", callback_data=f"adm_approve:{trx_id}", style="success"),
                make_button(text="❌ REJECT", callback_data=f"adm_reject:{trx_id}", style="danger"),
            ]
        ]
    )

    for admin_id in ADMIN_IDS:
        try:
            await send_rich_photo(
                bot=context.bot,
                chat_id=admin_id,
                photo=photo_file_id,
                parts=admin_parts,
                reply_markup=admin_kb,
            )
        except TelegramError as exc:
            logger.error("Failed to notify admin %s for TRX %s: %s", admin_id, trx_id, exc)


# ==============================================================================
# 8. ADMIN APPROVAL, REJECTION & PURCHASE ANNOUNCEMENTS
# ==============================================================================

async def handle_admin_payment_decision(
    update: Update, context: ContextTypes.DEFAULT_TYPE, decision: str, trx_id: str
) -> None:
    query = update.callback_query
    admin_user = query.from_user

    if admin_user.id not in ADMIN_IDS:
        await query.answer("Unauthorized: Admins only.", show_alert=True)
        return

    processed_iso = datetime.now(timezone.utc).isoformat()
    conn = get_db_connection()
    try:
        tx = conn.execute(
            "SELECT * FROM transactions WHERE trx_id = ?", (trx_id,)
        ).fetchone()
        if not tx:
            await query.answer("Transaction not found.", show_alert=True)
            return

        if tx["status"] != "SUBMITTED":
            await query.answer(f"Already processed ({tx['status']}).", show_alert=True)
            return

        buyer_id = int(tx["user_id"])
        plan_id = int(tx["plan_id"])
        amount = int(tx["amount"])
        screenshot_id = tx["screenshot_file_id"]
        created_at = tx["created_at"]

        if decision == "approve":
            cur = conn.execute(
                """
                UPDATE transactions
                SET status = 'APPROVED', processed_at = ?, processed_by = ?
                WHERE trx_id = ? AND status = 'SUBMITTED'
                """,
                (processed_iso, admin_user.id, trx_id),
            )
            if cur.rowcount == 0:
                await query.answer("Already approved by another action.", show_alert=True)
                return

            plans_to_grant: list[int] = [plan_id]
            if plan_id == 16 and tx["selected_plans_json"]:
                try:
                    sel = json.loads(tx["selected_plans_json"])
                    if isinstance(sel, list) and sel:
                        plans_to_grant = [int(x) for x in sel if int(x) in PLANS]
                except json.JSONDecodeError:
                    pass

            for pid in plans_to_grant:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO purchased_plans (user_id, plan_id, trx_id, granted_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (buyer_id, pid, trx_id, processed_iso),
                )

            buyer_row = conn.execute(
                "SELECT opted_in_announcements, share_screenshot_publicly FROM users WHERE user_id = ?",
                (buyer_id,),
            ).fetchone()
            share_public = bool(buyer_row and buyer_row["share_screenshot_publicly"])

            recipients = conn.execute(
                "SELECT user_id FROM users WHERE opted_in_announcements = 1"
            ).fetchall()
            recipient_ids = [int(r["user_id"]) for r in recipients]
            conn.commit()
        else:
            cur = conn.execute(
                """
                UPDATE transactions
                SET status = 'REJECTED', processed_at = ?, processed_by = ?
                WHERE trx_id = ? AND status = 'SUBMITTED'
                """,
                (processed_iso, admin_user.id, trx_id),
            )
            if cur.rowcount == 0:
                await query.answer("Already processed.", show_alert=True)
                return
            conn.commit()
            plans_to_grant = []
            share_public = False
            recipient_ids = []
    finally:
        conn.close()

    if decision == "reject":
        await query.answer("Payment rejected.")
        if query.message:
            try:
                await query.message.edit_caption(
                    caption=f"{query.message.caption or ''}\n\n❌ REJECTED (TRX: {trx_id})"
                )
            except BadRequest:
                pass
        try:
            await context.bot.send_message(
                chat_id=buyer_id,
                text=(
                    f"Your payment for TRX ID {trx_id} has been rejected. "
                    "Please contact support if you believe there has been a mistake."
                ),
            )
        except TelegramError as exc:
            logger.error("Failed to notify buyer %s of rejection: %s", buyer_id, exc)
        return

    await query.answer("Payment approved & access delivered.")
    if query.message:
        try:
            await query.message.edit_caption(
                caption=f"{query.message.caption or ''}\n\n✅ APPROVED (TRX: {trx_id})"
            )
        except BadRequest:
            pass

    plan_obj = PLANS.get(plan_id, {})
    plan_display_name = str(plan_obj.get("name", f"Plan {plan_id}"))
    join_buttons: list[list[InlineKeyboardButton]] = []
    for pid in plans_to_grant:
        p_info = PLANS.get(pid)
        if p_info and p_info.get("channel_link"):
            label = (
                f"JOIN NOW ({p_info['name']})"
                if len(plans_to_grant) > 1
                else "JOIN NOW"
            )
            join_buttons.append([make_button(text=label, url=str(p_info["channel_link"]))])

    success_heading = to_bold_sans("PAYMENT SUCCESSFUL")
    buyer_parts: list[tuple[str, str | None]] = [
        ("🎉 ", "boom_1"),
        (f"{success_heading}\n\n", None),
        (
            f"Congratulations! Your payment for {plan_display_name} has been approved. "
            "Click the button below to join your channel.",
            None,
        ),
    ]
    try:
        await send_rich_message(
            bot=context.bot,
            chat_id=buyer_id,
            parts=buyer_parts,
            reply_markup=InlineKeyboardMarkup(join_buttons) if join_buttons else None,
        )
    except TelegramError as exc:
        logger.error("Failed to send approval message to buyer %s: %s", buyer_id, exc)

    # Purchase Announcements
    delivery_time_str = format_elapsed_delivery(created_at, processed_iso)
    ann_parts: list[tuple[str, str | None]] = [
        ("🔥 ", "fire_3"),
        ("Our new user purchased a plan just now! Check it out.\n", None),
        ("🛍 ", "bag_1"),
        (f"Plan Name - {plan_display_name}\n", None),
        ("💰 ", "money_bag_2"),
        (f"Price - ₹{amount}\n", None),
        ("⚡ ", "star_3"),
        (f"Delivered In - {delivery_time_str}", None),
    ]
    check_plans_kb = InlineKeyboardMarkup(
        [[make_button(text="CHECK PLANS", callback_data="menu_check_plans", style="danger")]]
    )

    for uid in recipient_ids:
        for attempt in range(3):
            try:
                if share_public and screenshot_id:
                    await send_rich_photo(
                        bot=context.bot,
                        chat_id=uid,
                        photo=screenshot_id,
                        parts=ann_parts,
                        reply_markup=check_plans_kb,
                    )
                else:
                    await send_rich_message(
                        bot=context.bot,
                        chat_id=uid,
                        parts=ann_parts,
                        reply_markup=check_plans_kb,
                    )
                break
            except RetryAfter as ra:
                await asyncio.sleep(float(ra.retry_after) + 0.5)
            except (Forbidden, BadRequest):
                break
            except TelegramError as exc:
                logger.warning("Announcement error for user %s (attempt %d): %s", uid, attempt + 1, exc)
                await asyncio.sleep(0.5)
        await asyncio.sleep(0.04)


# ==============================================================================
# 9. PROFILE, PROOFS, SUPPORT & DEMO DETECTION
# ==============================================================================

async def send_user_profile(context: ContextTypes.DEFAULT_TYPE, chat_id: int, user: Any) -> None:
    upsert_user(user)
    conn = get_db_connection()
    try:
        u_row = conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user.id,)
        ).fetchone()
        approved_txs = conn.execute(
            "SELECT trx_id, plan_id, amount, selected_plans_json, processed_at FROM transactions WHERE user_id = ? AND status = 'APPROVED' ORDER BY processed_at DESC",
            (user.id,),
        ).fetchall()
        latest_tx = conn.execute(
            "SELECT trx_id, plan_id, amount, status, submitted_at, created_at FROM transactions WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (user.id,),
        ).fetchone()
    finally:
        conn.close()

    reg_date = u_row["registered_at"] if u_row else "N/A"
    total_purchases = len(approved_txs)

    purchased_names: list[str] = []
    for row in approved_txs:
        pid = int(row["plan_id"])
        if pid == 16 and row["selected_plans_json"]:
            try:
                sel = json.loads(row["selected_plans_json"])
                for sp in sel:
                    if int(sp) in PLANS:
                        purchased_names.append(str(PLANS[int(sp)]["name"]))
            except json.JSONDecodeError:
                pass
        elif pid in PLANS:
            purchased_names.append(str(PLANS[pid]["name"]))

    unique_purchased = list(dict.fromkeys(purchased_names))
    purchased_text = ", ".join(unique_purchased) if unique_purchased else "None yet"

    if latest_tx:
        latest_status = f"{latest_tx['status']} (TRX {latest_tx['trx_id']}, ₹{latest_tx['amount']})"
    else:
        latest_status = "No transactions yet"

    heading = to_bold_sans("MY PROFILE")
    username_str = f"@{user.username}" if user.username else "Not set"
    parts: list[tuple[str, str | None]] = [
        ("💎 ", "diamond_6"),
        (f"{heading}\n\n", None),
        ("👤 ", "star_1"),
        (f"User Name: {user.full_name or user.first_name or 'User'}\n", None),
        ("🆔 ", "coin_1"),
        (f"Telegram User ID: {user.id}\n", None),
        ("🔗 ", "star_2"),
        (f"Username: {username_str}\n", None),
        ("📅 ", "star_3"),
        (f"Registration Date: {reg_date}\n", None),
        ("💰 ", "money_bag_1"),
        (f"Total Successful Purchases: {total_purchases}\n", None),
        ("🛍 ", "bag_1"),
        (f"Purchased Plans: {purchased_text}\n", None),
        ("📊 ", "chart_up_1"),
        (f"Payment Status: {latest_status}", None),
    ]

    await send_rich_message(
        bot=context.bot,
        chat_id=chat_id,
        parts=parts,
        reply_markup=InlineKeyboardMarkup(
            [[make_button(text="◀️ BACK TO MENU", callback_data="menu_home")]]
        ),
    )


# ==============================================================================
# 10. ADMIN PANEL, BROADCAST & RECURRING 2-HOUR PROMO CAMPAIGN
# ==============================================================================

async def deliver_message_with_retry(
    bot: Any,
    target_chat_id: int,
    source_chat_id: int,
    source_message_id: int,
    max_retries: int = 3,
) -> tuple[bool, str | None]:
    for attempt in range(max_retries):
        try:
            await bot.copy_message(
                chat_id=target_chat_id,
                from_chat_id=source_chat_id,
                message_id=source_message_id,
            )
            return True, None
        except RetryAfter as ra:
            wait_sec = float(ra.retry_after) + 0.5
            logger.warning("Rate limited while sending to %s; sleeping %.1fs", target_chat_id, wait_sec)
            await asyncio.sleep(wait_sec)
        except (Forbidden, BadRequest) as exc:
            return False, str(exc)
        except TelegramError as exc:
            if attempt == max_retries - 1:
                return False, str(exc)
            await asyncio.sleep(0.5 * (attempt + 1))
    return False, "Max retries exceeded"


async def execute_broadcast(
    context: ContextTypes.DEFAULT_TYPE,
    admin_id: int,
    source_chat_id: int,
    source_message_id: int,
) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_db_connection()
    try:
        users = conn.execute(
            "SELECT user_id FROM users WHERE opted_in_broadcasts = 1 ORDER BY user_id ASC"
        ).fetchall()
        user_ids = [int(r["user_id"]) for r in users]
        cur = conn.execute(
            """
            INSERT INTO broadcasts (admin_id, source_chat_id, source_message_id, total_users, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (admin_id, source_chat_id, source_message_id, len(user_ids), now_iso),
        )
        broadcast_id = int(cur.lastrowid)
        conn.commit()
    finally:
        conn.close()

    status_msg = await context.bot.send_message(
        chat_id=admin_id,
        text=f"Broadcast started for {len(user_ids)} opted-in users...",
    )

    delivered = 0
    failed = 0
    processed = 0

    for uid in user_ids:
        conn = get_db_connection()
        try:
            already = conn.execute(
                "SELECT status FROM broadcast_logs WHERE broadcast_id = ? AND user_id = ?",
                (broadcast_id, uid),
            ).fetchone()
            if already:
                if already["status"] == "DELIVERED":
                    delivered += 1
                else:
                    failed += 1
                processed += 1
                continue
        finally:
            conn.close()

        ok, err_detail = await deliver_message_with_retry(
            bot=context.bot,
            target_chat_id=uid,
            source_chat_id=source_chat_id,
            source_message_id=source_message_id,
        )
        processed += 1
        log_status = "DELIVERED" if ok else "FAILED"
        if ok:
            delivered += 1
        else:
            failed += 1

        conn = get_db_connection()
        try:
            conn.execute(
                """
                INSERT OR IGNORE INTO broadcast_logs (broadcast_id, user_id, status, error_detail, logged_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (broadcast_id, uid, log_status, err_detail, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
        finally:
            conn.close()

        await asyncio.sleep(0.04)

    done_iso = datetime.now(timezone.utc).isoformat()
    conn = get_db_connection()
    try:
        conn.execute(
            """
            UPDATE broadcasts
            SET delivered_count = ?, failed_count = ?, completed_at = ?
            WHERE broadcast_id = ?
            """,
            (delivered, failed, done_iso, broadcast_id),
        )
        conn.commit()
    finally:
        conn.close()

    report_heading = to_bold_sans("BROADCAST REPORT")
    report_text = (
        f"{report_heading}\n\n"
        f"Total Registered Users: {len(user_ids)}\n"
        f"Successfully Delivered: {delivered}\n"
        f"Failed Deliveries: {failed}\n"
        f"Total Processed: {processed}"
    )
    try:
        await status_msg.edit_text(report_text)
    except TelegramError:
        await context.bot.send_message(chat_id=admin_id, text=report_text)


async def promo_tick_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Periodic job running every 2 hours while promo campaign is active."""
    conn = get_db_connection()
    try:
        promo = conn.execute("SELECT * FROM promo_config WHERE id = 1").fetchone()
        if not promo or not promo["is_running"]:
            return
        src_chat = promo["source_chat_id"]
        src_msg = promo["source_message_id"]
        if not src_chat or not src_msg:
            return
        users = conn.execute(
            "SELECT user_id FROM users WHERE opted_in_broadcasts = 1 ORDER BY user_id ASC"
        ).fetchall()
        user_ids = [int(r["user_id"]) for r in users]
    finally:
        conn.close()

    for uid in user_ids:
        await deliver_message_with_retry(
            bot=context.bot,
            target_chat_id=uid,
            source_chat_id=int(src_chat),
            source_message_id=int(src_msg),
        )
        await asyncio.sleep(0.04)

    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE promo_config SET last_run_at = ?, updated_at = ? WHERE id = 1",
            (datetime.now(timezone.utc).isoformat(), datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def schedule_promo_job(application: Application) -> None:
    if application.job_queue is None:
        logger.warning("JobQueue not available; recurring promo timer requires python-telegram-bot[job-queue].")
        return
    for job in application.job_queue.get_jobs_by_name("promo_campaign_job"):
        job.schedule_removal()
    application.job_queue.run_repeating(
        promo_tick_job,
        interval=PROMO_INTERVAL_SECONDS,
        first=PROMO_INTERVAL_SECONDS,
        name="promo_campaign_job",
    )


def unschedule_promo_job(application: Application) -> None:
    if application.job_queue is None:
        return
    for job in application.job_queue.get_jobs_by_name("promo_campaign_job"):
        job.schedule_removal()


async def post_init_restore_promo(application: Application) -> None:
    conn = get_db_connection()
    try:
        promo = conn.execute("SELECT * FROM promo_config WHERE id = 1").fetchone()
        is_running = bool(promo and promo["is_running"])
        has_msg = bool(promo and promo["source_chat_id"] and promo["source_message_id"])
    finally:
        conn.close()

    if is_running and has_msg:
        schedule_promo_job(application)
        logger.info("Restored active promo campaign schedule (every 2 hours).")


# ==============================================================================
# 11. COMMAND, CALLBACK & MESSAGE HANDLERS
# ==============================================================================

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    chat = update.effective_chat
    if not user or not chat:
        return
    upsert_user(user)
    update_user_state(user.id, mode=None, active_trx_id=None)
    await send_main_menu(context, chat.id)


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    chat = update.effective_chat
    if not user or not chat:
        return
    if user.id not in ADMIN_IDS:
        await update.effective_message.reply_text("Access denied. This command is for authorized admins only.")
        return

    upsert_user(user)
    heading = to_bold_sans("ADMIN PANEL")
    await send_rich_message(
        bot=context.bot,
        chat_id=chat.id,
        parts=[
            ("👑 ", "crown_1"),
            (f"{heading}\nSelect an action below:", None),
        ],
        reply_markup=build_admin_panel_keyboard(),
    )


async def delete_previous_bot_screen(query: Any) -> None:
    """Delete the bot message whose navigation button was clicked."""
    if not query or not query.message:
        return
    try:
        await query.message.delete()
    except TelegramError:
        pass


async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return

    user = query.from_user
    upsert_user(user)
    data = query.data
    chat_id = query.message.chat_id if query.message else update.effective_chat.id

    if data == "menu_home":
        await query.answer()
        await delete_previous_bot_screen(query)
        update_user_state(user.id, mode=None, active_trx_id=None)
        await send_main_menu(context, chat_id)
        return

    if data == "menu_check_plans":
        await query.answer()
        await delete_previous_bot_screen(query)
        heading = to_bold_sans("AVAILABLE PLANS")
        await send_rich_message(
            bot=context.bot,
            chat_id=chat_id,
            parts=[
                ("💎 ", "diamond_1"),
                (f"{heading}\nSelect a plan below:", None),
            ],
            reply_markup=build_check_plans_only_keyboard(),
        )
        return

    if data == "demo_menu":
        await query.answer()
        await delete_previous_bot_screen(query)
        await send_demo_selection_menu(context, chat_id)
        return

    if data == "menu_reviews":
        ensure_review_config_table()
        conn = get_db_connection()
        try:
            review_row = conn.execute(
                "SELECT source_chat_id, source_message_id FROM review_config WHERE id = 1"
            ).fetchone()
        finally:
            conn.close()
        if not review_row or not review_row["source_chat_id"] or not review_row["source_message_id"]:
            await query.answer("Reviews have not been set by the admin yet.", show_alert=True)
            return
        await query.answer()
        await delete_previous_bot_screen(query)
        try:
            await context.bot.copy_message(
                chat_id=chat_id,
                from_chat_id=int(review_row["source_chat_id"]),
                message_id=int(review_row["source_message_id"]),
            )
        except TelegramError as exc:
            logger.error("Unable to send review message: %s", exc)
            await context.bot.send_message(chat_id=chat_id, text="Reviews are temporarily unavailable.")
        return

    if data == "menu_proofs":
        await query.answer()
        await delete_previous_bot_screen(query)
        await context.bot.send_message(
            chat_id=chat_id,
            text="View verified customer proofs here:",
            reply_markup=InlineKeyboardMarkup(
                [
                    [make_button(text="✅ Open Proofs", url=PROOF_URL)],
                    [make_button(text="◀️ BACK TO MENU", callback_data="menu_home")],
                ]
            ),
        )
        return

    if data == "menu_support":
        await query.answer()
        await delete_previous_bot_screen(query)
        await context.bot.send_message(
            chat_id=chat_id,
            text="Need assistance? Reach our support team here:",
            reply_markup=InlineKeyboardMarkup(
                [
                    [make_button(text="💬 Contact Support", url=SUPPORT_URL)],
                    [make_button(text="◀️ BACK TO MENU", callback_data="menu_home")],
                ]
            ),
        )
        return

    if data == "menu_profile":
        await query.answer()
        await delete_previous_bot_screen(query)
        await send_user_profile(context, chat_id, user)
        return

    if data.startswith("plan_open:"):
        pid_raw = data.split(":", 1)[1]
        if pid_raw.isdigit() and int(pid_raw) in PLANS:
            await query.answer()
            await delete_previous_bot_screen(query)
            await open_plan_page(context, chat_id, user.id, int(pid_raw))
        else:
            await query.answer("Invalid plan.", show_alert=True)
        return

    if data.startswith("p16_"):
        await handle_plan_16_callback(update, context, data)
        return

    if data.startswith("vip_gal:"):
        idx_raw = data.split(":", 1)[1]
        if idx_raw.isdigit():
            await show_vip_gallery_image(update, context, int(idx_raw))
        else:
            await query.answer("Invalid gallery index.", show_alert=True)
        return

    if data.startswith("demo_start:"):
        pid_raw = data.split(":", 1)[1]
        if pid_raw.isdigit() and int(pid_raw) in PLANS:
            await query.answer()
            await send_demo_video_item(
                context,
                chat_id,
                int(pid_raw),
                0,
                old_message_id=query.message.message_id if query.message else None,
            )
        else:
            await query.answer("Invalid demo plan.", show_alert=True)
        return

    if data.startswith("demo_step:"):
        parts = data.split(":")
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            await handle_demo_step(update, context, int(parts[1]), int(parts[2]))
        else:
            await query.answer("Invalid demo step.", show_alert=True)
        return

    if data.startswith("pay_start:"):
        pid_raw = data.split(":", 1)[1]
        if pid_raw.isdigit() and int(pid_raw) in PLANS:
            pid = int(pid_raw)
            if pid == 16:
                await handle_plan_16_callback(update, context, "p16_continue")
                return
            await query.answer()
            await delete_previous_bot_screen(query)
            await start_qr_payment(
                context=context,
                chat_id=chat_id,
                user=user,
                plan_id=pid,
                amount=int(PLANS[pid]["price"]),
            )
        else:
            await query.answer("Invalid payment request.", show_alert=True)
        return

    if data.startswith("pay_verify:"):
        trx_id = data.split(":", 1)[1]
        await handle_verify_button(update, context, trx_id)
        return

    if data.startswith("pay_cancel:"):
        trx_id = data.split(":", 1)[1]
        await delete_previous_bot_screen(query)
        await handle_cancel_purchase(update, context, trx_id)
        return

    if data.startswith("adm_approve:"):
        trx_id = data.split(":", 1)[1]
        await handle_admin_payment_decision(update, context, "approve", trx_id)
        return

    if data.startswith("adm_reject:"):
        trx_id = data.split(":", 1)[1]
        await handle_admin_payment_decision(update, context, "reject", trx_id)
        return

    # Admin Panel actions
    if data.startswith("adm_"):
        if user.id not in ADMIN_IDS:
            await query.answer("Unauthorized.", show_alert=True)
            return

        if data == "adm_change_upi":
            update_user_state(user.id, mode="admin_awaiting_upi")
            await query.answer()
            await context.bot.send_message(chat_id=chat_id, text="Send your new UPI ID.")
            return

        if data == "adm_broadcast":
            update_user_state(user.id, mode="admin_awaiting_broadcast")
            await query.answer()
            await context.bot.send_message(chat_id=chat_id, text="Send your broadcast message.")
            return

        if data == "adm_set_promo":
            update_user_state(user.id, mode="admin_awaiting_promo")
            await query.answer()
            await context.bot.send_message(chat_id=chat_id, text="Send your promotional message.")
            return

        if data == "adm_set_review":
            update_user_state(user.id, mode="admin_awaiting_review")
            await query.answer()
            await context.bot.send_message(
                chat_id=chat_id,
                text="Send the review message now. You can send plain text, a photo with caption, or a video with caption.",
            )
            return

        if data == "adm_run_promo":
            conn = get_db_connection()
            try:
                promo = conn.execute("SELECT * FROM promo_config WHERE id = 1").fetchone()
                if not promo or not promo["source_chat_id"] or not promo["source_message_id"]:
                    await query.answer("Set a promo message first using 'Set Promo Message'.", show_alert=True)
                    return
                conn.execute(
                    "UPDATE promo_config SET is_running = 1, updated_at = ? WHERE id = 1",
                    (datetime.now(timezone.utc).isoformat(),),
                )
                conn.commit()
            finally:
                conn.close()

            schedule_promo_job(context.application)
            await query.answer("Promo campaign started (runs every 2 hours).")
            await context.bot.send_message(
                chat_id=chat_id,
                text="Promotional campaign is now ACTIVE and will repeat every 2 hours.",
                reply_markup=build_admin_panel_keyboard(),
            )
            return

        if data == "adm_stop_promo":
            conn = get_db_connection()
            try:
                conn.execute(
                    "UPDATE promo_config SET is_running = 0, updated_at = ? WHERE id = 1",
                    (datetime.now(timezone.utc).isoformat(),),
                )
                conn.commit()
            finally:
                conn.close()

            unschedule_promo_job(context.application)
            await query.answer("Promo campaign stopped.")
            await context.bot.send_message(
                chat_id=chat_id,
                text="Promotional campaign has been STOPPED.",
                reply_markup=build_admin_panel_keyboard(),
            )
            return

    await query.answer("Unknown action.", show_alert=False)


async def message_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat
    if not message or not user or not chat:
        return

    upsert_user(user)
    state = get_user_state(user.id)
    mode = state.get("mode")

    # 1. Admin interactive states
    if user.id in ADMIN_IDS:
        if mode == "admin_awaiting_upi":
            upi_candidate = (message.text or "").strip()
            if not is_valid_upi(upi_candidate):
                await message.reply_text("Invalid UPI ID format (example: name@bank). Please send a valid UPI ID:")
                return
            set_current_upi(upi_candidate)
            update_user_state(user.id, mode=None)
            await message.reply_text(
                f"UPI ID updated and saved permanently: {upi_candidate}",
                reply_markup=build_admin_panel_keyboard(),
            )
            return

        if mode == "admin_awaiting_broadcast":
            update_user_state(user.id, mode=None)
            await execute_broadcast(
                context=context,
                admin_id=user.id,
                source_chat_id=chat.id,
                source_message_id=message.message_id,
            )
            return

        if mode == "admin_awaiting_review":
            ensure_review_config_table()
            now_iso = datetime.now(timezone.utc).isoformat()
            conn = get_db_connection()
            try:
                conn.execute(
                    """
                    UPDATE review_config
                    SET source_chat_id = ?, source_message_id = ?, updated_at = ?
                    WHERE id = 1
                    """,
                    (chat.id, message.message_id, now_iso),
                )
                conn.commit()
            finally:
                conn.close()
            update_user_state(user.id, mode=None)
            await message.reply_text(
                "Review message saved. Users can now open it using the Reviews button.",
                reply_markup=build_admin_panel_keyboard(),
            )
            return

        if mode == "admin_awaiting_promo":
            update_user_state(user.id, mode=None)
            now_iso = datetime.now(timezone.utc).isoformat()
            conn = get_db_connection()
            try:
                conn.execute(
                    """
                    UPDATE promo_config
                    SET source_chat_id = ?, source_message_id = ?, updated_at = ?
                    WHERE id = 1
                    """,
                    (chat.id, message.message_id, now_iso),
                )
                conn.commit()
            finally:
                conn.close()
            await message.reply_text(
                "Promotional message saved permanently. Use 'Run Promo' when ready to start the 2-hour campaign.",
                reply_markup=build_admin_panel_keyboard(),
            )
            return

    # 2. Payment screenshot upload state
    if mode == "awaiting_screenshot":
        if message.photo:
            await handle_payment_screenshot_message(update, context)
        else:
            await message.reply_text(
                "Please upload your payment screenshot. Make sure the screenshot is clear and readable."
            )
        return

    # 3. Case-insensitive 'demo' detection (ignoring extra spaces; not triggered during commands/inputs)
    if message.text and re.fullmatch(r"\s*demo\s*", message.text, flags=re.IGNORECASE):
        await send_demo_selection_menu(context, chat.id)
        return


def main() -> None:
    if not BOT_TOKEN:
        raise ValueError("Set BOT_TOKEN as an environment variable in your hosting dashboard.")
    if not ADMIN_IDS or len(ADMIN_IDS) > 3:
        raise ValueError("Configure between 1 and 3 numeric Telegram IDs in ADMIN_IDS.")

    init_db()

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init_restore_promo)
        .build()
    )

    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("admin", cmd_admin))
    application.add_handler(CallbackQueryHandler(callback_router))
    application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, message_router))

    logger.info("Starting Premium Plan Selling Bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
