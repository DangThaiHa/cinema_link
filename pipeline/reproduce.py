"""Run in a fresh folder containing pipeline/ and the supplied data/."""
import os,shutil,sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collect import get
from parse import parse
import csv,json,hashlib
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ['PYTHONUTF8']='1'
out=Path('CinemaLink')
(out/'data').mkdir(parents=True,exist_ok=True)
Path('docs').mkdir(exist_ok=True)
def pull(x):
 url=x['url']
 if urlparse(url).hostname not in ('timesofindia.indiatimes.com','indianexpress.com','www.theguardian.com','tuoitre.vn','thanhnien.vn'):raise ValueError(url)
 if not get(url):return url
 d=parse(x)
 if not d or d['sha']!=x['sha']:return url
 (Path('docs')/(hashlib.sha256(url.encode()).hexdigest()+'.json')).write_text(json.dumps(d,ensure_ascii=False))
 return None
if __name__=='__main__':
 jobs=list(map(json.loads,open('manifest.jsonl')))
 with ThreadPoolExecutor(4) as pool:failed=[url for url in pool.map(pull,jobs) if url]
 Path('changed.txt').write_text('\n'.join(failed))
 if failed:raise SystemExit(f'{len(failed)} bài không tải được hoặc đã thay đổi. Xem changed.txt. Dừng để tránh trộn dữ liệu cũ.')
 for script in ['graph.py','audit.py','analyse.py']:subprocess.run([sys.executable,script],check=True)
