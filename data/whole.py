# 第一次用时把 data/parts 里的十块按顺序拼成 data/hubei.blend，核对无误才算数。由双击的 bat 或 sh 启动，不用手动运行
import os,sys,time,hashlib,shutil
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
HERE=os.path.dirname(os.path.abspath(__file__)); P=os.path.join(HERE,'parts'); TO=os.path.join(HERE,'hubei.blend'); TMP=TO+'.part'
SIZE=457355943; SHA='324747f3f0d1b5c455178fe18aa4212befcb0d72fff2390cec5150827d595d4e'; N=10
def end(m,c): print('\n==== '+m,flush=True); os._exit(c)
if os.path.exists(TO): end('工程已经拼好了。',0)
L=[os.path.join(P,'hubei.blend.%02d'%i) for i in range(1,N+1)]; miss=[os.path.basename(x) for x in L if not os.path.exists(x)]
if miss: end('包里缺了这几块：'+'、'.join(miss)+'。请重新下载，整个解压后再双击。',3)
if shutil.disk_usage(HERE).free<SIZE+2e8: end('这个盘的空间不够，至少要再空出 1 GB。',3)
print('\n==== 第一次用，先把工程拼好，只做这一次……',flush=True); t=time.time(); h=hashlib.sha256(); n=0
try:
    with open(TMP,'wb') as o:
        for x in L:
            with open(x,'rb') as f:
                while True:
                    b=f.read(1<<22)
                    if not b: break
                    o.write(b); h.update(b); n+=len(b)
except OSError as e: end('没能写完：%s'%e,3)
if n!=SIZE or h.hexdigest()!=SHA:
    os.remove(TMP); end('拼出来的工程不对，多半是没下载完整。请重新下载，整个解压后再双击。',3)
os.replace(TMP,TO); end('工程拼好了，用了 %.0f 秒。'%(time.time()-t),0)
