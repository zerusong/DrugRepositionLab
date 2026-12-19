"""药物重定位实验，仅监听本机回环地址。"""
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import subprocess as sp, sys, os, time, json, csv, secrets, threading, webbrowser, traceback, re, shutil
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
LOCK=threading.Lock()
TOKEN=secrets.token_hex(24)
from lab import run
class Local(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def common(self,mime):
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
    def allowed(self):
        return self.headers.get('Host')==self.server.addr
    def do_GET(self):
        if not self.allowed():return self.send_error(403)
        names={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css'),
               '/3Dmol-min.js':('3Dmol-min.js','text/javascript')}
        if self.path not in names:return self.send_error(404)
        name,typ=names[self.path]
        f=(ROOT/'web'/name).read_bytes()
        if name=='index.html':f=f.replace(b'__LOCAL_KEY__',TOKEN.encode())
        self.send_response(200);self.common(typ+'; charset=utf-8')
        self.send_header('Content-Length',str(len(f)));self.end_headers();self.wfile.write(f)
    def emit(self,d):
        self.wfile.write((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode());self.wfile.flush()
    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!='http://'+self.server.addr or self.headers.get('X-Lab-Session')!=TOKEN:return self.send_error(403)
        if self.path!='/run':return self.send_error(404)
        if self.headers.get('Content-Type')!='application/json':return self.send_error(415)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=32768:raise ValueError
            d=json.loads(self.rfile.read(size))
            if type(d) is not dict or type(d['task'])!=str:raise ValueError
        except Exception:return self.send_error(400)
        self.send_response(200);self.common('application/x-ndjson; charset=utf-8');self.end_headers()
        if not LOCK.acquire(blocking=False):return self.emit({'error':'另一个计算任务正在运行，请稍后再试。'})
        try:self.emit({'result':run(d,self.emit)})
        except (ConnectionAbortedError,BrokenPipeError,ConnectionResetError):print('Browser disconnected.')
        except Exception as err:
            traceback.print_exc()
            self.emit({'error':str(err)})
        finally:LOCK.release()
if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),Local) as srv:
        srv.addr='127.0.0.1:'+str(srv.server_port)
        url='http://'+srv.addr+'/'
        print('\n药物重定位 | 通用分子筛选与对接\n'+url+'\n请在使用期间保留本窗口。按 Ctrl+C 可停止本地服务。\n',flush=True)
        if '--no-browser' not in sys.argv:webbrowser.open(url)
        try:srv.serve_forever()
        except KeyboardInterrupt:pass

