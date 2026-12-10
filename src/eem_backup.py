import os
from pathlib import Path
from datetime import datetime, timezone
from netmiko import ConnectHandler

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_FILE = BASE_DIR / "logs" / "lab6.log"

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

print("Starting configuration backup...")
print("Connecting to Cat9k...")

with ConnectHandler(
    device_type="cisco_ios",
    host=os.environ["DEVICE_HOST"],
    username=os.environ["DEVICE_USERNAME"],
    password=os.environ["DEVICE_PASSWORD"],
    port=22,
    use_keys=False,
    allow_agent=False,
    conn_timeout=30,
    auth_timeout=30,
    banner_timeout=30
) as connection:

    print("Connected to Cat9k successfully")
    print("Retrieving running configuration...")

    config = connection.send_command(
        "show running-config",
        read_timeout=120
    )

if "hostname " not in config or "% Invalid input" in config:
    raise RuntimeError("Configuration retrieval failed")

output_file = DATA_DIR / "device_running_config.txt"

output_file.write_text(
    config + "\n",
    encoding="utf-8"
)

with LOG_FILE.open("a", encoding="utf-8") as log:
    log.write(
        f"{datetime.now(timezone.utc).isoformat()} "
        "[CONFIG_BACKUP_SAVED]\n"
    )

print("[CONFIG_BACKUP_SAVED]")
print("Saved: data/device_running_config.txt")