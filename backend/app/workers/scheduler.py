import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    logger.info("DocVault worker started. Waiting for jobs...")
    while True:
        # Reminder jobs will be added here in Phase 7
        time.sleep(60)

if __name__ == "__main__":
    main()
