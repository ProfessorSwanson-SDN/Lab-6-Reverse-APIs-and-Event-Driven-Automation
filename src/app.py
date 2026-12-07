import json
import requests
import os
import secrets
import xmltodict 
from ncclient import manager 
from pathlib import Path
from contextlib import asynccontextmanager
from netmiko import ConnectHandler
from netmiko.exceptions import (NetmikoAuthenticationException, NetmikoTimeoutException)

from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel

# File Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_FILE = BASE_DIR / "logs" / "lab6.log"

DATA_DIR.mkdir(exist_ok=True)
LOG_FILE.parent.mkdir(exist_ok=True)

# Shared Webhooks token
WEBHOOK_TOKEN = os.environ["WEBHOOK_TOKEN"]


# Centralized logging function
def log(marker, **fields):
    message = marker

    for key, value in fields.items():
        message += f" {key}={value}"

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(message + "\n")

    print(message)


# server startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    log("SERVER_STARTED")
    yield


app = FastAPI(
    title="Lab 6 - Webhook Automation",
    lifespan=lifespan
)


# Shared token validation
def validate_token(x_webhook_token: str = Header(default="")):
    if not secrets.compare_digest(
        x_webhook_token, WEBHOOK_TOKEN
    ):
        log("SECURITY_VALIDATION=FAIL")
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing webhook token"
        )

    log("SECURITY_VALIDATION=PASS")


# Request payload model
class WebhookEvent(BaseModel):
    event: str = "manual"


# Temporary joke endpoint for security testing
@app.post("/joke")
def joke(
    payload: WebhookEvent,
    auth=Depends(validate_token)
):
    log("WEBHOOK_RECEIVED=/joke")

    try:
        response = requests.get(
            "https://icanhazdadjoke.com/",
            headers={
                "Accept": "application/json",
                "User-Agent": "Lab6-Network-Automation"
            },
            timeout=15
        )

        response.raise_for_status()
        log("JOKE_API_CALLED")

        joke_data = response.json()

        # Save raw JSON response
        (DATA_DIR / "joke.json").write_text(
            json.dumps(joke_data, indent=4),
            encoding="utf-8"
        )

        # Save joke as plain text
        (DATA_DIR / "joke.txt").write_text(
            joke_data["joke"] + "\n",
            encoding="utf-8"
        )

        log("RAW_SAVED=joke.json")

        return joke_data

    except requests.RequestException as error:
        log("JOKE_API_ERROR", error=str(error))

        raise HTTPException(
            status_code=502,
            detail="Dad Jokes API request failed"

        )
    
# Step 5 - Deck of Cards API
@app.post("/card/draw")
def draw_card(
    payload: WebhookEvent,
    auth=Depends(validate_token)
):
    log("WEBHOOK_RECEIVED=/card/draw")

    try:
        # Create a new shuffled deck
        deck_response = requests.get(
            "https://deckofcardsapi.com/api/deck/new/shuffle/",
            params={"deck_count": 1},
            timeout=15
        )

        deck_response.raise_for_status()
        deck_id = deck_response.json()["deck_id"]

        # Draw one card
        card_response = requests.get(
            f"https://deckofcardsapi.com/api/deck/{deck_id}/draw/",
            params={"count": 1},
            timeout=15
        )

        card_response.raise_for_status()
        card_data = card_response.json()

        log("CARD_API_CALLED")

        # Extract card information
        card = card_data["cards"][0]

        summary = {
            "deck_id": deck_id,
            "code": card["code"],
            "value": card["value"],
            "suit": card["suit"],
            "remaining": card_data["remaining"]
        }

        # Save raw JSON response
        (DATA_DIR / "card.json").write_text(
            json.dumps(card_data, indent=4),
            encoding="utf-8"
        )

        # Save card summary as text
        (DATA_DIR / "card.txt").write_text(
            f'{card["value"]} of {card["suit"]}\n',
            encoding="utf-8"
        )

        log("RAW_SAVED=card.json")

        return summary

    except requests.RequestException as error:
        log("CARD_API_ERROR", error=str(error))

        raise HTTPException(
            status_code=502,
            detail="Deck of Cards API request failed"
        )
   

    # Endpoint 3 - Netmiko
@app.post("/device/command")
def device_command(
    authenticated=Depends(validate_token)
):
    log("WEBHOOK_RECEIVED=/device/command")

    device = {
        "device_type": "cisco_ios",
        "host": os.environ["DEVICE_HOST"],
        "username": os.environ["DEVICE_USERNAME"],
        "password": os.environ["DEVICE_PASSWORD"],
        "port": 22
    }

    try:
        log("NETWORK_DEVICE_CALLED")

        with ConnectHandler(**device) as connection:
            log("CONNECT_OK: NETMIKO")
            output = connection.send_command("show version")

        (DATA_DIR / "device_cmd.txt").write_text(
            str(output) + "\n",
            encoding="utf-8"
        )

        log("RAW_SAVED=device_cmd.txt")

        return {
            "status": "success",
            "command": "show version",
            "output": output
        }

    except (
        NetmikoAuthenticationException,
        NetmikoTimeoutException
    ) as error:
        log("NETMIKO_ERROR", error=str(error))

        raise HTTPException(
            status_code=502,
            detail="Network device connection failed"
        )

@app.post("/restconf/system")
def restconf_system(
    x_webhook_token: str = Header(default="")
):
    validate_token(x_webhook_token)

    log("WEBHOOK_RECEIVED=/restconf/system")
    log("RESTCONF_CALLED")

    try:
        url = (
            f"https://{os.environ['DEVICE_HOST']}"
            "/restconf/data/"
            "Cisco-IOS-XE-device-hardware-oper:"
            "device-hardware-data"
        )

        response = requests.get(
            url,
            auth=(
                os.environ["DEVICE_USERNAME"],
                os.environ["DEVICE_PASSWORD"]
            ),
            headers={
                "Accept": "application/yang-data+json"
            },
            verify=False,
            timeout=30
        )

        response.raise_for_status()
        system_data = response.json()

        (DATA_DIR / "restconf_system.json").write_text(
            json.dumps(system_data, indent=4),
            encoding="utf-8"
        )

        log("RAW_SAVED=restconf_system.json")

        return {
            "status": "success",
            "protocol": "RESTCONF",
            "device": os.environ["DEVICE_HOST"],
            "file": "restconf_system.json"
        }

    except requests.RequestException as error:
        log("RESTCONF_ERROR", error=str(error))

        raise HTTPException(
            status_code=502,
            detail="RESTCONF request failed"
        )


@app.post("/netconf/system")
def netconf_system(
    x_webhook_token: str = Header(default="")
):
    validate_token(x_webhook_token)

    log("WEBHOOK_RECEIVED=/netconf/system")
    log("NETCONF_CALLED")

    try:
        connection = manager.connect(
            host=os.environ["DEVICE_HOST"],
            port=830,
            username=os.environ["DEVICE_USERNAME"],
            password=os.environ["DEVICE_PASSWORD"],
            hostkey_verify=False,
            device_params={"name": "iosxe"},
            allow_agent=False,
            look_for_keys=False,
            timeout=30
        )

        if connection is None:
            raise RuntimeError("NETCONF connection failed")

        with connection:
          system_filter = """
          <device-hardware-data xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-device-hardware-oper"/>
          """

          response = connection.get(filter=("subtree", system_filter))
          raw_xml = response.xml

        (DATA_DIR / "netconf_system.xml").write_text(
            raw_xml,
            encoding="utf-8"
        )

        log("RAW_SAVED=netconf_system.xml")

        parsed_data = xmltodict.parse(raw_xml)

        return {
            "status": "success",
            "protocol": "NETCONF",
            "device": os.environ["DEVICE_HOST"],
            "file": "netconf_system.xml",
            "summary": parsed_data
        }

    except Exception as error:
        log("NETCONF_ERROR", error=str(error))

        raise HTTPException(
            status_code=502,
            detail="NETCONF request failed"
        )
