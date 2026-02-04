import re
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from config import Config
from database import (
    async_session_maker,
    URL,
    HealthCheck,
    calculate_uptime,
)

config = Config()
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()


def is_valid_url(url: str) -> bool:
    """Validate URL format"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


async def get_user_urls(user_id: int, session: AsyncSession) -> list[URL]:
    """Get all URLs for a specific user"""
    stmt = select(URL).where(URL.user_id == user_id).order_by(desc(URL.created_at))
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_url_by_id(url_id: int, user_id: int, session: AsyncSession) -> Optional[URL]:
    """Get URL by ID, ensuring user owns it"""
    stmt = select(URL).where(URL.id == url_id, URL.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


@dp.message(CommandStart())
async def cmd_start(message: Message):
    """Welcome message"""
    await message.answer(
        "👋 Welcome to Health Checker Bot!\n\n"
        "I can monitor your URLs and notify you when they're down.\n\n"
        "Commands:\n"
        "/add <url> - Add URL to track\n"
        "/list - List your tracked URLs\n"
        "/remove <id> - Remove URL by ID\n"
        "/interval <id> <seconds> - Set check interval\n"
        "/notify <id> <chat_id> - Set notification destination\n"
        "/status <id> - Show URL status and history\n"
        "/uptime <id> - Show uptime percentage\n\n"
        "You can also just send me a URL to add it!"
    )


@dp.message(Command("add"))
async def cmd_add(message: Message):
    """Add URL to track"""
    # Extract URL from command
    text = message.text or ""
    parts = text.split(maxsplit=1)
    
    if len(parts) < 2:
        await message.answer("❌ Please provide a URL.\nUsage: /add <url>")
        return
    
    url = parts[1].strip()
    
    if not is_valid_url(url):
        await message.answer("❌ Invalid URL format. Please provide a valid URL (e.g., https://example.com)")
        return
    
    async with async_session_maker() as session:
        # Check if URL already exists for this user
        stmt = select(URL).where(URL.url == url, URL.user_id == message.from_user.id)
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            await message.answer(f"⚠️ URL already tracked (ID: {existing.id})")
            return
        
        # Create new URL
        new_url = URL(
            url=url,
            user_id=message.from_user.id,
            check_interval=60,  # Default 1 minute
            notification_chat_id=message.chat.id,  # Default to current chat
        )
        session.add(new_url)
        await session.commit()
        await session.refresh(new_url)
        
        await message.answer(
            f"✅ URL added successfully!\n\n"
            f"ID: {new_url.id}\n"
            f"URL: {url}\n"
            f"Check interval: {new_url.check_interval}s\n"
            f"Notifications: {new_url.notification_chat_id or 'Not set'}\n\n"
            f"Use /notify {new_url.id} <chat_id> to set notification destination."
        )


@dp.message(F.text.regexp(re.compile(r'^https?://', re.IGNORECASE)))
async def handle_url_message(message: Message):
    """Handle URL sent as plain message"""
    url = message.text.strip()
    
    if not is_valid_url(url):
        await message.answer("❌ Invalid URL format.")
        return
    
    async with async_session_maker() as session:
        # Check if URL already exists for this user
        stmt = select(URL).where(URL.url == url, URL.user_id == message.from_user.id)
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            await message.answer(f"⚠️ URL already tracked (ID: {existing.id})")
            return
        
        # Create new URL
        new_url = URL(
            url=url,
            user_id=message.from_user.id,
            check_interval=60,
            notification_chat_id=message.chat.id,
        )
        session.add(new_url)
        await session.commit()
        await session.refresh(new_url)
        
        await message.answer(
            f"✅ URL added successfully!\n\n"
            f"ID: {new_url.id}\n"
            f"URL: {url}\n"
            f"Check interval: {new_url.check_interval}s\n"
            f"Notifications: {new_url.notification_chat_id or 'Not set'}"
        )


@dp.message(Command("list"))
async def cmd_list(message: Message):
    """List all URLs tracked by user"""
    async with async_session_maker() as session:
        urls = await get_user_urls(message.from_user.id, session)
        
        if not urls:
            await message.answer("📋 You don't have any tracked URLs yet.\nUse /add <url> to add one!")
            return
        
        response = "📋 Your tracked URLs:\n\n"
        
        for url in urls:
            uptime = await calculate_uptime(url.id, session)
            status_icon = "🟢" if url.is_active else "🔴"
            
            response += (
                f"{status_icon} ID: {url.id}\n"
                f"   URL: {url.url}\n"
                f"   Interval: {url.check_interval}s\n"
                f"   Uptime: {uptime}%\n"
                f"   Notify: {url.notification_chat_id or 'Not set'}\n\n"
            )
        
        await message.answer(response)


@dp.message(Command("remove"))
async def cmd_remove(message: Message):
    """Remove URL from tracking"""
    text = message.text or ""
    parts = text.split(maxsplit=1)
    
    if len(parts) < 2:
        await message.answer("❌ Please provide URL ID.\nUsage: /remove <id>")
        return
    
    try:
        url_id = int(parts[1].strip())
    except ValueError:
        await message.answer("❌ Invalid URL ID. Please provide a number.")
        return
    
    async with async_session_maker() as session:
        url = await get_url_by_id(url_id, message.from_user.id, session)
        
        if not url:
            await message.answer("❌ URL not found or you don't have permission to remove it.")
            return
        
        url_url = url.url
        await session.delete(url)
        await session.commit()
        
        await message.answer(f"✅ URL removed: {url_url}")


@dp.message(Command("interval"))
async def cmd_interval(message: Message):
    """Set check interval for URL"""
    text = message.text or ""
    parts = text.split()
    
    if len(parts) < 3:
        await message.answer("❌ Please provide URL ID and interval.\nUsage: /interval <id> <seconds>")
        return
    
    try:
        url_id = int(parts[1])
        interval = int(parts[2])
    except ValueError:
        await message.answer("❌ Invalid format. Both ID and interval must be numbers.")
        return
    
    if interval < 10:
        await message.answer("❌ Minimum interval is 10 seconds.")
        return
    
    async with async_session_maker() as session:
        url = await get_url_by_id(url_id, message.from_user.id, session)
        
        if not url:
            await message.answer("❌ URL not found or you don't have permission to modify it.")
            return
        
        url.check_interval = interval
        await session.commit()
        
        await message.answer(f"✅ Check interval updated to {interval} seconds for URL ID {url_id}.")


@dp.message(Command("notify"))
async def cmd_notify(message: Message):
    """Set notification destination"""
    text = message.text or ""
    parts = text.split()
    
    if len(parts) < 3:
        await message.answer("❌ Please provide URL ID and chat ID.\nUsage: /notify <id> <chat_id>")
        return
    
    try:
        url_id = int(parts[1])
        chat_id = int(parts[2])
    except ValueError:
        await message.answer("❌ Invalid format. Both ID and chat_id must be numbers.")
        return
    
    async with async_session_maker() as session:
        url = await get_url_by_id(url_id, message.from_user.id, session)
        
        if not url:
            await message.answer("❌ URL not found or you don't have permission to modify it.")
            return
        
        url.notification_chat_id = chat_id
        await session.commit()
        
        await message.answer(f"✅ Notification destination set to chat {chat_id} for URL ID {url_id}.")


@dp.message(Command("status"))
async def cmd_status(message: Message):
    """Show URL status and recent check history"""
    text = message.text or ""
    parts = text.split(maxsplit=1)
    
    if len(parts) < 2:
        await message.answer("❌ Please provide URL ID.\nUsage: /status <id>")
        return
    
    try:
        url_id = int(parts[1].strip())
    except ValueError:
        await message.answer("❌ Invalid URL ID. Please provide a number.")
        return
    
    async with async_session_maker() as session:
        url = await get_url_by_id(url_id, message.from_user.id, session)
        
        if not url:
            await message.answer("❌ URL not found or you don't have permission to view it.")
            return
        
        # Get recent checks (last 10)
        stmt = (
            select(HealthCheck)
            .where(HealthCheck.url_id == url_id)
            .order_by(desc(HealthCheck.checked_at))
            .limit(10)
        )
        result = await session.execute(stmt)
        checks = list(result.scalars().all())
        
        # Calculate uptime
        uptime = await calculate_uptime(url_id, session)
        
        # Get total check counts
        from sqlalchemy import func
        total_stmt = select(func.count(HealthCheck.id)).where(HealthCheck.url_id == url_id)
        total_result = await session.execute(total_stmt)
        total_checks = total_result.scalar() or 0
        
        success_stmt = select(func.count(HealthCheck.id)).where(
            HealthCheck.url_id == url_id,
            HealthCheck.is_success == True
        )
        success_result = await session.execute(success_stmt)
        successful_checks = success_result.scalar() or 0
        
        response = (
            f"📊 Status for URL ID {url_id}\n\n"
            f"URL: {url.url}\n"
            f"Status: {'🟢 Active' if url.is_active else '🔴 Inactive'}\n"
            f"Interval: {url.check_interval}s\n"
            f"Uptime: {uptime}%\n"
            f"Total checks: {total_checks}\n"
            f"Successful: {successful_checks}\n"
            f"Failed: {total_checks - successful_checks}\n\n"
        )
        
        if checks:
            response += "Recent checks:\n"
            for check in checks[:5]:  # Show last 5
                status_icon = "✅" if check.is_success else "❌"
                status_text = f"HTTP {check.status_code}" if check.status_code else check.error_message or "Error"
                time_str = check.checked_at.strftime("%Y-%m-%d %H:%M:%S") if check.checked_at else "N/A"
                response += f"{status_icon} {time_str} - {status_text}"
                if check.response_time:
                    response += f" ({check.response_time:.0f}ms)"
                response += "\n"
        else:
            response += "No checks performed yet."
        
        await message.answer(response)


@dp.message(Command("uptime"))
async def cmd_uptime(message: Message):
    """Show uptime percentage for URL"""
    text = message.text or ""
    parts = text.split(maxsplit=1)
    
    if len(parts) < 2:
        await message.answer("❌ Please provide URL ID.\nUsage: /uptime <id>")
        return
    
    try:
        url_id = int(parts[1].strip())
    except ValueError:
        await message.answer("❌ Invalid URL ID. Please provide a number.")
        return
    
    async with async_session_maker() as session:
        url = await get_url_by_id(url_id, message.from_user.id, session)
        
        if not url:
            await message.answer("❌ URL not found or you don't have permission to view it.")
            return
        
        uptime = await calculate_uptime(url_id, session)
        
        # Get check counts
        from sqlalchemy import func
        total_stmt = select(func.count(HealthCheck.id)).where(HealthCheck.url_id == url_id)
        total_result = await session.execute(total_stmt)
        total_checks = total_result.scalar() or 0
        
        if total_checks == 0:
            await message.answer(f"📈 URL: {url.url}\n\nNo checks performed yet.")
            return
        
        success_stmt = select(func.count(HealthCheck.id)).where(
            HealthCheck.url_id == url_id,
            HealthCheck.is_success == True
        )
        success_result = await session.execute(success_stmt)
        successful_checks = success_result.scalar() or 0
        
        failed_checks = total_checks - successful_checks
        
        await message.answer(
            f"📈 Uptime for URL ID {url_id}\n\n"
            f"URL: {url.url}\n"
            f"Uptime: {uptime}%\n\n"
            f"Total checks: {total_checks}\n"
            f"✅ Successful: {successful_checks}\n"
            f"❌ Failed: {failed_checks}"
        )
