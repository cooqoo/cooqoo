# BTC Trade Analyst V1.7.6 | Python 3.10+ for Windows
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
        if 'BTC 交易教練 V1.7.6' in title.value and user.IsWindowVisible(w.HWND(hwnd)):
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
    checks=[3175086144,2705335039,937564052,2614560609,1487001292]
    result=[]
    for i,crc in enumerate(checks,1):
        path=base/('BTCTradeAnalyst-Update-V1.7.%d.'%i+('pyw' if i==5 else 'cmd'))
        try:
            stat=path.lstat()
            if stat.st_file_attributes&1024 or stat.st_nlink!=1 or stat.st_size>220000:continue
            if zlib.crc32(path.read_bytes().replace(b'\r\n',b'\n').rstrip())==crc:
                result.append(path)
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
        (base/'BTCTradeAnalyst-Update-V1.7.6.log').write_text(traceback.format_exc(),encoding='utf8')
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
    base=Path.home()/'Documents'/'ChatGPT'/'交易'
    nested=Path('BTCTradeAnalyst-V1.7-Python')/'BTCTradeAnalyst'
    dirs=[base/nested,base/'BTCTradeAnalyst',src.parent/nested,src.parent/'BTCTradeAnalyst',src.parent]
    main=next((d/'main.pyw' for d in dirs if (d/'main.pyw').is_file()),None)
    if main is None:raise FileNotFoundError('找不到原有 BTCTradeAnalyst 主程式。請把更新檔放在原本 main.pyw 旁邊。')
    old=main.read_bytes()
    version=re.search(rb"(?m)^VERSION=['\"]V(\d+(?:\.\d+)*)['\"]",old)
    if not version or b'BTCTradeAnalyst.Python.Desktop' not in old or main.is_symlink():
        raise ValueError('無法確認原始程式，已停止更新。\n'+str(main))
    if tuple(map(int,version[1].split(b'.')))>(1,7,6):raise ValueError('已安裝較新版本。')
    payload=src.read_bytes().replace(b'\r\n',b'\n').split(b'\n# DESKTOP_SOURCE\n',1)[1]
    compile(payload,str(main),'exec')
    if old!=payload:
        with tempfile.NamedTemporaryFile(dir=main.parent,delete=False) as f:
            tmp=Path(f.name)
            f.write(payload)
        try:
            if main.read_bytes()!=old:raise RuntimeError('原程式已變更，請重新執行。')
            tmp.replace(main)
        finally:tmp.unlink(missing_ok=True)
    sys.argv=[str(main)]
    runpy.run_path(str(main),run_name='__main__',init_globals={'after_update':lambda app:cleanup(base,app) if main.parent==base/nested else None})

if __name__=='__main__':
    try:update()
    except Exception:
        error=traceback.format_exc()
        try:Path(__file__).with_suffix('.log').write_text(error,encoding='utf8')
        except OSError:pass
        ctypes.windll.user32.MessageBoxW(0,error[-1100:],'BTC V1.7.6 啟動失敗',0x40010)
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

def candles(exchange,tf,n=250):
    now=int(time.time()*1000); out={}; cursor=None
    for _ in range(math.ceil(n/(100 if exchange=='OKX' else 500))+3):
        if exchange=='OKX':
            p={'instId':SYMBOL,'bar':{'1W':'1Wutc','1D':'1Dutc'}.get(tf,tf),'limit':100}
            if cursor is not None:p['after']=cursor
            rows=request(OK,'/api/v5/market/history-candles',**p)['data']
            if not rows:break
            for a in rows:
                if str(a[8])=='1' and int(a[0])+INTERVALS[tf]<=now:
                    b=Bar(int(a[0]),*map(float,a[1:5]),float(a[6]));out[b.t]=b
        else:
            p={'symbol':'BTCUSDT','interval':tf.lower(),'limit':min(500,n+1)}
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

def ticker(exchange):
    if exchange=='OKX':
        d=request(OK,'/api/v5/market/ticker',instId=SYMBOL)['data'][0]
        return {'price':float(d['last']),'ts':int(d['ts']),'change':(float(d['last'])/float(d['open24h'])-1)*100}
    d=request(BN,'/fapi/v1/ticker/24hr',symbol='BTCUSDT')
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

def backtest(data,min_r=2.,fee_bps=5,slip_bps=3):
    # 4H-only execution; lower frames do not enter the signal algorithm.
    a=data['4H']; start=max(100,len(a)-900); end=len(a)-1; split=start+int((end-start)*.65)
    def run(begin,finish):
        trades=[]; i=begin; equity=0.; peak=0.; dd=0.; skipped=0
        while i<finish:
            ts=a[i].t+TF['4H']; hist=cut({k:data[k] for k in ('1W','1D','4H')},ts)
            if min(map(len,hist.values()))<25:i+=1;continue
            d={k:describe(v) for k,v in hist.items()}; qs=[plan(hist,d,s,a[i].c,min_r) for s in (1,-1)]; valid=[q for q in qs if q['active']]
            if len(valid)!=1:i+=1;continue
            q=valid[0]; s=q['side']; j=i+1; e=a[j].o*(1+s*slip_bps/10000); risk=(e-q['stop'])*s
            if not q['low']<=e<=q['high'] or risk<=0 or (q['t1']-e)*s/risk<min_r:skipped+=1;i+=1;continue
            # Full position at first target. No trailing, funding or leverage simulated.
            last=min(j+180-1,finish); outcome='時間／區段結束'; exitp=a[last].c
            for k in range(j,last+1):
                b=a[k]; hitstop=b.l<=q['stop'] if s==1 else b.h>=q['stop']; hittarget=b.h>=q['t1'] if s==1 else b.l<=q['t1']
                if hitstop:
                    exitp=min(b.o,q['stop']) if s==1 else max(b.o,q['stop']);outcome='止損（同根雙觸亦先止損）';break
                if hittarget:exitp=q['t1'];outcome='第一止盈';break
            else:k=last
            exitp*=1-s*slip_bps/10000; costs=(e+exitp)*fee_bps/10000
            r=((exitp-e)*s-costs)/risk; equity+=r;peak=max(peak,equity);dd=max(dd,peak-equity)
            trades.append({'t':a[j].t,'side':s,'entry':e,'exit':exitp,'r':r,'outcome':outcome,'kind':q['kind'],'days':(a[k].t+TF['4H']-a[j].t)/TF['1D']});i=k+1
        wins=[t['r'] for t in trades if t['r']>0]; losses=[t['r'] for t in trades if t['r']<=0]; streak=worst=0
        for t in trades:
            streak=streak+1 if t['r']<0 else 0;worst=max(worst,streak)
        return {'n':len(trades),'winrate':len(wins)/len(trades)*100 if trades else None,'expectancy':mean(t['r'] for t in trades) if trades else None,'drawdown':dd,'total_r':equity,'avg_win':mean(wins) if wins else None,'avg_loss':mean(losses) if losses else None,'loss_streak':worst,'skipped':skipped,'trades':trades,'from':a[begin].t,'to':a[finish].t}
    return {'early':run(start,split-1),'late':run(split,end),'note':'前65%／後35%依時間切分，未最佳化參數，後段不是獨立外部驗證。下一根4H開盤成交；同根止盈止損先計止損；單倉、第一目標全平、最長30天，未計資金費率、清算、移動止損及複雜委託。費用與滑價為使用者設定的每側估算。R為初始風險單位；樣本不足不應推論勝率。'}

"""BTC Trade Analyst: native Tk desktop GUI, no browser/server/order API."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys, os, time, math, json, threading, queue, datetime, traceback


VERSION='V1.7.6'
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

def pos_text(p,px=None):
    risk=(p['entry']-p['stop'])*p['side']*p['qty']; base=p['entry']*p['qty']
    out=f"{p['exchange']} | {side(p['side'])} | {p['qty']:g} BTC\n進場 {money(p['entry'])}　止損 {money(p['stop'])}\n名義價值 {money(base)} USDT｜初始保證金粗估 {money(base/p['lev'])}\n預設止損風險 {money(risk)} USDT（不含滑價、費用、資金費率）"
    if px is not None:
        pnl=(px-p['entry'])*p['side']*p['qty'];out+=f'\n現價 {money(px)}｜未實現損益粗估 {money(pnl)} USDT\n'+('已觸及或越過原始止損，請核對實際委託。' if (px-p['stop'])*p['side']<=0 else '尚未越過原始止損；不代表持倉一定健康。')
    else:out+='\n無同交易所新鮮即時價格，不估算浮動損益。'
    return out+'\n清算價及全倉風險需在交易所確認。'

def plan_text(p):
    ob=p.get('obstacle'); return (f"{side(p['side'])}｜{p['kind']}\n{p['status']}\n候選進場 {money(p['low'])} – {money(p['high'])}\n結構止損 {money(p['stop'])}（保守進場風險 {p['risk_pct']:.2f}%）\n第一目標 {money(p['t1'])}　第二目標 {money(p['t2'])}\n計畫第一目標 {ratio(p['rr'])}｜現價 {ratio(p['live_rr'])}\n"+(f"途中4H障礙 {money(ob)}（{ratio(p.get('obstacle_rr'))}），需先觀察能否突破。\n" if ob is not None else '')+f"確認條件：{p['reason']}\n目標依據：{p['source']}\n失效：{p['invalidation']}\n目標2為延伸情境，尚非獨立回測的出場規則。")

def report_text(r,d=None):
    d=d or {}; a=r['plans']; f=r['frames']['4H']; day=r['frames']['1D']; w=r['frames']['1W']
    lines=[r['conclusion'],'','【客觀事實】',r['facts'],f"週線：{w['label']}｜日線：{day['label']}｜4H：{f['label']}",'','【支持多方】',*r['bull'],'','【支持空方】',*r['bear'],'','【情境推演（非預測）】',f"向上：觀察4H收盤突破前20根區間高 {money(f['range_high'])} 後能否延續，並依多方候選條件驗證。",f"向下：觀察4H收盤跌破前20根區間低 {money(f['range_low'])} 後是否持續受壓，並依空方候選條件驗證。",'整理／假突破：若越界後收回區間，或量增而收盤無法推進，暫不將單根K線解讀為反轉。等待4H結構與後續確認。','','【理論教學】',r['lesson'],'結構止損：止損是交易假設的風險界線；倉位需配合距離調整，而不是因止損較寬就承擔更多資金風險。','盈虧比只表示潛在收益與初始風險的比值，不是勝率。計畫未經獨立驗證，不可視為高勝率。','','【反方證據與失效】',r['counter'],'','【自主思考】',r['question'],'','【合約輔助資訊】',f"未平倉量：{money(d.get('oi_btc'))} BTC｜資金費率：{('%.4f%%'%(d['funding']*100)) if 'funding' in d else '—'}（單次報價；非累計持倉成本）",f"近20根4H主動成交量差估算：{money(r.get('cvd'))} BTC（僅有主動買量資料時；未納入訊號）",'OI、資金費率為當前快照，不能單獨證明市場方向。']
    return '\n'.join(lines)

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
    def replay_load(self,ex):
        a,_=self.data(ex,True); only={k:a[k] for k in ('1W','1D','4H')}
        for i,b in enumerate(a['4H']):
            if min(map(len,cut(only,b.t+TF['4H']).values()))>=25:return only,i
        raise ValueError('歷史資料不足，無法回放')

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
        text=f'{stamp(b.t)}  O {b.o:,.0f}  H {b.h:,.0f}  L {b.l:,.0f}  C {b.c:,.0f}  V {b.v:,.1f} BTC'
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
        hi=max([b.h for b in a]+values);lo=min([b.l for b in a]+values);pad=max((hi-lo)*.1,1);hi+=pad;lo-=pad
        y=lambda p:12+(hi-p)/(hi-lo)*(pricebottom-12); step=(right-12-(fs*2 if live else 0))/len(a); self.step=step; self.right=right-(fs*2 if live else 0);self.bottom=bottom
        for i in range(6):
            p=lo+(hi-lo)*i/5; yy=y(p);self.create_line(12,yy,right,yy,fill=LINE)
            if abs(yy-y(a[-1].c))>fs*1.6:self.create_text(right+7,yy,text=f'{p:,.0f}',anchor='w',fill=MUT,font=axis)
        vmax=max(max(b.v for b in a),1); body=max(2,step*.62)
        for i,b in enumerate(a):
            x=12+(i+.5)*step;c=UP if b.c>=b.o else DOWN
            self.create_line(x,y(b.h),x,y(b.l),fill=c); y1,y2=sorted((y(b.o),y(b.c)));self.create_rectangle(x-body/2,y1,x+body/2,max(y1+1,y2),fill=c,outline='');self.create_rectangle(x-body/2,bottom-(bottom-vt)*b.v/vmax,x+body/2,bottom,fill='#32746e' if c==UP else '#905362',outline='')
        for q in self.levels:
            if q['tf']!=self.tf or not lo<=q['p']<=hi or q['t']<a[0].t or q['t']>a[-1].t:continue
            i=next((i for i,b in enumerate(a) if b.t==q['t']),None)
            if i is not None:
                x=12+(i+.5)*step;yy=y(q['p']);self.create_line(x,yy,right,yy,fill=ACC,dash=(2,4));self.create_oval(x-3,yy-3,x+3,yy+3,fill=ACC,outline='')
        last=a[-1];yy=y(last.c);color=UP if last.c>=last.o else DOWN
        self.create_line(12,yy,right,yy,fill=color,dash=(3,4))
        self.create_rectangle(right,yy-fs*.78,w-1,yy+fs*.78,fill=color,outline='')
        self.create_text((right+w)/2,yy,text=money(last.c),font=('Segoe UI',-fs,'bold'),fill=BG)
        if hasattr(self,'paint_extrema'):
            self.paint_extrema(points,lambda i:12+(i+.5)*step if i<len(a) else right-fs,y,right,2,pricebottom,fs)
        self.create_line(12,pricebottom+3,right,pricebottom+3,fill=LINE)
        self.create_text(12,pricebottom+fs*1.12,text='成交量     '+money(last.v)+' BTC',anchor='w',font=axis,fill=BODY)
        for i in sorted({0,len(a)//2,len(a)-1}):
            self.create_text(12+(i+.5)*step,bottom+fs,text=datetime.datetime.fromtimestamp(a[i].t/1000).strftime('%m/%d %H:%M'),anchor='w' if i==0 else ('e' if i==len(a)-1 else 'center'),fill=MUT,font=axis)


from tkinter import font as tkfont
from functools import partial

RAIL='#0f1724'; TILE='#182639'; GOLD='#f2c678'; WARM='#342c23'
GREEN='#15352f'; PINK='#392630'; ICE='#1c3148'; BODY='#c9d5e5'
TABS=('即時分析','交易計畫','持倉管理','交易教學','獨立判盤','歷史回放','策略回測','交易日誌','設定')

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
        self.preview_blind=False
        self.detail=None
        self.pending=False
        self.tests=None
        self.fonts={}
        self.shown=set()
        self.hits=[]
        self.c=c=tk.Canvas(self.root,highlightthickness=0,bg=BG)
        c.pack(fill='both',expand=True)
        self.classic_view=True
        self.layers={'markers':True,'history':True,'zones':True}
        self.chart=TradeChart(c,self)
        self.replay_chart=Chart(c)
        self.pside=tk.StringVar(value='多')
        self.pvars={key:tk.StringVar(value='1' if key=='lev' else '') for key in ('entry','qty','stop','lev')}
        self.restore_pos()
        self.fee=tk.StringVar(value='5')
        self.slip=tk.StringVar(value='3')
        self.entries={v._name:tk.Entry(c,textvariable=v,bg=RAIL,fg=FG,insertbackground=FG,
                          selectbackground=LINE,relief='flat',bd=0,highlightthickness=0)
                      for v in [*self.pvars.values(),self.minr,self.fee,self.slip]}
        self.blind_label=tk.StringVar(value='請啟動獨立判盤')
        self.replay_label=tk.StringVar(value='尚未載入歷史資料')
        self.ri=tk.IntVar(value=0)
        self.scale=tk.Scale(c,orient='horizontal',from_=0,to=1,variable=self.ri,showvalue=False,
              bg=GOLD,fg=FG,troughcolor=LINE,activebackground=GOLD,highlightthickness=0,
              relief='flat',bd=0,sliderrelief='flat',sliderlength=19,width=12,command=self.replay_changed)
        self.note,self.blind_input,self.replay_input=[
            tk.Text(c,bg=RAIL,fg=FG,insertbackground=FG,selectbackground='#345a7e',
                    relief='flat',bd=0,highlightthickness=0,undo=True,wrap='char',spacing3=4)
            for _ in range(3)]
        self.plan_boxes=[]
        for key in ('live_text','lesson_text','track_text','pos_report','blind_answer',
                    'replay_text','test_text','journal_text','dashboard_text','plan0','plan1','evidence','theory'):
            box,t=readonly(c,wrap='char')
            t.configure(padx=2,pady=2,bd=0,highlightthickness=0)
            if key.startswith('plan'):self.plan_boxes.append(t)
            else:setattr(self,key,t)
        settext(self.test_text,'前 65% 與後 35% 依時間切分。使用 4H 資料，第一目標全平，最長 30 天。未計入資金費率、清算與移動止損。')
        self.render_state()
        for v in (self.ex,self.auto,self.notify,self.pside,self.price,self.status,self.summary,
                  self.tf,self.tick_label,self.replay_label,self.ri):
            v.trace_add('write',self.queue_draw)
        c.bind('<Configure>',self.queue_draw)
        c.bind('<Motion>',self.hover)
        c.bind('<Leave>',lambda e:c.delete('hover'))
        c.bind('<Button-1>',self.click)
        self.root.bind('<Escape>',lambda e:self.show_detail(None))
        for i in range(9):self.root.bind('<Control-Key-%d>'%(i+1),lambda e,i=i:self.go(i))
        self.root.bind('<Control-Tab>',lambda e:self.go((self.page+1)%9))
        self.queue_draw()

    def queue_draw(self,*args):
        if not self.pending and not self.closed:
            self.pending=True
            self.root.after_idle(self.draw)

    def go(self,i):
        if self.page==4 and i!=4 and self.preview_blind:
            self.preview_blind=False
            if self.blind:
                self.blind=False
                self.render_report()
                self.render_chart()
        self.section=None
        self.page=i
        self.detail=None
        if i==4 and not self.blind:
            self.enter_blind()
            self.preview_blind=True
        self.c.focus_set()
        self.queue_draw()

    def show_detail(self,item):
        self.detail=item
        self.queue_draw()

    def source(self,name):
        if name!=self.ex.get():
            self.ex.set(name)
            self.tests=None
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
        target=self.entries[t._name] if isinstance(t,tk.StringVar) else t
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
            else:
                for i,name in enumerate(self.desk.names):
                    self.chip(36+i*229,99,216,name,partial(self.open_desk,i),self.section==i,45)
                self.box(34,162,1371,667)
                self.place(self.desk,44,171,1351,648)
        elif self.detail:
            name,t=self.detail
            self.box(34,203,1371,620)
            self.txt(61,246,name,23,FG,True)
            self.chip(1260,222,120,'返回   Esc',partial(self.show_detail,None),True)
            self.pane(t,60,282,1319,517,18)
        else:
            (self.home,self.plans_page,self.position_page,self.school,self.practice,
             self.replay_page,self.test_page,self.journal,self.preferences)[self.page]()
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

    def more_menu(self):
        self.popup_choices(764,[
            ('機器人決策與持倉',partial(self.open_desk,0)),
            ('詢問 AI／複製摘要',partial(self.open_desk,2)),
            ('持倉管理',partial(self.go,2)),
            ('交易日誌',partial(self.go,7)),
            ('績效與回測',partial(self.open_desk,3)),
            ('機器人決策紀錄',partial(self.open_desk,4)),
            None,
            ('交易教學',partial(self.go,3)),
            ('獨立判盤',partial(self.go,4)),
            ('歷史回放',partial(self.go,5)),
            ('策略回測',partial(self.go,6)),
            None,
            ('分析設定',partial(self.go,8)),
            ('機器人設定與自測',partial(self.open_desk,5)),
            ('目前程式位置',self.running_location)])

    def running_location(self):
        path=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve()
        messagebox.showinfo(APP,'目前執行的檔案\n\n'+str(path),parent=self.root)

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
        self.chip(307,17,139,'即時分析',partial(self.go,0),normal and self.page==0,43,sz=17)
        self.chip(460,17,139,'我的交易',partial(self.open_desk,1),self.section==1,43,sz=17)
        self.chip(613,17,139,'交易計畫',partial(self.go,1),normal and self.page==1,43,sz=17)
        more='更多' if not normal or self.page in (0,1) else TABS[self.page]
        self.chip(766,17,148,more+'  ▾',self.more_menu,normal and self.page not in (0,1),43,sz=17)
        if normal and self.page==0 and not self.detail and not self.blind:
            caption='顯示機器人 K 線' if self.classic_view else '返回一般看盤'
            self.chip(992,17,210,caption,self.toggle_classic,h=43,
                      fg=UP if self.classic_view else GOLD,bg=GREEN if self.classic_view else WARM,sz=17)
        self.chip(1224,19,180,'行情  '+self.ex.get()+'  ▾',self.source_menu,h=39,fg=GOLD,sz=16)
        if not normal:
            self.txt(988,39,'BTC/USDT',16,MUT,True)
            self.txt(1203,39,self.price.get(),20,UP,True,125,'e')
            self.line(34,846,1405,846)
            self.txt(37,874,'本機儲存    /    '+self.desk.names[self.section],15,ACC,True)
            self.txt(1401,874,APP,15,MUT,True,350,'e')
            return
        replay=self.page==5
        self.txt(35,111,'BTC / USDT',23,FG,True,144)
        self.chip(186,96,76,'永續',h=29,fg=ACC,bg=ICE,sz=15)
        px=money(self.replay_report['price']) if self.replay_report else '—'
        self.txt(33,157,px if replay else self.price.get().lstrip('$'),41,FG,True,260)
        for i,k in enumerate(FRAMES):
            x=323+i*145
            self.line(x-17,104,x-17,170)
            self.txt(x,118,LABELS[k],16,MUT)
            v=(self.report or {}).get('frames',{}).get(k)
            if replay or self.blind:label,col='已隱藏',MUT
            elif not v:label,col='—',MUT
            else:label,col=v['label'],{1:UP,-1:DOWN,0:BODY}.get(v['trend'],BODY)
            self.txt(x,154,label,19,col,True,123)
        self.line(1034,104,1034,170)
        self.switch(1065,106,self.auto,self.toggle)
        self.txt(1117,117,'自動更新',16,BODY,True)
        self.hit(1113,99,96,37,lambda:(self.auto.set(not self.auto.get()),self.toggle()))
        self.chip(1266,97,137,'立即更新',self.refresh)
        demo=self.ex.get()=='Demo'
        msg=self.tick_label.get()
        if replay:msg='回放收盤  ·  '+(stamp(self.replay_report['time']) if self.replay_report else '等待歷史資料')
        elif self.tick:
            t=self.tick
            msg=('合成行情' if demo else self.ex.get())+'   '+datetime.datetime.fromtimestamp(t['ts']/1000).strftime('%m/%d  %H:%M:%S')
            if t['change'] is not None:msg+='   24h %+.2f%%'%t['change']
        self.txt(1065,158,msg,16,GOLD if demo or replay else BODY,True,337)
        self.line(34,846,1405,846)
        self.box(37,870,8,8,GOLD if demo else UP if self.report else DOWN,4,None)
        self.txt(56,874,(getattr(self,'clean_note','') or self.status.get()) if not replay else '歷史回放  ·  即時行情已隱藏',15,GOLD if demo or not self.report else BODY,True,590)
        self.txt(674,874,'報價 5 秒   ·   K 線檢查 60 秒   ·   4H 收盤確認',15,MUT,w=380)
        self.txt(1403,874,'研究與教學用途    /    僅模擬交易      '+VERSION,15,MUT,w=330,anchor='e')

    def graph(self,practice=False):
        w=783 if practice else 814
        self.box(34,203,w,620)
        for i,k in enumerate(FRAMES):
            self.chip(57+83*i,222,77,LABELS[k],partial(self.frame,k),self.tf.get()==k,
                      bg=WARM if k==self.tf.get() else PANEL)
        if not practice:
            self.link(490,241,121,'詢問 AI',partial(self.open_desk,2))
            self.link(679,241,138,'獨立判盤',self.enter_blind)
        self.line(58,276,w+11,276)
        b=self.chart.bars[-1-self.chart.offset] if self.chart.bars else None
        for i,k in enumerate('ohlc'):
            x=58+i*(w-44)/4
            self.txt(x,303,'開高低收'[i],15,MUT)
            self.txt(x+30,303,money(getattr(b,k)) if b else '—',17,
                     (UP if b.c>=b.o else DOWN) if b and i==3 else BODY,True,136)
        self.place(self.chart,47,320,w-26,447)
        self.line(58,776,w+11,776)
        self.txt(58,799,'滾輪縮放    拖曳平移    雙擊重置',15,MUT)
        self.chip(367,782,146,self.chart.range_label(),self.chart.switch_range,h=33,bg=ICE,fg=ACC,sz=15)
        label='僅供歷史參考' if not self.report else '已隱藏判斷' if self.blind else '藍線為已確認樞紐'
        self.txt(w+11,799,label,15,ACC,False,244,'e')

    def home(self):
        self.graph()
        self.box(867,203,538,178)
        self.chip(888,222,106,'4H 判斷',sel=True,h=33)
        r=None if self.blind else self.report
        self.txt(1012,239,self.summary.get().split('；')[0],22,GOLD,True,373)
        if r:
            f=r['frames']
            self.txt(889,283,'週線'+f['1W']['label']+'，日線'+f['1D']['label']+'，4H '+f['4H']['label']+'。',17,BODY,w=493)
            self.txt(889,310,'最近一根 4H 實體 %+.2f ATR，相對成交量 %.2f 倍。'%(f['4H']['body_atr'],f['4H']['rv']),17,BODY,w=493)
        else:self.txt(889,291,'請先完成獨立判盤。' if self.blind else self.status.get(),17,BODY,w=485)
        self.link(889,351,123,'交易教學',partial(self.go,3))
        self.link(1060,351,124,'完整分析',partial(self.show_detail,('完整分析',self.live_text)))
        self.link(1219,351,156,'完整交易計畫',partial(self.go,1))
        for i in range(2):
            y=394+i*201
            self.box(867,y,538,187)
            col=DOWN if i else UP
            self.chip(888,y+17,70,side(1-2*i),h=33,fg=col,bg=PINK if i else GREEN)
            if not r:
                self.txt(888,y+96,'判盤中，候選結論已隱藏' if self.blind else '等待有效資料',18,MUT)
                continue
            v=r['plans'][i]
            self.txt(971,y+34,v['kind'],17,FG,True,192)
            self.txt(1382,y+34,v['status'].split('｜')[0],16,GOLD,True,208,'e')
            self.txt(888,y+78,'候選進場',15,MUT)
            self.txt(978,y+78,money(v['low'])+' – '+money(v['high']),20,FG,True,268)
            self.txt(1382,y+78,'計畫  '+ratio(v['rr']),17,col,True,134,'e')
            self.line(888,y+103,1382,y+103)
            for j,(k,title) in enumerate(zip(('stop','t1','t2','live_rr'),('結構止損','第一目標','第二目標','現價盈虧比'))):
                self.metric(888+127*j,y+126,title,ratio(v[k]) if j==3 else money(v[k]),116,col if j==3 else FG,19)
        if self.blind:
            self.link(869,808,154,'繼續獨立判盤',partial(self.go,4))
        else:
            self.txt(869,808,'盈虧比以第一目標計算',15,MUT,w=380)
        self.link(1271,808,125,'持倉管理',partial(self.go,2))

    def plans_page(self):
        for i,t in enumerate(self.plan_boxes):
            x=34+696*i
            col=DOWN if i else UP
            self.box(x,203,675,442)
            self.chip(x+24,224,83,side(1-2*i),h=36,fg=col,bg=PINK if i else GREEN,sz=18)
            if not self.report or self.blind:
                self.pane(t,x+26,290,623,284)
                continue
            v=self.report['plans'][i]
            self.txt(x+124,242,v['kind'],21,FG,True,250)
            self.txt(x+648,242,v['status'],16,GOLD,True,278,'e')
            self.metric(x+25,296,'候選進場區間',money(v['low'])+' – '+money(v['high']),300,FG,23)
            self.metric(x+339,296,'計畫盈虧比',ratio(v['rr']),148,col)
            self.metric(x+509,296,'現價盈虧比',ratio(v['live_rr']),133,col)
            self.line(x+25,355,x+650,355)
            for j,(k,key) in enumerate(zip(('結構止損','進場風險','第一目標','第二目標'),('stop','risk_pct','t1','t2'))):
                self.metric(x+25+j*159,378,k,money(v[key])+('%' if j==1 else ''),149,FG,20)
            for j,(key,title) in enumerate([('reason','確認'),('source','目標'),('invalidation','失效')]):
                self.txt(x+26,455+j*35,title,16,MUT,True)
                self.txt(x+87,455+j*35,v[key].replace('≥','≧'),16,BODY,w=559)
            if v.get('obstacle') is not None:
                self.txt(x+26,558,'途中 4H 障礙  '+money(v['obstacle'])+'    '+ratio(v.get('obstacle_rr')),16,GOLD)
            self.chip(x+25,583,183,'保存此交易假設',partial(self.track,i))
            self.link(x+484,603,154,'查看完整條件',partial(self.show_detail,(side(1-2*i)+'交易計畫',t)))
        self.box(34,663,1371,160)
        self.txt(60,697,'已保存的交易假設',21,FG,True)
        self.chip(1197,678,182,'清除已保存計畫',self.clear_tracks,h=35,fg=DOWN,bg=PINK)
        self.pane(self.track_text,60,724,1319,88,16)

    def position_page(self):
        self.box(34,203,544,620)
        self.txt(62,240,'手動持倉',24,FG,True)
        self.chip(451,222,97,'單一持倉',h=31,fg=ACC,bg=ICE)
        self.txt(62,298,'交易方向',17,MUT)
        for i,val in enumerate('多空'):
            self.chip(62+116*i,321,105,val+'方',partial(self.pside.set,val),self.pside.get()==val)
        for i,(var,title) in enumerate(zip(self.pvars.values(),('進場價  /  USDT','數量  /  BTC','原始止損  /  USDT','槓桿倍數'))):
            x=62+(i%2)*251
            y=396+(i//2)*107
            self.txt(x,y,title,17,BODY)
            self.edit(var,x,y+20,233,48)
        self.line(62,609,550,609)
        self.txt(62,650,'交易所',17,MUT)
        self.txt(548,650,self.ex.get(),19,FG,True,160,'e')
        self.txt(62,699,'請切換至 OKX 或 Binance 再儲存持倉。' if self.ex.get()=='Demo' else '記錄單筆持倉，估算風險與未實現損益。',17,BODY,w=480)
        self.primary(62,743,153,'保存',self.save_pos)
        self.chip(228,743,114,'清除',self.clear_pos,h=46)
        self.box(599,203,806,620)
        self.txt(628,240,'持倉概況',24,FG,True)
        p=self.state['position']
        if not p:
            self.txt(1002,499,'尚未保存持倉',24,MUT,True,420,'center')
            self.txt(1002,546,'填寫左側欄位後按「保存」',17,MUT,False,560,'center')
            return
        self.txt(1376,240,p['exchange']+'    /    '+side(p['side'])+'     %g BTC'%p['qty'],17,GOLD,True,460,'e')
        self.txt(628,302,'未實現損益估算  /  USDT',17,MUT)
        pnl=self.display_pnl
        self.txt(627,353,money(pnl),45,MUT if pnl is None else UP if pnl>=0 else DOWN,True,725)
        self.line(629,401,1375,401)
        for i,(title,value) in enumerate(self.position_values):
            self.metric(630+i%2*385,439+91*(i//2),title,value,360,FG,23)
        self.line(629,608,1375,608)
        self.pane(self.pos_report,630,632,744,169,16)

    def school(self):
        self.box(34,203,688,620)
        self.box(742,203,663,620)
        self.txt(60,239,'量價與市場結構',24,FG,True)
        self.link(531,239,163,'完整教學內容',partial(self.show_detail,('交易教學',self.lesson_text)))
        self.txt(771,239,'情境推演',24,FG,True)
        if self.blind or not self.report:
            self.pane(self.lesson_text,60,302,629,310)
            self.link(772,308,155,'獨立判盤',partial(self.go,4))
            return
        r=self.report
        f=r['frames']['4H']
        for j,(k,v) in enumerate([('相對成交量',money(f['rv'])+' 倍'),('實體',money(f['body_atr'])+' ATR'),('ATR 14',money(f['atr']))]):
            self.metric(60+214*j,298,k,v,193,FG,24)
        self.line(60,360,696,360)
        sections=self.lesson_text.get('1.0','end-1c').split('【情境推演（非預測）】')[-1].split('【理論教學】')[0].strip().splitlines()
        self.rich(self.evidence,[('多方證據',UP,'\n'.join(r['bull'])),('空方證據',DOWN,'\n'.join(r['bear'])),
                                 ('供需與結構',GOLD,r['lesson']),('合約輔助資訊',ACC,self.lesson_text.get('1.0','end-1c').split('【合約輔助資訊】')[-1].strip())])
        self.pane(self.evidence,60,378,635,423)
        self.rich(self.theory,[(name,color,line.split('：',1)[-1]) for (name,color),line in zip(
            [('向上突破',UP),('向下跌破',DOWN),('整理或假突破',GOLD)],sections)]+[('反方證據與失效',ACC,r['counter'])])
        self.pane(self.theory,771,281,606,346)
        self.box(766,644,613,155,RAIL,12,None)
        self.txt(789,670,'自主思考',17,ACC,True)
        self.c.create_text(789*self.sx,693*self.sy,text=r['question'],font=self.font(16),
                           fill=FG,anchor='nw',width=566*self.sx)
        self.link(789,772,162,'切到獨立判盤',self.enter_blind)

    def rich(self,t,sections):
        for _,color,_ in sections:t.tag_configure(color,foreground=color,font=self.font(18,True))
        if getattr(t,'contents',None)==sections:return
        top=t.yview()[0]
        t.contents=sections
        t.configure(state='normal')
        t.delete('1.0','end')
        for name,color,body in sections:
            t.insert('end',name+'\n',color)
            t.insert('end',body+'\n\n',())
        t.configure(state='disabled')
        t.yview_moveto(top)

    def practice(self):
        self.graph(True)
        self.box(837,203,568,620)
        self.txt(864,242,'獨立判盤',24,FG,True)
        self.chip(1235,223,143,'已隱藏結論' if self.blind else '已揭曉',h=34,fg=ACC,bg=ICE)
        if self.report:
            f=self.report['frames']['4H']
            self.txt(864,288,'4H 收盤  '+money(f['close'])+'     相對量  '+money(f['rv'])+' 倍',17,BODY)
            self.c.create_text(864*self.sx,310*self.sy,text=self.report['question'],font=self.font(16),fill=BODY,anchor='nw',width=505*self.sx)
        else:self.txt(864,294,'等待有效資料',18,MUT)
        self.txt(864,391,'我的推理',18,FG,True)
        self.edit(self.blind_input,864,411,513,130)
        self.chip(864,558,208,'開始／重新隱藏結論',self.enter_blind,h=46)
        self.primary(1084,558,293,'保存我的推理並揭曉',self.reveal)
        self.txt(864,642,'分析結果',18,GOLD,True)
        if not self.blind:self.link(1203,642,165,'查看完整結果',partial(self.show_detail,('判盤對照',self.blind_answer)))
        self.pane(self.blind_answer,864,670,512,130)

    def replay_page(self):
        self.box(34,203,1371,111)
        self.chip(56,220,117,'載入歷史',self.load_replay)
        self.chip(186,220,139,'下一根 4H',self.next_replay,True)
        self.chip(339,220,154,'揭曉此刻分析',self.reveal_replay)
        self.txt(1379,239,self.replay_label.get(),18,BODY,True,845,'e')
        self.place(self.scale,62,278,1312,12)
        self.box(34,332,817,491)
        self.txt(59,370,'4H 歷史走勢',21,FG,True)
        self.txt(823,370,'未來 K 線已隱藏',16,MUT,True,259,'e')
        self.place(self.replay_chart,48,396,787,411)
        self.box(871,332,534,491)
        self.txt(897,370,'回放推理',21,FG,True)
        self.edit(self.replay_input,897,408,481,129)
        self.primary(897,554,163,'保存回放推理',self.save_replay_note)
        self.link(1218,577,151,'放大閱讀',partial(self.show_detail,('歷史回放',self.replay_text)))
        self.line(897,622,1377,622)
        self.pane(self.replay_text,897,643,483,159,16)

    def test_page(self):
        self.box(34,203,1371,87)
        for i,(s,var) in enumerate([('每側費用  /  bps',self.fee),('每側滑價  /  bps',self.slip)]):
            x=58+280*i
            self.txt(x,246,s,17,BODY)
            self.edit(var,x+146,224,100,45)
        self.primary(620,224,143,'開始回測',self.run_backtest)
        self.txt(1378,246,'合成資料，無市場驗證意義' if self.ex.get()=='Demo' else '歷史回測無法預示未來勝率',17,GOLD,True,580,'e')
        for i,key in enumerate(('early','late')):
            x=34+696*i
            self.box(x,307,675,313)
            self.txt(x+25,341,['前段  65%','後段  35%'][i],22,FG,True)
            self.line(x+25,371,x+649,371)
            v=self.tests[key] if self.tests else None
            if not v:
                self.txt(x+337,480,'等待回測結果',20,MUT,True,350,'center')
                continue
            self.txt(x+649,341,stamp(v['from'])[:10]+'   –   '+stamp(v['to'])[:10],16,MUT,True,350,'e')
            pairs=[('交易次數',str(v['n'])),('勝率','%.1f%%'%v['winrate'] if v['winrate']!=None else '—'),
                   ('期望值',ratio(v['expectancy'])),('總損益',ratio(v['total_r'])),('平均獲利',ratio(v['avg_win'])),
                   ('平均虧損',ratio(v['avg_loss'])),('最大回撤',ratio(v['drawdown'])),('最長連虧',str(v['loss_streak']))]
            for j,(s,value) in enumerate(pairs):
                self.metric(x+25+j%4*161,401+j//4*87,s,value,145,DOWN if value.startswith('-') else FG)
            self.line(x+25,553,x+650,553)
            self.txt(x+25,585,'略過  '+str(v['skipped'])+'  筆',17,MUT)
            self.txt(x+649,585,'樣本少於 30 筆，統計不穩定' if v['n']<30 else 'R 為初始風險單位',16,GOLD,True,310,'e')
        self.box(34,637,1371,186)
        self.txt(60,672,'回測說明與成交紀錄',20,FG,True)
        self.link(1210,672,160,'完整回測紀錄',partial(self.show_detail,('策略回測',self.test_text)))
        self.pane(self.test_text,60,704,1319,101,16)

    def journal(self):
        self.box(34,203,539,620)
        self.box(594,203,811,620)
        self.txt(60,241,'新增筆記',24,FG,True)
        self.chip(445,222,99,'本機儲存',h=33,fg=ACC,bg=ICE)
        self.edit(self.note,60,282,486,370)
        self.txt(60,690,'記下當時的證據、反方理由與失效點。',17,BODY)
        self.primary(60,742,151,'儲存筆記',self.save_note)
        self.txt(621,241,'交易日誌',24,FG,True)
        self.link(798,241,177,'可編輯交易計畫',partial(self.open_desk,1))
        self.chip(1116,219,138,'匯出 JSON',self.export,h=42)
        self.chip(1266,219,112,'清除日誌',self.clear_journal,h=42,fg=DOWN,bg=PINK)
        self.line(621,280,1377,280)
        self.pane(self.journal_text,621,298,757,504,17)
        self.journal_text.tag_configure('time',foreground=GOLD,font=self.font(17,True),spacing3=round(10*self.s))
        self.journal_text.tag_configure('time',spacing1=round(8*self.s))

    def preferences(self):
        self.box(34,203,617,620)
        self.box(672,203,733,620)
        self.txt(61,240,'分析設定',24,FG,True)
        self.txt(61,303,'最低第一目標盈虧比',19,FG,True)
        self.txt(622,303,'1 – 5 R',17,MUT,False,140,'e')
        self.edit(self.minr,61,332,161,48)
        self.txt(238,356,'R',19,BODY,True)
        self.primary(290,332,190,'套用並重新分析',self.apply_minimum)
        self.line(61,422,623,422)
        self.txt(61,467,'候選提示音',19,FG,True)
        self.switch(579,454,self.notify)
        self.txt(61,509,'出現符合規則的候選時，視窗會發出一次提示音。',17,BODY,w=555)
        self.txt(61,542,'提示音只表示符合條件，無法預示交易結果。',17,BODY,w=555)
        self.line(61,593,623,593)
        self.txt(61,634,'更新頻率',19,FG,True)
        self.metric(61,688,'報價更新','每 5 秒',216,ACC,24)
        self.metric(344,688,'已收盤 K 線檢查','每 60 秒',242,ACC,24)
        self.txt(700,240,'BTC Trade Analyst',24,FG,True)
        self.link(1010,240,221,'機器人設定與自測',partial(self.open_desk,5))
        self.chip(1280,221,96,VERSION,sel=True,h=34)
        groups=[('波段週期','持有 3 至 10 天，可延伸至約 30 天。','週線、日線和 4 小時為主，1 小時和 15 分鐘為輔。'),
                ('行情來源','OKX 和 Binance 使用公開行情，Demo 使用離線合成資料。','連線逾時、資料過期或切換來源時，暫停顯示有效即時候選。'),
                ('分析方式','電腦本機依固定規則計算量價與市場結構，無需 GPT。','程式無需登入交易所，也不會自動下單。'),
                ('本機儲存',str(self.store),'舊網頁版日誌不會自動匯入。')]
        for i,(k,first,second) in enumerate(groups):
            y=295+i*130
            self.txt(700,y,k,19,GOLD,True)
            self.txt(700,y+37,first,17,BODY,w=674)
            self.txt(700,y+67,second,17,BODY,w=674)
            if i!=3:self.line(700,y+95,1377,y+95)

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
        self.root=root; self.store=store or STORE/'state.json';self.market=Market();self.pool=ThreadPoolExecutor(max_workers=4);self.events=queue.Queue();self.busy=set();self.gen=0;self.closed=False;self.data=None;self.report=None;self.tick=None;self.deriv={};self.blind=False;self.hist=None;self.replay_report=None;self.last_alert=None;self.live_error=None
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
        self.gen+=1;self.data=self.report=self.tick=self.hist=self.replay_report=None;self.deriv={};self.live_error=None;self.last_alert=None;self.price.set('—');self.tick_label.set('等待新交易所報價');self.refresh_title();self.trends.set('—');self.chart.set([],self.tf.get());self.replay_chart.set([],'4H');self.replay_label.set('來源已切換，請重新載入歷史');settext(self.replay_text,'');settext(self.test_text,'來源已切換，請重新回測。');self.invalidate('等待新來源資料');self.refresh()
    def invalidate(self,msg):
        self.queue_draw()
        self.summary.set(msg);self.report=None;self.trends.set('分析不可用｜圖表如有保留僅供歷史參考');settext(self.live_text,msg);settext(self.lesson_text,msg);settext(self.blind_answer,'');
        for t in self.plan_boxes:settext(t,msg)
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
        if self.data:self.chart.set(self.data[self.tf.get()],self.tf.get(),[] if self.blind or not self.report else self.report['levels'])
    def render_report(self):
        self.queue_draw()
        r=self.report
        if not r:return
        self.trends.set('   |   '.join(LABELS[k]+' '+r['frames'][k]['label'] for k in FRAMES if k in r['frames']));prefix='【離線合成行情】\n' if self.ex.get()=='Demo' else ''
        self.blind_label.set(prefix+r['facts']+'\n'+r['question'])
        if self.blind:
            self.trends.set('獨立判盤中｜請自行辨識各週期結構')
            self.summary.set('獨立判盤中｜結論隱藏');settext(self.live_text,prefix+r['facts']);settext(self.lesson_text,'請先完成獨立判盤。');
            for t in self.plan_boxes:settext(t,'獨立判盤中，候選結論已隱藏。')
        else:
            self.summary.set(r['conclusion']);settext(self.live_text,prefix+report_text(r,self.deriv));settext(self.lesson_text,prefix+report_text(r,self.deriv));
            for t,p in zip(self.plan_boxes,r['plans']):settext(t,prefix+plan_text(p))
            eligible=[p for p in r['plans'] if p['active']]
            if self.notify.get() and self.ex.get()!='Demo' and len(eligible)==1:
                p=eligible[0];key=(self.ex.get(),p['signal_time'],p['side'])
                if key!=self.last_alert:self.last_alert=key;self.root.bell()
    def enter_blind(self):
        self.preview_blind=False;self.blind=True;settext(self.blind_answer,'先寫下你的判斷、依據與失效條件。');self.render_report();self.render_chart();self.page=4;self.detail=None;self.queue_draw()
    def reveal(self):
        if not self.report:messagebox.showinfo(APP,'目前沒有可用分析');return
        note=self.blind_input.get('1.0','end').strip()
        if not note:messagebox.showinfo(APP,'請先寫下自己的交易推理。');return
        r=self.report;self.add_note('獨立判盤：\n'+note,report=r);self.blind=False;self.render_report();self.render_chart();settext(self.blind_answer,'【你的推理】\n'+note+'\n\n【規則引擎的觀點，不是標準答案】\n'+report_text(r,self.deriv)+'\n\n'+'\n\n'.join(map(plan_text,r['plans']))+'\n\n比較：你是否交代了反方證據、風險與失效條件？不以事後漲跌判定推理品質。')
    def persist(self):
        try:save_state(self.store,self.state)
        except Exception as e:messagebox.showerror('儲存失敗',str(e))
        self.render_state()
    def add_note(self,text,**extra):self.state['journal'].insert(0,{'time':now_ms(),'exchange':self.ex.get(),'text':text,**extra});self.persist()
    def track(self,i):
        if self.blind or not self.report:messagebox.showinfo(APP,'沒有可保存的可見計畫');return
        p=self.report['plans'][i].copy();self.state['tracked'].insert(0,{'time':now_ms(),'exchange':self.ex.get(),'plan':p});self.add_note('保存候選計畫：\n'+plan_text(p),plan=p)
    def clear_tracks(self):
        if messagebox.askyesno(APP,'清除所有已保存交易假設？'):self.state['tracked']=[];self.persist()
    def restore_pos(self):
        p=self.state['position']
        if p:
            self.pside.set('多' if p['side']==1 else '空')
            for k,v in self.pvars.items():v.set(str(p[k]))
    def save_pos(self):
        try:
            if self.ex.get()=='Demo':raise ValueError('請先選擇真實交易所')
            p={k:float(v.get()) for k,v in self.pvars.items()};p.update(exchange=self.ex.get(),side=1 if self.pside.get()=='多' else -1)
            if any(not math.isfinite(p[k]) or p[k]<=0 for k in self.pvars) or p['lev']<1 or (p['entry']-p['stop'])*p['side']<=0:raise ValueError('請輸入正數，槓桿至少1，初始止損須位於風險方向')
            self.state['position']=p;self.add_note('手動持倉：\n'+pos_text(p))
        except Exception as e:messagebox.showerror('持倉輸入',str(e))
    def clear_pos(self):self.state['position']=None;self.persist()
    def save_note(self):
        t=self.note.get('1.0','end').strip()
        if t:self.add_note(t);self.note.delete('1.0','end')
    def clear_journal(self):
        if messagebox.askyesno(APP,'清除本機日誌？'):self.state['journal']=[];self.persist()
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')],initialfile='BTC_Trade_Analyst_journal.json')
        if path:
            try:save_state(Path(path),self.state)
            except Exception as e:messagebox.showerror('匯出失敗',str(e))
    def render_state(self):
        self.queue_draw()
        p=self.state['position'];px=self.tick['price'] if self.tick and p and p['exchange']==self.ex.get() and self.ex.get()!='Demo' and fresh_tick(self.tick) else None;settext(self.pos_report,pos_text(p,px) if p else '尚未保存持倉。')
        self.display_pnl=None
        self.position_values=[]
        if p:
            if px is not None:self.display_pnl=(px-p['entry'])*p['side']*p['qty']
            base=p['entry']*p['qty']
            risk=(p['entry']-p['stop'])*p['side']*p['qty']
            self.position_values=[('現價',money(px)),('名義價值',money(base)+' USDT'),('初始保證金估算',money(base/p['lev'])+' USDT'),('預設止損風險',money(risk)+' USDT')]
        parts=[]
        for x in self.state['tracked']:
            p=x['plan'];msg=f"{stamp(x['time'])}｜{x['exchange']}｜{side(p['side'])}｜{p['kind']}\n原進場 {money(p['low'])} – {money(p['high'])}｜止損 {money(p['stop'])}｜目標1 {money(p['t1'])}"
            if self.tick and x['exchange']==self.ex.get() and (self.ex.get()=='Demo' or fresh_tick(self.tick)):
                px=self.tick['price']; risk=(px-p['stop'])*p['side']; reward=(p['t1']-px)*p['side'];rr=reward/risk if risk>0 else None
                msg+='\n現價：'+money(px)+'｜'+('原始止損已越過（僅依當前報價）' if risk<=0 else '第一目標已越過（僅依當前報價）' if reward<=0 else '剩餘 '+ratio(rr)+'；原始條件須另行重估')
            else:msg+='\n等待相同來源新鮮報價。'
            parts.append(msg)
        settext(self.track_text,'\n\n'.join(parts) or '尚無保存計畫。')
        t=self.journal_text
        entries=self.state['journal']
        mark=(len(entries),id(entries[0]) if entries else None)
        if getattr(t,'journal_mark',None)!=mark:
            t.journal_mark=mark
            t.configure(state='normal');t.delete('1.0','end')
            if not entries:t.insert('end','尚無日誌。')
            for x in entries:
                if not isinstance(x,dict) or not all(k in x for k in ('time','exchange','text')):continue
                t.insert('end',stamp(x['time'])+'    /    '+x['exchange']+'\n','time')
                t.insert('end',x['text']+'\n\n',())
            t.configure(state='disabled');t.yview_moveto(0)
    def load_replay(self):
        ex=self.ex.get();self.replay_label.set('載入中…');self.submit('history',lambda:self.market.replay_load(ex),self.on_history)
    def on_history(self,res,err):
        if err:self.replay_label.set('載入失敗：'+str(err));return
        self.hist,i=res;self.scale.configure(from_=i,to=len(self.hist['4H'])-1);self.ri.set(i);self.replay_changed()
    def replay_changed(self,value=None):
        if self.hist is None:return
        i=self.ri.get();b=self.hist['4H'][i];ts=b.t+TF['4H'];a=cut(self.hist,ts)
        if min(map(len,a.values()))<25:return
        try:self.replay_report=analyze(a,b.c,self.rvalue(),ts,check=False);self.replay_chart.set(a['4H'],'4H');self.replay_label.set(('合成示範｜' if self.ex.get()=='Demo' else '')+'回放時刻 '+stamp(ts));settext(self.replay_text,'未來K線已隱藏。先寫下自己的推理，再揭曉。\n'+self.replay_report['facts'])
        except Exception as e:settext(self.replay_text,str(e))
    def next_replay(self):
        if self.hist:self.ri.set(min(self.ri.get()+1,len(self.hist['4H'])-1));self.replay_changed()
    def reveal_replay(self):
        if self.replay_report:settext(self.replay_text,report_text(self.replay_report)+'\n\n'+'\n\n'.join(map(plan_text,self.replay_report['plans'])))
    def save_replay_note(self):
        s=self.replay_input.get('1.0','end').strip()
        if s and self.replay_report:self.add_note('歷史回放 '+stamp(self.replay_report['time'])+'\n'+s,report=self.replay_report);self.replay_input.delete('1.0','end')
    def run_backtest(self):
        try:
            r=self.rvalue();fee=float(self.fee.get());slip=float(self.slip.get());
            if not all(math.isfinite(v) and 0<=v<=100 for v in (fee,slip)):raise ValueError('成本需介於0–100 bps')
        except Exception as e:messagebox.showerror('回測設定',str(e));return
        self.tests=None;self.queue_draw()
        ex=self.ex.get();settext(self.test_text,'下載歷史並執行回測中…');self.submit('test',lambda:backtest(self.market.data(ex,True)[0],r,fee,slip),self.on_backtest)
    def on_backtest(self,res,err):
        self.tests=None if err else res;self.queue_draw()
        if err:settext(self.test_text,'回測失敗：'+str(err));return
        out=['【合成資料，無市場驗證意義】' if self.ex.get()=='Demo' else '【歷史規則回測，非未來勝率】',res['note']]
        for k in ('early','late'):
            a=res[k];out += ['',('前段65%' if k=='early' else '後段35%')+'｜'+stamp(a['from'])+' 至 '+stamp(a['to']),f"交易 {a['n']} 筆｜勝率 {('%.1f%%'%a['winrate']) if a['winrate'] is not None else '—'}｜期望值 {ratio(a['expectancy'])}｜總計 {ratio(a['total_r'])}",f"最大回撤 {ratio(a['drawdown'])}｜最大連虧 {a['loss_streak']}｜平均獲利 {ratio(a['avg_win'])}｜平均虧損 {ratio(a['avg_loss'])}｜跳過 {a['skipped']}"]
            if a['n']<30:out.append('樣本少於30筆，統計不穩定。')
            for t in a['trades']:out.append(f"{stamp(t['t'])} {side(t['side'])} {t['kind']}｜{money(t['entry'])} → {money(t['exit'])}｜{ratio(t['r'])}｜{t['days']:.1f}天｜{t['outcome']}")
        settext(self.test_text,'\n'.join(out))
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
CONFIG_LABELS = {'risk':'每筆風險 %','leverage':'槓桿上限','fee':'每側費用 bps','slip':'每側滑價 bps','minimum':'最低淨盈虧比 R'}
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
        blockers=[]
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
    lines.append('請以繁體中文獨立判盤。預計持有 3–10 天，可延伸至 30 天。推演主要與替代劇本、多空機會、確認與反證、進場區、止損和兩階段止盈，說明追價和等待回踩的差別。缺資料時指出限制。')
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

def review(rows):
    groups=defaultdict(list)
    equity=peak=1000.
    dd=0
    for x in rows:
        equity+=x['net']
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
        for k in [side(x['s']), x['kind'], x['regime']]:groups[k].append(x)
    lines=[stats(rows),'已結算資金 %.2f U    已結算最大回撤 %.2f%%    平均每筆 %+.2f U'%(equity,100*dd,(equity-1000)/len(rows) if rows else 0)]
    for key,part in groups.items():lines.append(key+'　'+stats(part))
    if len(rows)<30:lines.append('樣本少於 30 筆，勝率容易受單筆結果影響。')
    return '\n'.join(lines)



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

def simulate(data,cfg):
    # 15m bar opens are the first available prices after a decision.
    timeline=data['15m']
    closes={k:[b.t+TF[k] for b in bars] for k,bars in data.items()}
    book=new_book()
    rows=[]
    first=None
    for b in timeline[-2880:]:
        ts=b.t
        available={}
        for k,times in closes.items():
            i=bisect_right(times,ts)
            if i<26 or ts-times[i-1]>=TF[k]:break
            available[k]=data[k][max(0,i-125):i]
        if len(available)!=5:continue
        if first is None:first=ts
        report=analyze(available,b.o,cfg['minimum'],ts)
        if book['position'] is None and ts>=book['block_until']:
            choice=evaluate(available,report,{},cfg)['pick']
            if choice and choice['token'] not in book['used']:
                enter(book,choice,ts,'歷史回測',cfg,'')
        if book['position']:
            fill=Bar(ts,b.o,b.o,b.o,b.o,0)
            trade=manage(book,ts,fill,snapshot=report)
            if not trade:trade=manage(book,ts+TF['15m'],b,history=True)
            if trade:rows.append(trade)
    if first is None:raise ValueError('五週期重疊歷史不足')
    return ('機器人逐根驗證　'+stamp(first)+' 至 '+stamp(timeline[-1].t+TF['15m'])+
            '\n15 分鐘開盤決策，僅使用當時已收盤資料。同根止損優先。未計歷史 OI、資金費與強平，未平倉排除。\n'+
            review(rows)+'\n\n'+'\n'.join(stamp(x['opened'])+' → '+stamp(x['closed'])+'  '+x['kind']+'  '+x['reason']+'  %+.2f U'%x['net'] for x in rows))

def history_test(ex,cfg):
    if ex=='Demo':return simulate(demo_data(),cfg)
    history={k:candles(ex,k,n) for k,n in [('1W',80),('1D',110),('4H',320),('1H',850),('15m',3020)]}
    for k,seq in history.items():
        if any(b.t-a.t!=TF[k] for a,b in zip(seq,seq[1:])):raise ValueError(k+' 歷史有缺口')
    return simulate(history,cfg)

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

def personal_result(item):
    if item.get('status')!='已平倉':return None
    s=1 if item['direction']=='多' else -1
    return (float(item['exit'])-float(item['entry']))*float(item['qty'])*s-float(item.get('fees') or 0)+float(item.get('funding') or 0)

def validate_personal(item):
    if not item['title'].strip():raise ValueError('請填名稱')
    for key in ('low','high','stop','t1','t2','t3','entry','qty','exit','fees','funding','margin','leverage'):
        if item[key].strip():
            low=-1e9 if key=='funding' else 0 if key=='fees' else 1 if key=='leverage' else 1e-10
            item[key]=str(finite(item[key],low))
    if item['low'] and item['high'] and float(item['low'])>float(item['high']):raise ValueError('進場下限高於上限')
    if item['status'] in ('持倉中','已平倉') and not (item['entry'] and item['qty']):
        raise ValueError('請輸入實際進場價與數量')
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


def minute_window(ex):
    if ex=='OKX':
        rows=request(OK,'/api/v5/market/candles',instId=SYMBOL,bar='1m',limit=245)['data']
    else:rows=request(BN,'/fapi/v1/klines',symbol='BTCUSDT',interval='1m',limit=245)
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
        if not force and self.source_id==ex and t-self.requested<20000 and t//60000==self.requested//60000:return
        self.requested=t
        def received(data,err):
            if not err:
                self.minutes=data
                self.source_id=ex
                self.received=now_ms()
            self.draw()
            self.app.queue_draw()
        self.app.submit('extreme',lambda:minute_window(ex),received)

    def window(self):
        if self.source_id!=self.app.ex.get() or now_ms()-self.received>65000:return []
        return rolling_bars(self.minutes,now_ms())

    def extrema(self,bars):
        if not self.rolling or self.app.ex.get()=='Demo':
            high,low=peaks(bars)
            return [(bars.index(high),high.h,-1),(bars.index(low),low.l,1)]
        if self.offset:return []
        minutes=self.window()
        if not minutes:return []
        tick=self.app.tick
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
        if live:
            cx=x(len(self.visible))
            self.create_line(cx,y(max(live))-2,cx,y(min(live))+2,fill=ACC,dash=(3,3))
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
            self.create_line(cx,cy,cx,yy,tx-direction*4,yy,fill='#acbfd3',tags='ext-line')
            self.create_text(tx,yy,text=label,font=('Segoe UI',-size,'bold'),anchor='w' if direction>0 else 'e',fill='#e2eaf5',tags='ext-price')


    def active(self):
        return self.app.section is None and self.app.page==0 and not self.app.blind and not self.app.classic_view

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
        for q in self.levels:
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
        self.backresult='使用同一套進出場規則與當前風控參數，最多回放近 30 天。'
        self.apiresult=''
        initial=self.ledger.book['source'] or 'OKX'
        super().__init__(root,'Demo' if '--demo' in sys.argv else initial)
        self.minr.set(str(self.ledger.cfg['minimum']))
        try:install_icons(root,self.iconpath)
        except (OSError,tk.TclError,AttributeError,ValueError):pass
        self.c.bind('<Map>',self.wake,add='+')
        root.bind('<Control-b>',lambda e:self.open_desk(0))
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
        self.backresult='請重新執行此來源的回測'
        super().source(name)

    def invalidate(self,msg):
        self.brain=None
        self.reason=msg
        super().invalidate(msg)
        self.refresh_desk()

    def apply_minimum(self):
        try:
            value=self.rvalue()
            cfg={**self.ledger.cfg,'minimum':value}
            with self.ledger.db:
                self.ledger.put('cfg',cfg)
                self.ledger.log('設定',cfg)
            self.ledger.cfg=cfg
            if self.desk:
                field_min=self.desk.options['minimum']
                field_min.delete(0,'end')
                field_min.insert(0,str(value))
            self.refresh()
        except Exception as exc:messagebox.showerror(APP,str(exc))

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
        if self.live_position() or self.blind or not self.report or not self.brain or self.dashboard_price() is None:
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
        self.link(1250,434,132,'完整分析',partial(self.show_detail,('完整分析',self.live_text)))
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
        if self.classic_view or self.blind:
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
        if self.desk and self.desk.winfo_exists():self.desk.update_view()

    def open_desk(self,i):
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
        for key in ('title date low high stop t1 t2 t3 margin leverage period entry qty exit fees funding end').split():
            color=DOWN if key=='stop' else UP if key in ('t1','t2','t3') else FG
            widget=tk.Entry(self.a.c,bg=RAIL,fg=color,insertbackground=FG,bd=0,highlightthickness=0)
            widget.bind('<KeyRelease>',self.changed)
            self.fields[key]=widget
        for key in ('logic','confirm','invalid','review'):
            self.fields[key]=tk.Text(self.a.c,bg=RAIL,fg=FG,insertbackground=FG,bd=0,highlightthickness=0,wrap='char',undo=True)
        self.load(next(iter(desk.items),None))

    def changed(self,event):
        self.notice=''
        self.a.queue_draw()

    def values(self):
        d={}
        for k,w in self.fields.items():
            d[k]=w.get('1.0','end-1c') if isinstance(w,tk.Text) else w.get().strip()
        return dict(d,direction=self.direction,status=self.status,files=self.images.copy())

    def load(self,key,data=None):
        v=self.desk.items.get(key,data or {})
        self.key=key
        self.direction=v.get('direction','多')
        self.status=v.get('status','計畫中')
        self.images=list(v.get('files',[]))
        self.photo=None
        self.path_index=self.index=0
        self.pending=None
        self.notice=''
        for name,w in self.fields.items():
            default=stamp(now_ms()) if name=='date' else ''
            value=str(v.get(name,default))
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
        nets=[personal_result(v) for v in items.values() if v['status']=='已平倉']
        total=sum(nets)
        rate='%.1f%%'%(100*sum(n>1e-8 for n in nets)/len(nets)) if nets else '—'
        a.txt(36,118,'我的交易',29,FG,True)
        a.chip(1030,96,145,'匯出 JSON',self.desk.export_records)
        a.primary(1197,92,207,'＋ 新增計畫',self.switch)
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
            a.txt(80,y+29,v['title'],19,FG,True,219)
            a.chip(304,y+13,44,v['direction'],fg=col,bg=GREEN if col==UP else PINK,h=30)
            a.chip(361,y+13,104,v['status'],sel=chosen,h=30,sz=15)
            net=personal_result(v)
            amount='%+.2f U'%net if net is not None else v['date'][:10]
            a.txt(80,y+71,(v['low'] or '—')+' – '+(v['high'] or '—'),17,BODY,w=244)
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
            if self.status=='已平倉':return '本筆淨損益  %+.3f U'%personal_result(validate_personal(v))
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
        a.edit(self.fields['title'],539,283,373,46)
        a.edit(self.fields['date'],925,283,225,46)
        a.chip(1163,285,215,self.status+'  ▾',self.choose_status,True,h=41)
        for i,name in enumerate(('交易計畫','實際成交','交易復盤','截圖')):
            a.chip(539+i*176,340,161,name,partial(self.tab,i),self.index==i,bg=WARM if self.index==i else PANEL,sz=18)
        a.line(539,390,1380,390)
        if self.index in (0,1):
            groups=[('direction','方向'),('low','進場下限'),('high','進場上限'),('stop','止損'),('t1','第一止盈'),('t2','第二止盈')] if self.index==0 else [
                ('entry','實際進場均價'),('qty','實際數量 BTC'),('exit','實際出場均價'),
                ('margin','保證金 U'),('leverage','槓桿倍數'),('period','預計持倉時間'),
                ('fees','手續費合計 U'),('funding','資金費收正付負'),('end','結算時間'),('t3','第三止盈（選填）')]
            for i,(key,title) in enumerate(groups):
                x,y=539+284*(i%3),408+83*(i//3)
                a.txt(x,y,title,16,BODY,True)
                if key=='direction':
                    for j,d in enumerate('多空'):
                        on=self.direction==d
                        a.chip(x+j*135,y+16,129,'做'+d,partial(setattr,self,'direction',d),h=46,
                               fg=(UP if j==0 else DOWN) if on else MUT,bg=(GREEN if j==0 else PINK) if on else TILE)
                else:a.edit(self.fields[key],x,y+16,266,46)
        if self.index in (0,2):
            for i,(key,title) in enumerate([('logic','進場理由'),('invalid','失效條件')] if self.index==0 else [('confirm','確認條件'),('review','交易復盤')]):
                h=75 if self.index==0 else 157
                y=(562 if self.index==0 else 404)+i*(h+10)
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

    def choose_status(self):
        names=('計畫中','持倉中','已平倉','已取消')
        self.a.popup_choices(1163,[(n,partial(setattr,self,'status',n)) for n in names],330)

class Desk(tk.Frame):
    names=('機器人決策','我的交易','詢問 AI','績效與回測','決策紀錄','設定與自測')

    def __init__(self,app):
        super().__init__(app.c,bg=PANEL)
        self.app=app
        self.db=app.ledger
        self.pages=[tk.Frame(self,bg=PANEL) for _ in self.names]
        bot,personal,ai,chart,log,settings=self.pages
        self.items=dict(self.db.records())
        self.portfolio=Portfolio(self)
        self.balance=label(strip_row(bot),'',GOLD,14)
        self.desc=label(strip_row(bot),'',BODY,11)
        bar=strip_row(bot)
        button(bar,'存多方計畫',partial(self.clone,0))
        button(bar,'存空方計畫',partial(self.clone,1))
        button(bar,'詢問 AI',partial(app.open_desk,2),True)
        button(bar,'查看成交',lambda:self.logs('結算'))
        button(bar,'持倉完整依據',lambda:self.logs('持倉'))
        self.bot=area(bot)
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
        bar=strip_row(chart)
        button(bar,'實際模擬績效',self.performance,True)
        button(bar,'執行逐根回測',self.run_sim)
        button(bar,'上次回測',lambda:settext(self.result,self.app.backresult))
        self.rows=[]
        self.curve=tk.Canvas(chart,bg=RAIL,height=139,highlightthickness=0)
        self.curve.pack(fill='x',padx=14,pady=6)
        self.curve.bind('<Configure>',lambda e:self.plot())
        self.result=area(chart)
        bar=strip_row(log)
        for kind in ('持倉','結算','進場','判斷','補查','AI','設定'):
            button(bar,kind,partial(self.logs,kind))
        button(bar,'匯出全部',self.export_audit)
        self.entries=area(log)
        self.options={}
        bar=strip_row(settings)
        self.enable=tk.BooleanVar(value=self.db.cfg['enabled'])
        check(bar,'開啟 BTC 自動模擬進場',self.enable)
        button(bar,'套用風控參數',self.save_options,True)
        button(bar,'執行離線自測',self.check_local)
        button(bar,'資源用量',self.profile)
        for i,k in enumerate(CONFIG_LABELS):
            if i%3==0:bar=strip_row(settings)
            label(bar,CONFIG_LABELS[k],MUT)
            self.options[k]=field(bar,self.db.cfg[k],8)
        self.info=area(settings)
        settext(self.info,'單一模擬帳戶　1,000 USDT 起始，單筆持倉。只用公開行情。\n'
                '停用自動進場後仍追蹤止損。暫停首頁行情更新、睡眠或關機期間無法即時監控。\n'
                '第一目標減半並將止損移至進場價，餘倉依 4H 追蹤，最長 30 天。費用與滑價採每側基點。\n'
                '資金費以可取得的歷史記錄估算。5 秒報價取樣可能漏掉瞬間觸價，未模擬清算或委託深度。\n'
                '獨立判盤僅隱藏主畫面提示。機器人持續監控，Demo 僅供演練。\n'
                '機器人資料庫　'+str(STORE/'paper13.sqlite3'))
        self.shown_log='結算'

    def activate(self,index):
        for frame in self.pages:frame.pack_forget()
        if index==1:return
        self.pages[index].pack(fill='both',expand=True)
        if index==3:self.performance()
        if index==4:self.logs(self.shown_log)
        self.update_view()

    def update_view(self):
        if self.app.section!=0 or self.app.root.state() in ('withdrawn','iconic'):return
        a=self.app
        book=self.db.book
        p=book['position']
        px=a.tick['price'] if a.tick and fresh_tick(a.tick) and a.ex.get()==book['source'] else None
        unrealized=(px-p['entry'])*p['left']*p['s'] if px and p else 0 if not p else None
        equity=book['cash']+unrealized if unrealized is not None else None
        self.balance.configure(text='BTC / USDT    '+a.ex.get()+'     權益 '+money(equity)+' U      帳戶餘額 '+money(book['cash'])+' U      浮動 '+money(unrealized)+' U')
        self.desc.configure(text=a.reason,wraplength=max(self.winfo_width()-80,720))
        view='等待資料'
        if a.brain and a.report:view=rationale(a.report,a.brain)
        if p:view=position_text(p).split('開單時的行情')[0]+'\n\n最新觀察（已有持倉時不加倉）\n'+view
        settext(self.bot,view)

    def clone(self,i):
        a=self.app
        if not a.brain or not a.report:return messagebox.showinfo(APP,'等待有效行情',parent=self)
        p=a.brain['plans'][i]
        v={k:round(p[k],2) for k in ('low','high','stop','t1','t2')}
        v.update(direction=side(p['side'])[0],title=a.ex.get()+' '+p['kind'],logic=rationale(a.report,a.brain),
                 confirm=p['reason'],invalid=p['invalidation'],period='3–10 天')
        self.portfolio.switch(data=v)

    def export_records(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.json',initialfile='BTC-personal.json')
        if path:save_state(Path(path),list(self.items.values()))

    def export_audit(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.json',initialfile='BTC-paper.json')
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
        self.rows=[v for t,v in reversed(self.db.recent('結算',-1))]
        self.plot()
        mine=[{'net':personal_result(x)} for x in self.items.values() if x['status']=='已平倉']
        settext(self.result,review(self.rows)+'\n\n個人已平倉　'+stats(mine)+'\n\n'+'\n'.join(
            stamp(x['closed'])+'　'+x['ex']+'　'+side(x['s'])+'　'+x['reason']+'　%+.3f U'%x['net'] for x in reversed(self.rows)))

    def run_sim(self):
        ex=self.app.ex.get()
        cfg=self.db.cfg.copy()
        if getattr(self,'simulating',False):return
        self.simulating=True
        settext(self.result,'下載 '+ex+' 歷史資料並逐根驗證…')
        work=self.app.pool.submit(history_test,ex,cfg)
        def done():
            if not work.done():
                self.after(400,done)
                return
            self.simulating=False
            try:self.app.backresult=ex+'　'+work.result()
            except Exception as exc:self.app.backresult='回測失敗 '+str(exc)
            settext(self.result,self.app.backresult)
        self.after(400,done)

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
            cfg={**self.db.cfg,'enabled':self.enable.get()}
            for k,entry in self.options.items():cfg[k]=finite(entry.get(),*BOUNDS[k])
            with self.db.db:
                self.db.put('cfg',cfg)
                self.db.log('設定',cfg)
            self.db.cfg=cfg
            self.app.minr.set(str(cfg['minimum']))
            self.app.refresh()
            settext(self.info,'已儲存。新倉套用本次設定，既有持倉沿用進場時的費用與滑價。')
        except Exception as exc:messagebox.showerror(APP,str(exc),parent=self)

    def check_local(self):
        try:settext(self.info,self_test())
        except Exception:settext(self.info,traceback.format_exc())

    def profile(self):
        cpu=time.process_time()
        start=time.monotonic()
        settext(self.info,'量測 15 秒中。可縮小視窗測背景，完成後回此頁查看。')
        def finish():
            elapsed=time.monotonic()-start
            load=100*(time.process_time()-cpu)/elapsed/(os.cpu_count() or 1)
            settext(self.info,'平均 CPU %.3f%%（全機）　工作集 %.1f MB　取樣 %.1f 秒'%(load,memory_mb(),elapsed))
        self.after(15000,finish)

def memory_mb():
    class Counter(ctypes.Structure):
        _fields_=[('size',ctypes.c_uint32),('faults',ctypes.c_uint32)]+[(n,ctypes.c_size_t) for n in ('peak','current','p1','p2','n1','n2','page','pagepeak')]
    counters=Counter()
    counters.size=ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(counters),counters.size):
        raise OSError('無法讀取 Windows 工作集')
    return counters.current/1048576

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
def import_legacy():
    import tempfile,msvcrt,shutil
    old=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'BTCTradeAnalyst'
    if STORE.exists() or not old.is_dir():return
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        stage=Path(temp)/'Data'
        stage.mkdir()
        db=old/'paper13.sqlite3'
        if db.is_file():
            with (old/'v13.lock').open('rb') if (old/'v13.lock').is_file() else db.open('rb') as guard:
                if guard.name.endswith('v13.lock'):
                    try:msvcrt.locking(guard.fileno(),msvcrt.LK_NBRLCK,1)
                    except OSError:raise RuntimeError('請先結束舊版 BTC Trade Analyst，再重新啟動。')
                from contextlib import closing
                with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(stage/db.name)) as dst:
                    src.backup(dst)
                    if dst.execute('pragma quick_check').fetchone()!=('ok',):raise RuntimeError('資料庫驗證失敗')
        if (old/'state.json').is_file():
            load_state(old/'state.json')
            shutil.copyfile(old/'state.json',stage/'state.json')
        stage.rename(STORE)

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
            for i in (0,1,2,3,4,5,1):
                a.open_desk(i)
                paint()
            editor=a.desk.portfolio
            editor.fields['title'].insert(0,'測試交易')
            for i in range(4):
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
            a.go(0)
            paint()
        finally:
            a.close()
        db=Ledger(STORE/'paper13.sqlite3')
        try:
            assert len(db.records())==1 and db.records()[0][1]['title']=='測試交易修改'
        finally:db.db.close()

if __name__=='__main__':
    if '--release-smoke' in sys.argv:
        try:
            print(self_test())
            release_smoke()
        except Exception:
            if sys.stderr:traceback.print_exc()
            sys.exit(1)
    else:main()
