import os,time,sqlite3,statistics,logging
import requests
from dotenv import load_dotenv
load_dotenv()
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
DEX='https://api.dexscreener.com'; RPC=os.getenv('SOLANA_RPC','https://api.mainnet-beta.solana.com')
DB=os.getenv('DB_PATH','detector.db'); os.makedirs(os.path.dirname(DB) or '.',exist_ok=True)
db=sqlite3.connect(DB)
db.executescript('''CREATE TABLE IF NOT EXISTS samples(pair TEXT,t INTEGER,price REAL,vol REAL,liq REAL,PRIMARY KEY(pair,t)); CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY,pair TEXT,token TEXT,t INTEGER,price REAL,score INTEGER); CREATE TABLE IF NOT EXISTS outcomes(alert_id INTEGER,horizon INTEGER,t INTEGER,price REAL,return_pct REAL,PRIMARY KEY(alert_id,horizon));''')
s=requests.Session()
def get(url):
 r=s.get(url,timeout=20);r.raise_for_status();return r.json()
def rpc(method,params):
 r=s.post(RPC,json={'jsonrpc':'2.0','id':1,'method':method,'params':params},timeout=20);r.raise_for_status();return r.json()['result']['value']
def concentration(mint):
 try:
  a=rpc('getTokenLargestAccounts',[mint]); b=rpc('getTokenSupply',[mint]); total=int(b['amount']);return sum(int(x['amount']) for x in a[:5])/total*100 if total else None
 except Exception: return None
def notify(msg):
 logging.info(msg)
 token=os.getenv('TELEGRAM_BOT_TOKEN');chat=os.getenv('TELEGRAM_CHAT_ID')
 if token and chat:
  try:
   r=s.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':msg},timeout=15);r.raise_for_status()
  except requests.RequestException: logging.warning('Telegram delivery failed')
def scan():
 now=int(time.time()); profiles=get(DEX+'/token-profiles/latest/v1'); mints=list(dict.fromkeys(x['tokenAddress'] for x in profiles if x.get('chainId')=='solana'))[:100]
 # Keep previously discovered pairs under observation for outcomes.
 pairs={}
 for i in range(0,len(mints),30):
  for p in get(DEX+'/tokens/v1/solana/'+','.join(mints[i:i+30])): pairs[p['pairAddress']]=p
 pending=db.execute('SELECT DISTINCT pair FROM alerts WHERE t>?',(now-90000,)).fetchall()
 for (pair,) in pending:
  if pair not in pairs:
   try:
    for p in get(DEX+'/latest/dex/pairs/solana/'+pair).get('pairs') or []: pairs[p['pairAddress']]=p
   except Exception: logging.warning('Pair unavailable: %s',pair)
 for pair,p in pairs.items():
  try:
   price=float(p['priceUsd']);liq=float((p.get('liquidity') or {}).get('usd') or 0);vol=float((p.get('volume') or {}).get('m5') or 0)
   if price<=0: continue
   for aid,t,entry in db.execute('SELECT id,t,price FROM alerts WHERE pair=? AND t>?',(pair,now-90000)).fetchall():
    for h in (300,900,1800,3600,86400):
     if h<=now-t<=h+180: db.execute('INSERT OR IGNORE INTO outcomes VALUES(?,?,?,?,?)',(aid,h,now,price,100*(price/entry-1)))
   hist=db.execute('SELECT vol FROM samples WHERE pair=? AND t BETWEEN ? AND ?',(pair,now-7200,now-300)).fetchall()
   db.execute('INSERT OR IGNORE INTO samples VALUES(?,?,?,?,?)',(pair,now,price,vol,liq))
   cap=p.get('marketCap');age=(now-(p.get('pairCreatedAt') or now*1000)/1000)/86400
   if cap is None or not 100000<=float(cap)<=10000000 or liq<50000 or not 7<=age<=90 or len(hist)<20: continue
   baseline=statistics.median(x[0] for x in hist);change=(p.get('priceChange') or {}).get('h1')
   if baseline<=0 or change is None: continue
   ratio=vol/baseline; score=(50 if ratio>=3 else 0)+(30 if -2<=float(change)<=3 else 0)
   if score<80 or db.execute('SELECT 1 FROM alerts WHERE pair=? AND t>?',(pair,now-21600)).fetchone(): continue
   mint=p['baseToken']['address']; conc=concentration(mint)
   db.execute('INSERT INTO alerts(pair,token,t,price,score) VALUES(?,?,?,?,?)',(pair,mint,now,price,score));db.commit()
   notify(f"Anomalia sperimentale: {p['baseToken']['symbol']}\nVolume 5m / mediana: {ratio:.1f}x\nPrezzo 1h: {change}%\nLiquidità: ${liq:,.0f}\nScore mercato: {score}/100\nTop 5 conti token: {round(conc,1) if conc is not None else 'ND'}% (non proprietari verificati)\nMint: {mint}\nhttps://dexscreener.com/solana/{pair}\nNon è un segnale di acquisto.")
  except (ValueError,TypeError,KeyError) as e: logging.warning('Invalid pair data: %s',e)
 db.commit();logging.info('Observed %s pairs',len(pairs))
if __name__=='__main__':
 while True:
  try: scan()
  except Exception as e: logging.warning('Scan failed: %s',type(e).__name__)
  time.sleep(60)
