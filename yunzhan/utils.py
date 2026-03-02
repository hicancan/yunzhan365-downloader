import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def get_robust_session(retries=3, backoff_factor=0.3, status_forcelist=(500, 502, 503, 504, 404, 429)):
    """
    创建一个带有自动重试机制的 Requests Session。
    如果遇到特定的 HTTP 状态码或网络连接错误，最多重试 retries 次。
    """
    session = requests.Session()
    
    # 配置 Retry 策略
    retry = Retry(
        total=retries,
        read=retries,
        connect=retries,
        backoff_factor=backoff_factor,
        status_forcelist=status_forcelist,
    )
    
    adapter = HTTPAdapter(max_retries=retry)
    
    # 将重试适配器挂载到 HTTP 和 HTTPS
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    
    return session
