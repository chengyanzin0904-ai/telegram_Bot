import asyncio
import aiohttp
import time
import urllib.parse

# ====== 配置区域 ======
SYMBOLS = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'DOGEUSDT', 'ORDIUSDT'] 
OI_SPIKE_THRESHOLD = 0.05 

# 你的 Telegram 凭证 (已全部自动填好)
TG_BOT_TOKEN = "8991980860:AAEFif1JXcxb2Sj6wHmF_MBJn3bgR02QeGQ"
TG_CHAT_ID = "6416121257"
# ======================

state_db = {}

async def send_tg_msg(session, text):
    """异步发送 Telegram 消息"""
    encoded_text = urllib.parse.quote(text)
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage?chat_id={TG_CHAT_ID}&text={encoded_text}"
    try:
        async with session.get(url) as response:
            if response.status != 200:
                print(f"Telegram 消息发送失败，状态码: {response.status}")
    except Exception as e:
        print(f"Telegram 网络请求报错: {e}")

async def fetch_oi(session, symbol):
    """获取单个币种的 OI"""
    url = f"https://fapi.binance.com/fapi/v1/openInterest?symbol={symbol}"
    try:
        async with session.get(url) as response:
            data = await response.json()
            return symbol, float(data['openInterest'])
    except:
        return symbol, None

async def scan_market():
    async with aiohttp.ClientSession() as session:
        # 启动时先发一条测试消息
        await send_tg_msg(session, "✅ OI 雷达已启动，正在为您监控市场。")
        
        while True:
            current_time = time.time()
            tasks = [fetch_oi(session, sym) for sym in SYMBOLS]
            results = await asyncio.gather(*tasks)
            
            for symbol, current_oi in results:
                if current_oi is None: continue
                
                if symbol in state_db:
                    old_oi = state_db[symbol]['oi']
                    delta_pct = (current_oi - old_oi) / old_oi
                    
                    # 触发报警
                    msg = None
                    if delta_pct <= -OI_SPIKE_THRESHOLD:
                        msg = f"🚨 猎物出现！\n币种: {symbol}\n异动: 多头连环爆仓\nOI 暴跌: {delta_pct*100:.2f}%\n动作: 盯紧假跌破抽回，准备做多！"
                    elif delta_pct >= OI_SPIKE_THRESHOLD:
                        msg = f"🔥 高压锅蓄力！\n币种: {symbol}\n异动: 资金异常涌入\nOI 暴涨: {delta_pct*100:.2f}%\n动作: 即将出方向，盯紧突破边界！"
                    
                    if msg:
                        print(msg) # 本地终端打印
                        await send_tg_msg(session, msg) # 推送 Telegram
                
                state_db[symbol] = {'oi': current_oi, 'timestamp': current_time}
            
            # 每 5 分钟扫描一次
            await asyncio.sleep(300) 

if __name__ == "__main__":
    asyncio.run(scan_market())