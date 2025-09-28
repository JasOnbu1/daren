import base64
import json
import sys
from curl_cffi.requests import AsyncSession
import asyncio
from loguru import logger
from eth_account.messages import encode_defunct
from web3 import AsyncWeb3
from simplegmail import Gmail
from simplegmail.query import construct_query
from bs4 import BeautifulSoup
import random
import concurrent.futures

logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<g>{time:HH:mm:ss:SSS}</g> | <c>{level}</c> | <level>{message}</level>",
)

class Test():
    def __init__(self,privatekey, code) -> None:
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Origin": "https://daren.market",
            "Referer": "https://daren.market/",
        }
        self.privatekey = privatekey
        self.web3 = AsyncWeb3(
            AsyncWeb3.AsyncHTTPProvider("https://arbitrum.meowrpc.com")
        )
        self.account = self.web3.eth.account.from_key(privatekey)
        self.http = AsyncSession(
            timeout = 120,
            headers = self.headers,
            impersonate="chrome120"

        )
        self.code =code
        self.nonce = None
        self.token = None
        
    async def conncect(self):
        try:
            param = {"address": self.account.address}
            res = await self.http.get(
                "https://api.daren.market/v2/auth/web3/message", params = param
            )
            if "success" in res.text and res.json()["success"]:
                message = res.json()["message"]
                self.nonce = message.split("Nonce: ")[1].split("\n")[0]
                signature = self.account.sign_message(encode_defunct(text=message))
                print(signature.signature.hex())
                return signature.signature.hex()
            logger.error(f"[{self.account.address}] nonce: {res.text}")
        except Exception as e:
            logger.error(f"[{self.account.address}] encounter error: {e}")
            return None
        
    async def user(self):
        try:
            signature = await self.conncect()
            json_data = {
                "address": self.account.address,
                "message": f"Welcome to Daren!\n\nClick to sign in and accept the Daren Terms of Service: https://daren.market/tos\n\nThis request will not trigger a blockchain transaction or cost any gas fees.\n\nWallet address: {self.account.address}\nNonce: {self.nonce}\n",
                "signature": signature,
                "type": "NORMAL",
                "invitationCode": self.ref_code,
            }
            res = await self.http.post(
                "https://api.daren.market/v2/auth/web3/users",json = json_data
            )
            logger.success(f"[{self.account.address}] Registered: {res.text}")
            return res
        except Exception as e:
            logger.error(f"[{self.account.address}] encounter error: {e}")
            return None

async def main():
    private_key = "e3a72530c2b7d0d88cea9e45fceaf65e38a433a4f2d556a7befb82b0b69589be"
    code = "XZWW2"

    test_instance = Test(private_key, code)
    await test_instance.user()

if __name__ == "__main__":

    asyncio.run(main())