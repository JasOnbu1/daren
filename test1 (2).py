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

global random_introduction
introductions = [
    "Hello, my name is...",
    "Hi there, nice to meet you!",
    "Hey, what's up?",
    "Greetings, Earthling!",
    "Yo, what's good?",
    "Salutations!",
    "Howdy, partner!",
    "Hey, how's it going?",
    "Welcome to the world of web3!",
    "Crypto enthusiast here!",
    "Let's talk blockchain and crypto!",
    "Excited to dive into decentralized finance!",
    "Ready to explore the world of NFTs!",
    "Web3 advocate at your service!",
    "Crypto is the future, let's discuss!",
    "Looking to learn more about blockchain?",
    "Interested in the intersection of technology and finance?",
    "Let's chat about smart contracts and dApps!",
    "Curious about the potential of blockchain technology?",
    "Ready to explore the decentralized web?",
    "Blockchain explorer here, ready to guide you!"
]

random_introduction = random.choice(introductions)
logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<g>{time:HH:mm:ss:SSS}</g> | <c>{level}</c> | <level>{message}</level>",
)


class TestInvite:
    def __init__(self, private_key, domain, ref_code) -> None:
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Origin": "https://daren.market",
            "Referer": "https://daren.market/",
        }
        self.private_key = private_key
        self.ref_code = ref_code
        self.domain = domain
        self.http = AsyncSession(
            timeout=120,
            headers=self.headers,
            impersonate="chrome120",
            
            
        )
        self.web3 = AsyncWeb3(
            AsyncWeb3.AsyncHTTPProvider("https://arbitrum.meowrpc.com")
        )
        self.account = self.web3.eth.account.from_key(private_key)
        self.nonce = None
        self.token = None
        self.email_username = None

    async def get_nonce(self):
        try:
            params = {"address": self.account.address}
            res = await self.http.get(
                "https://api.daren.market/v2/auth/web3/message", params=params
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

    async def register(self):
        try:
            signature = await self.get_nonce()
            json_data = {
                "address": self.account.address,
                "message": f"Welcome to Daren!\n\nClick to sign in and accept the Daren Terms of Service: https://daren.market/tos\n\nThis request will not trigger a blockchain transaction or cost any gas fees.\n\nWallet address: {self.account.address}\nNonce: {self.nonce}\n",
                "signature": signature,
                "type": "NORMAL",
                "invitationCode": self.ref_code,
            }
            res = await self.http.post(
                "https://api.daren.market/v2/auth/web3/users", json=json_data
            )
            logger.success(f"[{self.account.address}] Registered: {res.text}")
            return res
        except Exception as e:
            logger.error(f"[{self.account.address}] encounter error: {e}")
            return None

    async def add_email(self):
        res_data = await self.register()
        self.email_username = str(res_data.json()["user"]["id"])
        self.token = res_data.json()["user"]["token"]
        email = f"{self.email_username.strip()}@{self.domain}"
        try:
            json_data = {"email": email}
            self.headers.update({"Authorization": self.token})

            res = await self.http.put(
                "https://api.daren.market/v2/auth/email/",
                json=json_data,
                headers=self.headers,
            )
            gmail = Gmail()

            query_params = {
                "recipient": email,
            }
            # wait for email to arrive, :/, Will remake this soon
            # This is for remaking if the email takes longer time to arrive
            # res text could be {"success":false,"errors":{"request":"exceeds limit"}} --> change proxy
            tries = 0
            while tries <= 5:
                try:
                    messages = gmail.get_messages(query=construct_query(query_params))
                    soup = BeautifulSoup(messages[0].html, "html.parser")
                    url = soup.find_all("a")
                    for a in url:
                        if "Verify your email" in str(a):
                            logger.info(f"Verification link: {a['href']}")
                            return a["href"]
                except Exception as e:
                    logger.error(f"[{self.account.address}] Getting email")
                    await asyncio.sleep(10)
                    tries += 1
        except Exception as e:
            logger.error(
                f"[{self.account.address}] encounter error when entering email: {e}"
            )
            return None

    async def verify_email(self):
        url_verify = await self.add_email()
        if not url_verify:
            return None
        try:
            res = await self.http.get(url_verify)
            soup = BeautifulSoup(res.text, "html.parser")
            code = (
                str(soup)
                .split('"/email-confirm","query":{"code":')[1]
                .split("}")[0]
                .replace('"', "")
            )

            logger.info(f"[{self.account.address}] Email code for verification: {code}")
            params = {"activation": code}
            # verify email
            res = await self.http.post(
                f"https://api.daren.market/v2/auth/email/confirm",
                headers=self.headers,
                params=params,
            )
            if res.status_code == 200:
                logger.success(f"[{self.account.address}] Email verified: {res.text}")
                return "Good"
            else:
                logger.error(f"[{self.account.address}] Email not verified: {res.text}")
                return None
        except Exception as e:
            logger.error(f"[{self.account.address}] encounter error: {e}")
            return None

    async def finalize(self):
        res = await self.verify_email()
        if not res:
            return None
        try:

            # first step
            json_data = {
                "title": self.email_username,
                "introduction": f"{random_introduction}",
                "publishStatistics": "false",
            }

            res = await self.http.put(
                "https://api.daren.market/v1/studios/",
                headers=self.headers,
                json=json_data,
            )

            # Second step
            json_data = {
                "username": self.email_username,
                "bio": "omg what the fuck",
                "socialMedia": {
                    "website": "",
                    "twitter": "",
                    "discord": "",
                    "telegram": "",
                    "instagram": "",
                    "linkedIn": "",
                },
                "profile": {"workExperience": ""},
            }

            res = await self.http.put(
                "https://api.daren.market/v2/users/",
                headers=self.headers,
                json=json_data,
            )
            if res.status_code == 200:
                logger.success(f"[{self.account.address}] Bio added: {res.text}")
                with open(rf"C:\Users\minhl\OneDrive\Desktop\tool\daren\save_data.txt", "a", encoding="utf-8") as f:
                    f.write(
                        f"{self.account.address},{self.private_key},{self.email_username},{self.token}\n"
                    )

            else:
                logger.error(f"[{self.account.address}] Bio not added: {res.text}")
        except Exception as e:
            logger.error(f"[{self.account.address}] encounter error: {e}")
            return None
        finally:
            await asyncio.sleep(10)




async def process_private_key(private_key, domain, ref_code, semaphore):
    async with semaphore:
        test = TestInvite(private_key, domain, ref_code)
        try:
            await test.finalize()
        except Exception as e:
            logger.error(f"Error processing private key: {private_key}, {e}")


async def main():
    semaphore = asyncio.Semaphore(8)  # Limit concurrency to 8 tasks
    with open(rf"C:\Users\minhl\OneDrive\Desktop\tool\daren\privatekey.txt", "r+", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines()]

    domain = "minlin.xyz"
    ref_code = "XZWW2"

    for private_key in lines: 
        await process_private_key(private_key, domain, ref_code, semaphore)

if __name__ == "__main__":
    asyncio.run(main())

