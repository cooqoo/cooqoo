# BTC Trade Analyst V2.1.0 | Python 3.10+ for Windows
import ctypes, sys, traceback, runpy, tempfile, re
from pathlib import Path
from ctypes import wintypes as w

def restore():
    user=ctypes.windll.user32
    found=[]
    @ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visit(hwnd,param):
        title=ctypes.create_unicode_buffer(512)
        user.GetWindowTextW(w.HWND(hwnd),title,512)
        if 'BTC 交易教練 V2.1.0' in title.value and user.IsWindowVisible(w.HWND(hwnd)):
            found.append(w.HWND(hwnd))
        return True
    user.EnumWindows(visit,0)
    if found:
        if user.IsIconic(found[0]):user.ShowWindow(found[0],9)
        user.SetForegroundWindow(found[0])
    return bool(found)


def candidates(base):
    import zlib
    if base.name!='交易' or base.parent.name!='ChatGPT':return []
    checks=[3175086144,2705335039,937564052,2614560609,1487001292,2615496959]
    result=[]
    for i,crc in enumerate(checks,1):
        path=base/('BTCTradeAnalyst-Update-V1.7.%d.'%i+('pyw' if i>=5 else 'cmd'))
        try:
            stat=path.lstat()
            if stat.st_file_attributes&1024 or stat.st_nlink!=1 or stat.st_size>220000:continue
            if zlib.crc32(path.read_bytes().replace(b'\r\n',b'\n').rstrip())==crc:
                result.append(path)
        except OSError:pass
    p=base/'BTCTradeAnalyst-Update-V1.8.0.pyw'
    try:
        st=p.lstat()
        if not st.st_file_attributes&1024 and st.st_nlink==1 and st.st_size<220000 and zlib.crc32(p.read_bytes().replace(b'\r\n',b'\n').rstrip())==3695120692:result.append(p)
    except OSError:pass
    p=base/'BTCTradeAnalyst-V1.9.0.pyw'
    try:
        st=p.lstat()
        if not st.st_file_attributes&1024 and st.st_nlink==1 and st.st_size<250000 and zlib.crc32(p.read_bytes().replace(b'\r\n',b'\n').rstrip())==2785426244:result.append(p)
    except OSError:pass
    p=base/'BTCTradeAnalyst-Update-V2.0.0.pyw'
    try:
        st=p.lstat()
        if not st.st_file_attributes&1024 and st.st_nlink==1 and st.st_size<260000 and zlib.crc32(p.read_bytes().replace(b'\r\n',b'\n').rstrip())==189393006:result.append(p)
    except OSError:pass
    zero=base/'3000000'
    try:
        st=zero.lstat()
        if (not st.st_file_attributes&1024 and st.st_nlink==1 and zero.is_file() and st.st_size==0
            and any(p.suffix=='.cmd' and b'>3000000' in p.read_bytes() for p in result)):result.insert(0,zero)
    except OSError:pass
    return result

def recycle(paths):
    import uuid
    P=ctypes.c_void_p
    ref=ctypes.byref
    def guid(s):return ctypes.create_string_buffer(uuid.UUID(s).bytes_le)
    def call(obj,index,types,*args):
        vt=ctypes.cast(obj,ctypes.POINTER(ctypes.POINTER(P))).contents
        hr=ctypes.WINFUNCTYPE(ctypes.c_long,P,*types)(vt[index])(obj,*args)
        if hr<0:raise OSError(hex(hr & 0xffffffff))
    ole=ctypes.OleDLL('ole32')
    ole.CoInitialize(None)
    op=P()
    try:
        ole.CoCreateInstance(guid('3ad05575-8857-4850-9277-11b85bdb8e09'),None,1,
                             guid('947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8'),ref(op))
        # IFileOperation: recycle on delete, undo record, no permanent fallback prompt.
        call(op,5,[w.DWORD],0x00080000|0x20000000|0x40|0x414)
        for path in paths:
            item=P()
            ctypes.OleDLL('shell32').SHCreateItemFromParsingName(ctypes.c_wchar_p(str(path)),None,
                       guid('43826d1e-e718-42ee-bc55-a1e261c37bfe'),ref(item))
            try:call(op,18,[P,P],item,None)
            finally:call(item,2,[])
        call(op,21,[])
    finally:
        if op:call(op,2,[])
        ole.CoUninitialize()

def cleanup(base,app):
    try:
        paths=candidates(base)
        if not paths:return
        sizes={p:p.stat().st_size for p in paths}
        if ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(base.anchor))!=3:return
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=1) as worker:
            worker.submit(recycle,paths).result()
        done=[p for p in paths if not p.exists()]
        note='已移至資源回收筒 %d 個檔案（%.1f KB）'%(len(done),sum(sizes[p] for p in done)/1024)
        if len(done)!=len(paths):note+='，部分保留'
    except Exception:
        note='舊檔清理未完成，請查看交易資料夾'
        (base/'BTCTradeAnalyst-Update-V2.1.0.log').write_text(traceback.format_exc(),encoding='utf8')
    app.clean_note=note
    app.queue_draw()
    def clear():
        app.clean_note=''
        app.queue_draw()
    app.root.after(30000,clear)

def update():
    if sys.version_info<(3,10):raise RuntimeError('請用 Python 3.10 或以上版本開啟。')
    import tkinter
    if restore():return
    src=Path(__file__).resolve()
    home=Path.home()/'Documents'/'ChatGPT'/'交易'
    base=home if home.is_dir() else src.parent
    root=src.parent if src.parent.name=='BTCTradeAnalyst' else base/'BTCTradeAnalyst'
    if root.is_symlink():raise RuntimeError('無法確認安裝位置')
    root.mkdir(exist_ok=True)
    main=root/'main.pyw'
    if main.exists():
        old=main.read_bytes()
        version=re.search(rb"(?m)^VERSION=['\"]V(\d+(?:\.\d+)*)['\"]",old)
        if not version or b'BTCTradeAnalyst.Python.Desktop' not in old or main.is_symlink():raise RuntimeError('無法確認原主程式，已停止')
        if tuple(map(int,version[1].split(b'.')))>(2,1,0):raise RuntimeError('已安裝較新版本')
    lock=root/'Data'/'v13.lock'
    if lock.is_file():
        import msvcrt
        with lock.open('r+b') as handle:
            try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:raise RuntimeError('請先關閉正在執行的 BTC Trade Analyst')
            msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
    payload=src.read_bytes().replace(b'\r\n',b'\n').split(b'\n# DESKTOP_SOURCE\n',1)[1]
    compile(payload,str(main),'exec')
    if not main.exists() or main.read_bytes()!=payload:
        with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
            tmp=Path(f.name);f.write(payload)
        try:tmp.replace(main)
        finally:tmp.unlink(missing_ok=True)
    sys.argv=[str(main),*sys.argv[1:]]
    runpy.run_path(str(main),run_name='__main__',init_globals={'after_update':lambda app:cleanup(base,app)})

if __name__=='__main__':
    try:update()
    except Exception:
        error=traceback.format_exc()
        try:Path(__file__).with_suffix('.log').write_text(error,encoding='utf8')
        except OSError:pass
        ctypes.windll.user32.MessageBoxW(0,error[-1100:],'BTC V2.1.0 啟動失敗',0x40010)
        sys.exit(1)
    sys.exit(0)
# DESKTOP_SOURCE
"""Transparent swing research engine. No order execution or probability claims."""
from dataclasses import dataclass, asdict
from statistics import median, mean
from datetime import timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import json, time, math, random, threading
_RATE_LOCK=threading.Lock()
_LAST_REQUEST={}

TF = {'1W':604800000,'1D':86400000,'4H':14400000,'1H':3600000,'15m':900000}
INTERVALS = dict(TF, **{'1m':60000})
OK = 'https://www.okx.com'; BN = 'https://fapi.binance.com'
SYMBOL='BTC-USDT-SWAP'
@dataclass(frozen=True)
class Bar:
    t:int; o:float; h:float; l:float; c:float; v:float
    taker:float|None=None

def request(base,path,**params):
    url=base+path+'?'+urlencode(params)
    with _RATE_LOCK:
        delay=.14-(time.monotonic()-_LAST_REQUEST.get(base,0))
        if delay>0:time.sleep(delay)
        _LAST_REQUEST[base]=time.monotonic()
    with urlopen(Request(url,headers={'User-Agent':'BTC-Trade-Analyst/1.1','Accept':'application/json'}),timeout=12) as r:
        obj=json.load(r)
    if isinstance(obj,dict) and 'code' in obj and str(obj['code'])!='0':
        raise RuntimeError(str(obj.get('msg',obj['code'])))
    return obj

def candles(exchange,tf,n=250,asset='BTC'):
    now=int(time.time()*1000); out={}; cursor=None
    for _ in range(math.ceil(n/(100 if exchange=='OKX' else 500))+3):
        if exchange=='OKX':
            p={'instId':asset+'-USDT-SWAP','bar':{'1W':'1Wutc','1D':'1Dutc'}.get(tf,tf),'limit':100}
            if cursor is not None:p['after']=cursor
            rows=request(OK,'/api/v5/market/history-candles',**p)['data']
            if not rows:break
            for a in rows:
                if str(a[8])=='1' and int(a[0])+INTERVALS[tf]<=now:
                    b=Bar(int(a[0]),*map(float,a[1:5]),float(a[6]));out[b.t]=b
        else:
            p={'symbol':asset+'USDT','interval':tf.lower(),'limit':min(500,n+1)}
            if cursor is not None:p['endTime']=cursor-1
            rows=request(BN,'/fapi/v1/klines',**p)
            if not rows:break
            for a in rows:
                if int(a[6])<now:
                    b=Bar(int(a[0]),*map(float,a[1:6]),float(a[9]));out[b.t]=b
        earliest=min(int(a[0]) for a in rows)
        if cursor is not None and earliest>=cursor:break
        cursor=earliest
        if len(out)>=n:break
    result=sorted(out.values(),key=lambda x:x.t)[-n:]
    if len(result)<min(n,60):raise RuntimeError(f'{tf} 已收盤K線不足：{len(result)}')
    return result

def ticker(exchange,asset='BTC'):
    if exchange=='OKX':
        d=request(OK,'/api/v5/market/ticker',instId=asset+'-USDT-SWAP')['data'][0]
        return {'price':float(d['last']),'ts':int(d['ts']),'change':(float(d['last'])/float(d['open24h'])-1)*100}
    d=request(BN,'/fapi/v1/ticker/24hr',symbol=asset+'USDT')
    return {'price':float(d['lastPrice']),'ts':int(d['closeTime']),'change':float(d['priceChangePercent'])}

def derivatives(exchange):
    result={}
    try:
        if exchange=='OKX':
            d=request(OK,'/api/v5/public/open-interest',instType='SWAP',instId=SYMBOL)['data'][0]
            result['oi_btc']=float(d['oiCcy'])
        else:result['oi_btc']=float(request(BN,'/fapi/v1/openInterest',symbol='BTCUSDT')['openInterest'])
    except Exception as e:result['oi_error']=str(e)
    try:
        if exchange=='OKX':result['funding']=float(request(OK,'/api/v5/public/funding-rate',instId=SYMBOL)['data'][0]['fundingRate'])
        else:result['funding']=float(request(BN,'/fapi/v1/premiumIndex',symbol='BTCUSDT')['lastFundingRate'])
    except Exception as e:result['funding_error']=str(e)
    return result

def snapshot(exchange,history=False):
    ns={'1W':120,'1D':400 if history else 160,'4H':1200 if history else 250,'1H':160,'15m':160}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs={tf:pool.submit(candles,exchange,tf,n) for tf,n in ns.items()}
        data={tf:f.result() for tf,f in jobs.items()}
    return data

def demo_data():
    rng=random.Random(117); step=TF['15m']; end=int(time.time()*1000)//step*step
    start=end-400*TF['1D']; price=52000.; raw=[]
    for t in range(start,end,step):
        i=(t-start)//step; drift=0.000018*math.sin(i/1100)+0.00004*math.sin(i/240)
        c=max(1000,price*(1+drift+rng.gauss(0,.002))); spread=price*abs(rng.gauss(.0012,.0007))
        raw.append(Bar(t,price,max(price,c)+spread,min(price,c)-spread,c,100+abs(c-price)/3+rng.random()*100,rng.uniform(30,110)));price=c
    result={}
    for tf,span in TF.items():
        groups={}
        offset=4*86400000 if tf=='1W' else 0 # Monday UTC
        for b in raw:
            key=(b.t-offset)//span*span+offset
            if key>=start and key+span<=end:groups.setdefault(key,[]).append(b)
        result[tf]=[Bar(t,a[0].o,max(x.h for x in a),min(x.l for x in a),a[-1].c,sum(x.v for x in a),sum(x.taker or 0 for x in a)) for t,a in groups.items() if len(a)==span//step]
    return result

def pivots(a,k=2,look=100):
    highs=[]; lows=[]; start=max(k,len(a)-look)
    for i in range(start,len(a)-k):
        x=a[i]; around=a[i-k:i+k+1]
        if x.h==max(b.h for b in around) and all(x.h>b.h for j,b in enumerate(around) if j!=k):highs.append((x.t,x.h))
        if x.l==min(b.l for b in around) and all(x.l<b.l for j,b in enumerate(around) if j!=k):lows.append((x.t,x.l))
    return highs,lows

def atr(a,n=14):
    return mean(max(x.h-x.l,abs(x.h-y.c),abs(x.l-y.c)) for y,x in zip(a[-n-1:-1],a[-n:]))

def describe(a):
    if len(a)<25:raise ValueError('K線數量不足')
    h,l=pivots(a); x=a[-1]; av=atr(a); prev=a[-21:-1]; vm=median(b.v for b in prev); rv=x.v/max(vm,1e-9)
    if len(h)>=2 and len(l)>=2:
        up=h[-1][1]>h[-2][1] and l[-1][1]>l[-2][1]; down=h[-1][1]<h[-2][1] and l[-1][1]<l[-2][1]
        trend=1 if up else -1 if down else 0
    else:trend=0
    body=(x.c-x.o)/av; closepos=(x.c-x.l)/max(x.h-x.l,1e-9)
    return {'trend':trend,'label':{1:'高低點抬高',-1:'高低點下移',0:'混合／區間'}[trend], 'atr':av,'rv':rv,'body_atr':body,'closepos':closepos,'highs':h[-8:],'lows':l[-8:], 'range_high':max(b.h for b in prev),'range_low':min(b.l for b in prev),'close':x.c,'t':x.t}

def validate(data,now):
    for tf,a in data.items():
        if len(a)<25:raise ValueError(f'{tf} 資料不足')
        tail=a[-100:]
        if any(y.t-x.t!=TF[tf] for x,y in zip(tail,tail[1:])):raise ValueError(f'{tf} K線有缺口，不產生訊號')
        if now-(a[-1].t+TF[tf])>TF[tf]+180000:raise ValueError(f'{tf} K線資料過期')
        if any(not (b.l>0 and b.l<=min(b.o,b.c)<=max(b.o,b.c)<=b.h and b.v>=0 and all(math.isfinite(z) for z in (b.o,b.h,b.l,b.c,b.v))) for b in tail):raise ValueError('K線數值異常')

def levels(d):
    out=[]
    for tf in ('1W','1D','4H'):
        for key,name in [('highs','確認前高'),('lows','確認前低')]:
            for t,p in d[tf][key]:out.append({'tf':tf,'kind':name,'t':t,'p':p})
    return out

def plan(data,d,side,price,min_r=2.):
    a=data['4H']; x=a[-1]; f=d['4H']; daily=d['1D']; av=f['atr']; eps=av*.35
    s=side; trend=f['trend']; aligned=trend==s and daily['trend']!=-s
    # The last completed candle is evaluated against prior, already visible levels.
    prior=a[:-1]; ph,pl=pivots(prior); pivot_list=pl if s==1 else ph
    candidates=[p for t,p in pivot_list if (x.c-p)*s>=0 and abs(x.c-p)<=4*av]
    ref=(max(candidates) if s==1 else min(candidates)) if candidates else (min(b.l for b in prior[-8:]) if s==1 else max(b.h for b in prior[-8:]))
    br=f['range_high'] if s==1 else f['range_low']
    strong_break=(x.c-br)*s>0 and f['rv']>=1.3 and (x.c-x.o)*s>=.35*av
    rejection=(x.l<=ref+.55*av if s==1 else x.h>=ref-.55*av) and (x.c-ref)*s>0 and (x.c-x.o)*s>.15*av and (f['closepos']>=.6 if s==1 else f['closepos']<=.4)
    if strong_break or not aligned:
        kind='20根4H區間突破'; trigger=br; confirmed=strong_break
        lo,hi=sorted((br-.2*av*s,br+1.1*av*s))
        if confirmed:lo=min(lo,x.c);hi=max(hi,x.c)
        stop=(min(br-1.2*av,x.l-eps) if s==1 else max(br+1.2*av,x.h+eps)) if confirmed else br-s*1.2*av
        reason=f'4H收盤越過前20根區間邊界 {br:,.0f}，相對成交量≥1.30 且同向實體≥0.35 ATR；不符合則等待。'
    else:
        kind='順勢回調／反彈'; trigger=ref; confirmed=rejection
        lo,hi=sorted((ref-.15*av*s,ref+.85*av*s))
        if confirmed:lo=min(lo,x.c);hi=max(hi,x.c)
        stop=(min(ref-av*.8,min(b.l for b in a[-6:])-eps) if s==1 else max(ref+av*.8,max(b.h for b in a[-6:])+eps))
        reason=f'日線不反向、4H結構同向；等待價格測試 {ref:,.0f} 附近並收回，4H同向收盤位置與實體確認。'
    # Use conservative end of entry zone for planning and actual price for current evaluation.
    entry=hi if s==1 else lo; risk=(entry-stop)*s
    if risk<.5*av:stop=entry-s*.5*av;risk=.5*av
    # Daily/4h weekly pivots ahead; earliest significant area, then next distinct level.
    ahead=sorted({q['p'] for q in levels(d) if q['tf'] in ('1D','1W') and (q['p']-entry)*s>0},reverse=s<0)
    distinct=[]
    for p in ahead:
        if not distinct or abs(p-distinct[-1])>=.5*av:distinct.append(p)
    if distinct:
        t1=distinct[0]; source='最近可見的日線／週線確認樞紐（波段目標，非必達）'
    else:t1=entry+s*max(2.5*risk,2*av);source='無可見日／週樞紐；至少2.5R、2 ATR情境投影，非價格預測'
    nearby=sorted({q['p'] for q in levels(d) if q['tf']=='4H' and (q['p']-entry)*s>0},reverse=s<0)
    obstacle=nearby[0] if nearby and (t1-nearby[0])*s>0 else None
    t2=next((p for p in distinct[1:] if (p-t1)*s>=av), t1+s*max(risk,av))
    if s<0:t1=max(0,t1);t2=max(0,t2)
    rr=(t1-entry)*s/risk if risk>0 else 0
    live_risk=(price-stop)*s; live_rr=(t1-price)*s/live_risk if live_risk>0 else None
    within=lo<=price<=hi
    live_valid=live_rr is not None and live_rr>=min_r and (t1-price)*s>0
    if (price-stop)*s<=0 and confirmed: status='此訊號止損邏輯已失效'; active=False
    elif confirmed and within and live_valid and rr>=min_r:status='條件符合｜可評估（非下單指令）';active=True
    elif confirmed and (not within):status='已離開區域｜等待回踩／新結構，不等於錯過';active=False
    elif rr<min_r or (confirmed and not live_valid):status='第一目標空間不足｜等待更有利價格';active=False
    else:status='等待4H條件確認';active=False
    return {'side':s,'kind':kind,'confirmed':confirmed,'active':active,'status':status,'trigger':trigger,'low':lo,'high':hi,'entry':entry,'stop':stop,'t1':t1,'t2':t2,'rr':rr,'live_rr':live_rr,'source':source,'reason':reason,'signal_time':x.t+TF['4H'],'invalidation':f'價格觸及 {stop:,.0f} 即按預設風險退出；4H結構若反向，先重估，不以15m單根K線翻向。','risk_pct':risk/entry*100,'obstacle':obstacle,'obstacle_rr':((obstacle-entry)*s/risk if obstacle is not None else None)}

def analyze(data,price,min_r=2.,now=None,check=True):
    if not math.isfinite(price) or price<=0:raise ValueError('價格異常')
    if check:validate(data,now or int(time.time()*1000))
    d={tf:describe(a) for tf,a in data.items()}; f=d['4H']; daily=d['1D']; w=d['1W']
    p=[plan(data,d,s,price,min_r) for s in (1,-1)]; eligible=sorted([q for q in p if q['active']],key=lambda q:q['live_rr'],reverse=True)
    conclusion=('優先評估'+('多方' if eligible[0]['side']==1 else '空方')+'候選；仍須自主確認') if len(eligible)==1 else ('多空條件衝突，觀望' if len(eligible)>1 else '觀望／等待確認；不強行開倉')
    a=data['4H']; x=a[-1]; span=(x.h-x.l)/f['atr']; rv=f['rv']; body=abs(f['body_atr']);
    if rv>=1.5 and body<.45:
        lesson='努力與結果：成交量偏高但實體偏小，可能是雙方吸收或暫時平衡；不是單獨的反轉訊號。觀察下一根4H能否延續、收盤是否離開區間。'
    elif rv>=1.3 and body>=.7:
        lesson='努力與結果：高成交量與同向較大實體同時出現，當下價格推進較明顯；仍需觀察後續是否延續或迅速收回。'
    elif rv<.8:
        lesson='縮量只代表成交活動較低，不自動等於供給枯竭。若回調幅度有限且結構保持，才支持順勢假設；若跌破結構則另當別論。'
    else:lesson='供需與結構：K線成交量是成交總量，不能單獨識別誰在吸籌或出貨。用已確認前高前低與後續收盤檢驗假設。'
    bull=[];bear=[]
    for tf in ('1W','1D','4H','1H','15m'):
        if tf not in d:continue
        if d[tf]['trend']==1:bull.append(tf+' 確認樞紐高低點抬高')
        elif d[tf]['trend']==-1:bear.append(tf+' 確認樞紐高低點下移')
    if f['body_atr']>0:bull.append(f'最近4H陽線，實體 {body:.2f} ATR，相對量 {rv:.2f}倍')
    elif f['body_atr']<0:bear.append(f'最近4H陰線，實體 {body:.2f} ATR，相對量 {rv:.2f}倍')
    # CVD proxy only when exchange provides taker base volume, not cross-exchange.
    cvd=None
    if all(b.taker is not None for b in a[-20:]):cvd=sum(2*b.taker-b.v for b in a[-20:])
    return {'price':price,'time':now or int(time.time()*1000),'frames':d,'levels':levels(d),'plans':p,'conclusion':conclusion,'bull':bull or ['未觀察到本規則的明確多方證據'],'bear':bear or ['未觀察到本規則的明確空方證據'],'lesson':lesson,'facts':f'最近已收盤4H：O {x.o:,.0f} / H {x.h:,.0f} / L {x.l:,.0f} / C {x.c:,.0f}；成交量 {rv:.2f} 倍（前20根中位數）；振幅 {span:.2f} ATR；ATR14 {f["atr"]:,.0f}。','counter':'多方假設：若4H跌破確認低點且無法收回，需重估。空方假設：若4H突破確認高點且回踩守穩，需重估。日線／週線背景未必同步；15m只作觀察。','question':'先不看建議：你會選哪個4H前高／前低作為假設失效點？若成交量增加但收盤無法推進，你需要哪項後續證據才能決定方向？','cvd':cvd}

def cut(data,ts):
    return {tf:[b for b in a if b.t+TF[tf]<=ts] for tf,a in data.items()}


"""BTC Trade Analyst: native Tk desktop GUI, no browser/server/order API."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys, os, time, math, json, threading, queue, datetime, traceback, re


VERSION='V2.1.0'
APP='BTC Trade Analyst '+VERSION
EXE_NAME='BTCTradeAnalyst-'+VERSION
BG='#0b111b'; PANEL='#131e2e'; FIELD='#0f1724'; LINE='#26354a'; FG='#f0f5fc'; MUT='#9aafc6'; ACC='#86c7fa'; UP='#55dab9'; DOWN='#ff868d'
ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
STORE=ROOT/'Data'
FRAMES=('1W','1D','4H','1H','15m')
LABELS={'1W':'週線','1D':'日線','4H':'4小時','1H':'1小時','15m':'15分鐘'}

def money(x): return '—' if x is None else f'{x:,.2f}'
def ratio(x): return '—' if x is None else f'{x:.2f}R'
def stamp(t): return datetime.datetime.fromtimestamp(t/1000).strftime('%Y-%m-%d %H:%M')
def side(s): return '多方' if s==1 else '空方'
def now_ms(): return int(time.time()*1000)
def fresh_tick(t,now=None):
    now=now_ms() if now is None else now
    return 0<t['price']<float('inf') and -60000<=now-t['ts']<=90000

def load_state(path):
    if not path.exists(): return {'journal':[],'tracked':[],'position':None}
    with path.open(encoding='utf-8') as f: a=json.load(f)
    if not isinstance(a,dict): raise ValueError('日誌格式錯誤')
    return {'journal':a.get('journal',[]),'tracked':a.get('tracked',[]),'position':a.get('position')}

def save_state(path,a):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(a,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8'); tmp.replace(path)


class Market:
    def __init__(self): self.cache={}; self.locks={x:threading.Lock() for x in ('OKX','Binance','Demo')};self.demo=None
    def data(self,ex,history=False):
        key=(ex,history)
        with self.locks[ex]:
            old=self.cache.get(key)
            if old and (ex=='Demo' or time.monotonic()-old[0]<(3600 if history else 55)):return old[1:]
            if ex=='Demo':
                if self.demo is None:self.demo=demo_data()
                data=self.demo; d={}
            else: data=snapshot(ex,history); d={} if history else derivatives(ex)
            self.cache[key]=(time.monotonic(),data,d);return data,d
    def tick(self,ex):
        if ex=='Demo':
            a,_=self.data(ex);return {'price':a['15m'][-1].c,'ts':now_ms(),'change':None}
        t=ticker(ex)
        if not fresh_tick(t):raise RuntimeError('報價異常或過期，請檢查網路／系統時間')
        return t
    def live(self,ex,r):
        a,d=self.data(ex);t=self.tick(ex);report=analyze(a,t['price'],r,now_ms(),check=ex!='Demo');return a,d,t,report

def readonly(parent,wrap='word',height=10):
    box=ttk.Frame(parent); text=tk.Text(box,wrap=wrap,height=height,bg=PANEL,fg=FG,insertbackground=FG,selectbackground='#345a7e',relief='flat',padx=12,pady=10,font=('Microsoft JhengHei UI',11),state='disabled',spacing3=4)
    scroll=ttk.Scrollbar(box,command=text.yview);text.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');text.pack(fill='both',expand=True);return box,text

def settext(w,s):
    if w.get('1.0','end-1c')==s:return
    top=w.yview()[0];w.configure(state='normal');w.delete('1.0','end');w.insert('1.0',s);w.configure(state='disabled');w.yview_moveto(top)

class Chart(tk.Canvas):
    def __init__(self,p):
        super().__init__(p,bg=PANEL,highlightthickness=0,height=300);self.bars=[];self.levels=[];self.count=42;self.offset=0;self.drag=None;self.tf='4H';self.cross=None
        self.bind('<Configure>',lambda e:self.draw());self.bind('<MouseWheel>',self.wheel);self.bind('<Button-4>',lambda e:self.zoom(-1));self.bind('<Button-5>',lambda e:self.zoom(1));self.bind('<ButtonPress-1>',self.press);self.bind('<B1-Motion>',self.move);self.bind('<Motion>',self.motion);self.bind('<Leave>',lambda e:self.delete('cross'));self.bind('<Double-Button-1>',self.reset)
    def reset(self,e=None):self.offset=0;self.count=42;self.draw()
    def set(self,bars,tf,levels=()):
        if tf!=self.tf:self.offset=0;self.count=42
        self.bars=bars;self.tf=tf;self.levels=levels;self.offset=min(self.offset,max(0,len(bars)-20));self.draw()
    def zoom(self,d): self.count=max(20,min(200,self.count+d*10));self.draw()
    def wheel(self,e):self.zoom(-1 if e.delta>0 else 1)
    def press(self,e):self.drag=(e.x,self.offset)
    def move(self,e):
        if self.drag:
            x,off=self.drag; self.offset=max(0,min(max(0,len(self.bars)-20),off+round((e.x-x)/max(2,getattr(self,'step',8)))));self.draw()
    def motion(self,e):
        self.delete('cross')
        if not getattr(self,'visible',[]) or not (12<=e.x<=self.right and 12<=e.y<=self.bottom):return
        idx=max(0,min(len(self.visible)-1,int((e.x-12)/self.step)));b=self.visible[idx];x=12+(idx+.5)*self.step
        self.create_line(x,12,x,self.bottom,fill=MUT,dash=(3,4),tags='cross');self.create_line(12,e.y,self.right,e.y,fill=MUT,dash=(3,4),tags='cross')
        text=f'{stamp(b.t)}  O {b.o:,.0f}  H {b.h:,.0f}  L {b.l:,.0f}  C {b.c:,.0f}  V {b.v:,.1f} {getattr(self.app,"asset","BTC")}'
        size=max(10,min(17,round(self.right/47)))
        self.create_rectangle(12,12,self.right,18+size*2,fill=PANEL,outline=LINE,tags='cross')
        self.create_text(17,15+size,text=text,anchor='w',fill=FG,font=('Segoe UI',-size),tags='cross')
    def draw(self):
        self.delete('all'); self.visible=[];w=self.winfo_width();h=self.winfo_height()
        if w<150 or h<90:return
        if not self.bars:self.create_text(w/2,h/2,text='等待已收盤 K 線資料',fill=MUT);return
        end=len(self.bars)-self.offset; a=self.bars[max(0,end-self.count):end];self.visible=a
        if not a:return
        fs=max(10,min(20,round(w/54)))
        axis=('Segoe UI',-fs)
        right=w-round(fs*6.7); bottom=h-2*fs; pricebottom=12+(bottom-12)*.73; vt=pricebottom+fs*2; points=self.extrema(a) if hasattr(self,'extrema') else []
        live=any(col==len(a) for col,v,d in points)
        values=[v for _,v,_ in points]
        hi=max([b.h for b in a]+values);lo=min([b.l for b in a]+values);pad=max((hi-lo)*.1,hi*.0001,.00001);hi+=pad;lo-=pad
        y=lambda p:12+(hi-p)/(hi-lo)*(pricebottom-12); step=(right-12-(fs*2 if live else 0))/len(a); self.step=step; self.right=right-(fs*2 if live else 0);self.bottom=bottom
        for i in range(6):
            p=lo+(hi-lo)*i/5; yy=y(p);self.create_line(12,yy,right,yy,fill=LINE)
            if abs(yy-y(a[-1].c))>fs*1.6:self.create_text(right+7,yy,text=money(p),anchor='w',fill=MUT,font=axis)
        vmax=max(max(b.v for b in a),1); body=max(2,step*.62)
        for i,b in enumerate(a):
            x=12+(i+.5)*step;c=UP if b.c>=b.o else DOWN
            self.create_line(x,y(b.h),x,y(b.l),fill=c); y1,y2=sorted((y(b.o),y(b.c)));self.create_rectangle(x-body/2,y1,x+body/2,max(y1+1,y2),fill=c,outline='');self.create_rectangle(x-body/2,bottom-(bottom-vt)*b.v/vmax,x+body/2,bottom,fill='#32746e' if c==UP else '#905362',outline='')
        for q in ():
            if q['tf']!=self.tf or not lo<=q['p']<=hi or q['t']<a[0].t or q['t']>a[-1].t:continue
            i=next((i for i,b in enumerate(a) if b.t==q['t']),None)
            if i is not None:
                x=12+(i+.5)*step;yy=y(q['p']);self.create_line(x,yy,right,yy,fill=ACC,dash=(2,4));self.create_oval(x-3,yy-3,x+3,yy+3,fill=ACC,outline='')
        last=a[-1];yy=y(last.c);color=UP if last.c>=last.o else DOWN
        self.create_rectangle(right,yy-fs*.78,w-1,yy+fs*.78,fill=color,outline='')
        self.create_text((right+w)/2,yy,text=money(last.c),font=('Segoe UI',-fs,'bold'),fill=BG)
        if hasattr(self,'paint_personal'):self.paint_personal(a,y,lo,hi,step,right,fs)
        if hasattr(self,'paint_extrema'):
            self.paint_extrema(points,lambda i:12+(i+.5)*step if i<len(a) else right-fs,y,right,2,pricebottom,fs)
        self.create_line(12,pricebottom+3,right,pricebottom+3,fill=LINE)
        self.create_text(12,pricebottom+fs*1.12,text='成交量     '+money(last.v)+' '+getattr(self.app,'asset','BTC'),anchor='w',font=axis,fill=BODY)
        for i in sorted({0,len(a)//2,len(a)-1}):
            self.create_text(12+(i+.5)*step,bottom+fs,text=datetime.datetime.fromtimestamp(a[i].t/1000).strftime('%m/%d %H:%M'),anchor='w' if i==0 else ('e' if i==len(a)-1 else 'center'),fill=MUT,font=axis)


from tkinter import font as tkfont
from functools import partial

RAIL='#0f1724'; TILE='#182639'; GOLD='#f2c678'; WARM='#342c23'
GREEN='#15352f'; PINK='#392630'; ICE='#1c3148'; BODY='#c9d5e5'


class Workspace:
    """One scalable drawing surface with native edit fields, charts and scroll panes."""
    def style(self):
        style=ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('TFrame', background=PANEL)
        style.configure('Vertical.TScrollbar', background=LINE, troughcolor=PANEL,
                        lightcolor=LINE,darkcolor=LINE,bordercolor=PANEL,arrowcolor=MUT,width=12)
        style.map('Vertical.TScrollbar',background=[('active','#436384')])

    def build(self):
        self.page=0
        self.section=None

        self.detail=None
        self.pending=False

        self.fonts={}
        self.shown=set()
        self.hits=[]
        self.c=c=tk.Canvas(self.root,highlightthickness=0,bg=BG)
        c.pack(fill='both',expand=True)
        self.classic_view=True
        self.personal_overlay=False
        self.layers={'markers':True,'history':True,'zones':True}
        self.chart=TradeChart(c,self)
        for key in ('live_text','dashboard_text'):
            box,t=readonly(c,wrap='char')
            t.configure(padx=2,pady=2,bd=0,highlightthickness=0)
            setattr(self,key,t)
        for v in (self.ex,self.auto,self.notify,self.price,self.status,self.summary,self.tf,self.tick_label):
            v.trace_add('write',self.queue_draw)
        c.bind('<Configure>',self.queue_draw)
        c.bind('<Motion>',self.hover)
        c.bind('<Leave>',lambda e:c.delete('hover'))
        c.bind('<Button-1>',self.click)
        self.root.bind('<Escape>',lambda e:self.show_detail(None))
        self.root.bind('<Control-Key-1>',lambda e:self.go(0))
        self.root.bind('<Control-Key-2>',lambda e:self.open_desk(1))
        self.root.bind('<Control-Tab>',lambda e:self.go(0) if self.section is not None else self.open_desk(1))
        self.queue_draw()

    def queue_draw(self,*args):
        if not self.pending and not self.closed:
            self.pending=True
            self.root.after_idle(self.draw)

    def go(self,i):
        if i!=0:return
        self.section=None
        self.page=0
        self.detail=None
        self.c.focus_set()
        self.queue_draw()

    def show_detail(self,item):
        self.detail=item
        self.queue_draw()

    def source(self,name):
        if name!=self.ex.get():
            self.ex.set(name)

            self.detail=None
            self.change()
            self.render_state()

    def frame(self,k):
        self.tf.set(k)
        self.render_chart()

    def hit(self,x,y,w,h,fn):
        self.hits.append((x,y,x+w,y+h,fn))

    def at(self,e):
        for a,b,d,f,fn in reversed(self.hits):
            if a<=e.x/self.sx<=d and b<=e.y/self.sy<=f:return a,b,d,f,fn

    def hover(self,e):
        hit=self.at(e)
        self.c.delete('hover')
        self.c.configure(cursor='hand2' if hit else '')
        if hit:
            a,b,d,f,_=hit
            self.c.create_line((a+8)*self.sx,(f-1)*self.sy,(d-8)*self.sx,(f-1)*self.sy,fill=GOLD,tags='hover')

    def click(self,e):
        if not self.hits:return
        hit=self.at(e)
        self.c.focus_set()
        if hit:
            hit[-1]()
            self.queue_draw()

    def font(self,size,bold=False,latin=False):
        key=(max(10,round(size*self.s)),bold,latin)
        if key not in self.fonts:
            self.fonts[key]=tkfont.Font(family='Segoe UI' if latin else 'Microsoft JhengHei UI',
                                        size=-key[0],weight='bold' if bold else 'normal')
        return self.fonts[key]

    def txt(self,x,y,v,size=17,col=FG,bold=False,w=0,anchor='w'):
        v=str(v)
        f=self.font(size,bold,v.isascii())
        if w:
            while f.measure(v)>w*self.sx and size>12:
                size-=1
                f=self.font(size,bold,v.isascii())
            if f.measure(v)>w*self.sx:
                while v and f.measure(v+'…')>w*self.sx:v=v[:-1]
                v+='…'
        self.c.create_text(round(x*self.sx),round(y*self.sy),text=v,anchor=anchor,font=f,fill=col)

    def box(self,x,y,w,h,fill=PANEL,r=15,edge=LINE):
        a,b=x*self.sx,y*self.sy
        d,f=a+w*self.sx,b+h*self.sy
        t=min(1.78*r*self.s,(f-b)/2,(d-a)/2)
        self.c.create_polygon(a+t,b,d-t,b,d,b,d,b+t,d,f-t,d,f,d-t,f,a+t,f,a,f,a,f-t,a,b+t,a,b,
                              smooth=True,splinesteps=18,fill=fill,outline=edge or '')
    def line(self,x,y,u,v):
        self.c.create_line(x*self.sx,y*self.sy,u*self.sx,v*self.sy,fill=LINE)
    def chip(self,x,y,w,label,fn=None,sel=False,h=39,fg=None,bg=None,sz=16):
        self.box(x,y,w,h,bg or (WARM if sel else TILE),9,None)
        self.txt(x+w/2,y+h/2,label,sz,fg or (GOLD if sel else BODY),True,w-10,'center')
        if fn:self.hit(x,y,w,h,fn)
    def primary(self,x,y,w,label,fn):
        self.chip(x,y,w,label,fn,h=46,fg=BG,bg=GOLD,sz=17)
    def link(self,x,y,w,label,fn,col=GOLD):
        self.txt(x,y,label,16,col,True,w-26)
        self.txt(x+w,y,'→',21,col,False,0,'e')
        self.hit(x-4,y-17,w+9,34,fn)
    def switch(self,x,y,var,fn=None):
        on=var.get()
        self.box(x,y,41,23,UP if on else LINE,12,None)
        self.box(x+(21 if on else 3),y+3,17,17,RAIL if on else BODY,9,None)
        def toggle():
            var.set(not var.get())
            if fn:fn()
        self.hit(x-5,y-6,51,35,toggle)

    def metric(self,x,y,k,val,w=150,col=FG,sz=22):
        self.txt(x,y,k,15,MUT,w=w)
        self.txt(x,y+33,val,sz,col,True,w)
    def place(self,widget,x,y,w,h):
        a,b=round(x*self.sx),round(y*self.sy)
        widget.place(x=a,y=b,width=round((x+w)*self.sx)-a,height=round((y+h)*self.sy)-b)
        self.visible.add(widget)
    def pane(self,t,x,y,w,h,sz=17):
        t.configure(font=self.font(sz),spacing3=max(3,round(5*self.s)))
        self.place(t.master,x,y,w,h)
    def edit(self,t,x,y,w,h):
        target=t
        self.box(x,y,w,h,RAIL,9,'#38506a')
        target.configure(font=self.font(18))
        self.place(target,x+12,y+9,w-24,h-18)
        self.hit(x,y,w,h,target.focus_set)
    def draw(self):
        self.pending=False
        if self.closed or self.c.winfo_width()<300:return
        self.sx=self.c.winfo_width()/1440
        self.sy=self.c.winfo_height()/900
        self.s=min(self.sx,self.sy)
        if len(self.fonts)>150:self.fonts.clear()
        self.c.delete('all')
        self.hits=[]
        self.visible=set()
        self.header()
        if self.section is not None:
            if self.section==1:
                self.desk.portfolio.draw()
            elif self.section==7:self.desk.portfolio.analytics()
            else:
                self.txt(37,120,self.desk.names[self.section],26,FG,True)
                self.chip(1240,99,165,'返回看盤',partial(self.go,0),h=41,fg=ACC)
                self.box(34,162,1371,667)
                self.place(self.desk,44,171,1351,648)
        elif self.detail:
            name,t=self.detail
            self.box(34,203,1371,620)
            self.txt(61,246,name,23,FG,True)
            self.chip(1260,222,120,'返回   Esc',partial(self.show_detail,None),True)
            if name=='機器人診斷':self.chip(1035,222,205,'檢查最近 30 天訊號',self.history_diagnostics,h=39)
            self.pane(t,60,282,1319,517,18)
        else:
            self.home()
        for obj in self.shown-self.visible:obj.place_forget()
        self.shown=self.visible

    def popup_choices(self, x, choices, y=64):
        if getattr(self,'current_popup',None) is not None:
            self.current_popup.destroy()
        popup=tk.Menu(self.root,tearoff=False,bg=PANEL,fg=FG,activebackground=WARM,
                      activeforeground=GOLD,relief='flat',bd=1,font=('Microsoft JhengHei UI',11))
        self.current_popup=popup
        for item in choices:
            if item is None:
                popup.add_separator()
            else:
                title,action=item
                popup.add_command(label=title,command=action)
        try:
            popup.tk_popup(self.c.winfo_rootx()+round(x*self.sx),
                           self.c.winfo_rooty()+round(y*self.sy))
        finally:
            popup.grab_release()


    def source_menu(self):
        self.popup_choices(1231,[(name,partial(self.source,name)) for name in ('OKX','Binance','Demo')])

    def header(self):
        self.box(0,0,1440,77,RAIL,0,None)
        self.line(0,77,1440,77)
        self.box(32,18,41,41,GOLD,11,None)
        for i,(top,body,ht) in enumerate([(35,41,8),(24,29,12),(29,34,10)]):
            x=43+i*10
            self.box(x-1,top,2,body-top+ht+6,BG,1,None)
            self.box(x-3,body,6,ht,BG,1,None)
        self.txt(85,39,'BTC Trade Analyst',21,FG,True,193)
        self.hit(29,12,241,52,partial(self.go,0))
        normal=self.section is None
        self.chip(307,17,139,'即時看盤',partial(self.go,0),normal,43,sz=17)
        self.chip(460,17,139,'我的交易',partial(self.open_desk,1),self.section in (1,7),43,sz=17)
        self.chip(613,17,112,'設定',partial(self.open_desk,5),self.section==5,43,sz=17)
        if normal and not self.detail:
            self.chip(908,18,137,'一般看盤',partial(self.mode,True),self.classic_view,h=41)
            self.chip(1049,18,151,'機器人 K 線',partial(self.mode,False),not self.classic_view,h=41)
        self.chip(1224,19,180,'行情  '+self.ex.get()+'  ▾',self.source_menu,h=39,fg=GOLD,sz=16)
        if not normal:
            self.txt(988,39,'BTC/USDT',16,MUT,True)
            self.txt(1203,39,self.price.get(),20,UP,True,125,'e')
            self.line(34,846,1405,846)
            self.txt(37,874,'本機儲存    /    '+self.desk.names[self.section],15,ACC,True)
            self.txt(1401,874,APP,15,MUT,True,350,'e')
            return

        self.txt(35,111,'BTC / USDT',23,FG,True,144)
        self.chip(186,96,76,'永續',h=29,fg=ACC,bg=ICE,sz=15)
        self.txt(33,157,self.price.get().lstrip('$'),41,FG,True,260)
        for i,k in enumerate(FRAMES):
            x=323+i*145
            self.line(x-17,104,x-17,170)
            self.txt(x,118,LABELS[k],16,MUT)
            v=(self.report or {}).get('frames',{}).get(k)
            if not v:label,col='—',MUT
            else:label,col=v['label'],{1:UP,-1:DOWN,0:BODY}.get(v['trend'],BODY)
            self.txt(x,154,label,19,col,True,123)
        self.line(1034,104,1034,170)
        self.switch(1065,106,self.auto,self.toggle)
        self.txt(1117,117,'自動更新',16,BODY,True)
        self.hit(1113,99,96,37,lambda:(self.auto.set(not self.auto.get()),self.toggle()))
        self.chip(1266,97,137,'立即更新',self.refresh)
        demo=self.ex.get()=='Demo'
        msg=self.tick_label.get()
        if self.tick:
            t=self.tick
            msg=('合成行情' if demo else self.ex.get())+'   '+datetime.datetime.fromtimestamp(t['ts']/1000).strftime('%m/%d  %H:%M:%S')
            if t['change'] is not None:msg+='   24h %+.2f%%'%t['change']
        self.txt(1065,158,msg,16,GOLD if demo else BODY,True,337)
        self.line(34,846,1405,846)
        self.box(37,870,8,8,GOLD if demo else UP if self.report else DOWN,4,None)
        self.txt(56,874,(getattr(self,'clean_note','') or self.status.get()),15,GOLD if demo or not self.report else BODY,True,590)
        self.txt(674,874,'報價 5 秒   ·   K 線檢查 60 秒   ·   4H 收盤確認',15,MUT,w=380)
        self.txt(1403,874,'研究與教學用途    /    僅模擬交易      '+VERSION,15,MUT,w=330,anchor='e')

    def mode(self,classic):
        if self.classic_view!=classic:self.toggle_classic()

    def graph(self):
        w=900
        self.box(34,203,w,620)
        for i,k in enumerate(FRAMES):
            self.chip(57+83*i,222,77,LABELS[k],partial(self.frame,k),self.tf.get()==k,
                      bg=WARM if k==self.tf.get() else PANEL)
        self.chip(472,222,113,'我的持倉',self.toggle_personal,self.personal_overlay,h=39,sz=15)
        self.chip(598,222,154,self.chart.range_label(),self.chart.switch_range,h=39,bg=ICE,fg=ACC,sz=15)
        self.chip(765,222,142,'詢問 AI',partial(self.open_desk,2),h=39,fg=GOLD,sz=16)
        self.line(58,276,w+11,276)
        b=self.chart.bars[-1-self.chart.offset] if self.chart.bars else None
        for i,k in enumerate('ohlc'):
            x=58+i*(w-44)/4
            self.txt(x,303,'開高低收'[i],15,MUT)
            self.txt(x+30,303,money(getattr(b,k)) if b else '—',17,
                     (UP if b.c>=b.o else DOWN) if b and i==3 else BODY,True,136)
        self.place(self.chart,47,320,w-26,489)

    def toggle_personal(self):
        self.personal_overlay=not self.personal_overlay
        self.chart.draw()
        self.queue_draw()

    def draft(self,index):
        if not self.report:return
        if self.desk is None:self.desk=Desk(self)
        self.desk.clone(index)

    def home(self):
        self.graph()
        x=951
        self.box(x,203,454,151)
        self.txt(x+21,231,'4H 市場方向',16,MUT,True)
        self.link(1273,231,110,'行情摘要',self.summary_view)
        r=self.report
        self.txt(x+21,274,self.summary.get().split('；')[0],22,GOLD,True,410)
        if r:
            f=r['frames']['4H']
            note='4H '+f['label']+'    成交量為近期中位數的 %.2f 倍'%f['rv']
        else:note=self.status.get()
        self.txt(x+21,321,note,16,BODY,w=410)
        for i in range(2):
            y=369+i*234
            col=DOWN if i else UP
            self.box(x,y,454,220)
            self.chip(x+20,y+15,73,('做多','做空')[i],h=32,fg=col,bg=PINK if i else GREEN)
            if not r:
                self.txt(x+21,y+103,'等待有效行情',17,MUT)
                continue
            p=r['plans'][i]
            self.txt(x+107,y+31,p['status'].split('｜')[0],16,GOLD,True,322)
            self.txt(x+21,y+78,'進場區間',15,MUT)
            self.txt(x+429,y+78,money(p['low'])+' – '+money(p['high']),20,FG,True,328,'e')
            self.line(x+20,y+103,x+431,y+103)
            for j,(key,title) in enumerate((('stop','止損'),('t1','止盈 1'),('t2','止盈 2'))):
                self.metric(x+21+141*j,y+123,title,money(p[key]),130,DOWN if j==0 else FG,18)
            self.txt(x+21,y+194,'盈虧比  '+ratio(p['rr']),15,MUT,True,202)
            self.link(x+300,y+194,130,'帶入計畫',partial(self.draft,i))


def quote_title(ex,t,auto,err=False):
    suffix=' ｜ BTC 交易教練 '+VERSION+' · '+ex
    if not auto:return 'BTC  ·  自動更新已暫停'+suffix
    if ex=='Demo':return 'BTC 模擬行情  '+(money(t['price']) if t else '—')+suffix
    if not t or not fresh_tick(t) or now_ms()-t['ts']>30000:
        return ('BTC  ·  行情中斷' if t or err else 'BTC  ·  等待報價')+suffix
    delta=t.get('change')
    trend='24h —'
    if delta is not None and math.isfinite(delta):
        trend=('▲' if delta>0 else '▼' if delta<0 else '◆')+f' 24h {delta:+.2f}%'
    return 'BTC '+money(t['price'])+'  '+trend+suffix

class App(Workspace):
    def __init__(self,root,initial='OKX',store=None):
        self.root=root; self.store=store or STORE/'state.json';self.market=Market();self.pool=ThreadPoolExecutor(max_workers=4);self.events=queue.Queue();self.busy=set();self.gen=0;self.closed=False;self.data=None;self.report=None;self.tick=None;self.deriv={};self.last_alert=None;self.live_error=None
        try:self.state=load_state(self.store)
        except Exception as ex:self.state={'journal':[],'tracked':[],'position':None};self.store=self.store.with_name('recovery-'+str(int(time.time()))+'.json');root.after(100,lambda:messagebox.showwarning('儲存檔讀取失敗','原檔保留；本次改用 recovery 檔。'))
        root.title('BTC  ·  等待報價 ｜ BTC 交易教練 '+VERSION);root.geometry('%dx%d'%(min(1440,root.winfo_screenwidth()-50),min(900,root.winfo_screenheight()-105)));root.minsize(940,640);root.configure(bg=BG)
        try:root.iconbitmap(str(ROOT/'icon.ico'))
        except tk.TclError:pass
        self.style();self.ex=tk.StringVar(value=initial);self.tf=tk.StringVar(value='4H');self.minr=tk.StringVar(value='2.0');self.auto=tk.BooleanVar(value=True);self.notify=tk.BooleanVar(value=False);self.price=tk.StringVar(value='—');self.status=tk.StringVar(value='等待資料');self.summary=tk.StringVar(value='尚未分析');self.trends=tk.StringVar(value='—');self.tick_label=tk.StringVar(value='尚未取得報價')
        self.build();root.protocol('WM_DELETE_WINDOW',self.close);root.after(200,self.poll);root.after(100,self.refresh);root.after(5000,self.tick_loop);root.after(60000,self.analysis_loop);root.after(1000,self.age_loop)
    def rvalue(self):
        v=float(self.minr.get());
        if not math.isfinite(v) or not 1<=v<=5:raise ValueError('最低盈虧比須介於1–5')
        return v
    def submit(self,key,fn,callback):
        g=self.gen;ident=(g,key)
        if ident in self.busy or self.closed:return False
        self.busy.add(ident);f=self.pool.submit(fn)
        def done(f):
            try:self.events.put((ident,callback,f.result(),None))
            except Exception as e:self.events.put((ident,callback,None,e))
        f.add_done_callback(done);return True
    def poll(self):
        while True:
            try:ident,cb,result,error=self.events.get_nowait()
            except queue.Empty:break
            self.busy.discard(ident)
            if ident[0]!=self.gen:continue
            try:cb(result,error)
            except Exception as e:self.status.set('介面錯誤：'+str(e));traceback.print_exc()
        if not self.closed:self.root.after(200,self.poll)
    def change(self,e=None):
        self.chart.source_id=None
        self.gen+=1
        self.data=self.report=self.tick=None
        self.deriv={}
        self.live_error=self.last_alert=None
        self.price.set('—')
        self.tick_label.set('等待新交易所報價')
        self.refresh_title()
        self.chart.set([],self.tf.get())
        self.invalidate('等待新來源資料')
        self.refresh()
    def invalidate(self,msg):
        self.queue_draw()
        self.summary.set(msg)
        self.report=None
        settext(self.live_text,msg)
    def refresh(self):
        try:r=self.rvalue()
        except Exception as e:messagebox.showerror('設定',str(e));return
        ex=self.ex.get();self.status.set('正在取得 '+ex+' 已收盤K線…');self.submit('analysis',lambda:self.market.live(ex,r),self.on_analysis)
    def toggle(self):
        self.refresh_title()
        if self.auto.get():self.refresh()
        else:self.status.set('已暫停自動更新；報價過期時停止顯示即時候選')
    def tick_loop(self):
        if self.auto.get() and ('analysis' not in {k for g,k in self.busy if g==self.gen} or self.data is not None):
            ex=self.ex.get();self.submit('tick',lambda:self.market.tick(ex),self.on_tick)
        if not self.closed:self.root.after(5000,self.tick_loop)
    def analysis_loop(self):
        if self.auto.get():self.refresh()
        if not self.closed:self.root.after(60000,self.analysis_loop)
    def refresh_title(self):
        if self.closed:return
        line=quote_title(self.ex.get(),self.tick,self.auto.get(),self.live_error or self.tick_label.get() in ('報價過期','報價失敗'))
        if line!=getattr(self,'_last_title',None):
            self.root.title(line)
            self._last_title=line
    def age_loop(self):
        self.refresh_title()
        if self.tick and self.ex.get()!='Demo' and not fresh_tick(self.tick):
            self.tick=None;self.price.set('—');self.tick_label.set('報價過期');self.status.set('報價過期，不顯示有效計畫');self.invalidate('即時報價過期');self.render_state()
        if not self.closed:self.root.after(1000,self.age_loop)
    def on_tick(self,t,err):
        if err:
            self.tick=None;self.live_error=str(err);self.price.set('—');self.tick_label.set('報價失敗');self.refresh_title();self.status.set('報價失敗：'+str(err));self.invalidate('報價失敗，不顯示有效交易計畫');self.render_state();return
        if self.tick and self.tick['ts']>t['ts']:return
        self.tick=t;self.show_tick();self.render_state()
        # Reuse cached closed candles to re-evaluate price; never use an unfinished candle as confirmation.
        if self.data is not None and self.live_error is None:
            try:self.report=analyze(self.data,t['price'],self.rvalue(),now_ms(),check=self.ex.get()!='Demo');self.render_report()
            except Exception as e:self.invalidate('資料不可用：'+str(e))
    def show_tick(self):
        self.refresh_title()
        t=self.tick;self.price.set('$'+money(t['price']));change='' if t['change'] is None else f" | 24h {t['change']:+.2f}%";self.tick_label.set(('離線合成資料｜' if self.ex.get()=='Demo' else '報價 '+stamp(t['ts'])+'｜')+self.ex.get()+change)
    def on_analysis(self,res,err):
        if err:self.data=None;self.live_error=str(err);self.status.set('分析失敗：'+str(err));self.invalidate('K線不可用，不產生交易計畫。'+str(err));return
        self.data,self.deriv,t,self.report=res;self.live_error=None
        if self.tick and self.tick['ts']>t['ts']:self.report=analyze(self.data,self.tick['price'],self.rvalue(),now_ms(),check=self.ex.get()!='Demo')
        else:self.tick=t
        if self.ex.get()!='Demo' and not fresh_tick(self.tick):self.invalidate('報價過期');return
        self.chart.update_minutes(True)
        self.show_tick();self.status.set(('離線示範（非真實行情）' if self.ex.get()=='Demo' else '公開行情連線成功')+'｜分析 '+stamp(now_ms()));self.render_chart();self.render_report();self.render_state()
    def render_chart(self):
        if self.data:self.chart.set(self.data[self.tf.get()],self.tf.get(),[] if not self.report else self.report['levels'])
    def render_report(self):
        self.queue_draw()
        r=self.report
        if not r:return
        self.summary.set(r['conclusion'])
        eligible=[p for p in r['plans'] if p['active']]
        if self.notify.get() and self.ex.get()!='Demo' and len(eligible)==1:
            p=eligible[0]
            key=(self.ex.get(),p['signal_time'],p['side'])
            if key!=self.last_alert:self.last_alert=key;self.root.bell()

    def summary_view(self):
        r=self.report
        if not r:return self.read_dashboard('行情摘要',self.status.get())
        lines=[self.ex.get()+' · '+stamp(r['time'])+'   BTC / USDT   '+money(r['price']),
               r['conclusion'],'',r['facts'],'']
        for p in r['plans']:
            lines.extend([side(p['side'])+'  ·  '+p['kind']+'    '+p['status'],
                          '進場 '+money(p['low'])+' – '+money(p['high'])+'     止損 '+money(p['stop'])+
                          '     止盈 '+money(p['t1'])+' / '+money(p['t2']),p['reason'],'失效條件  '+p['invalidation'],''])
        self.read_dashboard('行情摘要','\n'.join(lines))

    def render_state(self):
        self.queue_draw()

    def close(self):self.closed=True;self.pool.shutdown(wait=False,cancel_futures=True);self.root.destroy()



# V1.3 – closed-candle model, BTC paper execution and append-only accounting.
import sqlite3
import copy
import ctypes
import uuid
import zlib
import struct
from bisect import bisect_right
from collections import defaultdict
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler

DAY = TF['1D']
DEFAULTS = dict(risk=2., leverage=3., fee=5., slip=3., minimum=2., enabled=True, model='gpt-6.2-astra')
CONFIG_LABELS = {'risk':'每筆風險 %','leverage':'槓桿上限','fee':'單邊手續費（基點）','slip':'單邊滑價（基點）','minimum':'最低淨盈虧比 R'}
BOUNDS = {'risk':(.1,5), 'leverage':(1,5), 'fee':(0,100), 'slip':(0,100), 'minimum':(1,5)}

def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',',':'))

def finite(value, low=0., high=1e10):
    n=float(str(value).replace(',','').strip())
    if not math.isfinite(n) or not low<=n<=high:
        raise ValueError(f'請輸入 {low:g} 到 {high:g} 間的數值')
    return n

def change_in_oi(previous, current):
    if previous and current and previous>0:
        return 100*(current/previous-1)
    return None

def structure(data, report, deriv):
    """Prior pivots exclude the signal candle. Labels describe evidence only."""
    frames=report['frames']
    f=frames['4H']
    bars=data['4H']
    b=bars[-1]
    av=f['atr']
    hi,lo=f['range_high'],f['range_low']
    events=[]
    swing=0
    for sign,edge,extreme,label in ((1,lo,b.l,'Spring／掃低收回'),(-1,hi,b.h,'UTAD／掃高收回')):
        if (extreme-edge)*sign<0 and (b.c-edge)*sign>0:
            events.append(label+'候選')
            if (b.c-b.o)*sign>.25*av and (f['closepos']-.5)*sign>.15 and f['rv']>=1.1:
                swing=sign
    prior=describe(bars[:-1]) if len(bars)>25 else f
    for sign,key,level in [(1,'highs',hi),(-1,'lows',lo)]:
        piv=prior[key]
        name='上方' if sign==1 else '下方'
        if piv and (b.c-piv[-1][1])*sign>0 and (bars[-2].c-piv[-1][1])*sign<=0:
            events.append(name+('結構轉向 CHoCH' if prior['trend']==-sign else '結構突破 BOS'))
        if len(piv)>=2 and abs(piv[-1][1]-piv[-2][1])<=av*.16:
            events.append(name+'等高／等低流動性區 '+money(piv[-1][1]))
        if (b.c-level)*sign>0:
            events.append(name+'突破，原邊界 '+money(level)+' 轉為回測位')
        if (b.c-level)*sign>0 and f['rv']<1:
            events.append(name+'越界縮量，留意假突破')
    for key,title in [('highs','壓力'),('lows','支撐')]:
        pts=prior[key]
        if pts:
            at,px=pts[-1]
            age=(b.t-at)//TF['4H']
            touches=sum(x.l<=px<=x.h for x in bars[-min(age,50):]) if age else 0
            events.append('%s %s，%d 根前形成，近段觸及 %d 根%s'%(title,money(px),age,touches,'，反覆測試或過久，降低參考權重' if age>40 or touches>=4 else ''))
    speed=av/max(atr(bars,24),1e-9)
    mode=('波動擴張' if speed>1.15 else '波動收縮' if speed<.85 else '一般波動')
    regime='趨勢' if f['trend'] and f['trend']==frames['1D']['trend'] else '區間／週期分歧'
    if f['rv']>1.5 and abs(f['body_atr'])<.45:
        events.append('放量但實體偏小，觀察吸收或分配，等待後續確認')
    if f['rv']<.8 and (b.c-b.o)*frames['1D']['trend']<0:
        events.append('日線逆向縮量回調')
    if b.h>max(x.h for x in bars[-7:-1]) and b.v<median(x.v for x in bars[-7:-1]):
        events.append('局部新高但量能下降')
    if b.l<min(x.l for x in bars[-7:-1]) and b.v<median(x.v for x in bars[-7:-1]):
        events.append('局部新低但量能下降')
    oi=deriv.get('oi_change')
    if oi is not None:
        events.append('OI 較前次快照 %+.3f%%，僅反映未平倉量變化'%oi)
    prior_lo=prior['lows'][-1][1] if prior['lows'] else lo
    prior_hi=prior['highs'][-1][1] if prior['highs'] else hi
    if not f['trend'] and hi>lo:
        location=(b.c-lo)/(hi-lo)
        if location<.35 and b.l<=prior_lo and b.c>prior_lo and f['rv']>=1.25:
            events.append('區間低位放量承接，吸籌候選，待突破上緣確認')
        if location>.65 and b.h>=prior_hi and b.c<prior_hi and f['rv']>=1.25:
            events.append('區間高位放量受阻，派發候選，待跌破下緣確認')
    for sign in (1,-1):
        for i in range(len(bars)-2,max(1,len(bars)-22),-1):
            left,imp,right=bars[i-2:i+1]
            lower,upper=(left.h,right.l) if sign==1 else (right.h,left.l)
            if upper-lower<.12*av or (imp.c-imp.o)*sign<.6*av:continue
            if any((x.l<=lower if sign==1 else x.h>=upper) for x in bars[i+1:]):continue
            events.append(side(sign)+'未完全回補 FVG '+money(lower)+' – '+money(upper))
            origin=next((x for x in reversed(bars[max(0,i-6):i-1]) if (x.c-x.o)*sign<0),None)
            if origin:events.append(side(sign)+'推動前反向 K 線區（OB 候選） '+money(origin.l)+' – '+money(origin.h))
            break
    return regime,mode,events,swing

def edge_cost(entry,stop,target,sign,cfg):
    fee=cfg['fee']/10000
    slip=cfg['slip']/10000
    fill=entry*(1+sign*slip)
    out=stop*(1-sign*slip)
    win=target*(1-sign*slip)
    risk=(fill-out)*sign+fee*(fill+out)
    reward=(win-fill)*sign-fee*(fill+win)
    return fill,risk,reward/risk if risk>0 else -1

def evaluate(data, report, deriv, cfg, terrain=None):
    frames=report['frames']
    f=frames['4H']
    av=f['atr']
    px=report['price']
    regime,mode,events,sweep=terrain or structure(data,report,deriv)
    choices=[]
    for original in report['plans']:
        p=original.copy()
        s=p['side']
        if sweep==s and not p['confirmed']:
            b=data['4H'][-1]
            edge=f['range_low'] if s==1 else f['range_high']
            stop=(b.l if s==1 else b.h)-s*.35*av
            zone=sorted((edge,edge+s*.65*av))
            target=f['range_high'] if s==1 else f['range_low']
            p.update(kind='掃低收回' if s==1 else '掃高收回',trigger=edge,low=zone[0],high=zone[1],
                     stop=stop,t1=target,t2=target+s*av,confirmed=True,
                     reason='4H 刺穿區間再收回，量比至少 1.1，收盤位於反轉側，等回測守住。',
                     source='第一目標為區間對側，第二目標延伸 1 ATR',
                     invalidation='掃單極值外 0.35 ATR 止損，收盤反向重估')
        b=data['4H'][-1]
        hourly=frames['1H'];micro=frames['15m']
        edge=f['range_low'] if s==1 else f['range_high']
        opposite=f['range_high'] if s==1 else f['range_low']
        wick=b.l if s==1 else b.h
        # Range rejection, restricted to the boundary and confirmed by closed lower frames.
        if (not p['confirmed'] and not sweep and not f['trend'] and mode!='波動擴張'
            and 0<=(b.c-edge)*s<=.75*av and abs(wick-edge)<=.25*av
            and (b.c-b.o)*s>.15*av and f['rv']>=1.05 and (f['closepos']-.5)*s>.15
            and hourly['body_atr']*s>0 and micro['body_atr']*s>=0 and (opposite-edge)*s>3*av):
            lo,hi=sorted((edge,edge+s*.6*av))
            p.update(kind='區間邊緣反轉',confirmed=True,trigger=edge,low=lo,high=hi,
                stop=(min(edge,wick) if s==1 else max(edge,wick))-s*.5*av,
                t1=(edge+opposite)/2,t2=opposite,obstacle=None,
                reason='4H 邊界放量收回，1H 與 15 分收盤同向，等邊緣回測。',
                source='區間中點減倉，對側邊界為第二目標',invalidation='穿越邊界極值外 0.5 ATR')
        blockers=[]
        if p['confirmed'] and mode=='波動擴張' and hourly['body_atr']*s<0 and micro['body_atr']*s<0:
            blockers.append('波動擴張且短週期同步反向')
        if p['confirmed'] and '突破' in p['kind'] and hourly['close']*s<p['trigger']*s and micro['close']*s<p['trigger']*s:
            blockers.append('突破後兩個短週期均收回原區間')
        if p.get('obstacle') and (p['obstacle']-px)*s>0 and abs(p['obstacle']-px)<.3*av and not p['kind'].startswith('掃'):
            blockers.append('4H 障礙過近，等突破確認')
        if mode=='波動擴張' and (px-p['trigger'])*s>.7*av:
            blockers.append('波動放大，等待回測關鍵位')
        if deriv.get('oi_change') is not None and deriv['oi_change']<-.5 and '突破' in p['kind'] and f['rv']<1.6:
            blockers.append('突破伴隨 OI 回落，等待成交量確認')
        if not p['confirmed']:blockers.append('等待 4H 量價確認')
        if frames['1W']['trend']==frames['1D']['trend']==-s: blockers.append('週、日同向反對')
        if frames['1H']['trend']==-s and frames['15m']['body_atr']*s<0:
            blockers.append('1H 與 15 分均逆向')
        if frames['1H']['body_atr']*s<-.8: blockers.append('1H 反向衝擊')
        if sweep==-s: blockers.append('反向掃單收回')
        if (px-p['trigger'])*s<0: blockers.append('尚未站回觸發位')
        if not p['low']<=px<=p['high']: blockers.append('等回測進場區')
        if (px-p['trigger'])*s>av: blockers.append('離關鍵位超過 1 ATR，等回踩')
        if min(p['stop'],p['t1'],p['t2'])<=0 or (px-p['stop'])*s<av*.35 or (p['t2']-p['t1'])*s<=0:
            blockers.append('結構風險或目標失效')
        fill,risk,rr=edge_cost(px,p['stop'],p['t1'],s,cfg)
        if rr<cfg['minimum']: blockers.append('計入費用與滑價後未達 %.2fR'%cfg['minimum'])
        if abs(deriv.get('funding',0))>=.0005 and deriv['funding']*s>0 and f['rv']<1.5:
            blockers.append('同側資金費率偏高且量能不足')
        if report.get('cvd') is not None and report['cvd']*s<0 and f['rv']<1 and frames['1H']['trend']!=s:
            blockers.append('量差背離，等 1H 結構確認')
        p.update(fill=fill,unit_risk=risk,net_rr=rr,blocks=blockers,
                 token=str(p['signal_time'])+'/'+str(s),regime=regime)
        choices.append(p)
    valid=[p for p in choices if not p['blocks']]
    pick=valid[0] if len(valid)==1 else None
    return dict(regime=regime,mode=mode,events=events,plans=choices,pick=pick,
                action='可模擬開'+side(pick['side'])[0] if pick else '觀望' if not valid else '多空衝突，觀望')

def rationale(r,view):
    f=r['frames']['4H']
    major=1 if r['frames']['1D']['trend']+f['trend']>0 else -1 if r['frames']['1D']['trend']+f['trend']<0 else 0
    lines=[view['action']+'   ·   '+view['regime']+'   /   '+view['mode'],r['facts'],*view['events'],
           '多方證據　'+'、'.join(r['bull']),'空方證據　'+'、'.join(r['bear']),
           '反方檢查　'+r['counter'],r['lesson']]
    if not major:lines.append('主要劇本　區間 %s – %s 內整理，等待單側確認。'%(money(f['range_low']),money(f['range_high'])))
    for p in sorted(view['plans'],key=lambda x:x['side']!=major):
        title=('主要劇本' if p['side']==major else '替代劇本')+'  ·  '+side(p['side'])+'  '+p['kind']
        lines.extend(['',title,'觸發 '+money(p['trigger'])+'　進場 '+money(p['low'])+' – '+money(p['high']),
                      '止損 '+money(p['stop'])+'　止盈 '+money(p['t1'])+' / '+money(p['t2'])+'　現價淨比 '+ratio(p['net_rr']),
                      p['reason'],p['source'],'失效　'+p['invalidation'],'／'.join(p['blocks']) or '已通過條件'])
    lines.append('\n下次評估　觸及區間或風險邊界、15 分／1H／4H 收盤。')
    return '\n'.join(lines)

def brief(ex,data,r,deriv,pos=None):
    lines=['BTC/USDT 永續合約 · '+ex+(' 合成行情' if ex=='Demo' else ''),
           '台北時間 '+datetime.datetime.fromtimestamp(r['time']/1000,timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')+
           '　最新成交 '+money(r['price']),'已收盤資料，每週期附最近 6 根開高低收及成交量 BTC，從舊到新。']
    for k in FRAMES:
        f=r['frames'][k]
        lines.append('%s %s · 20 根區間 %s–%s · ATR %s · 量比 %.2f'%(k,f['label'],money(f['range_low']),money(f['range_high']),money(f['atr']),f['rv']))
        for b in data[k][-6:]:
            lines.append(' '.join('%.2f'%x for x in (b.o,b.h,b.l,b.c,b.v)))
    lines.extend(['OI BTC '+money(deriv.get('oi_btc'))+'　費率 '+('%.5f%%'%(100*deriv['funding']) if 'funding' in deriv else '缺資料')+
                  '　4H 近 20 根主動量差估計 '+money(r.get('cvd'))])
    if pos:
        lines.append('模擬持倉 '+side(pos['s'])+'　進場 '+money(pos['entry'])+'　剩餘 %.7f BTC'%pos['left']+
                     '　現止損 '+money(pos['stop'])+'　止盈 '+money(pos['t1'])+' / '+money(pos['t2']))
    else:lines.append('模擬帳戶空倉')
    lines.append('請以繁體中文分析行情。預計持有 3–10 天，可延伸至 30 天。推演主要與替代劇本、多空機會、確認與反證、進場區、止損和兩階段止盈，說明追價和等待回踩的差別。缺資料時指出限制。')
    return '\n'.join(lines)

def new_book():
    return {'cash':1000.,'position':None,'used':[], 'last':0,'source':'','block_until':0}

def enter(book,p,ts,ex,cfg,context):
    if book['position'] or p['token'] in book['used'] or ts<book['block_until'] or book['cash']<=0:return
    s=p['side']
    qty=min(book['cash']*cfg['risk']/100/p['unit_risk'],book['cash']*cfg['leverage']/p['fill'])
    qty=math.floor(qty*1e7)/1e7
    if qty<=0:return
    fee=p['fill']*qty*cfg['fee']/10000
    book['cash']-=fee
    book['used']=(book['used']+[p['token']])[-100:]
    book['source']=ex
    book['last']=ts
    book['position']=dict(id=uuid.uuid4().hex,opened=ts,ex=ex,entry=p['fill'],s=s,qty=qty,left=qty,
        stop=p['stop'],initial=p['stop'],t1=p['t1'],t2=p['t2'],kind=p['kind'],regime=p['regime'],
        net=-fee,fees=fee,funding=0.,paid=[],half=False,cfg=cfg.copy(),context=context,plan=p,
        events=[[ts,'開倉 '+side(s),p['fill'],qty,-fee]],gaps=[],funding_note='資金費待核對')

def settle(book,ts,price,reason,partial_exit=False):
    p=book['position']
    cfg=p['cfg']
    qty=p['qty']/2 if partial_exit else p['left']
    fill=price*(1-p['s']*cfg['slip']/10000)
    fee=qty*fill*cfg['fee']/10000
    delta=(fill-p['entry'])*p['s']*qty-fee
    p['fees']+=fee
    p['net']+=delta
    p['left']-=qty
    book['cash']+=delta
    p['events'].append([ts,reason,fill,qty,delta])
    if partial_exit:
        p['half']=True
        p['stop']=p['entry']
        p['events'].append([ts,'止損移至進場價',p['stop'],0,0])
        return
    p.update(closed=ts,exit=fill,reason=reason)
    book['position']=None
    book['block_until']=(ts//TF['4H']+1)*TF['4H']
    return p

def pay_funding(book,ts,records,mark):
    p=book['position']
    for when,rate,index in sorted(records):
        if p['opened']<when<=ts and when not in p['paid']:
            amount=-p['s']*p['left']*(index or mark)*rate
            p['paid'].append(when)
            p['funding']+=amount
            p['net']+=amount
            book['cash']+=amount
            p['events'].append([when,'資金費'+('估算' if not index else ''),index or mark,p['left'],amount])

def manage(book,ts,bar,records=(),snapshot=None,history=False):
    p=book['position']
    if not p:return
    s=p['s']
    pay_funding(book,ts,records,bar.c)
    up,down=(bar.h,bar.l) if s==1 else (bar.l,bar.h)
    stop_hit=(down-p['stop'])*s<=0
    target_hit=(up-(p['t2'] if p['half'] else p['t1']))*s>=0
    if stop_hit:
        if target_hit:p['gaps'].append('同根同時觸及止盈止損，採止損優先')
        return settle(book,ts,min(p['stop']*s,bar.o*s)*s,'移動止損' if p['half'] else '結構止損')
    if not p['half'] and target_hit:
        settle(book,ts,p['t1'],'第一止盈 50%',True)
        if history and (down-p['stop'])*s<=0:
            p['gaps'].append('同根觸及第一目標和新止損，假設減倉後回撤')
            return settle(book,ts,p['stop'],'同根保守止損')
    if (up-p['t2'])*s>=0:return settle(book,ts,p['t2'],'第二止盈')
    if ts-p['opened']>=30*DAY:return settle(book,ts,bar.c,'30 天期限')
    if snapshot:
        f=snapshot['frames']['4H']
        if f['t']+TF['4H']>p['opened']:
            if f['trend']==-s and f['body_atr']*s<-.35 and f['rv']>=1.1:
                return settle(book,ts,bar.c,'4H 結構放量反轉')
            if p['half']:
                new=f['close']-s*2*f['atr']
                if (new-p['stop'])*s>0 and (bar.c-new)*s>0:
                    p['stop']=new
                    p['events'].append([ts,'4H 追蹤止損',new,0,0])
    book['last']=ts

def stats(rows):
    total=len(rows)
    wins=sum(x['net']>1e-8 for x in rows)
    losses=sum(x['net']< -1e-8 for x in rows)
    net=sum(x['net'] for x in rows)
    return '%d 筆  ·  %d 勝  %d 敗  %d 平    勝率 %s    淨損益 %+.2f U'%(total,wins,losses,total-wins-losses,
        ('%.1f%%'%(100*wins/total)) if total else '—',net)


def funding_history(ex):
    if ex=='Binance':
        rows=request(BN,'/fapi/v1/fundingRate',symbol='BTCUSDT',limit=300)
        return [(int(x['fundingTime']),float(x['fundingRate']),float(x.get('markPrice') or 0)) for x in rows]
    rows=request(OK,'/api/v5/public/funding-rate-history',instId=SYMBOL,limit=100)['data']
    return [(int(x['fundingTime']),float(x.get('realizedRate') or x['fundingRate']),0.) for x in rows]

def recover(ex,last,until):
    # Use closed candles only. Bound requests even after a long outage.
    for key in ('1m','15m','1H','4H','1D'):
        span=INTERVALS[key]
        n=(until-last)//span+3
        if n<=240:break
    if n>500:raise ValueError('離線區間太長，請檢查時間與交易所歷史資料')
    bars=candles(ex,key,max(n,4))
    if not bars or bars[0].t>last or bars[-1].t+2*span<until or any(b.t-a.t!=span for a,b in zip(bars,bars[1:])):
        raise ValueError('歷史 K 線不完整，暫停補算')
    if any(not (0<b.l<=min(b.o,b.c)<=max(b.o,b.c)<=b.h and math.isfinite(b.h)) for b in bars):
        raise ValueError('離線資料異常')
    return key,[b for b in bars if last<b.t+span<=until]


class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=3)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS config(k TEXT PRIMARY KEY, v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, t INTEGER, category TEXT, data TEXT);
            CREATE INDEX IF NOT EXISTS category_idx ON audit(category,id);
            CREATE TABLE IF NOT EXISTS personal(id INTEGER PRIMARY KEY, data TEXT);
        """)
        self.book=self.read('book',new_book())
        self.cfg={**DEFAULTS,**self.read('cfg',{})}
        self.key=None

    def read(self,key,default):
        row=self.db.execute('SELECT v FROM config WHERE k=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self,key,value):
        self.db.execute('INSERT OR REPLACE INTO config VALUES(?,?)',(key,encode(value)))

    def log(self,category,payload):
        self.db.execute('INSERT INTO audit(t,category,data) VALUES(?,?,?)',(now_ms(),category,encode(payload)))

    def recent(self,category,limit=200):
        return [(t,json.loads(v)) for t,v in self.db.execute(
            'SELECT t,data FROM audit WHERE category=? ORDER BY id DESC LIMIT ?',(category,limit))]

    def update(self,book,category=None,payload=None,finished=None):
        with self.db:
            self.put('book',book)
            if category:self.log(category,payload)
            if finished:self.log('結算',finished)
        self.book=book

    def records(self):
        return [(i,json.loads(d)) for i,d in self.db.execute('SELECT id,data FROM personal ORDER BY id DESC')]

    def save_personal(self,ident,item):
        with self.db:
            if ident is None:
                return self.db.execute('INSERT INTO personal(data) VALUES(?)',(encode(item),)).lastrowid
            cursor=self.db.execute('UPDATE personal SET data=? WHERE id=?',(encode(item),ident))
            if cursor.rowcount!=1:raise ValueError('紀錄已刪除，請重新整理')
            return ident

def position_text(p):
    if not p:return '空倉'
    lines=[p['ex']+'  '+side(p['s'])+'  '+p['kind']+'　'+stamp(p['opened']),
           '進場 %s　數量 %.7f BTC　剩餘 %.7f BTC'%(money(p['entry']),p['qty'],p['left']),
           '原止損 %s　目前 %s　止盈 %s / %s'%(money(p['initial']),money(p['stop']),money(p['t1']),money(p['t2'])),
           '已實現 %+.3f U　費用 %.3f　資金費 %+.3f'%(p['net'],p['fees'],p['funding']),
           p['funding_note'],*p['gaps']]
    for t,reason,price,q,change in p['events']:
        lines.append('%s　%s　%s　%.7f BTC　%+.3f U'%(stamp(t),reason,money(price),q,change))
    lines.extend(['','開單時的行情與理由',p['context']])
    return '\n'.join(lines)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def cloud_review(model,question,secret):
    req=Request('https://api.openai.com/v1/responses',
        data=encode(dict(model=model,input=question,store=False)).encode(),
        headers={'Content-Type':'application/json','Authorization':'Bearer '+secret})
    try:
        with build_opener(NoRedirect).open(req,timeout=90) as response:
            obj=json.load(response)
    except HTTPError as error:
        raise ValueError('API HTTP %s，請檢查模型、金鑰和額度'%error.code) from None
    except Exception:
        raise ValueError('API 未完成，請檢查連線') from None
    result='\n'.join(item.get('text','') for block in obj.get('output',[]) for item in block.get('content',[]) if item.get('type')=='output_text')
    if not result:raise ValueError('未收到文字回覆')
    return result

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
                color=(247,201,114,alpha)
                for cx,cy in ((16,39),(32,25),(48,33)):
                    if (abs(u-cx)<=max(1.3,32/size) and abs(v-cy)<=16) or (abs(u-cx)<=5 and abs(v-cy)<=8):
                        color=(13,22,35,255)
                raw.extend(color)
        png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
        header.extend(struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(png),6+16*len(sizes)+len(images)))
        images.extend(png)
    path=ROOT/'icon.ico'
    if not path.exists() or path.read_bytes()!=header+images:
        path.write_bytes(header+images)
    return path

def install_icons(root,path):
    from ctypes import wintypes as w
    root.iconbitmap(default=str(path))
    root.iconbitmap(str(path))
    root.update_idletasks()
    user=ctypes.windll.user32
    load=user.LoadImageW
    load.argtypes=[w.HINSTANCE,w.LPCWSTR,w.UINT,ctypes.c_int,ctypes.c_int,w.UINT]
    load.restype=w.HANDLE
    send=user.SendMessageW
    send.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    send.restype=ctypes.c_ssize_t
    hwnd=int(root.wm_frame(),16)
    for kind,metric in ((0,49),(1,11)):
        size=user.GetSystemMetrics(metric)
        handle=load(None,str(path),1,size,size,0x10)
        if handle:send(hwnd,0x0080,kind,handle)


def trade_time(value):
    try:
        dt=datetime.datetime.fromisoformat(str(value).strip())
        if dt.tzinfo:dt=dt.astimezone().replace(tzinfo=None)
        return dt
    except (TypeError,ValueError):return None

def trade_value(value):
    if value in (None,''):return None
    return finite(value,-1e12,1e12)

def fills_result(item):
    events=item.get('fills',[])
    if not events:return None
    sign=1 if item.get('direction')=='多' else -1
    qty=basis=buyqty=buycost=sellqty=sellcost=gross=fees=funding=0.
    stop=trade_value(item.get('stop'))
    first=last=previous=None
    risk=None
    for e in events:
        dt=trade_time(e.get('date'))
        if dt is None or previous and dt<previous:raise ValueError('請依時間順序輸入 YYYY-MM-DD HH:MM')
        previous=dt
        kind=e.get('kind')
        fee=finite(e.get('fee') or 0,0,1e9)
        fund=finite(e.get('funding') or 0,-1e9,1e9)
        fees+=fee;funding+=fund
        if kind=='資金費':
            if not buyqty or qty<=1e-9:raise ValueError('資金費須記錄於持倉期間')
            continue
        price=finite(e.get('price'),1e-8,1e9)
        if kind=='移動止損':
            if qty<=1e-9:raise ValueError('目前沒有持倉可以移動止損')
            stop=price;continue
        size=finite(e.get('qty'),1e-8,1e6)
        if kind=='進場':
            if buyqty and qty<=1e-9:raise ValueError('此交易已平倉，請新增另一筆交易')
            if first is None:
                first=dt
                initial=trade_value(item.get('initial_stop'))
                r=(price-initial)*sign*size if initial is not None else 0
                risk=r if r>0 else None
            buyqty+=size;buycost+=price*size;basis+=price*size;qty+=size
        elif kind=='出場':
            if size>qty+1e-9:raise ValueError('出場數量超過剩餘持倉')
            size=min(size,qty)
            avg=basis/qty
            gross+=(price-avg)*size*sign
            qty-=size;basis-=avg*size
            if qty<=1e-9:qty=basis=0.;last=dt
            sellqty+=size;sellcost+=price*size
        else:raise ValueError('未知成交類型')
    if not buyqty:raise ValueError('至少需要一筆進場成交')
    net=gross-fees+funding
    closed=qty<=1e-9
    return dict(qty=qty,opened=first,closed=last if closed else None,entry=buycost/buyqty,
                remaining_entry=basis/qty if qty else None,exit=sellcost/sellqty if sellqty else None,
                entered=buyqty,exited=sellqty,fees=fees,funding=funding,net=net,stop=stop,risk=risk,
                r=net/risk if risk and closed else None)

def personal_result(item):
    if item.get('status')!='已平倉':return None
    if item.get('fills'):
        summary=fills_result(item)
        return summary['net'] if summary['closed'] else None
    s=1 if item['direction']=='多' else -1
    return (float(item['exit'])-float(item['entry']))*float(item['qty'])*s-float(item.get('fees') or 0)+float(item.get('funding') or 0)

def journal_metrics(items):
    rows=[]
    for ident,v in items:
        try:
            net=personal_result(v)
            if net is None:continue
            f=fills_result(v)
            opened=f['opened'] if f else trade_time(v.get('date'))
            closed=f['closed'] if f else trade_time(v.get('end'))
            r=f['r'] if f else None
            rows.append(dict(id=ident,item=v,net=net,opened=opened,closed=closed,r=r))
        except (TypeError,ValueError,KeyError):continue
    rows.sort(key=lambda r:r['closed'] or datetime.datetime.min)
    return rows

def journal_stats(rows):
    n=len(rows);wins=sum(r['net']>1e-8 for r in rows)
    losses=sum(r['net']<-1e-8 for r in rows)
    running=peak=dd=0.;streak=longest=0;curve=[0.]
    for r in rows:
        running+=r['net'];peak=max(peak,running);dd=max(dd,peak-running);curve.append(running)
        streak=streak+1 if r['net']<-1e-8 else 0;longest=max(streak,longest)
    rr=[r['r'] for r in rows if r['r'] is not None]
    days=[(r['closed']-r['opened']).total_seconds()/86400 for r in rows if r['opened'] and r['closed'] and r['closed']>=r['opened']]
    profit=sum(r['net'] for r in rows if r['net']>0)
    loss=-sum(r['net'] for r in rows if r['net']<0)
    return dict(n=n,wins=wins,losses=losses,net=running,winrate=wins/n*100 if n else None,
                payoff=(profit/wins)/(loss/losses) if wins and losses else None,rr=mean(rr) if rr else None,
                days=mean(days) if days else None,dd=dd,streak=longest,curve=curve)

def validate_personal(item):
    if not item['title'].strip():raise ValueError('請填名稱')
    if item.get('asset','BTC') not in ASSETS:raise ValueError('不支援的交易標的')
    if item.get('qty')=='!' and not item.get('fills'):raise ValueError('USDT 數量需搭配有效實際進場均價')
    if item.get('fills'):
        f=fills_result(item)
        item.update(status='已平倉' if f['closed'] else '持倉中',entry=str(f['entry']),
                    qty=str(f['entered']),exit=str(f['exit'] or ''),fees=str(f['fees']),funding=str(f['funding']),
                    date=f['opened'].strftime('%Y-%m-%d %H:%M'),
                    end=f['closed'].strftime('%Y-%m-%d %H:%M') if f['closed'] else '')
    for key in ('low','high','stop','t1','t2','t3','entry','qty','exit','fees','funding','margin','leverage','initial_stop'):
        if item.get(key):
            low=-1e9 if key=='funding' else 0 if key=='fees' else 1 if key=='leverage' else 1e-10
            item[key]=str(finite(item[key],low))
    if item['low'] and item['high'] and float(item['low'])>float(item['high']):raise ValueError('進場下限高於上限')
    if item['status'] in ('持倉中','已平倉') and not (item['entry'] and item['qty']):raise ValueError('請輸入實際進場價與數量')
    if item['status']=='已平倉' and not item['exit']:raise ValueError('請填加權平均出場價')
    return item


def distribute_labels(desired, top, bottom, gap):
    """Return label centers in input order, respecting order and available height."""
    if not desired:
        return []
    order=sorted(range(len(desired)),key=desired.__getitem__)
    gap=min(gap,(bottom-top)/max(1,len(order)-1))
    result=[0.0]*len(order)
    floor=top
    for rank,index in enumerate(order):
        ceiling=bottom-(len(order)-1-rank)*gap
        result[index]=min(ceiling,max(floor,desired[index]))
        floor=result[index]+gap
    return result

def marker_column(timestamp, first, span, count, latest):
    if timestamp<first:
        return None
    col=(timestamp-first)//span
    if col<count:
        return int(col)
    return count if latest else None

def execution_label(trade,event):
    t,name,price,qty,net=event
    if name.startswith('開倉'):
        return ('做多',UP) if trade['s']==1 else ('做空',DOWN)
    if '資金費' in name:
        return None
    if qty==0:
        return '移損',GOLD
    if name.startswith('第一止盈'):
        return '減倉',UP
    return ('止損',DOWN) if '止損' in name else ('平倉',UP if net>=0 else DOWN)

class DashboardHistory:
    """Keep only timeline and cash-flow data in memory. Fetch original reports on demand."""
    def __init__(self,ledger):
        self.db=ledger.db
        self.last_id=0
        self.trades=[]
        self.wins=0
        self.equity=self.peak=1000.
        self.drawdown=0.
        self.latest={}

    def sync(self):
        rows=self.db.execute("SELECT id,data FROM audit WHERE category='結算' AND id>? ORDER BY id",(self.last_id,))
        for ident,raw in rows:
            trade=json.loads(raw)
            entry={k:trade[k] for k in ('ex','s','opened','closed','net','events','kind','id')}
            entry['audit_id']=ident
            self.trades.append(entry)
            self.latest[entry['ex']]=entry
            self.equity+=entry['net']
            self.peak=max(self.peak,self.equity)
            self.drawdown=max(self.drawdown,1-self.equity/self.peak)
            self.wins+=int(entry['net']>1e-8)
            self.last_id=ident

    def full(self,trade):
        if 'audit_id' not in trade:
            return trade
        row=self.db.execute("SELECT data FROM audit WHERE id=? AND category='結算'",(trade['audit_id'],)).fetchone()
        return json.loads(row[0]) if row else None

    def within(self,source,begin,end):
        for trade in reversed(self.trades):
            if trade['closed']<begin:
                break
            if trade['opened']<end and trade['ex']==source:
                yield trade


def minute_window(ex,asset='BTC'):
    if ex=='OKX':
        rows=request(OK,'/api/v5/market/candles',instId=asset+'-USDT-SWAP',bar='1m',limit=245)['data']
    else:rows=request(BN,'/fapi/v1/klines',symbol=asset+'USDT',interval='1m',limit=245)
    out={}
    for row in rows:
        t=int(row[0])
        out[t]=Bar(t,*map(float,row[1:6]))
    return out

def rolling_bars(data,t):
    end=t//60000*60000
    try:return [data[end-i*60000] for i in range(239,-1,-1)]
    except KeyError:return []

def peaks(bars):
    return max(bars,key=lambda b:(b.h,b.t)),min(bars,key=lambda b:(b.l,-b.t))

class TradeChart(Chart):
    """Closed candles and a separate live time slot share a price axis."""
    def __init__(self,parent,app):
        self.app=app
        self.pins=[]
        self.paint_key=None
        self.last_offset=0
        self.dashboard=False
        self.rolling=True
        self.source_id=None
        self.received=self.requested=0
        self.minutes={}
        super().__init__(parent)


    def paint_personal(self,bars,y,lo,hi,step,right,fs):
        app=self.app
        if not app.personal_overlay or app.ex.get()=='Demo':return
        if app.desk is None:
            app.desk=Desk(app)
        start=bars[0].t;end=bars[-1].t+TF[self.tf]
        for ident,v in app.desk.items.items():
            if v.get('exchange')!=app.ex.get() or v.get('asset','BTC')!=app.asset:continue
            events=v.get('fills') or []
            if not events:
                events=[dict(date=v.get('date',''),price=v.get('entry',''),kind='進場')]
                if v.get('status')=='已平倉':events.append(dict(date=v.get('end',''),price=v.get('exit',''),kind='出場'))
            for e in events:
                dt=trade_time(e.get('date'))
                if not dt or e.get('kind') not in ('進場','出場'):continue
                try:px=float(e['price'])
                except (ValueError,TypeError,KeyError):continue
                t=int(dt.timestamp()*1000)
                if not (start<=t<end and lo<=px<=hi):continue
                i=next((i for i,b in enumerate(bars) if b.t<=t<b.t+TF[self.tf]),None)
                if i is None:continue
                cx=12+(i+.5)*step;cy=y(px)
                col=ACC if e['kind']=='進場' else GOLD
                self.create_oval(cx-4,cy-4,cx+4,cy+4,fill=col,outline=BG,tags='personal')
                self.create_text(cx,cy-fs,text='我'+('進' if e['kind']=='進場' else '出'),fill=col,font=('Microsoft JhengHei UI',-fs),tags='personal')
            if self.offset==0 and v.get('status')=='持倉中':
                try:f=fills_result(v)
                except (ValueError,TypeError,KeyError):continue
                for value,label,col in ((f['remaining_entry'] if f else v.get('entry'),'進場',ACC),
                                        (f['stop'] if f else v.get('stop'),'止損',DOWN),
                                        (v.get('t1'),'止盈',UP),(v.get('t2'),'止盈2',UP)):
                    try:px=float(value)
                    except (ValueError,TypeError):continue
                    if lo<=px<=hi:
                        cy=y(px);self.create_line(12,cy,right,cy,fill=col,dash=(4,6),tags='personal')
                        self.create_text(15,cy-fs/2,text='我 '+label+' '+money(px),fill=col,anchor='w',font=('Microsoft JhengHei UI',-fs),tags='personal')

    def range_label(self):
        if self.app.ex.get()=='Demo':return '高低 · 畫面'
        if not self.rolling:return '高低 · 畫面'
        return '高低 · 4H' if self.window() else '4H 待更新'

    def switch_range(self):
        self.rolling=not self.rolling
        if self.rolling:self.update_minutes(True)
        self.draw()
        self.app.queue_draw()

    def update_minutes(self,force=False):
        ex=self.app.ex.get()
        if ex=='Demo' or not self.rolling:return
        t=now_ms()
        key=(ex,self.app.asset)
        if not force and self.source_id==key and t-self.requested<20000 and t//60000==self.requested//60000:return
        self.requested=t
        def received(data,err):
            if not err:
                self.minutes=data
                self.source_id=key
                self.received=now_ms()
            self.draw()
            self.app.queue_draw()
        self.app.submit('extreme',lambda:minute_window(ex,key[1]),received)

    def window(self):
        if self.source_id!=(self.app.ex.get(),self.app.asset) or now_ms()-self.received>65000:return []
        return rolling_bars(self.minutes,now_ms())

    def extrema(self,bars):
        if not self.rolling or self.app.ex.get()=='Demo':
            high,low=peaks(bars)
            return [(bars.index(high),high.h,-1),(bars.index(low),low.l,1)]
        if self.offset:return []
        minutes=self.window()
        if not minutes:return []
        tick=self.app.asset_tick()
        if tick and fresh_tick(tick) and tick['ts']>=minutes[-1].t:
            price=tick['price']
            minutes.append(Bar(tick['ts'],price,price,price,price,0))
        high,low=peaks(minutes)
        cut=bars[-1].t+TF[self.tf]
        def column(t):
            if t>=cut:return len(bars)
            return next((i for i,b in enumerate(bars) if b.t<=t<b.t+TF[self.tf]),None)
        return [(column(b.t),v,d) for b,v,d in ((high,high.h,-1),(low,low.l,1)) if column(b.t)!=None]

    def paint_extrema(self,points,x,y,right,top,bottom,fs):
        if not points:
            if self.rolling:
                self.create_text(16,top+8,text='4H 高低點在最新區間' if self.offset else '等待 4H 分鐘資料',anchor='w',fill=MUT,font=('Microsoft JhengHei UI',-12))
            return
        size=max(11,min(fs,16))
        occupied=[]
        live=[v for col,v,d in points if col==len(self.visible)]
        for col,value,d in points:
            cx=x(col)
            cy=y(value)
            label=money(value)
            direction=1 if cx<right*.5 else -1
            for k in range(9):
                yy=max(top+size*.65,min(bottom-size*.65,cy+d*size*(1.02+k*.95)))
                dx=direction*size*(1.4+k*.9)
                tx=cx+dx
                x1,x2=sorted((tx,tx+direction*size*5.2))
                if x1<5 or x2>right-3:break
                if any(x1<r and x2>l and abs(yy-m)<size*1.35 for l,r,m in occupied):continue
                if any(x1<l+w and x2>l and t-size<yy<t+h+size for l,t,w,h,_ in self.pins):continue
                if not any(x1-size*.25<x(i)<x2+size*.25 and y(b.h)-size*.72<yy<y(b.l)+size*.72 for i,b in enumerate(self.visible)):break
            tx=max(7+size*5.2 if direction<0 else 7,min(right-5-(size*5.2 if direction>0 else 0),tx))
            occupied.append((*sorted((tx,tx+direction*size*5.2)),yy))
            self.create_line(cx,cy,cx,cy+d*size*.45,fill='#acbfd3',tags='ext-line')
            self.create_text(tx,yy,text=label,font=('Segoe UI',-size,'bold'),anchor='w' if direction>0 else 'e',fill='#e2eaf5',tags='ext-price')


    def active(self):
        return self.app.section is None and self.app.page==0 and not self.app.classic_view and self.app.asset=='BTC'

    def pin_at(self,event):
        if self.dashboard:
            for x,y,w,h,items in reversed(self.pins):
                if x<=event.x<=x+w and y<=event.y<=y+h:
                    return items

    def press(self,event):
        items=self.pin_at(event)
        if not items:
            return super().press(event)
        self.drag=None
        self.delete('cross')
        self.app.show_executions(items)
        return 'break'

    def motion(self,event):
        pin=self.pin_at(event)
        if pin:
            self.delete('cross')
            self.configure(cursor='hand2')
            return
        self.configure(cursor='')
        if self.visible and event.x>self.right:
            self.delete('cross')
            return
        super().motion(event)

    def repaint(self):
        if not self.active():
            if self.dashboard:self.draw()
            return
        app=self.app
        trade=app.live_position()
        key=(app.ex.get(),app.dashboard_price(),app.history14.last_id,
             tuple(app.layers.values()),app.reason,app.robot_error,
             (trade['id'],trade['stop'],len(trade['events'])) if trade else None,
             tuple((p['low'],p['high']) for p in app.dashboard_plans()))
        if not self.dashboard or key!=self.paint_key:
            self.draw()
            self.paint_key=key

    def draw(self):
        self.pins=[]
        self.dashboard=self.active()
        if self.last_offset!=self.offset:
            self.last_offset=self.offset
            self.app.queue_draw()
        if not self.dashboard:
            self.configure(cursor='')
            self.paint_key=None
            return super().draw()
        self.delete('all')
        self.visible=[]
        w,h=self.winfo_width(),self.winfo_height()
        if w<200 or h<130:return
        if not self.bars:
            self.create_text(w/2,h/2,text='等待已收盤 K 線資料',fill=MUT)
            return
        end=len(self.bars)-self.offset
        bars=self.bars[max(0,end-self.count):end]
        if not bars:return
        self.visible=bars
        app=self.app
        latest=self.offset==0
        span=TF[self.tf]
        start=bars[0].t
        cutoff=bars[-1].t+span
        price=app.dashboard_price() if latest else None
        pos=app.live_position() if app.layers['markers'] else None
        plans=app.dashboard_plans() if latest and app.layers['zones'] else []
        fs=max(10,min(20,round(min(w/65,h/26))))
        font=('Microsoft JhengHei UI',-fs)
        bold=('Microsoft JhengHei UI',-fs,'bold')
        axis=('Segoe UI',-fs)
        margin=12
        right=w-round(11.8*fs)
        live_width=round(5*fs) if latest else 0
        self.right=right-live_width
        self.step=(self.right-margin)/len(bars)
        self.bottom=h-2*fs
        top=fs+5
        bottom=top+(self.bottom-top)*.74
        x=lambda col:margin+(col+.5)*self.step if col<len(bars) else self.right+live_width*.48
        references=[]
        zones=[]
        pins=[]
        trades=[]
        if app.layers['history'] and app.ex.get()!='Demo':
            trades.extend(app.history14.within(app.ex.get(),start,math.inf if latest else cutoff))
        if pos:trades.append(pos)
        for trade in trades:
            for ev in trade['events']:
                col=marker_column(ev[0],start,span,len(bars),latest)
                label=execution_label(trade,ev)
                if col is not None and label:
                    pins.append((x(col),ev[2],trade,ev,label))
        if price is not None:references.append(('現價',price,FG,margin))
        if pos and latest:
            initial=max(start,pos['opened'])
            origin=x(marker_column(initial,start,span,len(bars),True))
            entry,stop=pos['entry'],pos['stop']
            if abs(entry-stop)<.005:
                references.append(('進場／止損',entry,GOLD,origin))
            else:
                references.extend([('開多' if pos['s']==1 else '開空',entry,GOLD,origin),
                                   ('移動止損' if stop!=pos['initial'] else '止損',stop,DOWN,origin)])
            references.append(('止盈 2',pos['t2'],UP,origin))
            references.append(('已減倉' if pos['half'] else '止盈 1',pos['t1'],MUT if pos['half'] else UP,origin))
            zones.append((origin,entry,pos['t2'],GREEN))
            if (entry-stop)*pos['s']>0:zones.append((origin,entry,stop,PINK))
        for plan in plans:
            begin=right-(right-margin)*.28
            color=UP if plan['side']==1 else DOWN
            zones.append((begin,plan['low'],plan['high'],GREEN if plan['side']==1 else PINK))
            references.append(('候多區' if plan['side']==1 else '候空區',(plan['low']+plan['high'])/2,color,begin))
        lows=[b.l for b in bars]
        highs=[b.h for b in bars]
        extra=[v[1] for v in references]+[v[1] for v in pins]
        for _,a,b,_ in zones:extra.extend([a,b])
        points=self.extrema(bars)
        extra.extend(v for _,v,_ in points)
        low,high=min(lows+extra),max(highs+extra)
        pad=max((high-low)*.08,1.)
        high+=pad
        low-=pad
        y=lambda value:top+(high-value)/(high-low)*(bottom-top)
        if latest:
            self.create_rectangle(self.right,top,right,self.bottom,fill=RAIL,outline='')
            self.create_text(x(len(bars)),self.bottom+fs,text='即時' if price is not None else '待更新',font=font,fill=ACC)
        for left,a,b,shade in zones:
            self.create_rectangle(left,min(y(a),y(b)),right,max(y(a),y(b)),fill=shade,outline='')
        for i in range(6):
            val=high-i*(high-low)/5
            self.create_line(margin,y(val),right,y(val),fill=LINE)
        if latest:self.create_line(self.right,top,self.right,self.bottom,fill=LINE,dash=(2,4))
        for q in ():
            if q['tf']==self.tf and start<=q['t']<cutoff and low<=q['p']<=high:
                xx=x((q['t']-start)//span)
                yy=y(q['p'])
                self.create_line(xx,yy,self.right,yy,fill='#365c78',dash=(2,5))
                self.create_oval(xx-2,yy-2,xx+2,yy+2,fill=ACC,outline='')
        vmax=max(max(b.v for b in bars),1)
        body=max(1,self.step*.61)
        volume_height=self.bottom-bottom-2.2*fs
        for i,b in enumerate(bars):
            cx=x(i)
            color=UP if b.c>=b.o else DOWN
            self.create_line(cx,y(b.h),cx,y(b.l),fill=color)
            a,bottom_body=sorted((y(b.o),y(b.c)))
            self.create_rectangle(cx-body/2,a,cx+body/2,max(a+1,bottom_body),fill=color,outline='')
            self.create_rectangle(cx-body/2,self.bottom-volume_height*b.v/vmax,cx+body/2,self.bottom,
                                  fill='#34736d' if color==UP else '#955464',outline='')
        self.create_line(margin,bottom+3,right,bottom+3,fill=LINE)
        self.create_text(margin,bottom+1.2*fs,text='成交量   '+money(bars[-1].v)+' BTC',font=font,fill=MUT,anchor='w')
        ticks=5 if self.right>600 else 3
        pattern='%m/%d %H:%M' if span<=TF['1H'] else '%y/%m/%d' if span>=DAY else '%m/%d'
        for i in range(ticks):
            j=round((len(bars)-1)*i/(ticks-1))
            lab=datetime.datetime.fromtimestamp(bars[j].t/1000).strftime(pattern)
            self.create_text(x(j),self.bottom+fs,text=lab,font=axis,fill=MUT,anchor='w' if i==0 else 'e' if i==ticks-1 else 'center')
        centers=distribute_labels([y(v[1]) for v in references],top,bottom,fs*1.94)
        for i in range(6):
            val=high-i*(high-low)/5
            if all(abs(y(val)-cy)>fs*1.62 for cy in centers):
                self.create_text(right+12,y(val),text=money(val),font=axis,anchor='w',fill=MUT)
        for (title,value,col,left),cy in zip(references,centers):
            yy=y(value)
            self.create_line(left,yy,right,yy,fill=col,dash=(2,3) if title=='現價' else (6,4))
            self.create_line(right,yy,right+9,cy,fill=col)
            self.create_rectangle(right+9,cy-.82*fs,w-1,cy+.82*fs,fill=col,outline='')
            self.create_text((right+9+w)/2,cy,text=title+' '+money(value),fill=BG,font=('Microsoft JhengHei UI',-max(9,fs-1),'bold'))
        self.draw_pins(pins,y,right,top,bottom,fs)
        self.paint_extrema(points,x,y,right,2,bottom,fs)

    def draw_pins(self,pins,y,right,top,bottom,fs):
        # Preserve every fill in dense areas by grouping overlapping badges.
        groups=[]
        bw,bh=4.65*fs,1.65*fs
        for cx,price,trade,ev,(title,col) in sorted(pins,key=lambda v:v[3][0]):
            cy=y(price)
            opening=ev[1].startswith('開倉')
            direction=trade['s'] if opening else -trade['s']
            if ev[3]==0:
                self.create_oval(cx-3,cy-3,cx+3,cy+3,fill=col,outline=BG)
            elif not opening and title=='減倉':
                r=fs*.56
                self.create_oval(cx-r,cy-r,cx+r,cy+r,fill=UP,outline=BG)
                self.create_line(cx-r*.55,cy,cx-r*.14,cy+r*.42,cx+r*.6,cy-r*.45,fill=BG,width=2)
            else:
                self.create_polygon(cx,cy,cx-fs*.5,cy+direction*fs,cx+fs*.5,cy+direction*fs,fill=col,outline=BG)
            left=max(4,min(right-bw-3,cx-bw/2))
            target=cy+direction*2.1*fs
            selected=None
            for shift in (0,1,-1,2,-2,3,-3):
                center=min(bottom-bh/2,max(top+bh/2,target+shift*bh*1.12))
                if all(abs(left-g[0])>bw+2 or abs(center-g[1])>bh+2 for g in groups):
                    selected=[left,center,cx,cy,title,col,[]]
                    groups.append(selected)
                    break
            if selected is None:
                selected=min(groups,key=lambda g:abs(g[0]-left)+abs(g[1]-target))
            selected[-1].append((trade,ev))
            self.pins.append((cx-fs*.66,cy-fs*.65,fs*1.32,fs*1.3,selected[-1]))
        for left,center,cx,cy,title,col,items in groups:
            top_edge=center-bh/2
            self.create_line(cx,cy,left+bw/2,center,fill=col,dash=(2,3))
            self.create_rectangle(left,top_edge,left+bw,top_edge+bh,fill=RAIL,outline=col)
            caption=title if len(items)==1 else str(len(items))+' 筆'
            self.create_text(left+bw/2,center,text=caption,fill=col,font=('Microsoft JhengHei UI',-fs,'bold'))
            self.pins.append((left,top_edge,bw,bh,items))

class Analyst(App):
    def __init__(self,root):
        STORE.mkdir(exist_ok=True,parents=True)
        self.ledger=Ledger(STORE/'paper13.sqlite3')
        self.history14=DashboardHistory(self.ledger)
        self.last_save=0
        self.brain=None
        self.reason='等待第一份有效行情'
        self.previous_oi=None
        self.rates=[]
        self.rate_note='資金費尚未取得'
        self.rate_time=-2000
        self.recovering=False
        self.robot_error=''
        self.desk=None
        self.terrain=None
        self.iconpath=trade_icon()
        self.secret=''
        self.inflight=False
        self.last_key=None

        self.apiresult=''
        initial=self.ledger.book['source'] or 'OKX'
        super().__init__(root,'Demo' if '--demo' in sys.argv else initial)
        self.minr.set(str(self.ledger.cfg['minimum']))
        self.notify.set(self.ledger.cfg.get('bell',False))
        try:install_icons(root,self.iconpath)
        except (OSError,tk.TclError,AttributeError,ValueError):pass
        self.c.bind('<Map>',self.wake,add='+')

        root.bind('<Control-j>',lambda e:self.open_desk(1))

    def wake(self,event=None):
        if not self.closed:
            self.render_chart()
            self.queue_draw()

    def queue_draw(self,*args):
        if not self.closed and self.root.state() not in ('withdrawn','iconic'):
            super().queue_draw()

    def render_chart(self):
        if self.root.state() not in ('withdrawn','iconic'):super().render_chart()

    def close(self):
        if self.closed:return
        try:
            with self.ledger.db:self.ledger.put('book',self.ledger.book)
        finally:
            self.ledger.db.close()
            super().close()

    def source(self,name):
        if name==self.ex.get():return
        p=self.ledger.book['position']
        if p and name!=p['ex']:
            messagebox.showinfo(APP,'目前有模擬持倉，請用持倉來源 '+p['ex']+' 監控至平倉。')
            return
        self.rates=[]
        self.rate_time=-2000
        self.rate_note='資金費待核對'
        self.previous_oi=None
        self.terrain=None
        self.brain=None
        self.last_key=None

        super().source(name)

    def invalidate(self,msg):
        self.brain=None
        self.reason=msg
        super().invalidate(msg)
        self.refresh_desk()


    def on_analysis(self,res,err):
        super().on_analysis(res,err)
        if err or not self.report:return
        oi=self.deriv.get('oi_btc')
        self.deriv['oi_change']=change_in_oi(self.previous_oi,oi)
        self.previous_oi=oi
        self.robot_step()

    def on_tick(self,t,err):
        if err:
            super().on_tick(t,err)
            return
        if self.tick and self.tick['ts']>t['ts']:return
        self.tick=t
        self.chart.update_minutes()
        if self.chart.rolling and self.root.state() not in ('withdrawn','iconic'):self.chart.draw()
        self.show_tick()
        if self.root.state() not in ('withdrawn','iconic'):self.render_state()
        if self.report and self.data and not self.live_error:
            try:
                r=self.report.copy()
                if self.ex.get()!='Demo' and any(now_ms()-f['t']>2*TF[k]+180000 for k,f in r['frames'].items()):
                    raise ValueError('等待最新已收盤 K 線')
                r.update(time=t['ts'],price=t['price'])
                minimum=self.rvalue()
                updated_plans=[]
                for p in r['plans']:
                    v=p.copy()
                    s=v['side']
                    risk=(t['price']-v['stop'])*s
                    rr=(v['t1']-t['price'])*s/risk if risk>0 else None
                    v['live_rr']=rr
                    v['active']=False
                    if risk<=0 and v['confirmed']:v['status']='此訊號止損邏輯已失效'
                    elif v['confirmed'] and not v['low']<=t['price']<=v['high']:v['status']='已離開區域｜等待回踩／新結構，不等於錯過'
                    elif v['rr']<minimum or (v['confirmed'] and (rr is None or rr<minimum)):v['status']='第一目標空間不足｜等待更有利價格'
                    elif v['confirmed']:
                        v['active']=True
                        v['status']='條件符合｜可評估（非下單指令）'
                    else:v['status']='等待4H條件確認'
                    updated_plans.append(v)
                r['plans']=updated_plans
                ready=[p for p in updated_plans if p['active']]
                r['conclusion']='優先評估'+side(ready[0]['side'])+'候選；仍須自主確認' if len(ready)==1 else '多空條件衝突，觀望' if ready else '觀望／等待確認；不強行開倉'
                self.report=r
                if self.root.state() not in ('withdrawn','iconic') or self.notify.get():self.render_report()
            except Exception as exc:self.invalidate(str(exc))
        self.robot_step()

    def robot_step(self):
        try:self.process_price()
        except Exception as exc:
            self.robot_error='模擬暫停，處理失敗 '+str(exc)
            self.reason=self.robot_error
        self.refresh_desk()
        self.queue_draw()

    def process_price(self):
        ex=self.ex.get()
        db=self.ledger
        cfg=db.cfg
        if not self.tick:return
        ts,px=self.tick['ts'],self.tick['price']
        if ex!='Demo' and (not fresh_tick(self.tick) or abs(now_ms()-ts)>30000):
            self.reason='暫停，等待 30 秒內的報價'
            self.brain=None
            return
        r=self.report
        if r:
            terrain_key=tuple(r['frames'][k]['t'] for k in FRAMES)+(ex,self.deriv.get('oi_change'))
            if not self.terrain or terrain_key!=self.terrain[0]:
                self.terrain=(terrain_key,structure(self.data,r,self.deriv))
            self.brain=evaluate(self.data,r,self.deriv,cfg,self.terrain[1])
        if ex=='Demo':
            self.reason='合成資料練習  ·  不寫入正式績效'
            return
        if self.robot_error:
            self.reason=self.robot_error
            return
        book=db.book
        p=book['position']
        if p and p['ex']!=ex:
            self.reason='請切換至 '+p['ex']+' 監控持倉'
            return
        if self.recovering:
            self.reason='核對離線區間，暫停新倉'
            return
        if p and ts<book['last']:return
        if p and ts-book['last']>30000:
            self.recovering=True
            self.reason='補查離線行情中'
            last=book['last']
            def fetch():
                key,bars=recover(ex,last,ts)
                try:return key,bars,funding_history(ex)
                except Exception:return key,bars,None
            self.submit('gap',fetch,partial(self.recovered,last,ts,px))
            return
        if time.monotonic()-self.rate_time>(300 if p else 1800):
            self.submit('rates',lambda:funding_history(ex),self.on_rates)
        if p:
            nxt=copy.deepcopy(book)
            nxt['position']['funding_note']=self.rate_note
            finished=manage(nxt,ts,Bar(ts,px,px,px,px,0),self.rates,r)
            if finished or nxt['position']['events']!=p['events'] or ts-self.last_save>=60000:
                db.update(nxt,finished=finished)
                self.last_save=ts
            else:db.book=nxt
            self.reason='已平倉  ·  '+finished['reason'] if finished else '持有 '+side(p['s'])+'  ·  追蹤止損與目標'
            return
        if not r or not self.brain:
            self.reason='等待完整有效行情'
            return
        choice=self.brain['pick']
        if not self.auto.get() or not cfg['enabled']:self.reason='已暫停新倉'
        elif ts<book['block_until']:self.reason='平倉後等待下一根 4H'
        elif any(ts-f['t']>=2*TF[k] for k,f in r['frames'].items()):self.reason='等收盤資料同步'
        elif not choice:self.reason=self.brain['action']
        elif choice['token'] in book['used']:self.reason='此訊號已使用'
        elif ts<choice['signal_time']:self.reason='等待新報價'
        else:
            nxt=copy.deepcopy(book)
            context=brief(ex,self.data,r,self.deriv)+'\n\n'+rationale(r,self.brain)
            enter(nxt,choice,ts,ex,cfg,context)
            if not nxt['position']:
                self.reason='餘額不足'
                return
            self.reason='模擬開倉  ·  '+side(choice['side'])
            db.update(nxt,'進場',context)
            self.last_save=ts
            return
        key=(ex,r['frames']['1H']['t'],self.reason,tuple(tuple(p['blocks']) for p in self.brain['plans']))
        if key!=self.last_key:
            with db.db:db.log('判斷',ex+'　'+money(px)+'　'+self.reason+'\n'+rationale(r,self.brain))
            self.last_key=key

    def on_rates(self,rows,error):
        self.rate_time=time.monotonic() if not error else time.monotonic()-240
        if not error:self.rates=rows
        self.rate_note='已採可取得歷史費率，缺標記價時以當時行情估算，最新一期可能延遲' if rows else '資金費歷史缺失或延遲，淨值可能不完整'

    def recovered(self,last,ts,px,res,error):
        self.recovering=False
        if error:
            self.reason='離線補查失敗，等下次報價重試 '+str(error)
            self.refresh_desk()
            return
        db=self.ledger
        book=copy.deepcopy(db.book)
        p=book['position']
        if not p or last!=book['last']:return
        key,bars,rows=res
        self.on_rates(rows,rows is None)
        p['funding_note']=self.rate_note
        p['gaps'].append(stamp(last)+' 至 '+stamp(ts)+' 以 '+key+' 已收盤線補查。首尾殘段只看可用報價，同根先止損。')
        trade=None
        for b in bars:
            if b.t<last:continue
            trade=manage(book,b.t+INTERVALS[key],b,self.rates,history=True)
            if trade:break
        if not trade:trade=manage(book,ts,Bar(ts,px,px,px,px,0),self.rates)
        db.update(book,'補查',p['gaps'],trade)
        self.last_save=ts
        self.reason='已補查，'+(trade['reason'] if trade else '持倉監控中')
        self.refresh_desk()

    def live_position(self):
        trade=self.ledger.book['position']
        if trade and trade['ex']==self.ex.get() and self.ex.get()!='Demo':
            return trade

    def dashboard_price(self):
        if self.tick and (self.ex.get()=='Demo' or (fresh_tick(self.tick) and abs(now_ms()-self.tick['ts'])<=30000)):
            return self.tick['price']

    def dashboard_plans(self):
        if self.live_position() or not self.report or not self.brain or self.dashboard_price() is None:
            return []
        return self.brain['plans']

    def toggle_layer(self,key):
        self.layers[key]=not self.layers[key]
        self.queue_draw()

    def toggle_classic(self):
        self.classic_view=not self.classic_view
        self.chart.drag=None
        self.chart.delete('cross')
        self.chart.paint_key=None
        self.queue_draw()

    def show_executions(self,items):
        sections=[]
        seen=set()
        for trade,ev in items:
            t,reason,price,qty,net=ev
            moment=datetime.datetime.fromtimestamp(t/1000).strftime('%Y-%m-%d %H:%M:%S')
            sections.append(moment+'　'+reason+'　'+money(price)+' U　%.7f BTC　%+.3f U'%(qty,net))
        for trade,ev in items:
            if trade['id'] in seen:continue
            seen.add(trade['id'])
            full=self.history14.full(trade)
            if full:
                heading='平倉淨損益 %+.3f U'%full['net'] if 'closed' in full else '持倉中'
                sections.append('\n'+heading+'\n'+position_text(full))
        self.read_dashboard('模擬成交與進出場依據','\n'.join(sections))

    def read_dashboard(self,title,body):
        settext(self.dashboard_text,body)
        self.dashboard_text.yview_moveto(0)
        self.show_detail((title,self.dashboard_text))

    def view_reasons(self):
        pos=self.live_position()
        parts=[self.reason]
        if self.report and self.brain:parts.append(rationale(self.report,self.brain))
        if pos:parts.append('持倉與原始計畫\n'+position_text(pos))
        if not self.report:parts.append(self.status.get())
        self.read_dashboard('機器人決策依據','\n\n'.join(parts))

    def chart_controls(self):
        self.box(34,203,932,512)
        for i,key in enumerate(FRAMES):
            self.chip(50+77*i,217,73,LABELS[key],partial(self.frame,key),self.tf.get()==key,
                      bg=WARM if key==self.tf.get() else PANEL,sz=16)
        for i,(key,title) in enumerate((('markers','機器人標記'),('history','歷史成交'),('zones','預計區域'))):
            x=476+161*i
            on=self.layers[key]
            self.box(x,228,34,19,UP if on else LINE,10,None)
            self.box(x+(17 if on else 3),231,14,13,RAIL if on else BODY,8,None)
            self.txt(x+43,237,title,15,FG if on else MUT,True,107)
            self.hit(x-4,216,151,42,partial(self.toggle_layer,key))
        self.line(53,266,945,266)
        bars=self.chart.bars
        b=bars[-1-self.chart.offset] if bars else None
        if b:
            if self.chart.offset:self.chip(55,273,141,'回到最新',self.chart.reset,h=31,fg=ACC,bg=ICE,sz=14)
            else:self.txt(55,288,'已收盤  '+stamp(b.t+TF[self.chart.tf])[5:],14,MUT,False,191)
            for j,key in enumerate('ohlc'):
                x=258+143*j
                self.txt(x,288,'開高低收'[j],15,MUT)
                self.txt(x+22,288,money(getattr(b,key)),16,(UP if b.c>=b.o else DOWN) if j==3 else BODY,True,115)
            self.chip(834,273,115,self.chart.range_label(),self.chart.switch_range,h=31,fg=ACC,bg=ICE,sz=14)
        else:self.txt(55,288,'等待已收盤行情',15,MUT)
        self.place(self.chart,47,306,905,397)
        self.chart.repaint()

    def monitor_state(self):
        if self.robot_error:return '處理異常',DOWN
        if self.ex.get()=='Demo':return '合成示意',GOLD
        if not self.auto.get():return '行情暫停',GOLD
        if self.recovering:return '補查中',GOLD
        if self.tick and abs(now_ms()-self.tick['ts'])>30000:return '報價延遲',GOLD
        if self.dashboard_price() is None or not self.report:return '等待資料',GOLD
        if not self.ledger.cfg['enabled']:return '暫停新倉',GOLD
        return '運行中',UP

    def draw_position(self,pos,plans):
        self.box(982,203,423,194)
        self.txt(1003,232,'機器人持倉',20,GOLD,True,187)
        status,color=self.monitor_state()
        self.txt(1382,232,'●  '+status,15,color,True,160,'e')
        self.line(1003,254,1384,254)
        if not pos:
            self.chip(1003,266,77,'空倉',h=30,bg=ICE,fg=ACC)
            self.txt(1097,281,'候選區間  /  USDT',16,MUT,w=280)
            if not plans:
                self.txt(1003,342,'等待可用的行情與判斷',17,MUT,w=375)
            for i,plan in enumerate(plans):
                y=321+42*i
                col=UP if plan['side']==1 else DOWN
                self.txt(1003,y,'候選做'+side(plan['side'])[0],16,col,True,91)
                self.txt(1382,y,money(plan['low'])+' – '+money(plan['high']),19,FG,True,281,'e')
            return
        col=UP if pos['s']==1 else DOWN
        self.chip(1003,264,104,'做'+side(pos['s'])[0]+' BTC',h=31,fg=col,bg=GREEN if pos['s']==1 else PINK)
        elapsed=max(0,(now_ms()-pos['opened'])//60000)
        duration='%d 天 %02d 小時 %02d 分'%(elapsed//1440,elapsed//60%24,elapsed%60)
        self.txt(1382,280,duration,15,MUT,False,258,'e')
        price=self.dashboard_price()
        floating=None if price is None else (price-pos['entry'])*pos['s']*pos['left']
        profit='—' if floating is None else '%+.2f U'%floating
        self.metric(1003,316,'浮動損益',profit,178,MUT if floating is None else UP if floating>=0 else DOWN,24)
        self.metric(1200,316,'剩餘數量',('%.7f'%pos['left']).rstrip('0').rstrip('.')+' BTC',182,FG,20)
        self.txt(1003,378,'均價  '+money(pos['entry']),15,BODY,True,178)
        self.txt(1200,378,'止損  '+money(pos['stop']),15,BODY,True,183)

    def draw_decision(self,pos,plans):
        self.box(982,409,423,132)
        self.txt(1003,434,'當前決策',17,BODY,True)
        self.link(1250,434,132,'機器人診斷',self.diagnostics_view)
        if pos:
            name=('持有剩餘' if pos['half'] else '持有')+side(pos['s'])[0]+'單'
            next_target=pos['t2'] if pos['half'] else pos['t1']
            info=('已減倉 50%　第二止盈 ' if pos['half'] else '第一止盈減半  ')+money(next_target)
            detail='追蹤止損 '+money(pos['stop'])+'，監控 4H 反轉與持倉期限。'
        elif plans:
            name=self.reason
            if self.ex.get()=='Demo':name='合成示意  ·  '+self.brain['action']
            messages=[]
            for plan in plans:
                waiting='、'.join(plan['blocks'][:2]) or '通過判斷，等待帳戶條件'
                messages.append(side(plan['side'])+'　'+waiting)
            info,detail=messages
        else:name,info,detail='等待行情',self.reason,self.status.get()
        state,color=self.monitor_state()
        if self.ex.get()!='Demo' and not self.ledger.cfg['enabled'] and not pos:
            name='暫停新倉'
        if state not in ('運行中','合成示意','暫停新倉') or self.recovering or self.robot_error:
            name='持倉監控待確認' if pos else state
            info=self.reason if self.auto.get() else '自動更新已暫停'
            if state=='報價延遲':info='最後報價已超過 30 秒，等待新報價。'
            detail=self.status.get()
        self.txt(1003,465,name,20,GOLD,True,379)
        self.txt(1003,495,info,15,BODY,w=378)
        self.txt(1003,519,detail,15,MUT,w=378)

    def all_fills(self):
        self.open_desk(4)
        self.desk.logs('結算')

    def draw_timeline(self,pos):
        self.box(982,553,423,162)
        self.txt(1003,577,'最新操作',17,FG,True)
        self.link(1267,577,116,'全部紀錄',self.all_fills)
        records=[]
        if self.ex.get()!='Demo':
            if pos:records.extend((pos,ev) for ev in reversed(pos['events']))
            for trade in self.history14.within(self.ex.get(),0,math.inf):
                if len(records)>=2:break
                records.extend((trade,ev) for ev in reversed(trade['events']))
        if not records:
            note='Demo 只顯示候選，實際模擬使用交易所行情。' if self.ex.get()=='Demo' else '尚無成交，符合條件後會在圖上標記。'
            self.txt(1003,623,note,16,MUT,w=375)
        for i,(trade,ev) in enumerate(records[:2]):
            when,reason,price,qty,change=ev
            y=606+28*i
            self.box(1003,y-4,8,8,UP if i==0 else MUT,4,None)
            self.txt(1020,y,stamp(when)[5:],14,MUT,w=103)
            self.txt(1132,y,reason,15,BODY,True,134)
            self.txt(1381,y,money(price),15,FG,True,103,'e')
            self.hit(1000,y-13,383,26,partial(self.show_executions,[(trade,ev)]))
        self.chip(1003,658,181,'查看依據',self.view_reasons,h=41,fg=GOLD)
        self.chip(1197,658,186,'詢問 AI',partial(self.open_desk,2),h=41,fg=BG,bg=GOLD)

    def draw_account(self,pos):
        hist=self.history14
        balance=self.ledger.book['cash']
        price=self.dashboard_price()
        pnl=(price-pos['entry'])*pos['s']*pos['left'] if pos and price is not None else 0 if not pos else None
        equity=balance+pnl if pnl is not None else None
        count=len(hist.trades)
        rate='%.1f%%'%(100*hist.wins/count) if count else '—'
        realized=balance-1000
        metrics=[('總帳初始資金','1,000 U',FG),
                 ('帳戶權益',money(equity)+' U' if equity is not None else '—',FG),
                 ('累計報酬率','%+.2f%%'%((equity/1000-1)*100) if equity is not None else '—',MUT if equity is None else UP if equity>=1000 else DOWN),
                 ('已平倉',str(count)+' 筆',FG),('勝率',rate,FG),
                 ('已實現損益','%+.2f U'%realized,UP if realized>=0 else DOWN),
                 ('平倉最大回撤','%.2f%%'%(hist.drawdown*100),DOWN if hist.drawdown else BODY)]
        self.box(34,730,1371,93)
        for i,(name,value,col) in enumerate(metrics):
            x=55+i*195
            if i:self.line(x-16,748,x-16,806)
            self.metric(x,757,name,value,163,col,22)
        self.hit(34,730,1371,93,partial(self.open_desk,3))

    def home(self):
        if self.classic_view:
            self.chart.repaint()
            super().home()
            return
        self.history14.sync()
        self.chart_controls()
        position=self.live_position()
        self.draw_position(position,self.dashboard_plans())
        self.draw_decision(position,self.dashboard_plans())
        self.draw_timeline(position)
        self.draw_account(position)

    def refresh_desk(self):
        if self.section==3 and self.desk and self.history14.last_id!=getattr(self.desk,'last_perf',None):self.desk.performance()

    def open_desk(self,i):
        if i not in (1,2,3,4,5,6,7):return
        if self.desk is None:self.desk=Desk(self)
        self.section=i
        self.detail=None
        self.c.focus_set()
        self.desk.activate(i)
        self.queue_draw()



def strip_row(parent):
    row=tk.Frame(parent,bg=PANEL)
    row.pack(fill='x',padx=14,pady=7)
    return row

def button(row,label,cmd,main=False):
    w=tk.Button(row,text=label,command=cmd,font=('Microsoft JhengHei UI',10,'bold'),padx=10,pady=5,
                relief='flat',cursor='hand2',bg=GOLD if main else TILE,fg=BG if main else FG,
                activebackground=ACC,activeforeground=BG,borderwidth=0)
    w.pack(side='left',padx=(0,7))
    return w

def label(row,title,color=BODY,size=11):
    w=tk.Label(row,text=title,font=('Microsoft JhengHei UI',size,'bold'),bg=PANEL,fg=color,anchor='w')
    w.pack(side='left',padx=5)
    return w

def field(row,value='',width=15,hide=False):
    box=tk.Entry(row,bg=RAIL,fg=FG,insertbackground=FG,relief='flat',show='*' if hide else '',
                 width=width,font=('Microsoft JhengHei UI',11))
    box.insert(0,str(value))
    box.pack(side='left',padx=4,ipady=4)
    return box

def check(row,title,var):
    tk.Checkbutton(row,text=title,variable=var,selectcolor=RAIL,bg=PANEL,fg=BODY,activeforeground=FG,
                   activebackground=PANEL,font=('Microsoft JhengHei UI',10)).pack(side='left',padx=4)

def area(parent,rows=9,expand=True):
    frame,t=readonly(parent,wrap='char',height=rows)
    frame.pack(fill='both',expand=expand,padx=14,pady=6)
    return t

class Portfolio:
    def __init__(self,desk):
        self.desk=desk
        self.a=desk.app
        self.fields={}
        self.filter='全部'
        self.offset=0
        self.index=0
        self.notice=''
        self.pending=None
        self.photo=None
        self.images=[]
        self.path_index=0
        self.fills=[];self.initial_stop='';self.exchange='';self.fill_offset=0
        self.asset='BTC';self.qty_unit='USDT'
        self.fill_fields={k:tk.Entry(self.a.c,bg=RAIL,fg=FG,insertbackground=FG,bd=0,highlightthickness=0) for k in ('date','price','qty','fee','funding')}
        self.fill_reset()
        self.month=datetime.datetime.now().strftime('%Y-%m');self.scope='全部';self.day='';self.day_offset=0
        self.analytics_rows=[];self.analytics_note=''
        for key in ('title date strategy low high stop t1 t2 t3 margin leverage period entry qty exit fees funding end').split():
            color=DOWN if key=='stop' else UP if key in ('t1','t2','t3') else FG
            widget=tk.Entry(self.a.c,bg=RAIL,fg=color,insertbackground=FG,bd=0,highlightthickness=0)
            widget.bind('<KeyRelease>',self.changed)
            self.fields[key]=widget
        for key in ('logic','confirm','invalid','review','alternative'):
            self.fields[key]=tk.Text(self.a.c,bg=RAIL,fg=FG,insertbackground=FG,bd=0,highlightthickness=0,wrap='char',undo=True)
        self.load(next(iter(desk.items),None))

    def changed(self,event):
        self.notice=''
        self.a.queue_draw()

    def values(self):
        d={}
        for k,w in self.fields.items():
            d[k]=w.get('1.0','end-1c') if isinstance(w,tk.Text) else w.get().strip()
        if self.qty_unit=='USDT' and d['qty']:
            d['qty']=to_coin(d['qty'],d['entry'])
        return dict(d,asset=self.asset,direction=self.direction,status=self.status,files=self.images.copy(),exchange=self.exchange,initial_stop=self.initial_stop,fills=copy.deepcopy(self.fills))

    def load(self,key,data=None):
        v=self.desk.items.get(key,data or {})
        self.key=key
        self.asset=v.get('asset','BTC' if key is not None else self.a.asset)
        self.direction=v.get('direction','多')
        self.status=v.get('status','計畫中')
        self.images=list(v.get('files',[]))
        self.exchange=v.get('exchange','' if key is not None or self.a.ex.get()=='Demo' else self.a.ex.get())
        self.fills=copy.deepcopy(v.get('fills',[]))
        self.initial_stop=v.get('initial_stop','')
        self.fill_offset=0
        self.fill_reset()
        self.photo=None
        self.path_index=self.index=0
        self.pending=None
        self.notice=''
        for name,w in self.fields.items():
            default=stamp(now_ms()) if name=='date' else ''
            value=str(v.get(name,default))
            if name=='qty' and self.qty_unit=='USDT':value=to_quote(value,v.get('entry',''))
            if isinstance(w,tk.Text):
                w.delete('1.0','end')
                w.insert('1.0',value)
                w.edit_reset()
            else:
                w.delete(0,'end')
                w.insert(0,value)
        self.baseline=self.values()
        self.a.queue_draw()

    def switch(self,key=None,data=None):
        self.a.open_desk(1)
        if self.values()!=self.baseline:
            self.pending=('捨棄目前修改？',partial(self.load,key,data))
        else:self.load(key,data)
        self.a.queue_draw()

    def save(self):
        try:
            v=validate_personal(self.values())
            if v['status']=='已平倉' and not v['end']:v['end']=stamp(now_ms())
            ident=self.desk.db.save_personal(self.key,v)
            self.desk.items=dict(self.desk.db.records())
            self.filter='全部'
            self.offset=list(self.desk.items).index(ident)//4*4
            self.load(ident)
            self.notice='已儲存至本機'
        except Exception as exc:self.notice=str(exc)
        self.a.queue_draw()

    def remove(self):
        with self.desk.db.db:
            self.desk.db.db.execute('DELETE FROM personal WHERE id=?',(self.key,))
        self.desk.items=dict(self.desk.db.records())
        self.offset=0
        self.filter='全部'
        self.load(next(iter(self.desk.items),None))

    def select_filter(self,name):
        self.filter=name
        self.offset=0

    def cards(self):
        a=self.a
        items=self.desk.items
        if getattr(self,'cached_items',None) is not items:
            self.cached_items=items;self.cached_nets=[r['net'] for r in journal_metrics(items.items())]
        nets=self.cached_nets
        total=sum(nets)
        rate='%.1f%%'%(100*sum(n>1e-8 for n in nets)/len(nets)) if nets else '—'
        a.txt(36,118,'我的交易',29,FG,True)
        a.chip(700,96,145,'績效 / 日曆',self.analytics_open,fg=ACC)
        if self.desk.has_journal:a.chip(860,96,145,'舊版日誌',partial(a.open_desk,6))
        a.chip(1030,96,145,'匯出紀錄',self.desk.export_records)
        a.primary(1197,92,207,'＋ 新增交易',self.switch)
        a.box(34,155,1371,94)
        for i,(title,val,color) in enumerate([('已實現損益','%+.2f U'%total,UP if total>=0 else DOWN),
                ('已平倉',str(len(nets))+' 筆',FG),('勝率',rate,FG),
                ('計畫中',str(sum(v['status']=='計畫中' for v in items.values()))+' 筆',GOLD)]):
            x=63+339*i
            if i:a.line(x-27,172,x-27,233)
            a.metric(x,182,title,val,292,color,24)
        a.box(34,267,463,566)
        for i,name in enumerate(('全部','計畫中','持倉中','已平倉','已取消')):
            a.chip(49+87*i,283,82,name,partial(self.select_filter,name),self.filter==name,h=36,sz=15)
        rows=[(k,v) for k,v in items.items() if self.filter in ('全部',v['status'])]
        for i,(k,v) in enumerate(rows[self.offset:self.offset+4]):
            y=333+i*111
            chosen=k==self.key
            col=UP if v['direction']=='多' else DOWN
            a.box(49,y,432,100,WARM if chosen else RAIL,12,GOLD if chosen else LINE)
            a.box(61,y+15,5,70,col,3,None)
            a.txt(80,y+29,v.get('asset','BTC')+' · '+v['title'],19,FG,True,219)
            a.chip(304,y+13,44,v['direction'],fg=col,bg=GREEN if col==UP else PINK,h=30)
            a.chip(361,y+13,104,v['status'],sel=chosen,h=30,sz=15)
            net=personal_result(v)
            amount='%+.2f U'%net if net is not None else str(v.get('date',''))[:10]
            a.txt(80,y+71,str(v.get('low') or '—')+' – '+str(v.get('high') or '—'),17,BODY,w=244)
            a.txt(464,y+71,amount,16,MUT if net is None else UP if net>=0 else DOWN,True,132,'e')
            a.hit(49,y,432,100,partial(self.switch,k))
        if not rows:a.txt(265,499,'目前沒有符合條件的紀錄',18,MUT,False,391,'center')
        if self.offset:a.chip(53,784,99,'上一頁',partial(setattr,self,'offset',self.offset-4),h=34)
        if self.offset+4<len(rows):a.chip(378,784,99,'下一頁',partial(setattr,self,'offset',self.offset+4),h=34)
        a.txt(265,801,'%d / %d'%(self.offset//4+1,max(1,(len(rows)+3)//4)),15,MUT,False,95,'center')

    def attach(self):
        for name in filedialog.askopenfilenames(parent=self.a.root,filetypes=[('圖片','*.png *.jpg *.jpeg *.webp *.bmp')]):
            if name not in self.images:self.images.append(name)
        if self.images:self.picture(len(self.images)-1)

    def picture(self,i):
        self.photo=None
        self.notice=''
        if not self.images:return
        self.path_index=i%len(self.images)
        path=self.images[self.path_index]
        try:
            width,height=int(765*self.a.sx),int(233*self.a.sy)
            try:
                from PIL import Image,ImageTk
                with Image.open(path) as img:
                    img.thumbnail((width,height))
                    self.photo=ImageTk.PhotoImage(img)
            except ImportError:
                img=tk.PhotoImage(file=path)
                self.photo=img.subsample(max(1,math.ceil(max(img.width()/width,img.height()/height))))
        except Exception:self.notice='請確認檔案位置或使用 PNG 圖片'
        self.a.queue_draw()

    def detach(self):
        self.images.pop(self.path_index)
        self.picture(0)

    def tab(self,i):
        self.index=i
        self.notice=''
        if i==3:self.picture(self.path_index)

    def estimate(self):
        v=self.values()
        try:
            if v['fills']:
                f=fills_result(v)
                text='已結算淨額 '+money(f['net'])+' U · 剩餘 '+format(f['qty'],'.8g')+' '+self.asset
                if f['qty'] and v['exchange']==self.a.ex.get() and self.a.ex.get()!='Demo':
                    px=self.a.asset_price(self.asset)
                    if px is not None:text+=' · 浮動 '+money((px-f['remaining_entry'])*f['qty']*(1 if v['direction']=='多' else -1))+' U'
                return text
            if self.status=='已平倉':return '本筆淨損益  %+.3f U'%personal_result(validate_personal(v))
            if self.status=='持倉中' and self.exchange==self.a.ex.get() and self.a.ex.get()!='Demo':
                price=self.a.asset_price(self.asset)
                if price is not None and v['entry'] and v['qty']:
                    pnl=(price-float(v['entry']))*float(v['qty'])*(1 if self.direction=='多' else -1)
                    return self.a.ex.get()+'    現價 '+money(price)+'    浮動損益 %+.2f U（未計費用）'%pnl
            s=1 if self.direction=='多' else -1
            price=float(v['entry'] or v['high' if s==1 else 'low'])
            risk=(price-float(v['stop']))*s
            gain=(float(v['t1'])-price)*s
            if min(price,risk,gain)<=0:return '請檢查方向、止損和第一目標'
            qty=float(v['qty']) if v['qty'] else float(v['margin'] or 0)*float(v['leverage'] or 1)/price
            return '第一目標 %.2fR'%(gain/risk)+('　風險 %.2f U　收益 %.2f U（未計成本）'%(risk*qty,gain*qty) if qty else '')
        except ValueError:return '填寫進場、止損與第一目標可試算盈虧比'

    def draw(self):
        self.cards()
        a=self.a
        a.box(515,267,890,566)
        a.edit(self.fields['title'],539,283,273,46)
        a.chip(825,285,87,self.asset+' ▾',self.choose_asset,h=41,sz=15)
        a.edit(self.fields['date'],925,283,225,46)
        a.chip(1163,285,215,self.status+'  ▾',self.choose_status,True,h=41)
        for i,name in enumerate(('交易計畫','實際成交','交易復盤','截圖','分批成交')):
            a.chip(539+i*168,340,156,name,partial(self.tab,i),self.index==i,bg=WARM if self.index==i else PANEL,sz=18)
        a.line(539,390,1380,390)
        if self.index in (0,1):
            groups=[('direction','方向'),('low','進場下限'),('high','進場上限'),('stop','止損'),('t1','第一止盈'),('t2','第二止盈')] if self.index==0 else [
                ('entry','實際進場均價'),('qty','數量 '+(self.asset if self.qty_unit=='COIN' else 'USDT')),('exit','實際出場均價'),
                ('margin','保證金 U'),('leverage','槓桿倍數'),('period','預計持倉時間'),
                ('fees','手續費合計 U'),('funding','資金費收正付負'),('end','結算時間'),('t3','第三止盈（選填）')]
            for i,(key,title) in enumerate(groups):
                x,y=539+284*(i%3),(400+70*(i//3) if self.index==0 else 408+83*(i//3))
                a.txt(x,y,title,16,BODY,True)
                if key=='direction':
                    for j,d in enumerate('多空'):
                        on=self.direction==d
                        a.chip(x+j*135,y+16,129,'做'+d,partial(setattr,self,'direction',d),h=46,
                               fg=(UP if j==0 else DOWN) if on else MUT,bg=(GREEN if j==0 else PINK) if on else TILE)
                else:
                    a.edit(self.fields[key],x,y+16,266,46)
                    if key=='qty':a.chip(x+168,y-11,98,'切換單位',self.toggle_unit,h=24,sz=12)
        if self.index==1 and self.fills:a.txt(539,732,'實際均價與費用由分批成交計算，請至分批成交修改。',14,ACC,w=830)
        if self.index==4:self.draw_fills()
        if self.index==0:
            a.chip(539,535,141,(self.exchange or '交易所')+' ▾',self.choose_exchange,h=30,sz=14)
            a.txt(694,550,'策略',14,MUT)
            a.edit(self.fields['strategy'],748,535,629,32)
        if self.index==2:
            a.txt(539,413,'替代劇本',16,BODY,True)
            a.edit(self.fields['alternative'],635,400,742,82)
        if self.index in (0,2):
            for i,(key,title) in enumerate([('logic','進場理由'),('invalid','失效條件')] if self.index==0 else [('confirm','確認條件'),('review','交易復盤')]):
                h=74 if self.index==0 else 112
                y=(572 if self.index==0 else 490)+i*(h+8)
                a.txt(539,y+25,title,16,BODY,True)
                a.edit(self.fields[key],635,y,742,h)
        if self.index==3:
            a.chip(540,405,141,'連結圖片',self.attach)
            if self.images:
                a.chip(697,405,100,'上一張',partial(self.picture,self.path_index-1))
                a.chip(814,405,100,'下一張',partial(self.picture,self.path_index+1))
                a.chip(931,405,147,'移除連結',self.detach)
                a.txt(540,464,'%d / %d   '%(self.path_index+1,len(self.images))+self.images[self.path_index],15,MUT,w=830)
                if self.photo:a.c.create_image(955*a.sx,602*a.sy,image=self.photo)
        a.line(540,739,1380,739)
        if self.pending:
            msg,act=self.pending
            a.txt(541,783,msg,18,GOLD,True,w=485)
            a.chip(1060,762,143,'返回編輯',partial(setattr,self,'pending',None))
            a.primary(1222,759,156,'確認',act)
        else:
            a.txt(540,757,self.notice or self.estimate(),15,GOLD if self.notice else ACC,w=830)
            if self.key:a.chip(540,779,98,'刪除',partial(setattr,self,'pending',('刪除這筆個人紀錄？',self.remove)),fg=DOWN,bg=PINK)
            a.chip(1035,779,141,'取消',partial(self.load,self.key or next(iter(self.desk.items),None)))
            a.primary(1194,774,185,'儲存變更' if self.key else '儲存計畫',self.save)


    def event_type(self):
        self.a.popup_choices(539,[(k,partial(setattr,self,'fill_kind',k)) for k in ('進場','出場','移動止損','資金費')],453)

    def fill_apply(self):
        try:
            e={k:w.get().strip() for k,w in self.fill_fields.items()}
            e['kind']=self.fill_kind
            if e['kind'] in ('進場','出場') and self.qty_unit=='USDT':
                e['qty']=to_coin(e['qty'],e['price'])
                if e['qty']=='!':raise ValueError('請輸入有效成交價與 USDT 名義金額')
            if not self.fills and self.key and self.baseline.get('entry') and not self.baseline.get('fills'):
                if not messagebox.askyesno(APP,'原有手動均價紀錄將由完整的分批成交序列重新計算。請記錄全部成交、費用及資金費。原紀錄在儲存前不會被更動。'):return
            proposed=copy.deepcopy(self.fills)
            if self.fill_selected is None:proposed.append(e)
            else:proposed[self.fill_selected]=e
            v=self.values()
            if not self.fills and not self.initial_stop:self.initial_stop=v['stop']
            v.update(fills=proposed,initial_stop=self.initial_stop)
            f=fills_result(v)
            self.fills=proposed
            self.status='已平倉' if f['closed'] else '持倉中'
            self.fill_offset=max(0,(len(proposed)-1)//4*4)
            self.fill_reset()
            self.notice='成交已加入，請儲存交易'
        except Exception as ex:self.notice=str(ex)
        self.a.queue_draw()

    def fill_reset(self):
        self.fill_selected=None
        self.fill_kind='進場'
        for k,w in self.fill_fields.items():
            w.delete(0,'end');w.insert(0,stamp(now_ms()) if k=='date' else '')

    def fill_edit(self,i):
        e=self.fills[i]
        self.fill_selected=i;self.fill_kind=e['kind']
        for k,w in self.fill_fields.items():
            w.delete(0,'end');w.insert(0,to_quote(e.get('qty',''),e.get('price','')) if k=='qty' and self.qty_unit=='USDT' else e.get(k,''))
        self.a.queue_draw()

    def fill_delete(self):
        if self.fill_selected is None:return
        proposed=self.fills[:self.fill_selected]+self.fills[self.fill_selected+1:]
        try:
            if proposed:
                f=fills_result(dict(self.values(),fills=proposed))
                self.status='已平倉' if f['closed'] else '持倉中'
            else:
                self.status='計畫中';self.initial_stop=''
                for k in ('entry','qty','exit','fees','funding','end'):self.fields[k].delete(0,'end')
            self.fills=proposed;self.fill_offset=max(0,min(self.fill_offset,(len(proposed)-1)//4*4))
            self.fill_reset();self.notice='已移除該筆，儲存後生效'
        except Exception as ex:self.notice=str(ex)
        self.a.queue_draw()

    def draw_fills(self):
        a=self.a
        a.chip(539,408,125,self.fill_kind+' ▾',self.event_type,h=36)
        for i,(k,title,width) in enumerate((('date','時間',211),('price','價格',113),('qty',self.asset if self.qty_unit=='COIN' else '數量 USDT',113),('fee','費用 U',100),('funding','資金費 U',109))):
            x=676+sum((221,123,123,110,119)[:i])
            a.txt(x,407,title,13,MUT)
            a.edit(self.fill_fields[k],x,420,width,34)
        a.chip(539,468,116,'新增' if self.fill_selected is None else '更新成交',self.fill_apply,h=35,fg=GOLD)
        a.chip(668,468,98,'清空輸入',self.fill_reset,h=35)
        if self.fill_selected is not None:a.chip(778,468,100,'移除這筆',self.fill_delete,h=35,fg=DOWN)
        a.txt(948,486,'資金費：收入＋／支出－',13,MUT,w=280)
        a.chip(1242,468,135,'切換數量單位',self.toggle_unit,h=35,sz=14)
        a.line(539,513,1380,513)
        a.txt(549,530,'時間 / 操作',14,MUT)
        a.txt(1010,530,'價格 / '+(self.asset if self.qty_unit=='COIN' else 'USDT'),14,MUT)
        a.txt(1364,530,'費用 / 資金費',14,MUT,anchor='e')
        for j,e in enumerate(self.fills[self.fill_offset:self.fill_offset+4]):
            i=self.fill_offset+j;y=550+j*39
            a.box(540,y,838,34,ICE if i==self.fill_selected else RAIL,5,None)
            a.txt(550,y+17,e.get('date','')+'  '+e['kind'],14,FG,w=385)
            a.txt(956,y+17,str(e.get('price',''))+' / '+str(to_quote(e.get('qty',''),e.get('price','')) if self.qty_unit=='USDT' else e.get('qty','')),14,BODY,w=230)
            a.txt(1361,y+17,str(e.get('fee','') or '0')+' / '+str(e.get('funding','') or '0'),14,MUT,anchor='e')
            a.hit(540,y,838,34,partial(self.fill_edit,i))
        if not self.fills:a.txt(955,610,'逐筆記錄進場、分批出場、移動止損和資金費',17,MUT,anchor='center')
        if self.fill_offset:a.chip(540,710,100,'上一頁',partial(setattr,self,'fill_offset',self.fill_offset-4),h=28)
        if self.fill_offset+4<len(self.fills):a.chip(1278,710,100,'下一頁',partial(setattr,self,'fill_offset',self.fill_offset+4),h=28)

    def period_rows(self):
        rows=self.analytics_rows
        if self.scope=='全部':return rows
        if self.scope=='本年':return [r for r in rows if r['closed'] and r['closed'].year==datetime.datetime.now().year]
        return [r for r in rows if r['closed'] and r['closed'].strftime('%Y-%m')==self.month]

    def analytics_open(self):
        self.analytics_rows=journal_metrics(self.desk.items.items())
        self.a.open_desk(7)

    def change_month(self,delta):
        yy,mm=map(int,self.month.split('-'));n=yy*12+mm-1+delta
        self.month='%04d-%02d'%(n//12,n%12+1);self.scope='月份';self.day='';self.day_offset=0
        self.a.queue_draw()

    def copy_review(self,limit=0):
        rows=self.period_rows()
        if limit:rows=self.analytics_rows[-limit:]
        s=journal_stats(rows)
        text='請檢討下列個人 BTC 交易紀錄。分析勝負、進場條件、遵守計畫、過早退出或持倉紀律。資料不足請指出，不要假設沒有記錄的行為。\n'
        text+=stats(rows)+'\n'
        for r in rows:
            v=r['item']
            text+='\n'+str(v.get('title',''))+' '+str(v.get('direction',''))+' '+str(v.get('strategy',''))+' '+str(v.get('date',''))+' → '+str(v.get('end',''))+' 淨損益 '+money(r['net'])+' U\n'
            text+='交易所 '+str(v.get('exchange') or '未指定')+' 進場 '+str(v.get('entry',''))+' 出場 '+str(v.get('exit',''))+' BTC '+str(v.get('qty',''))+' 止損 '+str(v.get('stop',''))+' 止盈 '+str(v.get('t1',''))+'/'+str(v.get('t2',''))+' 手續費 '+str(v.get('fees',''))+' 資金費 '+str(v.get('funding',''))+'\n'
            for k,name in [('logic','理由'),('confirm','確認'),('invalid','失效'),('alternative','替代劇本'),('review','復盤')]:
                if v.get(k):text+=name+'：'+str(v[k])+'\n'
            if v.get('fills'):text+='成交：'+encode(v['fills'])+'\n'
        self.a.root.clipboard_clear();self.a.root.clipboard_append(text)
        self.analytics_note='已複製 '+str(len(rows))+' 筆，可手動貼到 AI；未自動傳送'
        self.a.queue_draw()

    def day_open(self,day):
        self.day=day;self.day_offset=0
        self.a.queue_draw()

    def analytics(self):
        import calendar
        a=self.a
        rows=self.period_rows();s=journal_stats(rows)
        a.txt(36,117,'交易績效',29,FG,True)
        for i,scope in enumerate(('全部','本年','月份')):
            a.chip(415+105*i,99,96,scope,partial(setattr,self,'scope',scope),self.scope==scope,h=36)
        a.chip(760,99,126,'複製摘要',self.copy_review,h=36,fg=ACC)
        a.chip(899,99,126,'最近 10 筆',partial(self.copy_review,10),h=36)
        a.chip(1037,99,126,'最近 30 筆',partial(self.copy_review,30),h=36)
        a.chip(1180,99,225,'返回我的交易',partial(a.open_desk,1),h=36,fg=GOLD)
        a.box(34,155,1371,94)
        specs=[('淨損益',money(s['net'])+' U',UP if s['net']>=0 else DOWN),('勝率',('%.1f%%'%s['winrate']) if s['n'] else '—',FG),
               ('平均獲利 / 虧損',money(s['payoff']),FG),('平均持有天數',money(s['days']),FG),('最大已結算回撤',money(s['dd'])+' U',DOWN)]
        for i,(name,val,col) in enumerate(specs):a.metric(58+271*i,182,name,val,250,col,24)
        a.box(34,263,818,284)
        a.txt(53,289,'累計已實現損益',19,FG,True)
        a.txt(830,289,'%d 筆 · %d 勝 / %d 敗 / %d 平'%(s['n'],s['wins'],s['losses'],s['n']-s['wins']-s['losses']),15,MUT,anchor='e')
        lo,hi=min(s['curve']),max(s['curve']);span=max(hi-lo,1)
        x=lambda i:100+706*i/max(1,s['n'])
        y=lambda v:491-161*(v-lo)/span
        for i in range(5):
            val=lo+span*i/4;a.line(100,y(val),808,y(val));a.txt(93,y(val),money(val),12,MUT,anchor='e')
        pts=[v for i,n in enumerate(s['curve']) for v in (x(i)*a.sx,y(n)*a.sy)]
        if len(pts)>2:a.c.create_line(*pts,fill=UP if s['net']>=0 else DOWN,width=2)
        else:a.txt(453,412,'尚無已平倉資料',17,MUT,anchor='center')
        a.txt(54,524,'初始 R 平均 '+money(s['rr'])+'  ·  最長連敗 '+str(s['streak'])+' 筆',15,MUT)
        a.box(34,559,818,274)
        a.txt(54,585,'多空與策略表現',19,FG,True)
        group={}
        for r in rows:group.setdefault(r['item'].get('strategy') or '未分類',[]).append(r)
        seq=[(d,[r for r in rows if r['item'].get('direction')==d]) for d in ('多','空')]
        seq+=sorted(group.items(),key=lambda x:-len(x[1]))[:4]
        for j,(name,recs) in enumerate(seq):
            v=journal_stats(recs);yy=618+j*30
            a.txt(56,yy,name,15,FG,w=265);a.txt(345,yy,str(v['n'])+' 筆',14,MUT)
            a.txt(508,yy,('%.1f%%'%v['winrate']) if recs else '—',14,BODY)
            a.txt(813,yy,money(v['net'])+' U',15,UP if v['net']>=0 else DOWN,anchor='e')
        a.box(868,263,537,570)
        a.chip(890,278,55,'‹',partial(self.change_month,-1),h=34)
        a.txt(1136,296,self.month,20,FG,True,anchor='center')
        a.chip(1328,278,55,'›',partial(self.change_month,1),h=34)
        yy,mm=map(int,self.month.split('-'))
        grouped={}
        activity={}
        for ident,v in self.desk.items.items():
            dates={v.get('date',''),v.get('end','')}|{e.get('date','') for e in v.get('fills',[])}
            for d in {t.strftime('%Y-%m-%d') for raw in dates if (t:=trade_time(raw)) is not None}:
                activity.setdefault(d,[]).append((ident,v))
        for r in self.analytics_rows:
            if r['closed']:grouped.setdefault(r['closed'].strftime('%Y-%m-%d'),[]).append(r)
        for j,n in enumerate('一二三四五六日'):a.txt(924+j*70,337,n,15,MUT,anchor='center')
        for i,n in enumerate(calendar.Calendar().itermonthdays(yy,mm)):
            if not n:continue
            d='%s-%02d'%(self.month,n);rec=grouped.get(d,[]);v=sum(r['net'] for r in rec)
            x0=890+i%7*70;y0=352+i//7*55
            a.box(x0,y0,66,51,ICE if self.day==d else GREEN if rec and v>=0 else PINK if rec else RAIL,7,None)
            a.txt(x0+33,y0+13,str(n),15,FG,anchor='center')
            if rec:a.txt(x0+33,y0+35,'%+.0f'%v,13,UP if v>=0 else DOWN,anchor='center',w=64)
            elif d in activity:a.txt(x0+33,y0+35,str(len(activity[d]))+' 筆',13,ACC,anchor='center')
            a.hit(x0,y0,66,51,partial(self.day_open,d))
        a.txt(890,700,self.day or '選擇日期查看當日交易',16,FG,True)
        dayrows=activity.get(self.day,[])
        if self.day_offset:a.chip(1235,683,65,'上一頁',partial(setattr,self,'day_offset',self.day_offset-3),h=28,sz=13)
        if self.day_offset+3<len(dayrows):a.chip(1310,683,75,'下一頁',partial(setattr,self,'day_offset',self.day_offset+3),h=28,sz=13)
        for i,(ident,v) in enumerate(dayrows[self.day_offset:self.day_offset+3]):
            yy=730+i*28
            a.txt(892,yy,v.get('title','交易'),15,BODY,w=340)
            net=next((r['net'] for r in grouped.get(self.day,[]) if r['id']==ident),None)
            a.txt(1380,yy,money(net)+' U' if net is not None else v.get('status',''),15,MUT if net is None else UP if net>=0 else DOWN,anchor='e')
            a.hit(890,yy-12,495,25,partial(self.switch,ident))
        a.txt(55,818,self.analytics_note,13,ACC,w=765)

    def choose_asset(self):
        self.a.popup_choices(825,[(n,partial(setattr,self,'asset',n)) for n in ASSETS],330)

    def toggle_unit(self):
        next_unit='COIN' if self.qty_unit=='USDT' else 'USDT'
        pairs=[(self.fields['qty'],self.fields['entry']),(self.fill_fields['qty'],self.fill_fields['price'])]
        pending=[]
        for qty,px in pairs:
            value=qty.get().strip()
            if not value:continue
            converted=(to_coin(value,px.get()) if next_unit=='COIN' else to_quote(value,px.get()))
            if converted=='!':
                self.notice='切換前請先輸入有效成交均價'
                self.a.queue_draw()
                return
            pending.append((qty,converted))
        for field,value in pending:field.delete(0,'end');field.insert(0,value)
        self.qty_unit=next_unit
        self.notice=''
        self.a.queue_draw()

    def choose_exchange(self):
        self.a.popup_choices(539,[(n,partial(setattr,self,'exchange',n)) for n in ('OKX','Binance','其他')],568)

    def choose_status(self):
        names=('計畫中','持倉中','已平倉','已取消')
        self.a.popup_choices(1163,[(n,partial(setattr,self,'status',n)) for n in names],330)

class Desk(tk.Frame):
    names={1:'我的交易',2:'詢問 AI',3:'模擬績效',4:'機器人紀錄',5:'設定',6:'我的交易 · 舊版日誌',7:'個人績效'}

    def __init__(self,app):
        super().__init__(app.c,bg=PANEL)
        self.app=app
        self.db=app.ledger
        self.pages={i:tk.Frame(self,bg=PANEL) for i in (2,3,4,5,6)}
        ai,chart,log,settings,archive=self.pages.values()
        self.import_old(app.state)
        self.items=dict(self.db.records())
        self.portfolio=Portfolio(self)
        journal=app.state.get('journal') or []
        self.has_journal=bool(journal)
        if self.has_journal:
            button(strip_row(archive),'返回我的交易',partial(app.open_desk,1))
            notes=area(archive)
            settext(notes,'\n\n'.join(str(x.get('exchange',''))+'  '+(stamp(x['time']) if isinstance(x.get('time'),(int,float)) else '')+'\n'+str(x.get('text','')) for x in journal if isinstance(x,dict)))
        bar=strip_row(ai)
        self.include=tk.BooleanVar(value=False)
        check(bar,'附上本機結論',self.include)
        button(bar,'複製最新行情摘要',self.copy_summary,True)
        button(bar,'預覽摘要',self.preview_summary)
        button(bar,'歷史回覆',lambda:self.logs('AI'))
        bar=strip_row(ai)
        label(bar,'模型')
        self.model=field(bar,self.db.cfg['model'],19)
        label(bar,'API 金鑰')
        self.token=field(bar,'',18,True)
        button(bar,'請雲端 AI 判斷',self.ask)
        label(strip_row(ai),'手動送出才產生 API 費用。金鑰僅在本次執行期間使用，回覆與快照保存於本機。',MUT,10)
        self.answer=area(ai)
        settext(self.answer,app.apiresult or '可直接複製行情摘要，貼到 ChatGPT 詢問。')

        self.rows=[]
        self.curve=tk.Canvas(chart,bg=RAIL,height=139,highlightthickness=0)
        self.curve.pack(fill='x',padx=14,pady=6)
        self.curve.bind('<Configure>',lambda e:self.plot())
        self.result=area(chart)
        bar=strip_row(log)
        for kind in ('結算','進場','判斷','持倉'):
            button(bar,{'結算':'已平倉','進場':'進場','判斷':'決策','持倉':'目前持倉'}[kind],partial(self.logs,kind))
        button(bar,'匯出全部',self.export_audit)
        self.entries=area(log)
        self.options={}
        bar=strip_row(settings)
        self.enable=tk.BooleanVar(value=self.db.cfg['enabled'])
        check(bar,'開啟 BTC 自動模擬進場',self.enable)
        self.bell=tk.BooleanVar(value=app.notify.get())
        check(bar,'符合條件時提醒',self.bell)
        button(bar,'儲存設定',self.save_options,True)
        for i,k in enumerate(CONFIG_LABELS):
            if i%3==0:bar=strip_row(settings)
            label(bar,CONFIG_LABELS[k],MUT)
            self.options[k]=field(bar,self.db.cfg[k],8)
        self.info=area(settings)
        imported=self.db.read('migration190',None)
        prefix=('已保留舊資料：機器人歷史操作 %d 筆，已平倉 %d 筆，個人交易 %d 筆。\n\n'%(imported['audit'],imported['closed'],imported['personal'])) if imported else ''
        settext(self.info,prefix+'單一模擬帳戶　1,000 USDT 起始，單筆持倉。只用公開行情。\n'
                '停用自動進場後仍追蹤止損。暫停首頁行情更新、睡眠或關機期間無法即時監控。\n'
                '第一目標減半並將止損移至進場價，餘倉依 4H 追蹤，最長 30 天。費用與滑價採每側基點。\n'
                '資金費以可取得的歷史記錄估算。5 秒報價取樣可能漏掉瞬間觸價，未模擬清算或委託深度。\n'
                '1 基點等於 0.01%。本程式不會送出真實委託。')
        self.shown_log='結算'

    def activate(self,index):
        for frame in self.pages.values():frame.pack_forget()
        if index in (1,7):return
        self.pages[index].pack(fill='both',expand=True)
        if index==3:self.performance()
        if index==4:self.logs(self.shown_log)
    def import_old(self,state):
        if self.db.read('legacy180',False):return
        rows=[]
        for src in reversed(state.get('tracked') or []):
            if not isinstance(src,dict) or not isinstance(src.get('plan'),dict):continue
            p=src['plan']
            rows.append(dict(title=str(src.get('exchange',''))+' '+str(p.get('kind','原交易計畫')),
                date=stamp(src['time']) if isinstance(src.get('time'),(int,float)) else '',
                direction='空' if p.get('side')==-1 else '多',status='計畫中',
                logic=p.get('reason',''),invalid=p.get('invalidation',''),
                **{k:str(p.get(k,'')) for k in ('low','high','stop','t1','t2')}))
        p=state.get('position')
        if isinstance(p,dict) and p.get('entry') and p.get('qty'):
            rows.append(dict(title=str(p.get('exchange',''))+' 原手動持倉',date='',status='持倉中',
                 direction='空' if p.get('side')==-1 else '多',entry=str(p['entry']),qty=str(p['qty']),
                 low=str(p['entry']),high=str(p['entry']),stop=str(p.get('stop','')),leverage=str(p.get('lev',''))))
        if not rows:return
        with self.db.db:
            for row in rows:self.db.db.execute('INSERT INTO personal(data) VALUES(?)',(encode(row),))
            self.db.put('legacy180',True)

    def clone(self,i):
        a=self.app
        if not a.report:return
        p=a.report['plans'][i]
        v={k:round(p[k],2) for k in ('low','high','stop','t1','t2')}
        v.update(asset='BTC',exchange=a.ex.get() if a.ex.get()!='Demo' else '',direction=side(p['side'])[0],title=a.ex.get()+' '+p['kind'],logic=p['reason'],
                 confirm=p['status'],invalid=p['invalidation'],period='3–10 天')
        self.portfolio.switch(data=v)

    def export_records(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.json',initialfile='BTC-personal-V2.1.0.json')
        if path:save_state(Path(path),list(self.items.values()))

    def export_audit(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.json',initialfile='BTC-paper-V2.1.0.json')
        if path:
            rows=self.db.db.execute('SELECT t,category,data FROM audit ORDER BY id')
            save_state(Path(path),dict(book=self.db.book,history=[[t,c,json.loads(x)] for t,c,x in rows]))

    def snapshot_text(self):
        a=self.app
        if not a.report or not a.tick or not a.brain or (a.ex.get()!='Demo' and not fresh_tick(a.tick)):
            messagebox.showinfo(APP,'請先更新有效行情。',parent=self)
            return
        text=brief(a.ex.get(),a.data,a.report,a.deriv,self.db.book['position'] if a.ex.get()!='Demo' else None)
        if self.include.get():text+='\n本機意見\n'+rationale(a.report,a.brain)
        return text

    def preview_summary(self):
        text=self.snapshot_text()
        if text:settext(self.answer,text)

    def copy_summary(self):
        text=self.snapshot_text()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            settext(self.answer,'已複製至剪貼簿\n\n'+text)

    def ask(self):
        if self.app.inflight:return
        question=self.snapshot_text()
        if not question:return
        model=self.model.get().strip()
        token=self.token.get().strip() or self.app.secret or os.getenv('OPENAI_API_KEY','')
        if not model or not token:return messagebox.showinfo(APP,'請先輸入模型名稱與 API 金鑰。',parent=self)
        settext(self.answer,question)
        if not messagebox.askyesno(APP,'傳送本次行情摘要與模擬持倉至 OpenAI？\n模型 '+model+'，依 API 用量收費。',parent=self):return
        self.app.secret=token
        self.token.delete(0,'end')
        cfg={**self.db.cfg,'model':model}
        with self.db.db:self.db.put('cfg',cfg)
        self.db.cfg=cfg
        self.app.inflight=True
        settext(self.answer,'等待 '+model+' 回覆…')
        work=self.app.pool.submit(cloud_review,model,question,token)
        def done():
            if not work.done():
                self.after(300,done)
                return
            self.app.inflight=False
            try:
                answer=model+'\n'+work.result()
                with self.db.db:self.db.log('AI',answer+'\n\n送出時行情\n'+question)
                self.app.apiresult=answer
                settext(self.answer,answer)
            except Exception as exc:settext(self.answer,str(exc))
        self.after(300,done)

    def plot(self):
        c=self.curve
        c.delete('all')
        values=[1000.]
        for x in self.rows:values.append(values[-1]+x['net'])
        w=c.winfo_width()
        c.create_text(12,16,anchor='w',fill=MUT,text='模擬帳戶已結算權益  /  U     每筆平倉一個點')
        if len(values)<2:
            c.create_text(w/2,74,fill=BODY,text='起始 1,000.00 U　等待第一筆完整平倉')
            return
        points=[]
        bottom,top=min(values),max(values)
        for i,v in enumerate(values):
            points.extend([20+(w-132)*i/(len(values)-1),114-73*(v-bottom)/max(top-bottom,.001)])
        c.create_line(*points,fill=UP if values[-1]>=1000 else DOWN,width=2)
        c.create_text(w-101,points[-1],anchor='w',fill=FG,text=money(values[-1]))

    def performance(self):
        self.last_perf=self.app.history14.last_id
        self.rows=[v for t,v in reversed(self.db.recent('結算',-1))]

        settext(self.result,stats(self.rows)+'\n\n'+'\n'.join(
            stamp(x['closed'])+'　'+x['ex']+'　'+side(x['s'])+'　'+x['reason']+'　%+.3f U'%x['net'] for x in reversed(self.rows)))

    def logs(self,kind):
        self.shown_log=kind
        if self.app.section!=4:
            self.app.open_desk(4)
            return
        if kind=='持倉':return settext(self.entries,position_text(self.db.book['position']))
        lines=[kind+'　最新 200 筆，完整內容可匯出']
        for t,val in self.db.recent(kind):
            body=position_text(val) if kind=='結算' else str(val)
            lines.append(stamp(t)+'\n'+body)
        settext(self.entries,'\n\n'.join(lines) if len(lines)>1 else kind+'　尚無紀錄')

    def save_options(self):
        try:
            cfg={**self.db.cfg,'enabled':self.enable.get(),'bell':self.bell.get()}
            for k,entry in self.options.items():cfg[k]=finite(entry.get(),*BOUNDS[k])
            with self.db.db:
                self.db.put('cfg',cfg)
                self.db.log('設定',cfg)
            self.db.cfg=cfg
            self.app.minr.set(str(cfg['minimum']))
            self.app.notify.set(cfg['bell'])
            self.app.refresh()
            settext(self.info,'已儲存。新倉套用本次設定，既有持倉沿用進場時的費用與滑價。')
        except Exception as exc:messagebox.showerror(APP,str(exc),parent=self)


def self_test():
    checks=[]
    def verify(value,name):
        if not value:raise RuntimeError('自測失敗 '+name)
        checks.append('通過　'+name)
    cfg=DEFAULTS.copy()
    data=demo_data()
    ts=data['15m'][-1].t+TF['15m']
    r=analyze(data,data['15m'][-1].c,2,ts)
    view=evaluate(data,r,{},cfg)
    verify(len(view['plans'])==2 and '失效' in rationale(r,view),'五週期合成行情與雙向決策')
    verify('BTC/USDT' in brief('Demo',data,r,{}),'行情摘要')
    verify(all(b.t+TF[k]<=ts-DAY for k,bars in cut(data,ts-DAY).items() for b in bars),'回放截點排除未收盤資料')
    for sign in (1,-1):
        cfg=DEFAULTS.copy()
        book=new_book()
        stop=50000-sign*1500
        target=50000+sign*3500
        fill,risk,rr=edge_cost(50000,stop,target,sign,cfg)
        p=dict(side=sign,stop=stop,fill=fill,t1=target,t2=50000+sign*5000,token='example',unit_risk=risk,kind='測試',regime='測試')
        enter(book,p,ts,'測試',cfg,'')
        verify(book['position']['qty']*risk<=20.000001 and rr>=2,side(sign)+'成本及風險上限')
        other=copy.deepcopy(book)
        failure=manage(other,ts+1000,Bar(ts,50000,56000,44000,50500,0),history=True)
        verify(failure and -20.01<=failure['net']<0 and failure['gaps'],side(sign)+'同根止損優先')
        closed_cash=other['cash']
        enter(other,p,ts+TF['4H']*2,'測試',cfg,'')
        verify(other['position'] is None and other['cash']==closed_cash,side(sign)+'訊號防重')
        rate=(ts+1000,.001,50000)
        pay_funding(book,ts+2000,[rate,rate],50000)
        verify(len(book['position']['paid'])==1,side(sign)+'資金費防重')
        trade=manage(book,ts+3000,Bar(ts,target,target,target,target,0))
        verify(trade is None and book['position']['half'] and book['position']['stop']==fill,side(sign)+'第一止盈')
        end=p['t2']
        trade=manage(book,ts+4000,Bar(ts,end,end,end,end,0))
        verify(trade and book['position'] is None and abs(book['cash']-1000-trade['net'])<1e-8,side(sign)+'完整平倉淨損益')
        verify('100.0%' in stats([trade]),side(sign)+'整筆勝率')
    ledger=Ledger(':memory:')
    ledger.update(book,finished=trade)
    cache=DashboardHistory(ledger)
    cache.sync()
    cache.sync()
    verify(len(cache.trades)==1 and cache.wins==1 and cache.full(cache.trades[0])['id']==trade['id'],'圖表歷史去重與完整交易')
    verify(len(list(cache.within('測試',ts,ts+5000)))==1 and not list(cache.within('OKX',ts,ts+5000)),'跨來源標記隔離')
    verify(abs(cache.equity-book['cash'])<1e-7,'平倉權益核對')
    verify(marker_column(ts-1,ts,60000,2,True) is None and marker_column(ts+60000,ts,60000,2,True)==1,'成交時間對齊')
    verify(marker_column(ts+120000,ts,60000,2,True)==2 and marker_column(ts+120000,ts,60000,2,False) is None,'即時欄及歷史邊界')
    labels=sorted(distribute_labels([4,4,5,94,96,96],0,100,14))
    verify(labels[0]>=0 and labels[-1]<=100 and all(b-a>=14 for a,b in zip(labels,labels[1:])),'重疊價格標籤分隔')
    verify(ledger.read('book',{})['used']==['example'] and len(ledger.recent('結算'))==1,'帳戶保存與交易識別')
    test=dict(status='已平倉',direction='空',entry='50000',exit='49000',fees='1',funding='0',qty='.01')
    key=ledger.save_personal(None,test)
    test['fees']='2'
    ledger.save_personal(key,test)
    verify(len(ledger.records())==1 and personal_result(ledger.records()[0][1])==8,'個人紀錄編輯、損益')
    ledger.db.close()
    return '\n'.join(checks)


APPID='BTCTradeAnalyst.Python.Desktop'

def migration_sources(base):
    loc=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))
    dirs=[base/'BTCTradeAnalyst-V1.7-Python'/'BTCTradeAnalyst'/'Data',
          base/'Analyst13'/'Data',base/'Analyst13',
          base/'BTC-Trade-Analyst-V1.2-Coach'/'Data',loc/'BTCTradeAnalyst']
    return [d/'paper13.sqlite3' for d in dirs if (d/'paper13.sqlite3').is_file()]

def migrate_database(source,store):
    import tempfile,msvcrt,shutil,hashlib
    from contextlib import closing
    source=Path(source).resolve()
    if store.exists():raise RuntimeError('已有新版資料，停止匯入以避免覆蓋')
    guard=source.parent/'v13.lock'
    def locked_copy(stage):
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(stage/source.name)) as dst:
            # Read-only snapshot, including WAL changes. The old database is untouched.
            src.backup(dst)
            if dst.execute('pragma quick_check').fetchone()!=('ok',):raise RuntimeError('資料庫驗證失敗')
            tables={r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {'config','audit','personal'}<=tables:raise RuntimeError('無法辨識舊版交易資料庫')
            book=dst.execute("SELECT v FROM config WHERE k='book'").fetchone()
            if book:
                b=json.loads(book[0])
                if not isinstance(b,dict) or not {'cash','position','used','last','source','block_until'}<=b.keys():raise RuntimeError('機器人帳戶資料不完整')
            elif dst.execute('SELECT count(*) FROM audit').fetchone()[0]:raise RuntimeError('有歷史紀錄但缺少帳戶狀態，停止匯入')
            counts=[dst.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('audit','personal')]
            closed=dst.execute("SELECT count(*) FROM audit WHERE category='結算'").fetchone()[0]
            # Preserve attached images stored in the old installation when available.
            for ident,raw in list(dst.execute('SELECT id,data FROM personal')):
                item=json.loads(raw); refs=[]
                for entry in item.get('files',[]):
                    path=Path(entry)
                    try:
                        if path.is_file() and source.parent.parent in path.resolve().parents:
                            dest=stage/'attachments'/ (hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:20]+path.suffix)
                            dest.parent.mkdir(exist_ok=True)
                            shutil.copy2(path,dest)
                            refs.append(str(store/'attachments'/dest.name))
                        else:refs.append(entry)
                    except OSError:refs.append(entry)
                if refs!=item.get('files',[]):item['files']=refs;dst.execute('UPDATE personal SET data=? WHERE id=?',(encode(item),ident))
            dst.execute('INSERT OR REPLACE INTO config(k,v) VALUES(?,?)',
                ('migration190',encode(dict(audit=counts[0],personal=counts[1],closed=closed,when=stamp(now_ms())))))
            dst.commit()
        state=source.parent/'state.json'
        if state.is_file():
            load_state(state);shutil.copyfile(state,stage/'state.json')
    with tempfile.TemporaryDirectory(dir=store.parent) as temp:
        stage=Path(temp)/'Data';stage.mkdir()
        if guard.is_file():
            with guard.open('r+b') as handle:
                try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                except OSError:raise RuntimeError('請先正常關閉舊版交易程式，再執行 V2.1.0。')
                try:locked_copy(stage)
                finally:handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
        else:locked_copy(stage)
        stage.rename(store)

def import_legacy():
    if (STORE/'paper13.sqlite3').is_file():return
    if STORE.exists():raise RuntimeError('新版 Data 已存在但缺少資料庫。請保留內容並重新確認，避免建立空帳戶。')
    if '--import-db' in sys.argv:
        src=Path(sys.argv[sys.argv.index('--import-db')+1])
        if src.name!='paper13.sqlite3':raise ValueError('請選擇 paper13.sqlite3')
        migrate_database(src,STORE);return
    if '--new-account' in sys.argv:STORE.mkdir();return
    sources=migration_sources(ROOT.parent)
    src=sources[0] if sources else None
    if src:
        choice=messagebox.askyesnocancel(APP,'找到舊版交易資料：\n'+str(src)+'\n\n是：匯入此資料庫（含機器人帳戶、紀錄、個人交易）\n否：手動選擇其他資料庫\n取消：先結束')
        if choice is None:raise SystemExit(0)
        if not choice:src=None
    if src is None:
        path=filedialog.askopenfilename(title='選擇要保留的舊版 paper13.sqlite3',filetypes=[('交易資料庫','*.sqlite3'),('所有檔案','*')])
        if path:src=Path(path)
        elif not messagebox.askyesno(APP,'尚未選擇舊資料庫。確定要建立全新的 1,000 U 模擬帳戶？\n如要保留歷史紀錄，請選否並先找回資料庫。'):raise SystemExit(0)
    if src:
        if src.name!='paper13.sqlite3':raise ValueError('請選擇 paper13.sqlite3')
        migrate_database(src,STORE)
    else:STORE.mkdir()

def shortcut():
    import subprocess
    exe=Path(sys.executable).with_name('pythonw.exe')
    if not exe.exists():raise RuntimeError('找不到 pythonw.exe')
    script=ROOT/'main.pyw'
    icon=trade_icon()
    link=ROOT/'BTC Trade Analyst.lnk'
    if link.exists() and link.stat().st_size>0:return
    tmp=ROOT/('btc-'+uuid.uuid4().hex+'.lnk')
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
        for idx,string in [(20,str(exe)),(9,str(ROOT)),(11,'"'+str(script)+'"'),(7,'BTC Trade Analyst')]:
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

def main():
    if '--test' in sys.argv:
        print(self_test())
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APPID))
    except (OSError,AttributeError):pass
    root=tk.Tk()
    root.withdraw()
    try:
        import_legacy()
        STORE.mkdir(parents=True,exist_ok=True)
        import msvcrt
        lock=(STORE/'v13.lock').open('a+b')
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            messagebox.showinfo(APP,'交易程式已在執行。請先從工作列還原原視窗並關閉，再重新開啟。')
            root.destroy()
            return
        def handle_error(kind,value,tb):
            info=''.join(traceback.format_exception(kind,value,tb))
            (STORE/'ui13-error.log').write_text(info,encoding='utf8')
            if hasattr(root,'app'):root.app.status.set('介面錯誤　'+str(value))
        root.report_callback_exception=handle_error
        root.deiconify()
        root.app=Analyst(root)
        imported=root.app.ledger.read('migration190',None)
        if imported:root.app.clean_note='已匯入舊版：機器人平倉 %d 筆 · 個人交易 %d 筆'%(imported['closed'],imported['personal'])
        def ready():
            root.update_idletasks()
            if root.winfo_viewable() and root.winfo_width()>300:
                root.title(root.title())
                if 'after_update' in globals():after_update(root.app)
                if '--startup-check' in sys.argv:
                    print('BTC_WINDOW_READY',flush=True)
            elif not root.app.closed:root.after(250,ready)
        root.after(400,ready)
        root.lift()
        root.after(150,root.focus_force)
        if '--launch-check' in sys.argv:
            root.after(600,root.app.close)
        try:shortcut()
        except Exception as e:
            (STORE/'shortcut-error.log').write_text(traceback.format_exc(),encoding='utf8')
            root.app.status.set("捷徑建立失敗 "+str(e))
        root.mainloop()
    except Exception as exc:
        info=traceback.format_exc()
        try:(STORE/'startup13-error.log').write_text(info,encoding='utf8')
        finally:messagebox.showerror(APP,'啟動失敗　'+str(exc)+'\n'+str(STORE))
        raise


def release_smoke():
    import tempfile
    global STORE
    sys.argv.append('--demo')
    with tempfile.TemporaryDirectory() as base:
        STORE=Path(base)/'BTCTradeAnalyst'
        STORE.mkdir()
        errors=[]
        def report(kind,value,tb):
            errors.append(''.join(traceback.format_exception(kind,value,tb)))
        def reject(*a,**kw):
            raise RuntimeError(str(a))
        for n in ('showinfo','showerror','showwarning','askyesno'):
            setattr(messagebox,n,reject)
        root=tk.Tk()
        root.report_callback_exception=report
        root.app=a=Analyst(root)
        def paint():
            root.update()
            a.draw()
            root.update()
            if errors:raise RuntimeError(errors[0])
        try:
            deadline=time.monotonic()+15
            while a.report is None and time.monotonic()<deadline:
                root.update()
                time.sleep(.05)
            if a.report is None:raise RuntimeError('Demo load failed '+a.status.get())
            paint()
            assert a.classic_view
            assert not root.bind('<Control-Key-5>')
            labels={a.c.itemcget(i,'text') for i in a.c.find_all() if a.c.type(i)=='text'}
            assert {'即時看盤','我的交易','設定','帶入計畫','詢問 AI'}<=labels,repr(labels)
            assert not hasattr(a,'more_menu') and not hasattr(a,'enter_blind')
            assert len(a.chart.find_withtag('ext-price'))==2
            sample={i*60000:Bar(i*60000,1,500 if i==0 else i+2,0 if i==0 else i,1,1) for i in range(241)}
            highs,lows=peaks(rolling_bars(sample,240*60000))
            assert highs.h==242 and lows.l==1
            del sample[60000]
            assert not rolling_bars(sample,240*60000)
            a.chart.switch_range()
            a.chart.offset=3
            a.chart.draw()
            assert len(a.chart.find_withtag('ext-price'))==2
            a.chart.reset()
            a.chart.switch_range()
            assert '模擬行情' in root.title() and VERSION in root.title()
            previous=a.tick
            root.iconify()
            for _ in range(5):root.update();time.sleep(.08)
            assert root.state()=='iconic'
            a.tick=dict(price=45650.1,change=3.34,ts=now_ms())
            a.refresh_title()
            assert '45,650.10' in root.title() and VERSION in root.title()
            assert '▲ 24h +3.34%' in quote_title('OKX',a.tick,True)
            a.tick['change']=-2.18
            assert '▼ 24h -2.18%' in quote_title('Binance',a.tick,True)
            assert '暫停' in quote_title('OKX',a.tick,False)
            a.tick['ts']-=31000
            assert '行情中斷' in quote_title('OKX',a.tick,True)
            assert '行情中斷' in quote_title('OKX',None,True,True)
            a.tick=previous
            a.refresh_title()
            root.deiconify()
            root.update()
            a.toggle_classic()
            paint()
            assert len(a.chart.find_withtag('ext-price'))==2
            a.toggle_classic()
            for i in (1,2,3,4,5,1):
                a.open_desk(i)
                paint()
            editor=a.desk.portfolio
            a.go(0)
            paint()
            a.summary_view()
            paint()
            a.go(0)
            a.draft(0)
            paint()
            assert a.section==1 and editor.values()['low']
            editor.load(None)
            editor.fields['title'].insert(0,'測試交易')
            for i in range(5):
                editor.tab(i)
                paint()
            a.go(0)
            paint()
            a.open_desk(1)
            paint()
            assert editor.values()['title']=='測試交易'
            editor.save()
            assert a.ledger.records(),editor.notice
            editor.fields['title'].insert('end','修改')
            editor.save()
            assert a.ledger.records()[0][1]['title']=='測試交易修改',editor.notice
            editor.load(None)
            editor.fields['title'].insert(0,'分批成交測試')
            editor.fields['stop'].insert(0,'90')
            editor.tab(4)
            assert editor.qty_unit=='USDT'
            assert float(to_coin('200','100'))==2 and float(to_quote('2','100'))==200
            assert to_coin('10','')=='!'
            editor.fields['entry'].insert(0,'100')
            editor.fields['qty'].insert(0,'200')
            editor.asset='ETH'
            assert editor.values()['asset']=='ETH' and float(editor.values()['qty'])==2
            editor.toggle_unit()
            for kind,day,px,qty in (('進場','01','100','2'),('出場','02','120','1'),('出場','03','130','1')):
                editor.fill_kind=kind
                for k,val in [('date','2026-12-'+day+' 12:00'),('price',px),('qty',qty),('fee','1')]:
                    w=editor.fill_fields[k];w.delete(0,'end');w.insert(0,val)
                editor.fill_apply()
                paint()
            assert len(editor.fills)==3 and editor.status=='已平倉',editor.notice
            editor.save()
            assert personal_result(a.ledger.records()[0][1])==47
            editor.analytics_open()
            paint()
            a.go(0)
            a.show_watch(True)
            root.update()
            assert a.mini and a.watchpanel.winfo_ismapped()
            assert abs(root.attributes('-alpha')-.85)<.02
            assert a.watchpanel.lite.winfo_ismapped()
            a.watchpanel.fold.add('台股');a.watchpanel.paint()
            a.toggle_mini();root.update();a.toggle_mini();root.update()
            assert '台股' in a.watchpanel.fold
            a.leave_watch()
            root.update()
            a.open_desk(1)
            editor.analytics_open()
            paint()
            assert a.section==7
            editor.copy_review()
            a.go(0)
            a.toggle_personal()
            paint()
            original=a.desk.db
            tmp=Ledger(':memory:')
            a.desk.db=tmp
            old=dict(position=dict(side=-1,qty=1,entry=10,lev=2),tracked=[{'plan':a.report['plans'][0]}])
            for _ in range(2):a.desk.import_old(old)
            assert len(tmp.records())==2 and tmp.records()[0][1]['status']=='持倉中'
            tmp.db.close()
            a.desk.db=original
            a.go(0)
            paint()
        finally:
            a.close()
        db=Ledger(STORE/'paper13.sqlite3')
        try:
            assert len(db.records())==2 and db.records()[1][1]['title']=='測試交易修改' and personal_result(db.records()[0][1])==47
        finally:db.db.close()


# V2: multi-market display and unit-normalized journal. BTC execution engine remains separate.
ASSETS=('BTC','ETH','SOL')

def to_coin(amount,price):
    from decimal import Decimal,InvalidOperation
    if not str(amount).strip():return ''
    try:
        v,p=Decimal(str(amount)),Decimal(str(price))
        if not v.is_finite() or not p.is_finite() or v<=0 or p<=0:return '!'
        return str(v/p)
    except (InvalidOperation,ValueError,ZeroDivisionError):return '!'

def to_quote(qty,price):
    from decimal import Decimal,InvalidOperation
    if not str(qty).strip():return ''
    try:
        q,p=Decimal(str(qty)),Decimal(str(price))
        if not q.is_finite() or not p.is_finite() or q<=0 or p<=0:return '!'
        return format((q*p).normalize(),'f')
    except (InvalidOperation,ValueError):return '!'

def forming(ex,tf,asset):
    if ex=='OKX':
        row=request(OK,'/api/v5/market/candles',instId=asset+'-USDT-SWAP',bar={'1W':'1Wutc','1D':'1Dutc'}.get(tf,tf),limit=2)['data'][0]
        b=Bar(int(row[0]),*map(float,row[1:5]),float(row[6]))
        return b if str(row[8])=='0' else None
    row=request(BN,'/fapi/v1/klines',symbol=asset+'USDT',interval=tf.lower(),limit=2)[-1]
    return Bar(int(row[0]),*map(float,row[1:6])) if int(row[6])>=now_ms() else None

def append_forming(closed,current,tick,span):
    if not closed or not current or current.t!=closed[-1].t+span:return closed
    if not current.t<=now_ms()<current.t+span:return closed
    if tick and fresh_tick(tick) and current.t<=tick['ts']<current.t+span:
        p=tick['price']
        current=Bar(current.t,current.o,max(current.h,p),min(current.l,p),p,current.v)
    return [*closed,current]

WATCH_DEFAULT={
    '加密貨幣':[(x,x) for x in ASSETS],
    '台股':[('加權指數','^TWII'),('台指期 日盤','TXF_DAY'),('台指期 夜盤','TXF_NIGHT'),('0050','0050.TW'),('元大台灣50正2','00631L.TW'),('台積電','2330.TW')],
    '美股':[('道瓊','^DJI'),('S&P 500','^GSPC'),('那斯達克','^IXIC'),('費城半導體','^SOX'),('TQQQ','TQQQ'),('SOXL','SOXL')]
}

def yahoo_quote(symbol):
    from urllib.parse import quote
    last=None
    for host in ('https://query1.finance.yahoo.com','https://query2.finance.yahoo.com'):
        try:
            d=request(host,'/v8/finance/chart/'+quote(symbol,safe=''),range='1d',interval='5m')['chart']['result'][0]['meta']
            px=finite(d['regularMarketPrice'],1e-12)
            ts=int(d['regularMarketTime'])*1000
            if ts<=0 or ts>now_ms()+60000:raise ValueError('行情時間異常')
            prev=d.get('chartPreviousClose') or d.get('previousClose')
            return dict(price=px,ts=ts,change=(px/float(prev)-1)*100 if prev else None,source='Yahoo・可能延遲')
        except Exception as e:last=e
    raise RuntimeError('Yahoo 報價不可用') from last

def futures_quote(symbol,key):
    if not key:raise ValueError('需行情金鑰')
    from urllib.parse import quote
    session='afterhours' if symbol=='TXF_NIGHT' else 'regular'
    url='https://api.fugle.tw/marketdata/v1.0/futopt/intraday/quote/TXF1%21?session='+session
    with urlopen(Request(url,headers={'X-API-KEY':key,'Accept':'application/json'}),timeout=10) as r:d=json.load(r)
    t=d.get('lastTrade') or {}
    px=finite(t['price'],1e-12);ts=int(t['time'])//1000
    if ts<=0 or ts>now_ms()+60000:raise ValueError('行情時間異常')
    prev=d.get('previousClose')
    return dict(price=px,ts=ts,change=(px/float(prev)-1)*100 if prev else None,source='富果 '+str(d.get('symbol',''))+' '+('夜盤' if symbol=='TXF_NIGHT' else '日盤'))

def watch_quote(group,symbol,ex,key):
    if group=='加密貨幣':
        if ex=='Demo':raise RuntimeError('Demo 不提供真實行情')
        return dict(ticker(ex,symbol),source=ex)
    if symbol in ('TXF_DAY','TXF_NIGHT'):return futures_quote(symbol,key)
    return yahoo_quote(symbol)

def history_check(data,cfg,days=30):
    # One observation per closed hour; no current OI/funding substituted into historical observations.
    from collections import Counter
    counts=Counter();regimes=Counter();strategies=Counter();seen=set();observations=0;first=last=None
    if not data.get('1H'):return '沒有歷史資料'
    end=data['1H'][-1].t+TF['1H']
    for b in data['1H']:
        ts=b.t+TF['1H']
        if ts<end-days*DAY:continue
        d=cut(data,ts)
        if min(map(len,d.values()))<25:continue
        try:
            r=analyze(d,b.c,cfg['minimum'],ts)
            view=evaluate(d,r,{},cfg)
        except ValueError:continue
        observations+=1;first=first or ts;last=ts
        for p in view['plans']:counts.update(p['blocks'])
        regimes[view['regime']]+=1
        if view['pick'] and view['pick']['token'] not in seen:
            seen.add(view['pick']['token']);strategies[view['pick']['kind']]+=1
    if not observations:return '歷史資料不足，沒有有效樣本。'
    return ('已收盤 1H 取樣：%d 次（%s 至 %s）\n不同候選訊號：%d\n'%
            (observations,stamp(first),stamp(last),len(seen))+
            '環境樣本 '+str(dict(regimes))+'\n策略訊號 '+str(dict(strategies))+'\n'+
            '\n'.join('%s：%d'%(k,v) for k,v in counts.most_common(8))+
            '\n\n此為規則觸發檢查，不是績效回測。無歷史資金費、OI 與即時價格路徑；不會回填模擬交易。')

class WatchPanel(tk.Frame):
    def __init__(self,app):
        super().__init__(app.root,bg=BG);self.app=app
        self.watch=app.ledger.read('watch200',copy.deepcopy(WATCH_DEFAULT))
        if '槓桿 ETF' not in self.watch:
            self.watch['槓桿 ETF']=[p for p in self.watch['美股'] if p[1] in ('TQQQ','SOXL')]
            self.watch['美股']=[p for p in self.watch['美股'] if p[1] not in ('TQQQ','SOXL')]
            for n,s in [('那斯達克100','^NDX'),('羅素2000','^RUT')]:
                if not any(p[1]==s for p in self.watch['美股']):self.watch['美股'].append((n,s))
        self.rows={};self.results={};self.errors={};self.due={};self.busy=set();self.q=queue.Queue()
        self.pool=ThreadPoolExecutor(max_workers=3);self.key=''
        self.bar=tk.Frame(self,bg=RAIL);self.bar.pack(fill='x')
        self.exit=button(self.bar,'↗ 完整看盤',app.leave_watch,True)
        button(self.bar,'迷你 / 完整',app.toggle_mini)
        self.top=tk.BooleanVar(value=False);check(self.bar,'置頂',self.top)
        self.top.trace_add('write',lambda *_:app.root.attributes('-topmost',self.top.get()))
        self.alpha=tk.DoubleVar(value=1.)
        tk.Scale(self.bar,from_=.5,to=1.,resolution=.05,orient='horizontal',length=75,variable=self.alpha,
                 showvalue=False,bg=RAIL,fg=FG,highlightthickness=0,command=lambda v:app.root.attributes('-alpha',float(v))).pack(side='right')
        self.tree=ttk.Treeview(self,columns=('price','change','time'),show='tree headings',selectmode='browse')
        for col,heading,width in (('#0','市場 / 標的',140),('price','價格',105),('change','漲跌',75),('time','行情時間 / 來源',195)):
            self.tree.heading(col,text=heading);self.tree.column(col,width=width,minwidth=45,anchor='w' if col in ('#0','time') else 'e',stretch=True)
        self.tree.tag_configure('up',foreground=UP);self.tree.tag_configure('down',foreground=DOWN);self.tree.tag_configure('muted',foreground=MUT)
        self.tree.pack(fill='both',expand=True,padx=6,pady=6)
        self.tree.bind('<Double-1>',self.double)
        self.bar.bind('<Double-1>',lambda e:app.leave_watch())
        self.editor=tk.Frame(self,bg=RAIL);self.editor.pack(fill='x',padx=6,pady=(0,4))
        self.group=tk.StringVar(value='美股')
        ttk.Combobox(self.editor,values=list(self.watch),state='readonly',textvariable=self.group,width=8).pack(side='left',padx=3)
        self.symbol=field(self.editor,'',10);button(self.editor,'加入',self.add);button(self.editor,'移除',self.remove)
        label(self.editor,'台指期行情金鑰（選填）',MUT,10);self.api=field(self.editor,'',15,True)
        button(self.editor,'套用',self.apply_key)
        self.notice=tk.Label(self,bg=BG,fg=MUT,anchor='w',text='股票採公開報價，可能延遲・台指期須富果行情金鑰',font=('Microsoft JhengHei UI',10))
        self.notice.pack(fill='x',padx=8,pady=3)
        self.rebuild()
    def rebuild(self):
        opened={self.tree.item(i,'text'):self.tree.item(i,'open') for i in self.tree.get_children()}
        self.tree.delete(*self.tree.get_children());self.rows={}
        for group,items in self.watch.items():
            root=self.tree.insert('','end',text=group,open=opened.get(group,True))
            for name,symbol in items:
                key=(group,symbol)
                self.rows[key]=self.tree.insert(root,'end',text=name,values=('—','—','等待行情'))
        self.render()
    def compact(self,on):
        if on:
            self.editor.pack_forget()
            self.tree.column('#0',width=98);self.tree.column('price',width=86);self.tree.column('change',width=62);self.tree.column('time',width=103)
        else:
            self.editor.pack(fill='x',padx=6,pady=(0,4),before=self.notice)
            self.tree.column('#0',width=140);self.tree.column('time',width=195)
        self.render()
    def double(self,event):
        row=self.tree.identify_row(event.y)
        for (group,symbol),ident in self.rows.items():
            if row==ident and group=='加密貨幣' and symbol in ASSETS:
                self.app.leave_watch();self.app.select_asset(symbol);return 'break'
        if row and self.tree.parent(row):self.app.leave_watch();return 'break'
    def apply_key(self):
        self.key=self.api.get().strip()
        self.api.delete(0,'end')
        for k in list(self.due):
            if k[1].startswith('TXF_'):self.due[k]=0
        self.notice.configure(text='行情金鑰僅本次有效，不寫入磁碟。' if self.key else '台指期金鑰已清空。')
    def save(self):
        with self.app.ledger.db:self.app.ledger.put('watch200',self.watch)
        self.rebuild()
    def add(self):
        group=self.group.get();symbol=self.symbol.get().strip().upper()
        if not re.fullmatch(r'[\^A-Z0-9.=_!-]{1,24}',symbol):self.notice.configure(text='請輸入有效代號，例如 MU、2330.TW');return
        if group=='加密貨幣' and symbol not in ASSETS:self.notice.configure(text='加密貨幣支援 BTC / ETH / SOL');return
        if group=='台股' and symbol.isdigit():symbol+='.TW'
        if any(s==symbol for _,s in self.watch[group]):return
        self.watch[group].append((symbol,symbol));self.save();self.symbol.delete(0,'end')
    def remove(self):
        selected=self.tree.selection()
        if not selected:return
        for (group,symbol),row in self.rows.items():
            if row==selected[0]:
                self.watch[group]=[(n,s) for n,s in self.watch[group] if s!=symbol];self.save();return
    def update_quotes(self):
        ex=self.app.ex.get();now=time.monotonic()
        while True:
            try:k,source,value,error=self.q.get_nowait()
            except queue.Empty:break
            self.busy.discard(k)
            if k[0]=='加密貨幣' and source!=ex:continue
            if error:self.errors[k]=error
            else:self.results[k]=value;self.errors.pop(k,None)
        if not self.app.auto.get():self.render();return
        for k in self.rows:
            group,symbol=k
            if group=='加密貨幣':
                if symbol=='BTC':
                    t=self.app.tick
                else:t=self.app.asset_tick(symbol)
                if t and ex!='Demo':self.results[k]=dict(t,source=ex);self.errors.pop(k,None)
                else:self.results.pop(k,None);self.errors[k]='待報價' if ex!='Demo' else 'Demo'
                continue
            if symbol.startswith('TXF_') and not self.key:self.results.pop(k,None);self.errors[k]='需富果金鑰';continue
            if k in self.busy or now<self.due.get(k,0):continue
            self.due[k]=now+(300 if group=='台股' else 60);self.busy.add(k)
            f=self.pool.submit(watch_quote,group,symbol,ex,self.key)
            def done(f,k=k,ex=ex):
                try:self.q.put((k,ex,f.result(),None))
                except Exception as err:self.q.put((k,ex,None,'更新失敗'))
            f.add_done_callback(done)
        self.render()
    def render(self):
        for k,row in self.rows.items():
            t=self.results.get(k);err=self.errors.get(k)
            if not t:self.tree.item(row,values=('—','—',err or '待更新'),tags=('muted',));continue
            change=t.get('change')
            age=now_ms()-t['ts']
            stale=age>(30000 if k[0]=='加密貨幣' else 360000 if k[0]=='台股' else 120000)
            status=stamp(t['ts'])[5:]+(' · 舊' if stale else '')+(' · '+err if err else '')
            if not self.app.mini:status+=' · '+t['source']
            self.tree.item(row,values=(money(t['price']),'—' if change is None else '%+.2f%%'%change,status),
                           tags=('muted' if stale or err or change is None else 'up' if change>=0 else 'down',))

class AnalystV20(Analyst):
    def __init__(self,root):
        self.asset='BTC';self.alt_ticks={};self.alt_bars={};self.live_bars={};self.live_due={}
        self.auxpool=ThreadPoolExecutor(max_workers=2);self.auxq=queue.Queue();self.auxbusy=set()
        self.watchpanel=None;self.watch_open=False;self.mini=False;self.full_geometry=None
        self.last_diag_mono=None;self.last_diag_bucket=None
        super().__init__(root)
        self.diag=self.ledger.read('diagnostics200',dict(seconds=0,samples=0,candidates=0,errors=0,blocks={},last='—'))
        root.after(500,self.aux_loop)
    def aux(self,key,fn):
        if key in self.auxbusy or self.closed:return
        self.auxbusy.add(key);f=self.auxpool.submit(fn)
        def done(f):
            try:self.auxq.put((key,f.result(),None))
            except Exception as err:self.auxq.put((key,None,str(err)))
        f.add_done_callback(done)
    def asset_tick(self,asset=None):
        asset=asset or self.asset
        return self.tick if asset=='BTC' else self.alt_ticks.get((self.ex.get(),asset))
    def source(self,name):
        old=self.ex.get();super().source(name)
        if self.ex.get()!=old:
            self.alt_ticks.clear();self.alt_bars.clear();self.live_bars.clear();self.live_due.clear()
            self.render_chart()
    def asset_price(self,asset):
        t=self.asset_tick(asset)
        return t['price'] if t and self.ex.get()!='Demo' and fresh_tick(t) else None
    def aux_loop(self):
        if self.closed:return
        ex=self.ex.get();tf=self.tf.get();now=time.monotonic()
        changed=False
        while True:
            try:k,v,err=self.auxq.get_nowait()
            except queue.Empty:break
            self.auxbusy.discard(k)
            if k[0]=='history':
                self.read_dashboard('機器人歷史訊號檢查',v if not err else '歷史檢查未完成：'+err)
                continue
            if k[1]!=ex:continue
            if k[0]=='tick':
                if not err:self.alt_ticks[k[1:]]=v
                else:self.alt_ticks.pop(k[1:],None)
            elif k[0]=='bars':
                if not err:self.alt_bars[k[1:]]=v
                else:self.alt_bars.pop(k[1:],None)
            elif k[0]=='live':
                if not err:self.live_bars[k[1:]]=v
                else:self.live_bars.pop(k[1:],None)
            changed=True
        if self.auto.get() and ex!='Demo':
            for asset in ASSETS[1:]:
                if now>=self.live_due.get(('tick',ex,asset),0):
                    self.live_due['tick',ex,asset]=now+5
                    self.aux(('tick',ex,asset),lambda asset=asset:ticker(ex,asset))
            if not self.watch_open and self.section is None and self.classic_view:
                asset=self.asset
                k=('live',ex,asset,tf)
                current=self.live_bars.get(k[1:])
                if now>=self.live_due.get(k,0):
                    self.live_due[k]=now+30
                    self.aux(k,lambda:forming(ex,tf,asset))
                if asset!='BTC':
                    k=('bars',ex,asset,tf)
                    if now>=self.live_due.get(k,0):
                        self.live_due[k]=now+60
                        self.aux(k,lambda:candles(ex,tf,250,asset))
        if changed and not self.watch_open:
            self.render_chart();self.queue_draw()
        if self.watch_open and self.ex.get()!='Demo':self.watchpanel.update_quotes()
        if ex!='Demo' and self.monitor_state()[0] in ('等待資料','處理異常','報價延遲'):
            self.last_diag_active=False
            if int(time.time()//300)!=self.last_diag_bucket:
                self.last_diag_bucket=int(time.time()//300);self.diag['errors']+=1
                self.diag['last']=stamp(now_ms())+' · '+self.monitor_state()[0]
                with self.ledger.db:self.ledger.put('diagnostics200',self.diag)
        self.root.after(1000,self.aux_loop)
    def select_asset(self,asset):
        if asset not in ASSETS:return
        if self.asset!=asset:
            self.asset=asset;self.classic_view=True;self.chart.offset=0;self.chart.count=42
            self.chart.source_id=None;self.chart.minutes={};self.chart.set([],self.tf.get())
            self.chart.update_minutes(True);self.render_chart();self.queue_draw();self.refresh_title()
    def asset_menu(self):
        self.popup_choices(35,[(x+'/USDT',partial(self.select_asset,x)) for x in ASSETS],140)
    def render_chart(self):
        if self.root.state() in ('withdrawn','iconic') or self.watch_open:return
        tf=self.tf.get();ex=self.ex.get();asset=self.asset
        closed=((self.data or {}).get(tf,[]) if asset=='BTC' else self.alt_bars.get((ex,asset,tf),[]))
        plot=closed
        if self.classic_view and ex!='Demo':
            plot=append_forming(closed,self.live_bars.get((ex,asset,tf)),self.asset_tick(),TF[tf])
        if self.chart.tf!=tf or self.chart.bars!=plot:self.chart.set(plot,tf,[])
        else:self.chart.draw()
    def on_tick(self,t,err):
        super().on_tick(t,err)
        if not self.watch_open and self.classic_view:self.render_chart()
    def refresh_title(self):
        if self.asset=='BTC' or self.watch_open:return super().refresh_title()
        t=self.asset_tick()
        line=self.asset+' '+(money(t['price']) if t and fresh_tick(t) else '等待報價')+' ｜ BTC 交易教練 '+VERSION+' · '+self.ex.get()
        if line!=getattr(self,'_last_title',None):self.root.title(line);self._last_title=line
    def header(self):
        super().header()
        self.chip(736,18,79,'市場',self.show_watch,h=41,sz=16)
        self.chip(823,18,74,'迷你',lambda:self.show_watch(True),h=41,sz=15)
        if self.section is None:
            self.chip(33,94,225,self.asset+' / USDT  ▾',self.asset_menu,h=34,sz=20,bg=RAIL)
            if self.asset!='BTC':
                self.box(25,128,1002,62,BG,0,None)
                t=self.asset_tick()
                valid=t and fresh_tick(t)
                self.txt(33,157,money(t['price']) if valid else '—',40,FG,True,260)
                self.txt(325,154,('24h %+.2f%%'%t['change'] if valid and t.get('change') is not None else '等待報價')+'  ·  個人看盤',18,UP if valid and (t.get('change') or 0)>=0 else DOWN)
                self.box(304,95,723,40,BG,0,None)
                self.txt(325,117,'BTC 機器人獨立運行',17,MUT)
                self.box(1051,145,353,37,BG,0,None)
                self.txt(1065,158,self.ex.get()+'  '+stamp(t['ts']) if valid else '行情未取得',16,MUT)
    def mode(self,classic):
        if not classic and self.asset!='BTC':self.select_asset('BTC')
        super().mode(classic);self.render_chart()
    def toggle_classic(self):
        super().toggle_classic();self.render_chart()
    def home(self):
        if self.asset=='BTC':return super().home()
        self.graph()
        self.box(951,203,454,620)
        self.txt(975,236,self.asset+' / USDT',23,FG,True)
        self.txt(975,281,'個人交易與行情',18,ACC,True)
        self.txt(975,324,'BTC 模擬帳戶不會交易此標的。',17,MUT,w=400)
        self.primary(975,367,400,'新增 '+self.asset+' 交易計畫',self.new_asset_trade)
        self.chip(975,424,400,'查看我的交易',partial(self.open_desk,1),h=45)
        self.chip(975,480,400,'返回 BTC 機器人',lambda:self.mode(False),h=45)
    def new_asset_trade(self):
        self.open_desk(1);self.desk.portfolio.switch(data={'asset':self.asset,'exchange':self.ex.get() if self.ex.get()!='Demo' else ''})
    def graph(self):
        super().graph()
        if self.asset!='BTC':
            self.chip(765,222,142,'新增交易',self.new_asset_trade,h=39,fg=GOLD,sz=16)
        tf=self.tf.get();bars=self.chart.bars
        if bars and self.classic_view and bars[-1].t+TF[tf]>now_ms() and not self.chart.offset:
            self.txt(905,303,'未收盤',12,ACC,anchor='e')
    def show_watch(self,mini=False):
        if self.watchpanel is None:self.watchpanel=WatchPanel(self)
        if not self.watch_open:
            self.full_geometry=self.root.geometry();self.watch_open=True;self.c.pack_forget()
            self.watchpanel.pack(fill='both',expand=True)
        if mini!=self.mini:self.toggle_mini()
        self.refresh_title()
    def toggle_mini(self):
        if not self.watch_open:return self.show_watch(True)
        if self.mini:self.watchpanel.remember()
        self.mini=not self.mini
        if self.mini:
            self.root.minsize(340,235);self.root.geometry('450x445')
        else:
            self.root.minsize(940,640);self.root.geometry(self.full_geometry or '1100x720')
        self.watchpanel.compact(self.mini)
    def leave_watch(self):
        if not self.watch_open:return
        if self.mini:self.watchpanel.remember()
        self.watchpanel.pack_forget();self.watch_open=False;self.mini=False
        self.root.attributes('-topmost',False);self.root.attributes('-alpha',1.)
        self.watchpanel.top.set(False);self.watchpanel.alpha.set(1.);self.watchpanel.compact(False)
        self.root.minsize(940,640);self.root.geometry(self.full_geometry or '1100x720')
        self.c.pack(fill='both',expand=True);self.render_chart();self.queue_draw();self.refresh_title()
    def queue_draw(self,*args):
        if not self.watch_open:super().queue_draw(*args)
    def robot_step(self):
        super().robot_step()
        if self.ex.get()=='Demo' or not hasattr(self,'diag'):return
        now=time.monotonic()
        active=self.monitor_state()[0]=='運行中'
        if self.last_diag_mono is not None and active and getattr(self,'last_diag_active',False):
            self.diag['seconds']+=min(max(0,now-self.last_diag_mono),10)
        self.last_diag_mono=now;self.last_diag_active=active
        bucket=int(time.time()//300)
        if self.last_diag_bucket==bucket:return
        self.last_diag_bucket=bucket
        self.diag['last']=stamp(now_ms())+' · '+self.reason
        self.diag['samples']+=int(active)
        self.diag['errors']+=int(self.monitor_state()[0] in ('處理異常','報價延遲','等待資料'))
        if active and self.brain:
            if self.brain['pick']:self.diag['candidates']+=1
            for p in self.brain['plans']:
                for b in p['blocks']:self.diag['blocks'][b]=self.diag['blocks'].get(b,0)+1
        with self.ledger.db:self.ledger.put('diagnostics200',self.diag)
    def diagnostics_view(self):
        d=self.diag
        body=('BTC 模擬帳戶｜V2.0 開始累計\n有效監控約 %.1f 小時\n有效 5 分鐘樣本：%d\n通過進場規則樣本：%d\n行情／處理異常樣本：%d\n最近紀錄：%s\n\n'%
              (d['seconds']/3600,d['samples'],d['candidates'],d['errors'],d['last']))
        body+='規則阻擋次數（多空各自計數）\n'+'\n'.join('%s：%d'%(k,v) for k,v in sorted(d['blocks'].items(),key=lambda x:-x[1])[:10])
        body+='\n\n目前狀態：'+self.reason+'\n'+(rationale(self.report,self.brain) if self.report and self.brain else self.status.get())
        body+='\n\n監控只計程式開啟且行情有效的時間。舊帳戶資料維持原樣；沒有強制進場。'
        self.read_dashboard('機器人診斷',body)
    def history_diagnostics(self):
        ex=self.ex.get();cfg=self.ledger.cfg.copy()
        self.read_dashboard('機器人歷史訊號檢查','下載歷史 K 線中，可能需要一分鐘…')
        def job():
            if ex=='Demo':data=self.market.data(ex)[0]
            else:
                ns={'1W':100,'1D':160,'4H':260,'1H':900,'15m':3300}
                data={tf:candles(ex,tf,n) for tf,n in ns.items()}
            return history_check(data,cfg)
        self.aux(('history',ex),job)
    def close(self):
        if self.closed:return
        if self.mini:self.watchpanel.remember()
        if hasattr(self,'diag'):
            with self.ledger.db:self.ledger.put('diagnostics200',self.diag)
        self.auxpool.shutdown(wait=False,cancel_futures=True)
        if self.watchpanel:self.watchpanel.pool.shutdown(wait=False,cancel_futures=True)
        super().close()

class LitePanel(WatchPanel):
    def __init__(self,app):
        super().__init__(app)
        self.opts=app.ledger.read('lite210',{})
        self.fold=set(self.opts.get('fold',[]))
        self.offset=0
        self.lite=c=tk.Canvas(self,bg='#0e131c',highlightthickness=0)
        c.bind('<Configure>',lambda e:self.paint())
        c.bind('<MouseWheel>',self.scroll)
        c.bind('<Button-1>',self.tap)
        c.bind('<Double-Button-1>',lambda e:app.leave_watch() if e.y<40 and e.x<c.winfo_width()-140 else None)
        c.bind('<B1-Motion>',self.drag)
        self.dragxy=None
        self.lastpaint=None
    def drag(self,e):
        if self.dragxy:
            self.app.root.geometry('+%d+%d'%(max(0,e.x_root-self.dragxy[0]),max(0,e.y_root-self.dragxy[1])))
    def scroll(self,e):
        self.offset+=-65 if e.delta>0 else 65
        self.paint()
    def tap(self,e):
        self.dragxy=None
        r=self.app.root;w=self.lite.winfo_width()
        if e.y<40:
            if e.x>w-38:self.app.leave_watch()
            elif e.x>w-78:
                m=tk.Menu(r,tearoff=False)
                m.add_command(label='編輯自選清單',command=self.app.toggle_mini)
                for n in (55,70,80,85,90,95,100):
                    m.add_command(label='不透明度 %d%%'%n,command=lambda n=n:r.attributes('-alpha',n/100))
                m.tk_popup(e.x_root,e.y_root)
            elif e.x>w-140:self.top.set(not self.top.get())
            else:self.dragxy=(e.x_root-r.winfo_x(),e.y_root-r.winfo_y())
        elif e.y<self.lite.winfo_height()-26:
            for y,g in self.heads:
                if y<=e.y<y+26:
                    self.fold.symmetric_difference_update([g]);break
        self.paint()
    def compact(self,on):
        r=self.app.root
        if on:
            for widget in (self.bar,self.tree,self.editor,self.notice):widget.pack_forget()
            self.lite.pack(fill='both',expand=True)
            sw,sh=r.winfo_screenwidth(),r.winfo_screenheight()
            w,h,x,y=self.opts.get('rect',[388,min(710,sh-110),sw-410,36])
            w=min(sw,max(w,340));h=min(sh-65,max(h,235))
            r.geometry('%dx%d+%d+%d'%(w,h,max(0,min(x,sw-w)),max(0,min(y,sh-h-60))))
            r.attributes('-alpha',self.opts.get('alpha',.85))
            self.top.set(self.opts.get('top',False));self.paint()
        elif self.lite.winfo_manager():
            self.lite.pack_forget()
            self.bar.pack(fill='x');self.notice.pack(side='bottom',fill='x')
            self.editor.pack(side='bottom',fill='x');self.tree.pack(fill='both',expand=True)
            r.attributes('-alpha',1.);self.top.set(False)
    def remember(self):
        r=self.app.root
        if r.state()=='normal':
            self.opts.update(rect=[r.winfo_width(),r.winfo_height(),r.winfo_x(),r.winfo_y()])
        self.opts.update(alpha=r.attributes('-alpha'),top=self.top.get(),fold=list(self.fold))
        with self.app.ledger.db:self.app.ledger.put('lite210',self.opts)
    def render(self):
        if not getattr(self.app,'mini',False) or not hasattr(self,'lite'):return super().render()
        key=(repr(self.results),repr(self.errors),now_ms()//15000,self.app.auto.get())
        if key!=self.lastpaint:self.paint();self.lastpaint=key
    def paint(self):
        c=self.lite;w=c.winfo_width();h=c.winfo_height()
        if w<200:return
        c.delete('all');self.heads=[]
        gold='#f5c979';dim='#9bb3ce';white='#edf3ff';rail='#181f2b'
        def label(x,y,v,size=14,color=white,anchor='w',bold=False):
            c.create_text(x,y,text=v,fill=color,anchor=anchor,font=('Microsoft JhengHei UI',-size,'bold' if bold else 'normal'))
        def strip(y,n):c.create_rectangle(0,y,w,y+n,fill=rail,outline='')
        total=sum(26+(0 if g in self.fold else 30*len(rows)) for g,rows in self.watch.items())
        self.offset=max(0,min(self.offset,total-h+68))
        y=41-self.offset;pending=0;last=0
        for g,rows in self.watch.items():
            strip(y,26);self.heads.append((y,g))
            label(12,y+13,('▸ ' if g in self.fold else '▎')+g,12,gold)
            label(w-13,y+13,{'加密貨幣':'USDT  ·  5 秒','台股':'TWD  ·  5 分'}.get(g,'USD  ·  60 秒'),12,dim,'e')
            y+=26
            if g in self.fold:continue
            for name,sym in rows:
                k=(g,sym);t=self.results.get(k);err=self.errors.get(k)
                old=not t or err or now_ms()-t['ts']>{'加密貨幣':30000,'台股':360000}.get(g,120000)
                if old:pending+=1
                if t:last=max(last,t['ts'])
                if 25<y<h:
                    label(15,y+15,name[:14],14,gold if sym=='BTC' else white)
                    if t:
                        label(w-104,y+15,money(t['price']),15,dim if old else white,'e',True)
                        d=t.get('change')
                        label(w-14,y+15,('舊 ' if old else '')+('—' if d is None else '%+.2f%%'%d),13,dim if old or not d else '#ff5266' if d>0 else '#29e3b2','e',True)
                    else:label(w-14,y+15,err or '待更新',12,dim,'e')
                y+=30
        strip(0,41);label(13,20,'↗',21,gold);label(44,20,'Market Lite',17,white,'w',True)
        label(w-112,20,'置頂',12,gold if self.top.get() else dim,'center')
        label(w-57,18,'⋯',18,white,'center');label(w-20,20,'↗',17,white,'center')
        strip(h-26,26)
        label(12,h-13,'已暫停' if not self.app.auto.get() else '%d 筆待更新'%pending if pending else '行情更新中',12,dim)
        label(w-12,h-13,'最近報價 '+(stamp(last)[5:] if last else '—')+'  ·  '+VERSION,11,dim,'e')

WatchPanel=LitePanel

Analyst=AnalystV20


if __name__=='__main__':
    if '--release-smoke' in sys.argv:
        try:
            print(self_test())
            release_smoke()
        except Exception:
            if sys.stderr:traceback.print_exc()
            sys.exit(1)
    else:main()
