import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [int(admin_id.strip()) for admin_id in os.getenv("ADMIN_IDS", "").split(",") if admin_id.strip()]
DB_PATH = os.getenv("DB_PATH", "bot.db")

XUI_URL_1 = os.getenv("XUI_URL_1")
XUI_USER_1 = os.getenv("XUI_USER_1")
XUI_PASS_1 = os.getenv("XUI_PASS_1")
XUI_INBOUND_ID_1 = int(os.getenv("XUI_INBOUND_ID_1", "1"))

XUI_URL_2 = os.getenv("XUI_URL_2")
XUI_USER_2 = os.getenv("XUI_USER_2")
XUI_PASS_2 = os.getenv("XUI_PASS_2")
XUI_INBOUND_ID_2 = int(os.getenv("XUI_INBOUND_ID_2", "1"))

YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID")
YOOKASSA_SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY")

CRYPTOCLOUD_API_KEY = os.getenv("CRYPTOCLOUD_API_KEY")
CRYPTOCLOUD_SHOP_ID = os.getenv("CRYPTOCLOUD_SHOP_ID")
