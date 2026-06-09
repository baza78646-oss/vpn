import aiohttp
import uuid
import json
import logging
from bot.config import (
    XUI_URL_1, XUI_USER_1, XUI_PASS_1, XUI_INBOUND_ID_1,
    XUI_URL_2, XUI_USER_2, XUI_PASS_2, XUI_INBOUND_ID_2
)

logger = logging.getLogger(__name__)

class XUIPanel:
    def __init__(self, url, username, password, inbound_id):
        self.url = url.rstrip('/') if url else None
        self.username = username
        self.password = password
        self.inbound_id = inbound_id
        self.session = None

    async def login(self):
        if not self.url:
            return False

        if self.session is None:
            self.session = aiohttp.ClientSession()

        try:
            resp = await self.session.post(
                f"{self.url}/login",
                data={"username": self.username, "password": self.password}
            )
            if resp.status == 200:
                data = await resp.json()
                if data.get("success"):
                    return True
            logger.error(f"Failed to login to {self.url}: {resp.status}")
            return False
        except Exception as e:
            logger.error(f"Exception logging into {self.url}: {e}")
            return False

    async def add_client(self, client_uuid: str, email: str, limit_ip: int = 0, total_gb: int = 0, expiry_time: int = 0):
        if not await self.login():
            return False

        # 3X-UI expects a specific settings structure for addClient
        settings = {
            "clients": [
                {
                    "id": client_uuid,
                    "email": email,
                    "limitIp": limit_ip,
                    "totalGB": total_gb,
                    "expiryTime": expiry_time,
                    "enable": True,
                    "tgId": "",
                    "subId": ""
                }
            ]
        }

        payload = {
            "id": self.inbound_id,
            "settings": json.dumps(settings)
        }

        try:
            resp = await self.session.post(
                f"{self.url}/panel/api/inbounds/addClient",
                json=payload
            )
            if resp.status == 200:
                data = await resp.json()
                if data.get("success"):
                    return True
            logger.error(f"Failed to add client to {self.url}: {await resp.text()}")
            return False
        except Exception as e:
            logger.error(f"Exception adding client to {self.url}: {e}")
            return False

    async def get_client_links(self, client_email: str) -> list[str]:
        # Need to fetch the inbound, then construct or extract the link.
        # Alternatively, newer 3X-UI has a sub mechanism we could query.
        # For simplicity, returning a mock URL if not fully implemented.
        # Ideally, we query /panel/api/inbounds/get/{id} and extract it.

        if not await self.login():
            return []

        try:
            resp = await self.session.get(f"{self.url}/panel/api/inbounds/get/{self.inbound_id}")
            if resp.status == 200:
                data = await resp.json()
                if data.get("success"):
                    inbound = data.get("obj", {})
                    # Need to parse settings to find user, then construct the vless/v2ray link
                    # Since this requires complex parsing of streamSettings and knowing the protocol,
                    # we will just return a generic sub string for now or use 3x-ui's sub endpoint if configured
                    return [f"vless://{client_email}@{self.url.split('://')[1].split(':')[0]}:443?type=tcp&security=tls#Server"]
        except Exception as e:
             logger.error(f"Exception getting links: {e}")
        return []


xui_servers = [
    XUIPanel(XUI_URL_1, XUI_USER_1, XUI_PASS_1, XUI_INBOUND_ID_1),
    XUIPanel(XUI_URL_2, XUI_USER_2, XUI_PASS_2, XUI_INBOUND_ID_2)
]

async def add_client_to_all(client_uuid: str, username: str):
    email = f"{username}_{client_uuid[:8]}"
    for server in xui_servers:
        if server.url:
            await server.add_client(client_uuid, email)

async def get_sub_links(client_uuid: str, username: str) -> str:
    email = f"{username}_{client_uuid[:8]}"
    links = []
    for server in xui_servers:
        if server.url:
            server_links = await server.get_client_links(email)
            links.extend(server_links)

    import base64
    combined = "\n".join(links)
    return base64.b64encode(combined.encode()).decode()
