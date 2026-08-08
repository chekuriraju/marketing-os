import logging
from typing import Iterable, List, Optional

from marketing_os.utils.env import get_env

logger = logging.getLogger(__name__)

# TODO: Edit this list for your repo to include all envs that must be present before startup
# Keep SENDGRID_API_KEY in the list but do NOT check it into source control. The key should be
# provided via environment at runtime or via secrets in CI/CD.
DEFAULT_REQUIRED_ENVS = [
    "SENDGRID_API_KEY",
    # add additional names here as needed
]


def validate_envs(required: Optional[Iterable[str]] = None) -> List[str]:
    """
    Validate that required environment variables are present.
    Returns a list of missing environment variable names.
    """
    required_list = list(required or DEFAULT_REQUIRED_ENVS)
    missing: List[str] = []
    for name in required_list:
        try:
            # Will raise EnvironmentError and log if missing when required=True
            get_env(name, required=True)
        except EnvironmentError:
            missing.append(name)

    if missing:
        logger.error("Missing required environment variables: %s", ", ".join(missing))
    else:
        logger.info("All required environment variables present")
    return missing
