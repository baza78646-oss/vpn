import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import web
import aiosqlite

from bot.config import BOT_TOKEN, DB_PATH
from bot.database import init_db
from bot.xui import get_sub_links
from bot.handlers import user, payment, admin, support

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def sub_handler(request):
    uuid = request.match_info.get('uuid', None)
    if not uuid:
         return web.Response(status=400, text="Bad Request")

    # Validate UUID exists in DB
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT username, sub_end_date FROM users WHERE sub_uuid = ?', (uuid,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return web.Response(status=404, text="Not Found")
            import datetime
            end_date_str = row['sub_end_date']
            if not end_date_str:
                return web.Response(status=403, text="Subscription not active")
            end_date = datetime.datetime.fromisoformat(end_date_str)
            if end_date < datetime.datetime.now():
                return web.Response(status=403, text="Subscription expired")
            username = row['username']

    # Fetch from 3X-UI servers
    links_base64 = await get_sub_links(uuid, username)

    return web.Response(text=links_base64, content_type='text/plain')

async def main():
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(user.router)
    dp.include_router(payment.router)
    dp.include_router(admin.router)
    dp.include_router(support.router)

    # Web app for subscription links
    app = web.Application()
    app.router.add_get('/sub/{uuid}', sub_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()
    logger.info("Web server started on 0.0.0.0:8080")

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")
