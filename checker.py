import asyncio
import time
from datetime import datetime, timedelta, timezone
from typing import Dict

import aiohttp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot import bot
from database import async_session_maker, URL, HealthCheck, CheckFailure


class HealthChecker:
    """Background service for checking URL health"""
    
    def __init__(self):
        self.running = False
        self.url_timers: Dict[int, float] = {}  # url_id -> next_check_time
    
    async def check_url(self, url_obj: URL, session: AsyncSession):
        """Perform a single health check for a URL"""
        start_time = time.time()
        is_success = False
        status_code = None
        error_message = None
        
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as http_session:
                async with http_session.get(url_obj.url, allow_redirects=True) as response:
                    status_code = response.status
                    is_success = status_code == 200
                    if not is_success:
                        error_message = f"HTTP {status_code}"
        except asyncio.TimeoutError:
            error_message = "Request timeout"
        except aiohttp.ClientError as e:
            error_message = f"Connection error: {str(e)}"
        except Exception as e:
            error_message = f"Unexpected error: {str(e)}"
        
        response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        # Record check in database
        check = HealthCheck(
            url_id=url_obj.id,
            status_code=status_code,
            response_time=response_time,
            is_success=is_success,
            error_message=error_message,
            checked_at=datetime.now(timezone.utc),
        )
        session.add(check)
        
        # Handle failure or recovery
        if not is_success:
            await self.handle_failure(url_obj, session, error_message or f"HTTP {status_code}")
        else:
            # URL recovered - reset failure tracker
            await self.reset_failure_tracker(url_obj.id, session)
        
        await session.commit()
    
    async def handle_failure(self, url_obj: URL, session: AsyncSession, error_message: str):
        """Handle URL failure - send notification if needed"""
        if not url_obj.notification_chat_id:
            return  # No notification destination configured
        
        # Get or create failure tracking
        stmt = select(CheckFailure).where(CheckFailure.url_id == url_obj.id)
        result = await session.execute(stmt)
        failure_tracker = result.scalar_one_or_none()
        
        if not failure_tracker:
            failure_tracker = CheckFailure(
                url_id=url_obj.id,
                failure_count=0,
            )
            session.add(failure_tracker)
        
        failure_tracker.failure_count += 1
        
        # Send notification (avoid spamming - notify on first failure or after 5 minutes)
        should_notify = False
        if failure_tracker.last_notified_at is None:
            should_notify = True
        else:
            time_since_notification = datetime.now(timezone.utc) - failure_tracker.last_notified_at
            if time_since_notification > timedelta(minutes=5):
                should_notify = True
        
        if should_notify:
            try:
                message = (
                    f"⚠️ URL Health Check Failed\n\n"
                    f"URL: {url_obj.url}\n"
                    f"Error: {error_message}\n"
                    f"Failure count: {failure_tracker.failure_count}\n"
                    f"Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
                )
                await bot.send_message(
                    chat_id=url_obj.notification_chat_id,
                    text=message
                )
                failure_tracker.last_notified_at = datetime.utcnow()
            except Exception as e:
                # Log error but don't fail the check
                print(f"Failed to send notification: {e}")
        
        await session.commit()
    
    async def reset_failure_tracker(self, url_id: int, session: AsyncSession):
        """Reset failure tracker when URL recovers"""
        stmt = select(CheckFailure).where(CheckFailure.url_id == url_id)
        result = await session.execute(stmt)
        failure_tracker = result.scalar_one_or_none()
        
        if failure_tracker and failure_tracker.failure_count > 0:
            # URL recovered - reset counter
            failure_tracker.failure_count = 0
            failure_tracker.last_notified_at = None
            await session.commit()
    
    async def run_check_cycle(self):
        """Run a single check cycle for all active URLs"""
        async with async_session_maker() as session:
            # Get all active URLs
            stmt = select(URL).where(URL.is_active == True)
            result = await session.execute(stmt)
            urls = list(result.scalars().all())
            
            current_time = time.time()
            
            for url_obj in urls:
                # Check if it's time to check this URL
                next_check = self.url_timers.get(url_obj.id, 0)
                
                if current_time >= next_check:
                    # Perform check
                    await self.check_url(url_obj, session)
                    
                    # Schedule next check
                    self.url_timers[url_obj.id] = current_time + url_obj.check_interval
                else:
                    # Initialize timer if not set
                    if url_obj.id not in self.url_timers:
                        self.url_timers[url_obj.id] = current_time + url_obj.check_interval
    
    async def start(self):
        """Start the health checker service"""
        self.running = True
        print("Health checker service started")
        
        while self.running:
            try:
                await self.run_check_cycle()
                # Sleep for a short time to avoid busy waiting
                await asyncio.sleep(5)  # Check every 5 seconds for new URLs or timer updates
            except Exception as e:
                print(f"Error in health checker cycle: {e}")
                await asyncio.sleep(10)  # Wait longer on error
    
    async def stop(self):
        """Stop the health checker service"""
        self.running = False
        print("Health checker service stopped")


# Global checker instance
checker = HealthChecker()
