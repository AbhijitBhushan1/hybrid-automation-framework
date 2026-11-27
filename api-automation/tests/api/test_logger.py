
from api_framework.utils.logger import get_logger


logger = get_logger(__name__)

def test_logger_rotation():
  
      # Generate enough logs to trigger rotation
      for i in range(100):
          logger.info(
              "Testing log rotation | iteration=%s | message=%s",
              i,
              "A" * 100
          )
  
      print("Log rotation test completed!")    


# def test_logger_levels_and_rotation():

#     # 1. Test all logging levels
#     logger.debug("Testing DEBUG level")
#     logger.info("Testing INFO level")
#     logger.warning("Testing WARNING level")
#     logger.error("Testing ERROR level")
#     logger.critical("Testing CRITICAL level")

#     # 2. Generate enough logs to trigger rotation
#     for i in range(100):
#         logger.info(
#             "Testing log rotation | iteration=%s | message=%s",
#             i,
#             "A" * 100
#         )

#     # 3. Verify log directory and main file
#     log_directory = Path("logs")
#     log_file = log_directory / "automation.log"

#     assert log_directory.exists(), "Logs directory not found"
#     assert log_file.exists(), "Main log file not found"

#     # 4. Verify that rotation created backup files
#     backup_files = list(
#         log_directory.glob("automation.log.*")
#     )

#     assert len(backup_files) > 0, (
#         "Log rotation did not create backup files"
#     )

#     print("\nLog rotation test completed successfully.")
#     print("Main log file:", log_file)
#     print("Backup files:", [file.name for file in backup_files])
