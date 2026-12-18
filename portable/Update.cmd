@echo off
setlocal
cd /d "%~dp0"
set "JR_CMD=%~f0"
set "PY=py -3"
py -3 -c "import tkinter,sys;assert sys.version_info>=(3,10)" >nul 2>&1
if errorlevel 1 set "PY=python"
%PY% -c "import os,pathlib;f=pathlib.Path(os.environ['JR_CMD']);code=f.read_bytes().replace(bytes([13]),b'').split(b'#INSTALL'+bytes([10]),1)[1];exec(code.split(b'#SOURCE'+bytes([10]),1)[0])"
if errorlevel 1 (
 echo Close JobRadar and check Python 3.10 or newer with Tk.
 if not defined JR_TEST pause
 exit /b 1
)
if not defined JR_TEST pause
exit /b 0
#INSTALL
import tempfile,msvcrt,sys,re,zlib,subprocess
folder=f.parent
main=folder/'main.pyw'
if not main.is_file() or main.is_symlink() or sys.version_info<(3,10):raise RuntimeError('Check the installation folder and Python version')
old=main.read_bytes()
version=re.search(rb"^VERSION='([0-9.]+)'",old,re.M)
if b"APPID='JobRadarTW.Python.Desktop'" not in old or not version or tuple(map(int,version[1].split(b'.')))>(2,3):raise RuntimeError('Unknown program or newer version')
lock=folder/'Data'/'app.lock'
if lock.is_file():
    handle=lock.open('r+b')
    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
data=code.split(b'#SOURCE\n',1)[1].split(b'\n#ENDSOURCE',1)[0]
if zlib.crc32(data)!=2918555984:raise ValueError('Update damaged')
with tempfile.TemporaryDirectory(dir=folder) as tmp:
    stage=pathlib.Path(tmp)/'main.pyw'
    stage.write_bytes(data)
    def test(p):subprocess.run([sys.executable,'-X','utf8',str(p),'--test'],timeout=55,check=True)
    test(stage)
    backup=stage.with_name('previous.pyw')
    backup.write_bytes(old)
    stage.replace(main)
    try:test(main)
    except BaseException:
        backup.replace(main)
        raise
print('JobRadar V2.3 ready')
#SOURCE
import tkinter as tk
from tkinter import ttk,messagebox
import json,html,re,io,csv,os,sys,time,datetime,uuid,threading,queue,webbrowser,shutil,tempfile,struct,zlib,ctypes,unicodedata
from pathlib import Path
from urllib.parse import urljoin,urlsplit,quote
from urllib.request import Request,urlopen
import xml.etree.ElementTree as ET
VERSION='2.3'
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'Data'
APPID='JobRadarTW.Python.Desktop'
def trade_icon():
    # PNG-compressed ICO entries for Windows high-DPI taskbar and shell.
    def chunk(tag,payload):
        return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload))
    sizes=(16,20,24,32,40,48,64,128,256)
    header=bytearray(struct.pack('<HHH',0,1,len(sizes)))
    images=bytearray()
    for size in sizes:
        raw=bytearray()
        for y in range(size):
            raw.append(0)
            for x in range(size):
                u,v=(x+.5)*64/size,(y+.5)*64/size
                alpha=255 if max(0,abs(u-32)-18)**2+max(0,abs(v-32)-18)**2<=14**2 else 0
                d=math.hypot(u-32,v-32)
                color=(16,38,53,alpha)
                if min(abs(d-21),abs(d-11))<1.65 or (34<=u<=51 and abs(u+v-64)<2):color=(101,234,199,255)
                if d<4 or math.hypot(u-49,v-15)<4:color=(250,255,255,255)
                raw.extend(color)
        png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
        header.extend(struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(png),6+16*len(sizes)+len(images)))
        images.extend(png)
    path=ROOT/'icon.ico'
    if not path.exists() or path.read_bytes()!=header+images:
        path.write_bytes(header+images)
    return path

import math
def shortcut():
    import subprocess
    exe=Path(sys.executable).with_name('pythonw.exe')
    if not exe.exists():raise RuntimeError('找不到 pythonw.exe')
    script=ROOT/'main.pyw'
    icon=trade_icon()
    link=ROOT/'JobRadar.lnk'
    if link.exists():return
    tmp=ROOT/('jr-'+uuid.uuid4().hex+'.lnk')
    try:
        assign_id(tmp,exe,script,icon)
        tmp.rename(link)
    finally:tmp.unlink(missing_ok=True)

def assign_id(link,exe,script,icon):
    c=ctypes
    ptr=c.c_void_p
    def guid(t):return (c.c_ubyte*16).from_buffer_copy(uuid.UUID(t).bytes_le)
    class Key(c.Structure):
        _fields_=[('fmtid',c.c_ubyte*16),('id',c.c_uint32)]
    class Val(c.Structure):
        _fields_=[('vt',c.c_ushort),('pad',c.c_ushort*3),('s',c.c_wchar_p),('more',ptr)]
    def check(hr):
        if hr<0:raise OSError(hex(hr&0xffffffff))
    ole=c.windll.ole32
    hr=ole.CoInitialize(None)
    shell=ptr()
    def fn(obj,i,*args):
        table=c.cast(obj,c.POINTER(c.POINTER(ptr))).contents
        return c.WINFUNCTYPE(c.c_long,ptr,*args)(table[i])
    def release(obj):
        if obj.value:fn(obj,2)(obj)
    def query(obj,iid):
        out=ptr()
        check(fn(obj,0,ptr,ptr)(obj,c.byref(guid(iid)),c.byref(out)))
        return out
    try:
        check(ole.CoCreateInstance(c.byref(guid('00021401-0000-0000-C000-000000000046')),None,1,c.byref(guid('000214F9-0000-0000-C000-000000000046')),c.byref(shell)))
        for idx,string in [(20,str(exe)),(9,str(ROOT)),(11,'"'+str(script)+'"'),(7,'JobRadar')]:
            check(fn(shell,idx,c.c_wchar_p)(shell,string))
        check(fn(shell,17,c.c_wchar_p,c.c_int)(shell,str(icon),0))
        store=query(shell,'886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99')
        try:
            key=Key(guid('9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3'),5)
            val=Val();val.vt=31;val.s=APPID
            check(fn(store,6,ptr,ptr)(store,c.byref(key),c.byref(val)))
            check(fn(store,7)(store))
        finally:release(store)
        persist=query(shell,'0000010B-0000-0000-C000-000000000046')
        try:check(fn(persist,6,c.c_wchar_p,c.c_int)(persist,str(link),1))
        finally:release(persist)
    finally:
        release(shell)
        if hr>=0:ole.CoUninitialize()

TOPICS=[["市場研究|競品|商業分析|情報|調研|資料分析|數據分析|研究助理","市場研究","資料蒐集、競品比較與分析報告，可往市場研究或商業分析發展。","能自己提出研究問題和解讀數據嗎？資料輸入佔幾成？"],["遊戲企劃|遊戲設計|系統企劃|產品設計|產品企劃|產品經理","產品企劃","需求分析、原型設計及測試，有機會累積獨立作品。","能參與功能設計與測試，還是主要負責例行維護？"],["自動化|AI應用|AI工具|程式開發|Python|API串接|低程式碼|生成式AI","數位工具","拆解流程、串接工具和驗證成果，可累積自動化接案能力。","能否自行設計流程？重複輸入及人工校對各佔多少時間？"],["電商|營運企劃|行銷|SEO|社群經營|廣告投放|數位廣告|品牌企劃","數位經營","經營通路、分析轉換率與測試廣告，未來可用在自己的產品。","能看到投放數據並決定下一步嗎？上架、客服、出貨佔幾成？"],["調查|徵信|反詐|洗錢防制|風控|風險管理|稽核|理賠","調查判讀","可運用調查經驗，練習交叉比對、證據判讀與風險分析。","能獨立分析案件嗎？有沒有即時警報和每日件數要求？"],["內容企劃|腳本|影片剪輯|平面設計|文案|撰稿|網站設計|編輯|旅遊企劃","內容創作","選題、編輯與成效分析，可往內容經營或創作接案發展。","能自行選題和保存作品集嗎？每天要產出幾篇？"],["專案|策劃|企劃|策略|課程設計","專案規劃","提案、驗證與進度規劃，適合練習拆解問題。","前三個月可以獨立完成哪項成果？會議和行政工作佔幾成？"]]

def today():return datetime.date.today().isoformat()
def write(f,v):
    if f.is_symlink():raise ValueError('資料檔為連結，已停止')
    path=f.with_name(uuid.uuid4().hex+'.tmp')
    try:
        with path.open('x',encoding='utf8') as h:
            json.dump(v,h,ensure_ascii=False)
            h.flush();os.fsync(h.fileno())
        path.replace(f)
    finally:path.unlink(missing_ok=True)
def read(f):return json.loads(f.read_text('utf-8-sig'))
def load():
    if not DATA.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            stage=Path(tmp)/'Data';stage.mkdir()
            old=ROOT if any((ROOT/n).exists() for n in ['profile.json','jobs.db']) else Path(os.environ.get('LOCALAPPDATA',str(ROOT)))/'JobRadarTW'/'Desktop2'
            for n in ['profile.json','jobs.db']:
                f=old/n
                if f.is_file():
                    d=read(f)
                    if not isinstance(d,dict) or ('Stars' if n=='profile.json' else 'Pages') not in d:raise ValueError('無法辨識 '+str(f))
                    shutil.copyfile(f,stage/n)
                    assert (stage/n).read_bytes()==f.read_bytes()
            if not (stage/'jobs.db').exists():
                pages={}
                for f in old.glob('feed-*.json'):
                    try:pages[f.stem[5:]]=dict(Time=int(f.stat().st_mtime*1e7)+621355968000000000,Jobs=read(f))
                    except ValueError:pass
                write(stage/'jobs.db',dict(Format='JobRadar22',Pages=pages))
            stage.rename(DATA)
    p=dict(Salary=30000,Hour=0,Interests='研究 企劃 行銷 情報 調查 AI 自動化 產品 遊戲 電商 策略 分析 風控 SEO',Stars=[],Block=[],Hidden={},Stages={},First={},Archive={},Manual=[])
    if (DATA/'profile.json').exists():p.update(read(DATA/'profile.json'))
    else:write(DATA/'profile.json',p)
    return p,read(DATA/'jobs.db')['Pages'] if (DATA/'jobs.db').exists() else {}
def norm(x):return re.sub(r'[\s【】()·\-－]','',unicodedata.normalize('NFKC',str(x or '')).lower().replace('臺','台'))
def num(x):
    n=re.search(r'\d+',str(x).replace(',',''))
    return int(n[0]) if n else 0
def clean(x):return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',str(x or '')))).strip()
def safe(url):
    try:
        u=urlsplit(url)
        return u.scheme in ('https','http') and '.' in u.hostname and not u.username and not re.search(r'[\\\s"]',url)
    except Exception:return False
def job(j):
    d={k:clean(j.get(k)) for k in 'Name Company Place Body Pay Edu Kind Industry Until Source Link Seen'.split()}
    d.update(Min=num(j.get('Min')),Max=num(j.get('Max')))
    if d['Min']>=9999999:d['Min']=0
    if not d['Min']:
        nums=re.findall(r'\d{2,7}',d['Pay'].replace(',',''))
        if nums:d['Min']=int(nums[0])
        if len(nums)>1:d['Max']=int(nums[1])
    return d
def analyze(j,p):
    name,place,company=map(norm,[j['Name'],j['Place'],j['Company']])
    t=name+norm(j['Body'])+place
    has=lambda pat,s=t:bool(re.search(pat,s,re.I))
    pay=j['Pay'];kind=j['Name']+j['Kind']
    pt=has('兼職|工讀|計時|部分工時|短期打工|臨時工|part.time',kind) or (not has('全職|正職|full.time',kind) and has('時薪|日薪',pay))
    shift=re.search('大夜|早班|晚班|夜班|日班|午班|輪班',name)
    key='|'.join([re.sub('股份有限公司|有限公司','',company),re.sub('^(台北市|新北市)','',place),shift[0] if shift else '',re.sub('無經驗可|經驗不拘|急徵|誠徵|人員|急聘|歡迎新鮮人|月薪[0-9,]+元?','',name),str(pt)])
    remote=has('全遠端|完全遠端|100%遠端|全程遠端|全台居家上班') and not has('非全遠端|非完全遠端|部分遠端|混合辦公')
    local=has(r'^(台灣)?\d*((台北市)?(萬華|大安|大同|中正)區|(新北市)?(永和|中和|三重|板橋)區)',place)
    far=not remote and not local and has('基隆市|桃園市|新竹[縣市]|苗栗縣|台中市|彰化縣|南投縣|雲林縣|嘉義[縣市]|台南市|高雄市|屏東縣|宜蘭縣|花蓮縣|台東縣|澎湖縣|金門縣|連江縣',place)
    risk=[];why=[];reason=''
    unit='月薪' if has('月薪|月給|按月|每月|^月$',pay) else '時薪' if has('時薪|按時|每小時|^時$',pay) else '日薪' if '日薪' in pay else ''
    edu=has('不拘|不限|無限制|免學歷',j['Edu'])
    if not edu:risk.append('學歷條件待確認')
    if not (local or remote or far) or pt and far:reason='地區不符或地點不明'
    elif has('傳產|傳統製造|鋼鐵|紡織|塑膠製品|金屬加工|機械製造|營造|水電|土木|五金製造|加工廠|工業社|製造業|機電工程|工業股份',company+j['Industry']+name) or has('作業員|生產線|產線|流水線|品檢員|包裝員|機台操作|無塵室|工廠|科技廠|技術學徒|機電維修|設備維修|電梯安裝|非破壞檢測|揀貨|理貨|倉儲物流|電話行銷|搬運工|傳產'):reason='產業或工作類型不符'
    elif not edu and has('高中|高職|大學|國中|專科|碩士|博士|學士',j['Edu']):reason='明列學歷要求'
    elif 0<j['Min']<(p['Hour'] if pt and unit=='時薪' else p['Salary'] if not pt and unit=='月薪' else 0):reason='薪資低於門檻'
    date=re.match(r'(\d{3,4})[-/.年](\d{1,2})[-/.月](\d{1,2})',j['Until'])
    if date:
        y,m,d=map(int,date.groups())
        if (y+1911 if y<1911 else y,m,d)<time.localtime()[:3]:reason='已截止'
    check=not unit or not j['Min'] or not pt and unit!='月薪' or has('面議|含加班|含獎金|含津貼|含全勤|底薪加',pay+t)
    if check:risk.append('請確認固定薪資與計薪方式')
    topic=next((x for field in [name,t] for x in TOPICS if has(x[0],field)),['','一般職缺','確認可累積的專業技能','每天主要任務和考核方式是什麼？'])
    score=40
    for flag,points,label in [(local or remote,12,'通勤範圍符合' if not remote else '全遠端'),(edu,8,'學歷不限'),(not check,8,'有明列薪資'),(topic[1]!='一般職缺',10,topic[1]),(any(norm(x) in t for x in p['Interests'].split()),10,'符合興趣'),(pt and has('彈性排班|固定班|場地管理|租借|定點值班'),10,'班別或場地工作符合偏好'),(has('高壓|長時間專注|須全程監看|業績壓力|輪班|加班頻繁'),-20,'注意壓力、專注或工時要求')]:
        if flag:score+=points;(why if points>0 else risk).append(label)
    if reason:risk.insert(0,reason);score-=35
    return dict(key=key,j=j,pt=pt,far=far,remote=remote,risk=risk,why=why,reason=reason,check=check,edu=edu,topic=topic,score=max(0,score),urls={j['Source']:j['Link']} if safe(j['Link']) else {})

def queries():
    return {'就業通':['https://free.taiwanjobs.gov.tw/webservice_taipei/webservice.ashx?count=1000&zipno='+z+'&T=CSV' for z in '108 100 106 103 220 235 234 241'.split()]+['https://free.taiwanjobs.gov.tw/webservice_taipei/webservice.ashx?count=1000&T=CSV'],
    '104':['https://www.104.com.tw/jobs/search/api/jobs?jobsource=2018indexpoc&order=16&asc=0&mode=s&page='+str(n)+'&keyword='+quote(x)+('&area=6001001000%2C6001002000' if i<10 else '') for n in (1,2) for i,x in enumerate('市場研究 兼職 遊戲企劃 場地管理 自動化助理 展場 電商營運 櫃檯工讀 數位行銷 計時人員 商業分析 全遠端 產品企劃 AI應用'.split())],
    '1111':['https://www.1111.com.tw/search/job?c0=100100,100200&ks='+quote(x)+'&page='+str(n) for n in (1,2) for x in '兼職 行銷企劃 場地管理 市場研究 企劃助理 計時'.split()],
    '518':['https://www.518.com.tw/job-index'+n+'.html?aa='+a+'&'+v for n in ('','-P-2') for a in ['3001001013,3001001007,3001001003,3001001010','3001002004,3001002002,3001002010','3001002009'] for v in ['ai=2','ad='+quote('企劃'),'ad='+quote('行銷')]]}
def parse(src,s):
    out=[]
    def add(**j):
        if j.get('Name') and j.get('Company'):out.append(job(dict(j,Source=src,Seen=today())))
    if src=='就業通':
        if s.lstrip().startswith('<'):
            rows=[{f.tag.split('}')[-1]:f.text for f in e} for e in ET.fromstring(s).iter() if any(x.tag.endswith('OCCU_DESC') for x in e)]
        else:rows=csv.DictReader(io.StringIO(s))
        for r in rows:
            def get(k):return next((r[x] for x in k.split('|') if r.get(x)),'')
            add(Name=get('OCCU_DESC|職務名稱|職缺名稱'),Company=get('COMPNAME|公司名稱'),Place=get('CITYNAME|工作地點'),Kind=get('WK_TYPE|職務性質'),Body=' '.join(get(x) for x in ['JOB_DETAIL|工作內容','WKTIME|工作時間','EXPERIENCE|工作經驗']),Min=get('NT_L|薪資下限'),Max=get('NT_U|薪資上限'),Pay=get('SALARYCD|核薪方式'),Edu=get('EDGRDESC|學歷要求'),Until=get('STOP_DATE|截止日期'),Link=get('URL_QUERY|職缺連結'))
    elif src=='104':
        rows=json.loads(s).get('data',[])
        if isinstance(rows,dict):rows=rows.get('list',rows.get('jobs',[]))
        for r in rows:
            link=r.get('link') or {}
            url=(link.get('job') if isinstance(link,dict) else link) or ('/job/'+str(r['jobNo']) if r.get('jobNo') else '')
            add(Name=r.get('jobName'),Company=r.get('custName'),Place=r.get('jobAddrNoDesc'),Body=r.get('description') or r.get('jobDesc'),Min=r.get('salaryLow'),Max=r.get('salaryHigh'),Pay=r.get('salaryDesc') or r.get('salary'),Edu=r.get('eduDesc') or r.get('educationDesc') or r.get('eduText'),Industry=r.get('coIndustryDesc'),Kind=r.get('jobTypeDesc'),Link=urljoin('https://www.104.com.tw',url) if url else '')
    else:
        host='https://www.'+src+'.com.tw'
        path=r'/job/\d+' if src=='1111' else r'/job-[\w-]+\.html'
        matches=list(re.finditer(r'<a\b[^>]*?href=["\x27](?:https?:)?(?://www\.'+src+r'\.com\.tw)?('+path+r')[^"\x27]*["\x27][^>]*>(.*?)</a>',s,re.S|re.I))
        for i,m in enumerate(matches):
            chunk=s[m.start():min(m.end()+10000,matches[i+1].start() if i+1<len(matches) else len(s))]
            co=re.search(r'<a\b[^>]*?href=["\x27][^"\x27]*(?:/corp/|/company[-/])[^>]*>(.*?)</a>',chunk,re.S|re.I)
            if not co:continue
            text=clean(chunk)
            def find(p):
                x=re.search(p,text)
                return x[0] if x else ''
            add(Name=clean(m[2]),Company=clean(co[1]).split('｜')[0],Place=find(r'[\u4e00-\u9fff]{2}[市縣][- ]?[\u4e00-\u9fff]{1,4}[區鄉鎮市]'),Pay=find(r'(?:月薪|時薪|日薪)\s*[\d,]+(?:\s*(?:至|~|～|-)\s*[\d,]+)?|面議'),Edu=find('學歷不拘|學歷不限|高中|專科|大學'),Body=text[:1000],Link=host+m[1])
    return out
def pull(src,urls,q,stop):
    failures=ok=0;msg=''
    for i,url in enumerate(urls):
        if stop.is_set():return
        try:
            headers={'User-Agent':'JobRadar/2.3 Windows'}
            if src=='104':headers['Referer']='https://www.104.com.tw/jobs/search/'
            with urlopen(Request(url,headers=headers),timeout=12) as r:
                raw=r.read(12000000)
                try:s=raw.decode('utf-8-sig')
                except UnicodeError:s=raw.decode('cp950','replace')
            jobs=parse(src,s)
            if not jobs:raise ValueError('未取得職缺')
            q.put((src,i,jobs));ok+=1;failures=0
        except Exception as e:
            msg=str(e)[:36];failures+=1
            if getattr(e,'code',0) in (401,403,429) or failures>=2:break
        if stop.wait(1.9):return
    q.put((src,None,f'{ok}/{len(urls)} 批 '+msg))
BG='#0a111b';CARD='#131f2d';EDGE='#213348';TEXT='#edf4ff';MUT='#a3b5ca';MINT='#67e6c5';GOLD='#ffcb80'
TABS=['全部職缺','成長型正職','輕鬆打工','全遠端','值得搬家','冷門探索','今日新發現','條件待確認','我的收藏','應徵進度','已隱藏']
def records(p,pages):
    unique={};links={}
    for j in p['Manual']+[j for page in sorted(pages.values(),key=lambda b:-b['Time']) if page['Time']>ticks()-6048000000000 for j in page['Jobs']]:
        j=job(j)
        if not j['Name'] or not j['Company']:continue
        r=analyze(j,p);k=links.get(j['Link'],r['key'])
        if k in unique:unique[k]['urls'].update(r['urls'])
        else:
            unique[k]=r;p['First'].setdefault(k,today())
        if j['Link']:links[j['Link']]=k
    for k,j in p['Archive'].items():
        if k not in unique:
            r=analyze(job(j),p);r['key']=k;r['risk'].insert(0,'歷史紀錄，請確認是否仍開放');r['historical']=True;unique[k]=r
    return sorted(unique.values(),key=lambda r:-r['score'])
def ticks():return int(time.time()*10000000)+621355968000000000
def blocked(p,r):return r['key'] in p['Hidden'] or norm(r['j']['Company']) in p['Block']
def matches(p,r,i):
    k=r['key'];hidden=blocked(p,r)
    if i==10:return hidden
    if i==0:return True
    if hidden:return False
    if i==8:return k in p['Stars']
    if i==9:return k in p['Stages']
    if k in p['Stages'] or r['reason'] or r.get('historical'):return False
    if i==7:return r['check'] or not r['edu']
    if r['check']:return False
    return [False,not r['pt'] and not r['far'],r['pt'],r['remote'],r['far'],not r['pt'] and k not in p['Stars'],p['First'].get(k)==today()][i]
def salary(j):
    if not j['Min'] or re.search(r'\d',j['Pay']):return j['Pay'] or '待遇待確認'
    return j['Pay']+f" {j['Min']:,}"+(f"–{j['Max']:,}" if j['Max']>j['Min'] else '')

def frame(parent,bg=CARD,**kw):return tk.Frame(parent,bg=bg,**kw)
def label(w,text,size=11,fg=TEXT,**kwargs):
    return tk.Label(w,text=text,fg=fg,bg=w['bg'],font=('Microsoft JhengHei UI',size,'bold' if size>11 else 'normal'),anchor='w',justify='left',**kwargs)
def btn(w,t,f,accent=False):
    return tk.Button(w,text=t,command=f,bg=MINT if accent else EDGE,fg=BG if accent else TEXT,activebackground='#438273',activeforeground='white',relief='flat',bd=0,padx=12,pady=7,cursor='hand2',font=('Microsoft JhengHei UI',10,'bold'))
def field(w,val=''):
    e=tk.Entry(w,bg=BG,fg=TEXT,insertbackground=MINT,relief='flat',font=('Microsoft JhengHei UI',12));e.insert(0,val);return e
class App:
    def __init__(self,w,test=False):
        self.w=w;self.p,self.pages=load();self.tab=1;self.key='';self.editing=False
        self.stop=threading.Event();self.q=queue.Queue();self.active=set();self.states={};self.last=-100
        w.title('JobRadar V2.3 | 職涯雷達');w.geometry('1210x785');w.minsize(970,620);w.configure(bg=BG);w.iconbitmap(str(trade_icon()))
        w.protocol('WM_DELETE_WINDOW',self.close)
        top=frame(w);top.pack(fill='x')
        label(top,'◉  JobRadar',17,MINT).pack(side='left',padx=20,pady=17)
        label(top,'職涯雷達   2.3',10,MUT).pack(side='left')
        btn(top,'設定與匯入',self.settings).pack(side='right',padx=15)
        self.update=btn(top,'更新職缺',self.refresh,True);self.update.pack(side='right')
        self.search=field(top);self.search.pack(side='left',fill='x',expand=True,padx=18,ipady=6)
        self.search.bind('<KeyRelease>',lambda e:self.render())
        w.bind('<Control-f>',lambda e:self.search.focus_set());w.bind('<F5>',lambda e:self.refresh())
        self.status=label(w,'本機職缺   ·   Ctrl+F 搜尋    F5 更新',10,MUT);self.status.pack(side='bottom',fill='x',padx=18,pady=9)
        nav=frame(w);nav.pack(side='left',fill='y',pady=(12,0))
        self.nav=[]
        for i,t in enumerate(TABS):
            b=btn(nav,t,lambda i=i:self.go(i));b.config(anchor='w',width=13);b.pack(padx=9,pady=(13 if i in (0,8) else 3,3));self.nav.append(b)
        body=frame(w,BG);body.pack(fill='both',expand=True,padx=12,pady=(12,0))
        body.columnconfigure(0,weight=4,uniform='a');body.columnconfigure(1,weight=6,uniform='a');body.rowconfigure(0,weight=1)
        left=frame(body);left.grid(row=0,column=0,sticky='nsew',padx=(0,10))
        self.count=label(left,'',13);self.count.pack(fill='x',padx=14,pady=14)
        self.grid=ttk.Treeview(left,show='tree',selectmode='browse',style='Jobs.Treeview')
        st=ttk.Style(w);st.theme_use('clam');st.configure('Jobs.Treeview',background=CARD,fieldbackground=CARD,foreground=TEXT,font=('Microsoft JhengHei UI',10),rowheight=83,borderwidth=0);st.map('Jobs.Treeview',background=[('selected','#244549')],foreground=[('selected',MINT)])
        bar=ttk.Scrollbar(left,command=self.grid.yview);bar.pack(side='right',fill='y');self.grid.configure(yscrollcommand=bar.set)
        self.grid.pack(fill='both',expand=True);self.grid.bind('<<TreeviewSelect>>',self.select)
        self.right=frame(body);self.right.grid(row=0,column=1,sticky='nsew')
        self.reload()
        if not test:
            w.after(300,self.refresh);w.after(400,self.poll);w.after(14400000,self.period)
            try:shortcut()
            except Exception as e:messagebox.showwarning('捷徑建立失敗',str(e))
    def save(self):write(DATA/'profile.json',self.p)
    def cache(self):
        self.pages={k:v for k,v in self.pages.items() if v['Time']>ticks()-6048000000000}
        write(DATA/'jobs.db',dict(Format='JobRadar22',Pages=self.pages))
    def close(self):
        self.stop.set()
        if self.active:self.cache()
        self.w.destroy()
    def period(self):self.refresh();self.w.after(14400000,self.period)
    def refresh(self):
        if self.active:return
        if time.monotonic()-self.last<90:self.status.config(text='請間隔 90 秒再更新');return
        self.last=time.monotonic();self.states={};self.update.config(state='disabled');self.status.config(text='更新四個來源中，先顯示本機紀錄…')
        for name,urls in queries().items():
            self.active.add(name);threading.Thread(target=pull,args=(name,urls,self.q,self.stop),daemon=True).start()
    def poll(self):
        self.w.after(700,self.poll)
        dirty=False
        while not self.q.empty():
            src,i,x=self.q.get()
            if i is None:
                self.active.discard(src);self.states[src]=x;dirty=True
            else:self.pages[f'{src}-{i}']=dict(Time=ticks(),Jobs=x)
        if dirty:
            if not self.active:self.update.config(state='normal')
            self.status.config(text='   •   '.join(k+' '+self.states.get(k,'更新中') for k in queries()))
            self.cache();self.reload()
    def reload(self):
        n=len(self.p['First']);self.rows=records(self.p,self.pages)
        if len(self.p['First'])!=n:self.save()
        self.render()
    def go(self,i):
        self.tab=i;self.render()
    def render(self):
        for i,b in enumerate(self.nav):b.config(bg='#214344' if self.tab==i else CARD,fg=MINT if self.tab==i else MUT)
        query=norm(self.search.get())
        self.filtered=[r for r in self.rows if matches(self.p,r,self.tab) and (not query or query in norm(' '.join(str(x) for x in r['j'].values())))]
        if self.tab==5:self.filtered=self.filtered[:5]
        self.count.config(text=TABS[self.tab]+f'    {len(self.filtered)} 筆')
        self.grid.delete(*self.grid.get_children())
        focus='0'
        for i,r in enumerate(self.filtered):
            j=r['j'];star='★ ' if r['key'] in self.p['Stars'] else ''
            name=j['Name'];title=name[:17]+('…' if len(name)>17 else '')
            self.grid.insert('','end',iid=str(i),text=f"{star}{r['score']}   {title}\n{j['Company'][:20]}\n{salary(j)}   {j['Place'][:9]}")
            if r['key']==self.key:focus=str(i)
        if self.filtered:self.grid.selection_set(focus);self.grid.see(focus)
        self.select()
    def clear(self):
        for x in self.right.winfo_children():x.destroy()
    def select(self,event=None):
        if self.editing:return
        self.clear()
        sel=self.grid.selection()
        if not sel:
            label(self.right,'目前沒有符合的職缺',15).pack(pady=(70,10))
            label(self.right,'試試「全部職缺」、清除搜尋或更新來源。',10,MUT).pack();return
        r=self.filtered[int(sel[0])];j=r['j'];k=self.key=r['key'];p=self.p;w=self.right
        label(w,j['Name'],15,wraplength=max(340,w.winfo_width()-50)).pack(fill='x',padx=18,pady=(16,4))
        label(w,j['Company']+'   ·   '+j['Place'],11,MUT,wraplength=420).pack(fill='x',padx=18)
        label(w,salary(j)+f"    /    適合度 {r['score']}",13,MINT).pack(fill='x',padx=18,pady=10)
        def commit():
            p['Archive'][k]=j;self.save();self.reload()
        def star():
            stars=p['Stars'];stars.remove(k) if k in stars else stars.append(k);commit()
        def stage(v):
            if v=='未應徵':p['Stages'].pop(k,None)
            else:p['Stages'][k]=v
            commit()
        def hide(v):
            c=norm(j['Company'])
            if blocked(p,r):
                p['Hidden'].pop(k,None)
                if c in p['Block']:p['Block'].remove(c)
            elif v=='封鎖公司':p['Block'].append(c)
            else:p['Hidden'][k]=v
            commit()
        def menu(t,items,fn):
            m=tk.Menu(w,tearoff=False,bg=EDGE,fg=TEXT)
            for v in items:m.add_command(label=v,command=lambda v=v:fn(v))
            b=btn(bar,t+' ▾',lambda:m.tk_popup(b.winfo_rootx(),b.winfo_rooty()+b.winfo_height()))
            b.pack(side='left',padx=3)
        bar=frame(w);bar.pack(fill='x',padx=14,pady=6)
        btn(bar,'★ 已收藏' if k in p['Stars'] else '☆ 收藏',star).pack(side='left',padx=3)
        menu(p['Stages'].get(k,'應徵進度'),'未應徵 已應徵 面試 錄取 未錄取 婉拒'.split(),stage)
        if blocked(p,r):btn(bar,'恢復',lambda:hide('')).pack(side='left')
        else:menu('隱藏','太無聊 太趕 薪水太低 太遠 排班不合 缺乏成長 社交太多 產業不合 封鎖公司'.split(),hide)
        links=frame(w);links.pack(side='bottom',fill='x',padx=16,pady=12)
        for n,url in r['urls'].items():btn(links,(n or '原站')+' ↗',lambda url=url:webbrowser.open(url),True).pack(side='left',padx=3)
        if not r['urls']:label(links,'沒有可開啟的職缺網址',10,MUT).pack()
        box=tk.Text(w,bg=CARD,fg=TEXT,bd=0,wrap='char',font=('Microsoft JhengHei UI',11),spacing2=4,padx=18,pady=8)
        box.pack(fill='both',expand=True);box.tag_config('h',foreground=MINT);box.tag_config('r',foreground=GOLD)
        for title,text in [('適合原因','、'.join(r['why']) or '待確認'),('注意事項','、'.join(r['risk']) or '面試前確認薪資與工時'),('工作內容',j['Body'] or '請至原站查看完整資訊'),('發展方向',r['topic'][2]),('面試可以問',r['topic'][3]),('職缺資訊','  ·  '.join(filter(None,[j['Source'],j['Edu'],j['Seen'],j['Until'],p['Hidden'].get(k)])))]:
            box.insert('end',title+'\n','r' if title=='注意事項' else 'h');box.insert('end',text+'\n\n')
        box.config(state='disabled')
    def settings(self):
        if self.editing:return
        self.editing=True;self.clear();w=self.right
        label(w,'設定與匯入',15).pack(fill='x',padx=18,pady=15)
        fields={}
        for k,t in [('Salary','最低月薪（至少 30,000）'),('Hour','最低時薪'),('Interests','興趣關鍵字，以空格分隔')]:
            label(w,t,10,MUT).pack(fill='x',padx=18)
            fields[k]=field(w,self.p[k]);fields[k].pack(fill='x',padx=18,ipady=5,pady=(3,9))
        label(w,'手動匯入，每行一筆，欄位用 Tab 分隔',10,MINT).pack(fill='x',padx=18)
        label(w,'職稱　公司　地點　薪資　學歷　網址　工作內容',10,MUT).pack(fill='x',padx=18,pady=5)
        bar=frame(w);bar.pack(side='bottom',fill='x',padx=16,pady=14)
        text=tk.Text(w,bg=BG,fg=TEXT,insertbackground=MINT,relief='flat',height=5);text.pack(fill='both',expand=True,padx=18)
        def exitform():self.editing=False;self.reload()
        def apply():
            try:
                new=[];sal=max(30000,int(fields['Salary'].get().replace(',','')));hour=max(0,int(fields['Hour'].get()))
                for line in text.get('1.0','end').splitlines():
                    if not line.strip():continue
                    vals=line.split('\t',6)
                    if len(vals)<2 or not all(vals[:2]):raise ValueError('請至少填入職稱和公司，用 Tab 分隔')
                    new.append(job(dict(zip('Name Company Place Pay Edu Link Body'.split(),vals),Source='手動',Seen=today())))
                self.p.update(Salary=sal,Hour=hour,Interests=fields['Interests'].get())
                self.p['Manual'].extend(new);self.save();exitform()
            except ValueError as e:messagebox.showerror('設定',str(e))
        def reset():
            if messagebox.askyesno('清除','只清除手動匯入的清單？收藏與應徵紀錄會保留。'):
                self.p['Manual']=[];self.save();exitform()
        for t,cmd in [('儲存',apply),('取消',exitform),('清除手動清單',reset)]:btn(bar,t,cmd,t=='儲存').pack(side='left',padx=4)

def test():
    global ROOT,DATA
    with tempfile.TemporaryDirectory() as tmp:
        ROOT=Path(tmp);DATA=ROOT/'Data'
        rows=parse('就業通','OCCU_DESC,COMPNAME,CITYNAME,SALARYCD,NT_L,EDGRDESC\n企劃,甲公司,新北市板橋區,月薪,33000,不拘')
        assert parse('就業通','<r><i><OCCU_DESC>研究</OCCU_DESC><COMPNAME>乙公司</COMPNAME></i></r>')
        assert parse('104','{"data":[{"jobName":"助理","custName":"測試"}]}')
        for src,path,co in [('1111','/job/111','/corp/11'),('518','/job-test.html','/company-x.html')]:
            item=parse(src,f'<a href="{path}">租借工讀</a><a href="{co}">星河公司</a>時薪 220 至 280 元 新北市-板橋區 學歷不拘')[0]
            assert item['Min']==220 and item['Max']==280
        write(ROOT/'profile.json',dict(Salary=30000,Stars=[],Archive={},Stages={},Manual=[item]))
        orig=(ROOT/'profile.json').read_bytes()
        write(ROOT/'jobs.db',dict(Format='JobRadar22',Pages={'104-0':dict(Time=ticks(),Jobs=rows*2)}))
        errors=[]
        w=tk.Tk();w.report_callback_exception=lambda *args:errors.append(str(args[1]))
        a=App(w,True);w.update()
        assert len(a.rows)==2 and len(a.filtered)==1
        k=a.key;a.p['Stars'].append(k);a.p['Stages'][k]='面試';a.p['Archive'][k]=rows[0];a.save()
        for i in range(len(TABS)):a.go(i);w.update()
        a.go(8);assert len(a.filtered)==1
        a.go(9);assert len(a.filtered)==1
        a.settings();w.update()
        shortcut();assert (ROOT/'JobRadar.lnk').exists()
        w.iconify()
        for _ in range(12):w.update();time.sleep(.05)
        assert w.state()=='iconic'
        w.deiconify();w.update();assert w.state()=='normal'
        a.cache();a.close()
        assert not errors,errors
        assert load()[0]['Stages'][k]=='面試' and orig==(ROOT/'profile.json').read_bytes()
        print('PASS 4 source fixtures, dedup, profile migration, filters, shortcut, minimize and restore')
def main():
    if '--test' in sys.argv:test();return
    import msvcrt
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APPID))
    w=tk.Tk();w.withdraw()
    try:
        load()
        with (DATA/'app.lock').open('a+b') as guard:
            guard.seek(0)
            try:msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:messagebox.showinfo('JobRadar','程式已在執行，請從工作列還原。');return
            w.report_callback_exception=lambda kind,value,tb:messagebox.showerror('JobRadar',str(value))
            app=App(w);w.deiconify();w.mainloop()
    except Exception as exc:messagebox.showerror('JobRadar 無法啟動',str(exc))
if __name__=='__main__':main()

#ENDSOURCE
