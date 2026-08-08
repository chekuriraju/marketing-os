import logging
import sys
from marketing_os.validate_startup import validate_envs


def configure_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def main():
    configure_logging()
    missing = validate_envs()
    if missing:
        logging.fatal("Startup validation failed: missing env vars: %s", ", ".join(missing))
        # exit non-zero to fail fast in CI / containers
        sys.exit(1)

    logging.info("Startup validation passed")
    # Continue with normal startup logic here if needed
    sys.exit(0)


if __name__ == '__main__':
    main()
