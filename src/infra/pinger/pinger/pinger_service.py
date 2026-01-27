#!/usr/bin/env python3
"""
BlackFlag Pinger Service
Main service that monitors Redis and processes scan requests automatically
"""

import logging
import signal
import sys
import time
from datetime import datetime

from colorama import Fore, Style, init

from .redis_client import RedisClient
from .request_processor import RequestProcessor
from .result_formatter import ResultFormatter

init(autoreset=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class PingerService:
    def __init__(self):
        self.processor = RequestProcessor()
        self.formatter = ResultFormatter()
        self.running = False
        self.monitor_interval = 5  # Check every 5 seconds

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info("🛑 Shutdown signal received, stopping pinger service...")
        self.running = False

    def start(self):
        """Start the pinger service"""
        logger.info(
            f"{Style.BRIGHT}{Fore.GREEN}🚀 BlackFlag Pinger Service Starting{Style.RESET_ALL}"
        )
        logger.info("=" * 80)

        self.running = True

        self._initial_setup()

        self._monitoring_loop()

        logger.info("👋 Pinger service stopped")

    def _initial_setup(self):
        """Perform initial setup"""
        logger.info("🔧 Performing initial setup...")

        if not self.processor.redis_client.is_connected():
            logger.error("❌ Failed to connect to Redis, retrying...")
            if not self.processor.redis_client.connect():
                logger.error("💥 Could not establish Redis connection, exiting...")
                sys.exit(1)

        # Check for existing requests
        self.processor.ensure_requests_available()

        # Cleanup old data
        cleaned = self.processor.cleanup_old_data()
        if cleaned > 0:
            logger.info(f"🧹 Cleaned up {cleaned} old records")

        logger.info("✅ Initial setup completed")

    def _monitoring_loop(self):
        """Main monitoring loop"""
        logger.info(
            f"👁️ Starting monitoring loop (checking every {self.monitor_interval}s)"
        )

        while self.running:
            try:
                # Always check and log queue status
                queue_length = self.processor.redis_client.get_queue_length(
                    RedisClient.QUEUE_QUEUED
                )

                if queue_length > 0:
                    logger.info(f"📥 Found {queue_length} request(s) in queue!")

                # Process all queued requests
                processed = self.processor.process_all_queued_requests()

                if processed > 0:
                    logger.info(f"✅ Processed {processed} requests in this cycle")

                # Display status when idle
                if processed == 0:
                    self._display_status()

                time.sleep(self.monitor_interval)

            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"💥 Error in monitoring loop: {e}", exc_info=True)
                time.sleep(self.monitor_interval)

    def _display_status(self):
        """Display current system status"""
        try:
            system_status = self.processor.get_system_status()

            status_display = self.formatter.format_monitoring_status(
                system_status["redis"], system_status["scanners"]
            )

            # Clear screen and display status
            print("\033[2J\033[H", end="")
            print(f"{Fore.CYAN}{'=' * 80}{Style.RESET_ALL}")
            print(
                f"{Style.BRIGHT}{Fore.GREEN}BlackFlag Security Scanner - Monitoring Dashboard{Style.RESET_ALL}"
            )
            print(f"{Fore.CYAN}{'=' * 80}{Style.RESET_ALL}")
            print(f"Last Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            print(status_display)

            # Show queue status with colors
            redis_stats = system_status["redis"]

            print(f"\n{Fore.WHITE}📊 Queue Status:{Style.RESET_ALL}")

            queued = redis_stats.get("queued_requests", 0)
            processing = redis_stats.get("processing_requests", 0)
            completed = redis_stats.get("completed_requests", 0)
            failed = redis_stats.get("failed_requests", 0)

            if queued > 0:
                print(
                    f"  {Fore.YELLOW}⏳ Queued: {queued} requests waiting{Style.RESET_ALL}"
                )
            else:
                print(
                    f"  {Fore.WHITE}⏳ Queued: 0 (waiting for new requests){Style.RESET_ALL}"
                )

            if processing > 0:
                print(
                    f"  {Fore.BLUE}🔄 Processing: {processing} requests in progress{Style.RESET_ALL}"
                )
            else:
                print(f"  {Fore.WHITE}🔄 Processing: 0{Style.RESET_ALL}")

            print(
                f"  {Fore.GREEN}✅ Completed: {completed} scans done{Style.RESET_ALL}"
            )

            if failed > 0:
                print(f"  {Fore.RED}❌ Failed: {failed} scans failed{Style.RESET_ALL}")
            else:
                print(f"  {Fore.WHITE}❌ Failed: 0{Style.RESET_ALL}")

            print(
                f"\n{Fore.CYAN}Monitoring '{RedisClient.QUEUE_QUEUED}' for new requests...{Style.RESET_ALL}"
            )
            print(f"{Fore.CYAN}Press Ctrl+C to stop{Style.RESET_ALL}")

        except Exception as e:
            logger.error(f"Failed to display status: {e}")


def main():
    """Main entry point"""
    print(f"{Style.BRIGHT}{Fore.GREEN}")
    print("=" * 80)
    print("  ██████╗ ██╗      █████╗  ██████╗██╗  ██╗███████╗██╗      █████╗  ██████╗ ")
    print("  ██╔══██╗██║     ██╔══██╗██╔════╝██║ ██╔╝██╔════╝██║     ██╔══██╗██╔════╝ ")
    print("  ██████╔╝██║     ███████║██║     █████╔╝ █████╗  ██║     ███████║██║  ███╗")
    print("  ██╔══██╗██║     ██╔══██║██║     ██╔═██╗ ██╔══╝  ██║     ██╔══██║██║   ██║")
    print("  ██████╔╝███████╗██║  ██║╚██████╗██║  ██╗██║     ███████╗██║  ██║╚██████╔╝")
    print("  ╚═════╝ ╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝     ╚══════╝╚═╝  ╚═╝ ╚═════╝ ")
    print("=" * 80)
    print("                    🔍 PINGER SERVICE - AUTO SCANNER 🔍")
    print("=" * 80)
    print(Style.RESET_ALL)

    service = PingerService()
    service.start()


if __name__ == "__main__":
    main()
