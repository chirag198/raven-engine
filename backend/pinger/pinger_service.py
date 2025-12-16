#!/usr/bin/env python3
"""
BlackFlag Pinger Service
Main service that monitors Redis and processes scan requests automatically
"""

import time
import logging
import signal
import sys
from datetime import datetime
from .request_processor import RequestProcessor
from .result_formatter import ResultFormatter
from colorama import Fore, Style, init

# Initialize colorama for colored output
init(autoreset=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

class PingerService:
    def __init__(self):
        self.processor = RequestProcessor()
        self.formatter = ResultFormatter()
        self.running = False
        self.monitor_interval = 5  # seconds
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info("🛑 Shutdown signal received, stopping pinger service...")
        self.running = False
    
    def start(self):
        """Start the pinger service"""
        logger.info(f"{Style.BRIGHT}{Fore.GREEN}🚀 BlackFlag Pinger Service Starting{Style.RESET_ALL}")
        logger.info("="*80)
        
        self.running = True
        
        # Initial setup
        self._initial_setup()
        
        # Main monitoring loop
        self._monitoring_loop()
        
        logger.info("👋 Pinger service stopped")
    
    def _initial_setup(self):
        """Perform initial setup"""
        logger.info("🔧 Performing initial setup...")
        
        # Ensure Redis connection
        if not self.processor.redis_client.is_connected():
            logger.error("❌ Failed to connect to Redis, retrying...")
            if not self.processor.redis_client.connect():
                logger.error("💥 Could not establish Redis connection, exiting...")
                sys.exit(1)
        
        # Ensure requests are available
        self.processor.ensure_requests_available()
        
        # Cleanup old data
        cleaned = self.processor.cleanup_old_data()
        if cleaned > 0:
            logger.info(f"🧹 Cleaned up {cleaned} expired keys")
        
        logger.info("✅ Initial setup completed")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        logger.info(f"👁️ Starting monitoring loop (checking every {self.monitor_interval}s)")
        
        while self.running:
            try:
                # Check for pending requests and process them
                processed = self.processor.process_all_pending_requests()
                
                if processed > 0:
                    logger.info(f"✅ Processed {processed} requests")
                
                # Display status (only if no requests were processed)
                if processed == 0:
                    self._display_status()
                
                # Wait for next cycle
                time.sleep(self.monitor_interval)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"💥 Error in monitoring loop: {e}")
                time.sleep(self.monitor_interval)
    
    def _display_status(self):
        """Display current system status"""
        try:
            system_status = self.processor.get_system_status()
            
            # Format status display
            status_display = self.formatter.format_monitoring_status(
                system_status['redis'],
                system_status['scanners']
            )
            
            # Clear screen and show status
            print("\033[2J\033[H", end="")  # Clear screen
            print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
            print(f"{Style.BRIGHT}{Fore.GREEN}BlackFlag Security Scanner - Monitoring Dashboard{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
            print(f"Last Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            print(status_display)
            
            # Show any recent activity
            if system_status['redis'].get('completed_requests', 0) > 0:
                print(f"\n{Fore.GREEN}✅ Recent Activity: {system_status['redis']['completed_requests']} scans completed{Style.RESET_ALL}")
            
            if system_status['redis'].get('pending_requests', 0) > 0:
                print(f"{Fore.YELLOW}⏳ Pending: {system_status['redis']['pending_requests']} requests waiting{Style.RESET_ALL}")
            
            if system_status['redis'].get('processing_requests', 0) > 0:
                print(f"{Fore.BLUE}🔄 Processing: {system_status['redis']['processing_requests']} requests in progress{Style.RESET_ALL}")
            
            print(f"\n{Fore.CYAN}Press Ctrl+C to stop monitoring{Style.RESET_ALL}")
            
        except Exception as e:
            logger.error(f"Failed to display status: {e}")

def main():
    """Main entry point"""
    print(f"{Style.BRIGHT}{Fore.GREEN}")
    print("="*80)
    print("  ██████╗ ██╗      █████╗  ██████╗██╗  ██╗███████╗██╗      █████╗  ██████╗ ")
    print("  ██╔══██╗██║     ██╔══██╗██╔════╝██║ ██╔╝██╔════╝██║     ██╔══██╗██╔════╝ ")
    print("  ██████╔╝██║     ███████║██║     █████╔╝ █████╗  ██║     ███████║██║  ███╗")
    print("  ██╔══██╗██║     ██╔══██║██║     ██╔═██╗ ██╔══╝  ██║     ██╔══██║██║   ██║")
    print("  ██████╔╝███████╗██║  ██║╚██████╗██║  ██╗██║     ███████╗██║  ██║╚██████╔╝")
    print("  ╚═════╝ ╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝     ╚══════╝╚═╝  ╚═╝ ╚═════╝ ")
    print("="*80)
    print("                    🔍 PINGER SERVICE - AUTO SCANNER 🔍")
    print("="*80)
    print(Style.RESET_ALL)
    
    service = PingerService()
    service.start()

if __name__ == "__main__":
    main()