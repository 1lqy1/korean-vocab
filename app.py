import os, sqlite3, json, csv, io
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime, timezone
DB=os.environ.get('DB_PATH','data/vocab.db')
SEED=[('가다','去、走','','학교에 가다','去学校'),('오다','来','','집에 오다','回家'),('만나다','见面','','친구를 만나다','见朋友'),('인사하다','打招呼','','친구에게 인사하다','向朋友打招呼'),('자다','睡觉','','잠을 자다','睡觉'),('먹다','吃','먹따','밥을 먹다','吃饭'),('입다','穿','입따','옷을 입다','穿衣服'),('듣다','听','듣따','음악을 듣다','听音乐'),('읽다','读','익따','책을 읽다','读书'),('쓰다','写','','글을 쓰다','写文章')]
def db():
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row; return c
Path(DB).parent.mkdir(parents=True,exist_ok=True)
with db() as c:
 c.execute('CREATE TABLE IF NOT EXISTS words(id INTEGER PRIMARY KEY, ko TEXT UNIQUE NOT NULL, zh TEXT NOT NULL, sound TEXT DEFAULT "", example TEXT DEFAULT "", translation TEXT DEFAULT "", level INTEGER DEFAULT 0, due INTEGER DEFAULT 0, right INTEGER DEFAULT 0, wrong INTEGER DEFAULT 0, last TEXT DEFAULT "")')
 c.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY)')
 if not c.execute("SELECT 1 FROM meta WHERE key='seed'").fetchone():
  c.executemany('INSERT OR IGNORE INTO words(ko,zh,sound,example,translation) VALUES(?,?,?,?,?)',SEED); c.execute("INSERT INTO meta VALUES('seed')")
class Handler(BaseHTTPRequestHandler):
 def send_data(self,data,status=200,kind='application/json; charset=utf-8'):
  b=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  if self.path=='/': self.send_data(Path(__file__).with_name('index.html').read_bytes(),kind='text/html; charset=utf-8')
  elif self.path=='/api/words':
   with db() as c: self.send_data([dict(r) for r in c.execute('SELECT * FROM words ORDER BY id')])
  elif self.path=='/api/export':
   s=io.StringIO(); w=csv.writer(s); fields=['ko','zh','sound','example','translation']; w.writerow(fields)
   with db() as c: w.writerows([tuple(r) for r in c.execute('SELECT '+','.join(fields)+' FROM words ORDER BY id')])
   self.send_data(s.getvalue().encode('utf-8-sig'),kind='text/csv; charset=utf-8')
  else: self.send_data({'error':'Not found'},404)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n>2000000: raise ValueError('请求过大')
   p=json.loads(self.rfile.read(n)); now=int(datetime.now(timezone.utc).timestamp())
   with db() as c:
    if self.path=='/api/review':
     r=c.execute('SELECT * FROM words WHERE id=?',(int(p['id']),)).fetchone()
     if not r: raise ValueError('单词不存在')
     if not isinstance(p['known'],bool): raise ValueError('无效评分')
     known=p['known']; level=min(r['level']+1,6) if known else 0; due=now+([0,86400,259200,604800,1209600,2592000,5184000][level] if known else 600)
     c.execute('UPDATE words SET level=?,due=?,right=right+?,wrong=wrong+?,last=? WHERE id=?',(level,due,int(known),int(not known),'known' if known else 'missed',r['id']))
    elif self.path=='/api/save':
     vals=[str(p.get(k,'')).strip() for k in ('ko','zh','sound','example','translation')]
     if not all(vals[:2]): raise ValueError('韩语和中文不能为空')
     if p.get('id'): c.execute('UPDATE words SET ko=?,zh=?,sound=?,example=?,translation=? WHERE id=?',(*vals,int(p['id'])))
     else: c.execute('INSERT INTO words(ko,zh,sound,example,translation) VALUES(?,?,?,?,?)',vals)
    elif self.path=='/api/delete': c.execute('DELETE FROM words WHERE id=?',(int(p['id']),))
    elif self.path=='/api/import':
     reader=csv.DictReader(io.StringIO(p['csv'].lstrip('\ufeff')))
     if not {'ko','zh'}.issubset(reader.fieldnames or []): raise ValueError('CSV 必须包含 ko,zh 列')
     count=0
     for row in reader:
      vals=[(row.get(k) or '').strip() for k in ('ko','zh','sound','example','translation')]
      if all(vals[:2]): count+=c.execute('INSERT OR IGNORE INTO words(ko,zh,sound,example,translation) VALUES(?,?,?,?,?)',vals).rowcount
     self.send_data({'ok':True,'count':count}); return
    else: self.send_data({'error':'Not found'},404); return
   self.send_data({'ok':True})
  except (ValueError,KeyError,TypeError,sqlite3.Error) as e: self.send_data({'error':str(e)},400)
if __name__=='__main__': ThreadingHTTPServer(('0.0.0.0',8080),Handler).serve_forever()
