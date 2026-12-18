"""Build, test and stage the portable application on a clean Windows x64 runner."""
from pathlib import Path
import os, tempfile, subprocess, hashlib, sys, base64, zipfile, runpy, shutil, ctypes, time
from ctypes import wintypes
UPDATE=r'''@echo off
setlocal
set "BTA_FILE=%~f0"
powershell.exe -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $path=$env:BTA_FILE; $dir=Split-Path -LiteralPath $path; $dest=Join-Path $dir '@EXE@'; $tmp=Join-Path $dir ([guid]::NewGuid().ToString()+'.tmp'); $lock=$null; try { $guard=Join-Path $env:LOCALAPPDATA 'BTCTradeAnalyst\v13.lock'; if(Test-Path -LiteralPath $guard){$lock=[IO.File]::Open($guard,'Open','ReadWrite','None')}; $content=[IO.File]::ReadAllText($path); $start=$content.LastIndexOf('::BTA_PAYLOAD::'); if($start -lt 0){throw 'Missing payload'}; $bytes=[Convert]::FromBase64String($content.Substring($start+15)); $actual=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($bytes)).Replace('-',''); if($actual -ne '@SHA@'){throw 'Invalid package checksum'}; if(Test-Path -LiteralPath $dest){if([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($dest))).Replace('-','') -ne $actual){throw 'Different EXE with same version exists. No files replaced.'}}else{[IO.File]::WriteAllBytes($tmp,$bytes); if([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($tmp))).Replace('-','') -ne $actual){throw 'Write failed'}; [IO.File]::Move($tmp,$dest)}; Write-Host ('Ready: '+$dest) } catch { Write-Host $_.Exception.Message; exit 1 } finally { if($lock){$lock.Dispose()}; if([IO.File]::Exists($tmp)){[IO.File]::Delete($tmp)} }"
if errorlevel 1 (
 echo Update stopped. Exit the app including tray icon and check your update file.
 if not defined BTA_BATCH pause
 exit /b 1
)
if not defined BTA_BATCH pause
exit /b 0
::BTA_PAYLOAD::
'''
root=Path(__file__).resolve().parent
os.chdir(root)
src=root/'analyst.pyw'
def run(*cmd,where=root,ok=True):
    r=subprocess.run(cmd,cwd=where,timeout=240)
    if (r.returncode==0)!=ok: raise RuntimeError((cmd[0],r.returncode))
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def smoke(path,where):
    run(path,'--release-smoke',where=where)
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    os.environ.update(LOCALAPPDATA=str(t),BTA_BATCH='1',PYTHONUTF8='1')
    app=runpy.run_path(str(src))
    store=app['STORE']
    store.mkdir(parents=True,exist_ok=True)
    icon=app['trade_icon']()
    run(sys.executable,src,'--release-smoke')
    name=app['EXE_NAME']
    run(sys.executable,'-m','PyInstaller','--onefile','--windowed','--noconfirm','--noupx',
        '--icon',icon,'--name',name,'--distpath',t,'--specpath',t,'--workpath',t/'work',src)
    exe=t/(name+'.exe')
    sha=digest(exe)
    zipfile_path=t/(name+'.zip')
    with zipfile.ZipFile(zipfile_path,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(exe,exe.name)
        z.write(root/'Readme.txt','Readme.txt')
    unpack=t/'全新 安裝'
    with zipfile.ZipFile(zipfile_path) as z:
        assert z.testzip() is None
        z.extractall(unpack)
    assert digest(unpack/exe.name)==sha
    smoke(unpack/exe.name,unpack)
    print('PASS ZIP, extraction, portable UI, chart and trade tests',flush=True)
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.FindWindowW.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR]
    user.FindWindowW.restype=wintypes.HWND
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user.IsWindowVisible.argtypes=[wintypes.HWND]
    title=app['APP']+' | 波段交易教練'
    if user.FindWindowW(None,title):raise RuntimeError('Existing application window')
    proc=subprocess.Popen([unpack/exe.name,'--demo'],cwd=unpack)
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        if proc.poll() is not None:raise RuntimeError('Early exit')
        hwnd=user.FindWindowW(None,title)
        if hwnd and user.IsWindowVisible(hwnd):break
        time.sleep(.2)
    else:raise RuntimeError('Main window did not appear')
    time.sleep(2)
    assert user.PostMessageW(hwnd,0x10,0,0)
    assert proc.wait(timeout=30)==0
    for err in store.glob('*error.log'):raise RuntimeError(err.read_text(encoding='utf8'))
    print('PASS regular Windows entry point, visible window, close',flush=True)
    update=t/('Update-'+name+'.cmd')
    head=UPDATE.replace('@EXE@',exe.name).replace('@SHA@',sha)
    update.write_bytes(head.replace('\n','\r\n').encode('ascii')+base64.encodebytes(exe.read_bytes()))
    old=t/'舊版 資料夾'
    old.mkdir()
    previous=old/'BTCTradeAnalyst-V1.6.0.exe'
    previous.write_bytes(b'old-file-preservation-fixture')
    db=app['Ledger'](store/'paper13.sqlite3')
    db.save_personal(None,dict(title='更新測試',status='計畫中'))
    db.book['cash']=947.25
    with db.db: db.put('book',db.book)
    db.db.close()
    app['save_state'](store/'state.json',dict(journal=[dict(time=1766000000000,exchange='Demo',text='測試')],tracked=[],position=None))
    stamps={p:digest(p) for p in (previous,store/'paper13.sqlite3',store/'state.json')}
    cmd=old/update.name
    def install(success):
        run('cmd.exe','/d','/c',cmd.name,where=old,ok=success)
        assert all(digest(p)==v for p,v in stamps.items())
        assert not list(old.glob('*.tmp'))
    broken=bytearray(update.read_bytes())
    broken[len(head)+1024]=66 if broken[len(head)+1024]==65 else 65
    cmd.write_bytes(broken)
    install(False)
    assert not (old/exe.name).exists()
    cmd.write_bytes(update.read_bytes())
    with (store/'v13.lock').open('a+b'):
        install(False)
    assert not (old/exe.name).exists()
    install(True)
    install(True)
    assert digest(old/exe.name)==sha
    smoke(old/exe.name,old)
    assert all(digest(p)==v for p,v in stamps.items())
    print('PASS corrupt payload, open app, repeated install, saved records, account and journal',flush=True)
    # Deliver the complete directory distribution after verifying the standalone updater.
    run(sys.executable,'-m','PyInstaller','--onedir','--windowed','--noconfirm','--noupx',
        '--icon',icon,'--name',name,'--distpath',t/'full','--specpath',t,'--workpath',t/'dirwork',src)
    folder=t/'full'/name
    sources=folder/'Source'
    sources.mkdir()
    shutil.copyfile(src,sources/'analyst.pyw')
    shutil.copyfile(icon,sources/'BTCTradeAnalyst.ico')
    (sources/'requirements.txt').write_text('pyinstaller==6.14.2\npillow==11.3.0\n',encoding='ascii')
    (sources/'Rebuild.bat').write_bytes(('@echo off\r\ncd /d "%~dp0"\r\npy -3.12 -m PyInstaller --onedir --windowed --icon BTCTradeAnalyst.ico --name '+name+' analyst.pyw\r\npause\r\n').encode('ascii'))
    (folder/'DEMO.bat').write_bytes(('@echo off\r\n"%~dp0'+exe.name+'" --demo\r\n').encode('ascii'))
    intro=(root/'Readme.txt').read_text('utf8').split('未來更新')[0]
    info=intro+'資料夾說明\n請保留 _internal 與主程式在同一層。DEMO.bat 啟動模擬行情。Source 供查看原始碼，正常使用不需要執行任何建置腳本。\n\n'+'個人資料\n個人交易及模擬紀錄保存在 %LOCALAPPDATA%\\BTCTradeAnalyst。\n'
    (folder/'README.txt').write_text(info,encoding='utf-8-sig')
    assert {x.name for x in folder.iterdir()}=={exe.name,'Source','_internal','DEMO.bat','README.txt'}
    archive=shutil.make_archive(str(t/'complete'),'zip',folder)
    unpack=t/'完整 測試'
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(unpack)
    assert all(digest(f)==digest(unpack/f.relative_to(folder)) for f in folder.rglob('*') if f.is_file())
    smoke(unpack/exe.name,unpack)
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.FindWindowW.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR]
    user.FindWindowW.restype=wintypes.HWND
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user.IsWindowVisible.argtypes=[wintypes.HWND]
    title=app['APP']+' | 波段交易教練'
    if user.FindWindowW(None,title):raise RuntimeError('Existing application window')
    proc=subprocess.Popen(['cmd.exe','/d','/c','DEMO.bat'],cwd=unpack)
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        if proc.poll() is not None:raise RuntimeError('Early exit')
        hwnd=user.FindWindowW(None,title)
        if hwnd and user.IsWindowVisible(hwnd):break
        time.sleep(.2)
    else:raise RuntimeError('Main window did not appear')
    time.sleep(2)
    assert user.PostMessageW(hwnd,0x10,0,0)
    assert proc.wait(timeout=30)==0
    for err in store.glob('*error.log'):raise RuntimeError(err.read_text(encoding='utf8'))
    print('PASS regular Windows entry point, visible window, close',flush=True)
    print('PASS full directory and demo batch file',len(list(unpack.rglob('*'))),digest(unpack/exe.name))
    shutil.copytree(folder,root/'release'/('BTCTradeAnalyst-V1.6.1-Windows'))
