import requests

def check_proxy_alive(proxy_url):
    try:
        response = requests.get('https://httpbin.org/ip', proxies={'http': proxy_url, 'https': proxy_url}, timeout=5)
        if response.status_code == 200:
            return True
    except Exception as e:
        pass
    return False

proxy_url = 'http://1.53.12.248:15090:admin:ducanh'
if check_proxy_alive(proxy_url):
    print(f"The proxy {proxy_url} is alive.")
else:
    print(f"The proxy {proxy_url} is not alive.")