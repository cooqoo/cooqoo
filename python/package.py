import os,sys,shutil,runpy,hashlib,subprocess,ctypes,time,tempfile,base64,zlib
from pathlib import Path
from ctypes import wintypes as w
out=Path('release/BTCTradeAnalyst').resolve()
out.mkdir(parents=True)
src=out/'main.pyw'
shutil.copyfile('python/main.pyw',src)
a=runpy.run_path(str(src))
a['trade_icon']()
head=r"""@echo off
setlocal
cd /d "%~dp0"
set "JR_CMD=%~f0"
set "PY=py -3"
py -3 -c "import tkinter,sys;assert sys.version_info>=(3,10)" >nul 2>&1
if errorlevel 1 set "PY=python"
%PY% -c "import pathlib,os;f=pathlib.Path(os.environ['JR_CMD']);exec(f.read_bytes().split(b'#PYCODE'+bytes([10]),1)[1])"
if errorlevel 1 (
 echo Update failed. Close BTC Trade Analyst and check Python 3.10+ with Tk.
 if not defined JR_TEST pause
 exit /b 1
)
if not defined JR_TEST pause
exit /b 0
#PYCODE
import sys,os,hashlib,zlib,base64,tempfile,subprocess,msvcrt,re
from pathlib import Path
dest=f.parent
main=dest/'main.pyw'
assert main.is_file() and sys.version_info>=(3,10)
old=main.read_bytes()
version=re.search(rb"^VERSION='V([\d.]+)'",old,re.M)
if not version or b'class Analyst(App)' not in old or tuple(map(int,version[1].split(b'.')))>(1,7,2):raise RuntimeError('Unknown application or newer version')
lock=dest/'Data'/'v13.lock'
if lock.exists():
    guard=lock.open('r+b')
    msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
data=zlib.decompress(base64.b64decode(payload))
if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Checksum')
with tempfile.TemporaryDirectory(dir=dest) as d:
    stage=Path(d)/'main.pyw'
    stage.write_bytes(data)
    def test(path):
        subprocess.run([sys.executable,str(path),'--release-smoke'],check=True,timeout=65)
    test(stage)
    if data!=old:
        backup=Path(d)/'old.pyw'
        backup.write_bytes(old)
        stage.replace(main)
        try:test(main)
        except BaseException:
            backup.replace(main)
            raise
print('Ready: BTC Trade Analyst V1.7.2')
"""
cmd=out/'Update.cmd'
payload=base64.b64encode(zlib.compress(src.read_bytes(),9))
head=head.replace('data=zlib.decompress',f'expected={hashlib.sha256(src.read_bytes()).hexdigest()!r}\npayload={payload!r}\ndata=zlib.decompress')
cmd.write_bytes(head.encode('ascii'))
start=out/'Start.cmd'
start.write_bytes(b'@echo off\r\ncd /d "%~dp0"\r\nwhere pyw.exe >nul 2>&1\r\nif errorlevel 1 (start "" pythonw.exe "%~dp0main.pyw") else (start "" pyw.exe -3 "%~dp0main.pyw")\r\n')
(out/'README.txt').write_text("""BTC Trade Analyst V1.7.2  Windows Python 版
需要 Python 3.10 以上及 tkinter。選用的 Pillow 可讀取更多截圖格式。
先關閉舊版，解壓到固定可寫入的位置。雙擊 main.pyw，或執行 Start.cmd。
首次開啟會在同一資料夾產生 BTC Trade Analyst 捷徑。右鍵點捷徑，選釘選到工作列。
縮小留在工作列，按 X 關閉。程式結束後不再更新行情。
Data 不存在時會從舊版 AppData 複製交易資料庫與日誌。兩份資料不會同步。請保留截圖原檔。
更新前關閉程式。把新版 Update.cmd 放進 main.pyw 所在資料夾再雙擊，無需重新下載整包。
本包的 Update.cmd 僅包含 V1.7.2，不會上網搜尋新版。搬動資料夾後請移除舊捷徑重開程式並重新釘選。
""",encoding='utf-8-sig')
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    os.environ.update(LOCALAPPDATA=str(t),JR_TEST='1')
    old=t/'BTCTradeAnalyst'
    old.mkdir()
    db=a['Ledger'](old/'paper13.sqlite3')
    db.save_personal(None,dict(title='Migration',status='計畫中'))
    db.db.close()
    (old/'v13.lock').touch()
    a['save_state'](old/'state.json',dict(journal=[],position=None,tracked=[]))
    folder=t/'程式 測試'
    shutil.copytree(out,folder)
    entry=folder/'main.pyw'
    entry.write_bytes(entry.read_bytes().replace(b"VERSION='V1.7.2'",b"VERSION='V1.6.1'"))
    subprocess.run(['cmd.exe','/d','/c','Update.cmd'],cwd=folder,check=True,timeout=145)
    assert entry.read_bytes()==src.read_bytes()
    print('PASS updater, trade and UI tests',flush=True)
    u=ctypes.WinDLL('user32')
    u.FindWindowW.argtypes=[w.LPCWSTR,w.LPCWSTR]
    u.FindWindowW.restype=w.HWND
    u.ShowWindow.argtypes=[w.HWND,ctypes.c_int]
    u.IsIconic.argtypes=[w.HWND]
    u.IsWindowVisible.argtypes=[w.HWND]
    u.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    u.GetWindowLongW.argtypes=[w.HWND,ctypes.c_int]
    def find_app():
        found=[]
        @ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        def visit(hwnd,param):
            text=ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(w.HWND(hwnd),text,256)
            if u.IsWindowVisible(hwnd) and 'BTC 交易教練 '+a['VERSION'] in text.value:found.append(hwnd)
            return True
        u.EnumWindows(visit,0)
        return found[0] if found else 0
    link=folder/'BTC Trade Analyst.lnk'
    for i in range(2):
        if i==0:subprocess.Popen([Path(sys.executable).with_name('pythonw.exe'),entry,'--demo'],cwd=folder)
        else:os.startfile(link)
        for _ in range(180):
            hwnd=find_app()
            if hwnd and link.exists() and u.IsWindowVisible(hwnd):break
            time.sleep(.2)
        else:raise RuntimeError(str(list(folder.iterdir()))+str([p.read_text('utf8') for p in folder.glob('Data/*.log')]))
        time.sleep(1)
        u.ShowWindow(hwnd,6)
        time.sleep(1.5)
        assert u.IsIconic(hwnd) and u.IsWindowVisible(hwnd) and not (u.GetWindowLongW(hwnd,-20)&128)
        u.ShowWindow(hwnd,9)
        time.sleep(.8)
        assert not u.IsIconic(hwnd) and u.IsWindowVisible(hwnd)
        u.PostMessageW(hwnd,16,0,0)
        time.sleep(3)
        assert not find_app()
        print('PASS minimize, wait, restore and close',i,flush=True)
    db=a['Ledger'](folder/'Data/paper13.sqlite3')
    assert db.records()[0][1]['title']=='Migration'
    db.db.close()
    assert not list(folder.glob('Data/*error.log'))
    print('PASS shortcut activation and data migration')
