"""Git settings for the repositories that the tests make. Imported by every test module that starts Git.

`git commit` and `git fetch` start maintenance in the background. It still writes into the repository when a test
deletes the folder, and the deletion fails with "Directory not empty". The variables reach the Git processes of the
test run only; the Git configuration of the machine stays as it is."""
import os

_count = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
os.environ[f"GIT_CONFIG_KEY_{_count}"] = "maintenance.auto"
os.environ[f"GIT_CONFIG_VALUE_{_count}"] = "false"
os.environ["GIT_CONFIG_COUNT"] = str(_count + 1)
