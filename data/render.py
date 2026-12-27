# 湖北农家院 渲染脚本（由双击的 bat 或 sh 启动，不用手动运行）
# blender -b 工程/hubei.blend -P 工程/render.py -- test | render 4k|2k|1080|720 | join 4k|2k|1080|720 | check
import bpy,sys,os,time,json,subprocess,shutil
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
if os.name=='nt': # 渲染的时候别让电脑自动睡着；只在这个窗口开着时有效，不改系统设置
    try: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    except Exception: pass
A=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
MODE=A[0] if A else 'test'; SIZE=A[1] if len(A)>1 else '1080'
SIZES={'4k':(3840,2160,40),'2k':(2560,1440,48),'1080':(1920,1080,64),'720':(1280,720,32)}
NAME={'4k':'4K','2k':'2K','1080':'1080p','720':'720p 小样'}
OUT=os.path.join(ROOT,'渲染出来的帧'); FILM=os.path.join(ROOT,'成片'); REC=os.path.join(ROOT,'测速结果.json')
FR=lambda k,f:os.path.join(OUT,k,'%05d.jpg'%f)
def say(*a): print('\n==== '+' '.join(str(x) for x in a),flush=True)
def die(*a): say(*a); sys.stdout.flush(); os._exit(3)
def hms(s):
    s=int(s); d,s=divmod(s,86400); h,s=divmod(s,3600); m,s=divmod(s,60)
    return ('%d 天 %d 小时'%(d,h) if d else '%d 小时 %d 分'%(h,m) if h else '%d 分 %d 秒'%(m,s) if m else '%d 秒'%s)
S=bpy.context.scene
if not S.timeline_markers: # 直接用 python 模块测试时
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,'hubei.blend'),use_scripts=False,load_ui=False); S=bpy.context.scene
if bpy.app.version<(5,2,0): die('你装的是 Blender %s，太旧了。请到 blender.org 下载 5.2 LTS 版再来。'%bpy.app.version_string)
END=S.frame_end; TAB=json.loads(S.get('镜头表','[]')); SPP=float(os.environ.get('HUBEI_SPP','1'))
# 第二版的 25 个镜头还在原来的帧号上，新补的镜头接在后面；看的时候按“播放顺序”排，渲和合成都照这个顺序
PLAY=[f for i in json.loads(S.get('播放顺序','[]')) for f in range(TAB[i][0],TAB[i][1]+1)] or list(range(1,END+1)); ODD=[f for f in PLAY if f%2]; EVEN=[f for f in PLAY if f%2==0]; OLD=int(S.get('第二版帧数',0)); OLDSIZE=418160355
assert sorted(PLAY)==list(range(1,END+1))
def whole(p): # 半路关掉时最后一张可能没写完，没写完的重渲
    try:
        if os.path.getsize(p)<4000: return False
        with open(p,'rb') as f: f.seek(-2,2); return f.read(2)==b'\xff\xd9'
    except OSError: return False
def gpu():
    """挑出显卡；只改这一次运行，不动 Blender 里保存的设置"""
    P=bpy.context.preferences.addons['cycles'].preferences; best=None
    for t in('OPTIX','CUDA','HIP','ONEAPI','METAL'):
        try: P.compute_device_type=t
        except TypeError: continue
        try: P.refresh_devices()
        except Exception: pass
        d=[x for x in P.devices if x.type==t]
        if d: best=t; break
    if not best:
        try: P.compute_device_type='NONE'
        except TypeError: pass
        S.cycles.device='CPU'; return None,'没有找到能用的显卡，只能用处理器慢慢渲'
    for x in P.devices: x.use=x.type==best
    S.cycles.device='GPU'; return best,'、'.join(x.name for x in P.devices if x.use)
def vram():
    try:
        q=subprocess.run(['nvidia-smi','--query-gpu=memory.total,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=15,creationflags=0x08000000 if os.name=='nt' else 0).stdout.strip().splitlines()[0].split(','); return int(q[0])/1024,int(q[1])/1024
    except Exception: return None,None
def setup(k):
    w,h,spp=SIZES[k]; R=S.render; R.resolution_x=w; R.resolution_y=h; R.resolution_percentage=100; S.cycles.samples=max(1,int(spp*SPP)); BASE[0]=spp*SPP; R.use_persistent_data=True; R.use_overwrite=True; R.use_file_extension=True; I=R.image_settings
    try: I.media_type='IMAGE'
    except Exception: pass
    I.file_format='JPEG'; I.color_mode='RGB'; I.quality=96; kind,nm=gpu(); tot,used=vram(); say('显卡：',nm,'' if tot is None else '，显存 %.0f GB，已经被别的程序占了 %.1f GB'%(tot,used)); S.cycles.use_denoising=True
    S.cycles.denoiser='OPENIMAGEDENOISE'; S.cycles.denoising_use_gpu=kind is not None; S.cycles.use_auto_tile=True; S.cycles.tile_size=2048
    free=None if tot is None else tot-used; R.use_simplify=True; lim='OFF'
    if free is not None: lim='4096' if free>9 else '2048' if free>5 else '1024'
    elif kind is None: lim='2048'
    try: S.cycles.texture_limit_render=lim
    except Exception: pass
    if free is not None and free<5.5: say('空闲显存偏少，已把贴图自动缩小一档。把游戏、浏览器、剪辑软件关掉再渲，会更快。'); S.cycles.tile_size=1024
    return kind,nm
def every(): # 工程里所有会动的数据
    D=bpy.data
    for c in(D.objects,D.lights,D.cameras,D.meshes,D.materials,D.node_groups,D.shape_keys,D.worlds,D.scenes):
        for x in c:
            yield x
            nt=getattr(x,'node_tree',None) if not isinstance(x,bpy.types.Scene) else None
            if nt: yield nt
ANI=None; NOW=[None]; MUL=json.loads(S.get('采样倍数','[]')); BASE=[64]
def spp_at(f): # 屋里暗的镜头多算一些，不留噪点
    k=next((i for i,t in enumerate(TAB) if t[0]<=f<=t[1]),None); S.cycles.samples=max(1,int(BASE[0]*(MUL[k] if k is not None and k<len(MUL) else 1.)))
def curves(ad):
    try: return list(ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves)
    except Exception: return None
def pin(f):
    """这个镜头里其实不动的东西先钉住，电脑就不用每帧都重新整理一遍；换镜头时放开"""
    global ANI
    k=next((i for i,t in enumerate(TAB) if t[0]<=f<=t[1]),None)
    if k is None or k==NOW[0]: return
    if ANI is None: ANI=[(x,x.animation_data.action,x.animation_data.action_slot) for x in every() if x.animation_data and x.animation_data.action and not isinstance(x,bpy.types.Scene)]
    for x,a,sl in ANI:
        if x.animation_data.action is None: x.animation_data.action=a; x.animation_data.action_slot=sl
    S.frame_set(f); a0,b0,_=TAB[k]; n=0
    for x,a,sl in ANI:
        see=x.get('看得见'); L=curves(x.animation_data); still=see is not None and (k+1) not in json.loads(see)
        if not still:
            if not L: continue
            still=True
            for c in L:
                if len(c.modifiers): still=False; break
                v=c.evaluate(a0); KP=c.keyframe_points; q=[p.co[1] for p in KP if a0<=p.co[0]<=b0] if len(KP)<40 else [c.evaluate(a0+(b0-a0)*j/23) for j in range(24)]
                if any(abs(y-v)>1e-6 for y in q+[c.evaluate(b0)]): still=False; break
        if still: x.animation_data.action=None; n+=1
    NOW[0]=k
def shot(f,p):
    pin(f); S.frame_set(f); spp_at(f); t=p[:-4]+'_未完成'; S.render.filepath=t+'.jpg'; t0=time.time(); bpy.ops.render.render(write_still=True)
    if not whole(t+'.jpg'): raise RuntimeError('这一帧没有写出来')
    os.replace(t+'.jpg',p); return time.time()-t0
def disk(p):
    q=p
    while not os.path.exists(q): q=os.path.dirname(q)
    return shutil.disk_usage(q).free/1e9
MB={'4k':3.6,'2k':1.8,'1080':1.1,'720':.55} # 每帧大约多大
def second(): # 找旁边的第二版文件夹；只认第二版的工程，第一版的画面对不上，不要
    up=os.path.dirname(ROOT); L=[]; tops=[up,os.path.dirname(up)]
    for t in tops:
        try: L+=[os.path.join(t,x) for x in os.listdir(t) if '渲染包' in x and '第二版' in x]
        except OSError: pass
    for d in list(L):
        try: L+=[os.path.join(d,x) for x in os.listdir(d) if '渲染包' in x and '第二版' in x]
        except OSError: pass
    o=[]
    for d in L:
        try:
            if os.path.getsize(os.path.join(d,'data','hubei.blend'))==OLDSIZE and os.path.realpath(d)!=os.path.realpath(ROOT) and d not in o: o.append(d)
        except OSError: pass
    return o
def carry(k): # 第二版里渲好的帧直接接过来用；同一个盘上不多占空间，第二版的文件夹原样不动
    n=0; to=os.path.join(OUT,k)
    for d in second():
        src=os.path.join(d,'渲染出来的帧',k)
        if not os.path.isdir(src): continue
        os.makedirs(to,exist_ok=True)
        for f in range(1,OLD+1):
            a=os.path.join(src,'%05d.jpg'%f); b=FR(k,f)
            if whole(b) or not whole(a): continue
            t=b[:-4]+'_未完成.jpg'
            try:
                if os.path.exists(t): os.remove(t)
                try: os.link(a,t)
                except OSError:
                    if disk(OUT)<3: say('硬盘快满了，第二版的帧先接到这里。'); return n
                    shutil.copyfile(a,t)
                os.replace(t,b); n+=1
            except OSError: continue
    if n: say('从第二版接过来 %s 的 %d 帧，这些不用重渲。'%(NAME[k],n))
    return n
def test():
    M=[(m.name,m.frame) for m in S.timeline_markers]; M.sort(key=lambda m:m[1]); pick=[M[i] for i in(2,7,10,17,20,23,26) if i<len(M)]; d=os.path.join(OUT,'测速'); os.makedirs(d,exist_ok=True); setup('1080'); say('测速：先花几分钟把整座院子读进显卡，再渲 %d 张样张。'%len(pick)); shot(pick[0][1]+30,os.path.join(d,'热身.jpg')); r=[]
    for n,f in pick: # 同一张渲两种大小，就能分出“准备”和“算像素”各要多久
        setup_quiet('1080',.5); a=shot(f+30,os.path.join(d,'小_%05d.jpg'%f)); setup_quiet('1080',1.); b=shot(f+31,os.path.join(d,'样张_%s.jpg'%n)); r.append((a,b)); say('%s：一张 1080p 用了 %.1f 秒'%(n,b))
    a=sum(x[0] for x in r)/len(r); b=sum(x[1] for x in r)/len(r); k=max(0.,(b-a)/.75); o=max(0.,b-k); T={}
    L=['','按你这台电脑刚测出来的速度，整条片子大约要：','']
    for z in('4k','2k','1080','720'):
        w,h,s=SIZES[z]; p=o+k*(w*h*s)/(1920*1080*64); T[z]=p; L.append('  %-10s 每帧约 %5.1f 秒   30 帧版 %s   补到 60 帧一共 %s   占硬盘约 %d GB'%(NAME[z],p,hms(p*len(ODD)),hms(p*END),MB[z]*END/1000+1))
    have={z:sum(1 for f in PLAY if whole(FR(z,f))) for z in SIZES if carry(z)+1}
    for z in('4k','2k','1080','720'):
        if have[z]: L.append('  %s 已经有 %d 帧，还差 %d 帧，大约 %s'%(NAME[z],have[z],END-have[z],hms(T[z]*(END-have[z]))))
    L+=['','时间会随镜头上下浮动两三成。可以分几个晚上渲，关掉再开会接着渲。']; json.dump({'每帧秒数':T,'准备':o,'满幅':k},open(REC,'w',encoding='utf-8'),ensure_ascii=False); open(os.path.join(ROOT,'测速结果.txt'),'w',encoding='utf-8-sig').write('\n'.join(L)); open(os.path.join(HERE,'times.txt'),'w',encoding='utf-8',newline='\r\n').write('\n'.join(L)+'\n'); print('\n'.join(L)); say('测速完成。样张在“渲染出来的帧/测速”里，可以先看看画质。')
def setup_quiet(k,f): w,h,spp=SIZES[k]; S.render.resolution_percentage=int(100*f); BASE[0]=spp*SPP
def render():
    if SIZE not in SIZES: die('没有这个档位：',SIZE)
    d=os.path.join(OUT,SIZE); os.makedirs(d,exist_ok=True); carry(SIZE); lim=int(os.environ.get('HUBEI_MAX','0')); todo=[f for f in ODD+EVEN if not whole(FR(SIZE,f))]; done=END-len(todo); setup(SIZE)
    for f in os.listdir(d):
        if '_未完成' in f: os.remove(os.path.join(d,f))
    if not todo: return say('%s 的 %d 帧都已经渲好了，双击“3 合成视频”就行。'%(NAME[SIZE],END))
    need=MB[SIZE]*len(todo)/1000; have=disk(OUT)
    if have<need+3: say('注意：这个盘只剩 %.0f GB，剩下的帧大约要 %.0f GB。会先渲着，空间不够时自动停下。'%(have,need))
    say('%s：一共 %d 帧，已经有 %d 帧，接着往下渲。'%(NAME[SIZE],END,done),'\n     先渲单数帧（渲完就能合成 30 帧版），再补双数帧（合成 60 帧版）。\n     想停就直接关掉这个窗口，下次再双击会接着渲。'); t0=time.time(); av=None; bad=0; n=0
    for f in todo:
        if disk(OUT)<2: die('硬盘快满了，先停在这里。腾出空间后再双击“2 开始渲染”会接着渲。')
        try: s=shot(f,FR(SIZE,f)); bad=0
        except Exception as e:
            bad+=1; say('第 %d 帧出错：%s'%(f,str(e).strip()[:200]))
            if bad>=3: die('连着三次出错，先停下。多半是显存不够：关掉别的程序，或者选低一档的分辨率再试。')
            S.cycles.tile_size=1024
            try: S.cycles.texture_limit_render='1024'
            except Exception: pass
            continue
        n+=1; av=s if av is None or n<4 else av*.95+s*.05; half=len([1 for q in todo[n:] if q%2]) if n%20==1 or n==1 else half-(f%2); left=len(todo)-n
        print('==== 第 %d / %d 帧好了，这帧 %.1f 秒%s；到 60 帧版还要约 %s'%(done+n,END,s,'；到 30 帧版还要约 '+hms(av*half) if half>0 else '',hms(av*left)),flush=True)
        if f==ODD[-1]: say('30 帧版的画面已经齐了，可以另开一次“3 合成视频”先看成片，这里会继续补到 60 帧。')
        if lim and n>=lim: return say('测试到此为止，渲了 %d 帧。'%n)
    say('全部渲完，用了 %s。双击“3 合成视频”得到成片。'%hms(time.time()-t0))
def join():
    carry(SIZE); d=os.path.join(OUT,SIZE); ok=lambda L:next((i for i,f in enumerate(L) if not whole(FR(SIZE,f))),len(L)); a=ok(PLAY); o=ok(ODD)
    if a==END: fr,fps,note=PLAY,60,''
    elif o==len(ODD): fr,fps,note=ODD,30,''
    elif o*2>a and o>=15: fr,fps,note=ODD[:o],30,'（还没渲完，先合成前 %d 秒）'%(o/30)
    elif a>=30: fr,fps,note=PLAY[:a],60,'（还没渲完，先合成前 %d 秒）'%(a/60)
    else: die('%s 还没有渲出足够的帧，先双击“2 开始渲染”。'%NAME[SIZE])
    w,h,_=SIZES[SIZE]; os.makedirs(FILM,exist_ok=True); say('正在合成 %s %d 帧的视频%s'%(NAME[SIZE],fps,note)); C=bpy.data.scenes.new('合成'); R=C.render; R.resolution_x=w; R.resolution_y=h; R.resolution_percentage=100; R.fps=fps; R.fps_base=1.; C.frame_start=1; C.frame_end=len(fr); C.view_settings.view_transform='Standard'; C.view_settings.look='None'; R.use_sequencer=True; R.use_compositing=False; E=C.sequence_editor_create(); s=E.strips.new_image('画面',FR(SIZE,fr[0]),1,1,fit_method='FIT')
    for f in fr[1:]: s.elements.append('%05d.jpg'%f)
    s.frame_final_duration=len(fr); wav=os.path.join(HERE,'声音.wav')
    if os.path.exists(wav): q=E.strips.new_sound('声音',wav,2,1); q.frame_final_end=len(fr)+1
    I=R.image_settings
    try: I.media_type='VIDEO'
    except Exception: pass
    I.file_format='FFMPEG'; F=R.ffmpeg; F.format='MPEG4'; F.codec='H264'; F.constant_rate_factor='PERC_LOSSLESS' if a==END or o==len(ODD) else 'HIGH'; F.ffmpeg_preset='GOOD'; F.gopsize=fps; F.audio_codec='AAC'; F.audio_bitrate=320; F.audio_mixrate=48000; F.audio_channels='STEREO'; p=os.path.join(FILM,'湖北农家院2004_%s_%d帧%s.mp4'%(NAME[SIZE].split()[0],fps,'_未完' if note else '')); R.filepath=p; R.use_file_extension=False; t0=time.time(); bpy.ops.render.render(animation=True,scene=C.name)
    if not os.path.exists(p) or os.path.getsize(p)<10000: die('没有合成出来，请把这个窗口里最后几行字发给我。')
    say('合成好了，用了 %s：%s（%.0f MB）'%(hms(time.time()-t0),p,os.path.getsize(p)/1e6))
def check(): # 工程自检：贴图齐不齐
    bad=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))]; lib=[l.filepath for l in bpy.data.libraries]; say('贴图 %d 张，缺 %d 张；外部工程 %d 个；镜头 %d 个；共 %d 帧'%(len(bpy.data.images),len(bad),len(lib),len(S.timeline_markers),END)); print(bad[:20])
try: {'test':test,'render':render,'join':join,'check':check}[MODE]()
except KeyboardInterrupt: say('已停下，下次会接着渲。')
