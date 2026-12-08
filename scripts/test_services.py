"""Start the throwaway PostgreSQL and Redis the tests need (`make test-services`)."""

import subprocess

subprocess.run(
    ["docker", "compose", "-f", "docker-compose.test.yml", "up", "-d", "--wait"], check=True
)
