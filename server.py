#!/usr/bin/env python3
"""Apex — local telemetry receiver. Python 3.9+, no external dependencies."""
import argparse, json, math, os, socket, struct, threading, time, uuid, csv, io, tempfile, logging
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from statistics import mean
from advisor import SETUP_TRACKS, TEAM_IDS, WEATHER, recommend
from engineer import build as build_engineer
from energy import build as build_energy
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'sessions'; DATA.mkdir(exist_ok=True)
LOCK=threading.RLock()
SETTINGS=ROOT/'settings.local.json'
MODES=('Demo','F1 25','GT7')
def checked_ip(value):
    if value is None or value=='': return ''
    if not isinstance(value,str): raise ValueError('Invalid PS5 IPv4 address')
    value=value.strip()
    if not value:return ''
    socket.inet_pton(socket.AF_INET,value)
    return value

def load_settings(path):
    try:
        row=json.loads(path.read_text())
        if not isinstance(row,dict):raise ValueError('Expected settings object')
        mode=row.get('mode','Demo')
        if mode not in MODES:raise ValueError('Unknown mode')
        ip=checked_ip(row.get('gt_ip',''))
        if mode=='GT7' and not ip:mode='Demo'
        return mode,ip
    except FileNotFoundError:return 'Demo',''
    except (OSError,ValueError,TypeError) as ex:
        print('Local settings could not be read; starting in Demo:',ex,flush=True)
        return 'Demo',''

def save_settings(path,mode,ip):
    if mode not in MODES:raise ValueError('Unknown mode')
    ip=checked_ip(ip)
    if mode=='GT7' and not ip:raise ValueError('Enter the PS5 IPv4 address')
    # Atomic replacement; mkstemp creates a private file (0600).
    fd,tmp=tempfile.mkstemp(prefix=path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f:
            json.dump({'mode':mode,'gt_ip':ip},f,indent=2);f.write('\n')
        os.replace(tmp,path)
    finally:
        try:os.unlink(tmp)
        except FileNotFoundError:pass

def clamp(v,a=0,b=1): return max(a,min(b,v))
def unpack(fmt,b,o): return struct.unpack_from('<'+fmt,b,o)
def field(fmt,b,o): return unpack(fmt,b,o)[0]
def base(game): return dict(game=game,speed=0,gear=0,rpm=0,throttle=0,brake=0,lap=0,lap_time=0,last_lap=0,distance=0,x=None,z=None,track='Unknown track',fuel=None,tyres=None,valid=True,position=None,drs=None,car=None,team=None,track_id=None,weather=None,track_temp=None,air_temp=None,setup=None,formula=None)
def salsa20(data,key,nonce):
    # Salsa20/20, standard 32-byte-key construction.
    rot=lambda x,n: ((x<<n)|(x>>(32-n)))&0xffffffff
    k=struct.unpack('<8I',key); n=struct.unpack('<2I',nonce)
    c=struct.unpack('<4I',b'expand 32-byte k'); output=bytearray()
    for counter in range((len(data)+63)//64):
        initial=[c[0],*k[:4],c[1],*n,counter&0xffffffff,counter>>32,c[2],*k[4:],c[3]]
        x=initial[:]
        def qr(a,b,c,d):
            x[b]^=rot((x[a]+x[d])&0xffffffff,7); x[c]^=rot((x[b]+x[a])&0xffffffff,9)
            x[d]^=rot((x[c]+x[b])&0xffffffff,13); x[a]^=rot((x[d]+x[c])&0xffffffff,18)
        for _ in range(10):
            for q in [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11),(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)]: qr(*q)
        block=struct.pack('<16I',*((a+b)&0xffffffff for a,b in zip(x,initial)))
        output.extend(a^b for a,b in zip(data[counter*64:(counter+1)*64],block))
    return bytes(output)
def decode_gt(packet):
    if len(packet)!=296: return None
    if field('I',packet,0)!=0x47375330:
        iv=field('I',packet,0x40)
        packet=salsa20(packet,b'Simulator Interface Packet GT7 ver 0.0'[:32],struct.pack('<II',iv^0xDEADBEAF,iv))
    if field('I',packet,0)!=0x47375330: return None
    flags=field('H',packet,0x8e)
    return dict(speed=field('f',packet,0x4c)*3.6,gear=(-1 if packet[0x90]&15==15 else packet[0x90]&15),rpm=field('f',packet,0x3c),throttle=packet[0x91]/255,brake=packet[0x92]/255,lap=field('h',packet,0x74),total_laps=field('h',packet,0x76),fuel_capacity=field('f',packet,0x48),last_lap=field('i',packet,0x7c)/1000,x=field('f',packet,4),z=field('f',packet,12),fuel=field('f',packet,0x44),tyres=list(unpack('4f',packet,0x60)),position=field('h',packet,0x84),car=field('i',packet,0x124),active=bool(flags&1) and not bool(flags&2),seq=field('I',packet,0x70))
TRACKS={k:v[0] for k,v in SETUP_TRACKS.items()}
TEAM_IDS.update(dict(enumerate([x+' 26' for x in ('Mercedes','Ferrari','Red Bull Racing','Williams','Aston Martin','Alpine','RB','Haas','McLaren','Audi','Cadillac')],476)))
def decode_f1(b):
    if len(b)<29 or field('H',b,0) not in (2025,2026) or b[5]!=1: return None
    new=field('H',b,0)==2026; n=24 if new else 22
    typ=b[6]; idx=b[27]; uid=str(field('Q',b,7)); d={}
    if idx>=n: return None
    if typ==6 and len(b)==(1448 if new else 1352):
        o=29+idx*(59 if new else 60)
        d=dict(speed=field('H',b,o),throttle=field('f',b,o+2),brake=field('f',b,o+10),gear=field('b',b,o+15),rpm=field('H',b,o+16),drs=bool(b[o+18]),tyres=list(b[o+30:o+34]))
    elif typ==2 and len(b)==(1399 if new else 1285):
        o=29+idx*57
        d=dict(last_lap=field('I',b,o)/1000,lap_time=field('I',b,o+4)/1000,distance=field('f',b,o+20),position=b[o+32],lap=b[o+33],pit_status=b[o+34],pit_stops=b[o+35],sector=b[o+36],valid=not bool(b[o+37]),penalties=b[o+38],warnings=b[o+39],active=b[o+44] in (1,2,3,4),result_status=b[o+45])
        gap=lambda k:(field('H',b,k)+60000*b[k+2])/1000
        d['gap_ahead']=gap(o+14) if d['position']>1 and gap(o+14)>0 else None
        d['gap_leader']=gap(o+17) if d['position']>1 and gap(o+17)>0 else None
        d['gap_behind']=None
        if d['position']>0:
            for j in range(n):
                k=29+j*57
                if b[k+32]==d['position']+1 and b[k+45]==2 and gap(k+14)>0:
                    d['gap_behind']=gap(k+14);break
    elif typ==0 and len(b)==(1325 if new else 1349):
        o=29+idx*(54 if new else 60); x,y,z=unpack('3f',b,o); d=dict(x=x,z=z)
    elif typ==1 and len(b)==(926 if new else 753):
        t=field('b',b,36); d=dict(track=TRACKS.get(t,'Circuit '+str(t)),track_id=t,track_length=field('H',b,33),weather=WEATHER.get(b[29],'Unknown'),track_temp=field('b',b,30),air_temp=field('b',b,31),formula=b[37],total_laps=b[32],session_type=b[35],pit_speed=b[42],paused=bool(b[43]),safety_car=b[153],pit_ideal=b[682],pit_latest=b[683],pit_rejoin=b[684])
        d['forecast']=[dict(minutes=b[156+i*8+1],weather=WEATHER.get(b[156+i*8+2],'Unknown'),rain=b[156+i*8+7]) for i in range(min(64,b[155])) if b[156+i*8]==b[35]]
    elif typ==4 and len(b)==(1470 if new else 1284):
        o=30+idx*(60 if new else 57); team=field("H",b,o+5) if new else b[o+3]
        d=dict(team=TEAM_IDS.get(team,'Unknown team '+str(team)),team_id=team,car=TEAM_IDS.get(team,'Team '+str(team)),race_number=b[o+(8 if new else 5)])
    elif typ==5 and len(b)==(1233 if new else 1133):
        o=29+idx*50
        if not any(b[o:o+50]): return None
        setup=dict(zip(('front_wing','rear_wing','on_diff','off_diff'),b[o:o+4]))
        setup.update(zip(('front_camber','rear_camber','front_toe','rear_toe'),unpack('4f',b,o+4)))
        setup.update(zip(('front_suspension','rear_suspension','front_arb','rear_arb','front_height','rear_height','brake_pressure','brake_bias','engine_braking'),b[o+20:o+29]))
        setup.update(zip(('pressure_rl','pressure_rr','pressure_fl','pressure_fr'),unpack('4f',b,o+29)))
        setup.update(ballast=b[o+45],fuel_load=field('f',b,o+46))
        if not all(math.isfinite(v) for v in setup.values()): return None
        d=dict(setup=setup)
    elif typ==7 and len(b)==(1445 if new else 1239):
        o=29+idx*(59 if new else 55); d=dict(brake_bias=b[o+3],max_rpm=field('H',b,o+17),fuel=field('f',b,o+5),fuel_capacity=field('f',b,o+9),fuel_laps=field('f',b,o+13),limiter=b[o+4],drs_allowed=bool(b[o+22]),compound=b[o+26],tyre_age=b[o+27],fia_flag=field('b',b,o+28),ers_energy=field('f',b,o+37),ers_mode=b[o+41])
        d.update(ers_harvest_k=field('f',b,o+42),ers_harvest_h=field('f',b,o+46),ers_deployed=field('f',b,o+(54 if new else 50)),mguk_power=field('f',b,o+33))
        if new: d['ers_harvest_limit']=field('f',b,o+50)
    elif typ==16 and new and len(b)==269:
        o=29+idx*10
        d=dict(active_aero=bool(b[o]),aero_available=bool(b[o+1]),overtake_available=bool(b[o+4]),overtake_active=bool(b[o+5]),overtake_distance=field('H',b,o+6),regulations_2026=bool(b[o+8]),wrong_way=bool(b[o+9]))
    elif typ==10 and len(b)==(1133 if new else 1041):
        o=29+idx*46
        d=dict(wear=list(unpack('4f',b,o)),tyre_damage=list(b[o+16:o+20]),wing_damage=list(b[o+28:o+31]),floor_damage=b[o+31])
        # Damage offsets: wear 16 bytes, tyre damage 4, brake damage 4, blisters 4.
    else: return None
    d["packet_format"]=2026 if new else 2025
    return uid,typ,d
def ip_address():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try: s.connect(('192.0.2.1',80)); return s.getsockname()[0]
    except OSError: return '127.0.0.1'
    finally: s.close()
def demo_sample(p,lap=1):
    corners=sum(math.exp(-((p-c)/w)**2) for c,w in [(0.14,.036),(.36,.045),(.59,.028),(.82,.043)])
    variation=1+.025*math.sin(lap*2+p*12)
    speed=(292-176*min(1,corners))*variation
    braking=sum(math.exp(-((p-c+.035)/.022)**2) for c in (.14,.36,.59,.82))
    throttle=clamp(1-.88*corners-.9*braking)
    a=p*math.tau
    return dict(game='Demo',track='Apex Circuit · fictional',speed=speed,gear=int(clamp(round(speed/40),2,8)),rpm=7400+speed*16,throttle=throttle,brake=clamp(braking),lap=lap,lap_time=p*(82+lap*.8),distance=p*4900,x=math.cos(a)*(230+45*math.cos(3*a)),z=math.sin(a)*(134+30*math.sin(2*a)),fuel=19-lap*.7-p*.7,tyres=[91+3*math.sin(a),89+3*math.sin(a),96+2*math.cos(a),94+2*math.cos(a)],valid=True,position=4,drs=throttle>.96,car='Demo car',track_length=4900,ers_energy=2400000+85000*math.sin(a*4)-p*(900000+(lap-1)*70000),ers_deployed=p*(3500000+(lap-1)*70000)-85000*math.sin(a*4),ers_harvest_k=p*2600000,ers_harvest_h=0,ers_mode=3 if throttle>.9 else 1,mguk_power=130000 if throttle>.9 else -80000)
def compact(d):
    return {k:round(v,4) if isinstance(v,float) and math.isfinite(v) else (None if isinstance(v,float) else v) for k in ('speed','throttle','brake','rpm','gear','distance','lap_time','x','z','ers_energy','ers_deployed','ers_harvest_k','ers_harvest_h','ers_mode','mguk_power') for v in [d.get(k)]}
def make_demo():
    return [dict(id='demo'+str(i),game='Demo',track='Apex Circuit · fictional',car='Demo car',lap=i,time=82+i*.8,valid=True,created=0,samples=[compact(demo_sample(j/500,i)) for j in range(501)],group='demo',setup={'front_wing':27-i,'rear_wing':27-i,'on_diff':65+5*i,'off_diff':50,'brake_bias':56},setup_changed=False) for i in (1,2,3)]
class Engine:
    def __init__(self):
        self.mode='Demo'; self.gt_ip=''; self.started=time.monotonic(); self.state=base('Demo'); self.states={g:base(g) for g in ('F1 25','GT7')}; self.last=0; self.group=''; self.uid=None; self.samples=[]; self.current_lap=None; self.complete=False; self.valid=True; self.sample_time=0; self.last_gt=None; self.gt_start=None; self.gt_distance=0.; self.gt_seq=None; self.gt_car=None; self.error=''; self.demo=make_demo(); self.lap_setup=None; self.setup_changed=False; self.race_rows=[]; self.fresh={}; self.lap_context=None; self.pit_or_caution=False
    def reset(self):
        self.samples=[]; self.current_lap=None; self.complete=False; self.valid=True; self.sample_time=0; self.group=uuid.uuid4().hex; self.last_gt=None; self.gt_start=None; self.gt_distance=0.; self.gt_seq=None; self.gt_car=None; self.lap_setup=None; self.setup_changed=False; self.race_rows=[]; self.fresh={}; self.lap_context=None; self.pit_or_caution=False
    def select(self,mode,ip):
        with LOCK:
            self.mode=mode; self.gt_ip=ip; self.last=0; self.started=time.monotonic(); self.reset(); self.uid=None; self.states={g:base(g) for g in ('F1 25','GT7')}; self.error=''
    def ingest(self,game,d,uid=None,sample=True):
        with LOCK:
            if self.mode!=game: return
            now=time.monotonic()
            if game=='F1 25' and (uid,d.get('packet_format'))!=self.uid:
                self.reset(); self.states[game]=base(game); self.uid=(uid,d.get('packet_format'))
            if game=='GT7':
                if self.gt_car is not None and (d.get('car')!=self.gt_car or (d.get('lap',0)>0 and self.states[game].get('lap',0)>d['lap']) or (self.gt_seq is not None and d.get('seq',0)<self.gt_seq-120)):
                    self.reset(); self.states[game]=base(game)
                self.gt_car=d.get('car')
                if self.gt_seq is not None and d.get('seq',0)<=self.gt_seq: return
                self.gt_seq=d.get('seq')
                if not d.get('active'):
                    self.last_gt=None; self.complete=False; self.samples=[]; self.current_lap=None
                    self.states[game].update(d); self.last=now; return
                prev=self.states[game].get('lap')
                if prev!=d['lap'] or self.gt_start is None:
                    self.gt_start=now; self.gt_distance=0
                elif self.last_gt is not None:
                    dt=now-self.last_gt
                    if dt>.5:
                        self.complete=False
                    self.gt_distance+=max(0,d['speed'])/3.6*min(.25,dt)
                self.last_gt=now; d.update(lap_time=now-self.gt_start,distance=self.gt_distance)
            st=self.states[game]
            if any(isinstance(v,float) and not math.isfinite(v) for v in d.values()): return
            if any(isinstance(v,list) and any(isinstance(x,float) and not math.isfinite(x) for x in v) for v in d.values()): return
            if game=='GT7':
                for key in ('lap','telemetry','car_status','session'): self.fresh[key]=now
            else:
                for key,marker in [('lap','lap_time'),('telemetry','rpm'),('car_status','fuel_laps'),('damage','wear'),('session','session_type'),('aero','regulations_2026')]:
                    if marker in d: self.fresh[key]=now
                if 'setup' in d: self.fresh['setup']=now
            st.update(d); self.last=now
            lap=st.get('lap',0)
            if lap<=0: return
            if lap!=self.current_lap:
                previous=self.current_lap; samples=self.samples; valid=self.valid; complete=self.complete; lap_setup=self.lap_setup; changed=self.setup_changed
                self.samples=[]; self.current_lap=lap; self.valid=True; self.complete=(previous is not None and lap==previous+1) or (game=='F1 25' and st['lap_time']<2 and 0<=st['distance']<100)
                if previous is not None and lap==previous+1 and complete and len(samples)>50 and st['last_lap']>5:
                    self.save(st,previous,samples,valid,lap_setup,changed,self.lap_context,self.pit_or_caution)
                self.lap_setup=st.get('setup'); self.setup_changed=False
                self.lap_context={k:st.get(k) for k in ('fuel','wear','compound','tyre_age','pit_stops','weather','track_temp')}
                self.pit_or_caution=False
            self.pit_or_caution=self.pit_or_caution or st.get('pit_status') in (1,2) or st.get('safety_car') in (1,2,3) or st.get('fia_flag')==3
            if self.lap_setup is None and st.get('setup') is not None: self.lap_setup=st['setup']
            elif st.get('setup') and self.lap_setup and st['setup']!=self.lap_setup: self.setup_changed=True
            self.valid=self.valid and st.get('valid',True)
            if game=='F1 25' and self.samples and st['lap_time']+1<self.samples[-1]['lap_time']:
                self.samples=[]; self.complete=False
            if sample and st.get('active',True) and st['distance']>=0 and now-self.sample_time>=.045:
                self.sample_time=now; self.samples.append(compact(st if game=='GT7' or now-self.fresh.get('car_status',-999)<1 else {k:v for k,v in st.items() if not k.startswith('ers_') and k!='mguk_power'}))
                if len(self.samples)>36000: self.samples=self.samples[-36000:]; self.complete=False
    def save(self,st,lap,samples,valid,setup=None,changed=False,context=None,pit_or_caution=False):
        row=dict(id=uuid.uuid4().hex,game=st['game'],track=st['track'],car=st.get('car'),lap=lap,time=st['last_lap'],valid=valid,created=time.time(),samples=samples,group=self.group,setup=setup,setup_changed=changed,team=st.get('team'),weather=st.get('weather'),track_temp=st.get('track_temp'))
        row.update(packet_format=st.get('packet_format'),track_length=st.get('track_length'),formula=st.get('formula'))
        context=context or {}
        start=context.get('fuel'); end=st.get('fuel')
        fuel_used=start-end if isinstance(start,(int,float)) and isinstance(end,(int,float)) and start>=end else None
        if context.get('pit_stops')!=st.get('pit_stops') or context.get('compound')!=st.get('compound') or context.get('weather')!=st.get('weather'): pit_or_caution=True
        row['race']=dict(compound=context.get('compound'),tyre_age=context.get('tyre_age'),pit_stops=context.get('pit_stops'),wear_end=st.get('wear'),fuel_used=fuel_used,fuel_start=start,pit_or_caution=pit_or_caution)
        row['weather']=context.get('weather');row['track_temp']=context.get('track_temp')
        p=DATA/(row['id']+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(row,allow_nan=False)); tmp.replace(p)
        self.race_rows.append(row); self.race_rows=self.race_rows[-80:]
    def status(self):
        with LOCK:
            if self.mode=='Demo':
                p=((time.monotonic()-self.started)%55)/55
                st=demo_sample(p,4); st.update(lap_time=p*85.2,last_lap=84.4,team='Red Bull Racing (demo)',track_id=7,weather='Clear',track_temp=32,air_temp=23,formula=0,setup=dict(front_wing=25,rear_wing=23,on_diff=70,off_diff=50,front_camber=-3.2,rear_camber=-1.5,front_toe=.05,rear_toe=.2,front_suspension=32,rear_suspension=10,front_arb=9,rear_arb=7,front_height=24,rear_height=45,brake_pressure=100,brake_bias=56,engine_braking=60,pressure_fl=24.5,pressure_fr=24.5,pressure_rl=22.5,pressure_rr=22.5,ballast=0,fuel_load=20)); st.update(total_laps=26,session_type=15,gap_ahead=.82,gap_behind=1.34,gap_leader=6.8,compound=17,tyre_age=4,wear=[43.0,40.0,45.0,40.0],fuel_laps=21.8,drs_allowed=True,limiter=0,pit_ideal=9,pit_latest=12,pit_rejoin=9,pit_stops=0,pit_status=0,pit_speed=80,safety_car=0,penalties=0,warnings=1,wing_damage=[0,0,0],result_status=2,active=True)
                trace=[compact(demo_sample(j/500,4)) for j in range(int(p*500)+1)]
            else:
                st=self.states[self.mode].copy(); trace=self.samples[::max(1,len(self.samples)//400)]
            return dict(mode=self.mode,gt_ip=self.gt_ip,ip=ip_address(),connected=self.mode=='Demo' or time.monotonic()-self.last<2,recording=self.mode!='Demo' and time.monotonic()-self.last<2 and bool(self.samples),error=self.error,state=st,trace=trace[-400:],fresh={k:time.monotonic()-v for k,v in self.fresh.items()})
    def engineer(self):
        with LOCK:
            status=self.status(); rows=list(self.demo if self.mode=='Demo' else self.race_rows); group='demo' if self.mode=='Demo' else self.group
        result=build_engineer(status,rows,curve,compare,group)
        result['energy']=build_energy(status,rows)
        en=result['energy']
        if result['active'] and en['action'] in ('CONSERVE','DEPLOY CANDIDATE'):
            result['notes'].append(dict(id=f'{group}:{result["lap"]}:energy:{en["action"]}:{en["current"]}',category='Energy coach',title=en['action'],detail=en['detail'],priority=1,radio='Save battery.' if en['action']=='CONSERVE' else 'Boost candidate on exit.'))
        result['packet_format']=status['state'].get('packet_format')
        return result
    def laps(self):
        if self.mode=='Demo': return self.demo
        out=[]
        for p in DATA.glob('*.json'):
            try: out.append(json.loads(p.read_text()))
            except (OSError,ValueError): pass
        return sorted(out,key=lambda x:x['created'],reverse=True)
E=Engine()
def f1_loop(port=20777):
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try: s.bind(('0.0.0.0',port))
    except OSError as e: E.error='F1 UDP: '+str(e); return
    while True:
        try:
            b,_=s.recvfrom(4096); r=decode_f1(b)
            if r: uid,typ,d=r; E.ingest('F1 25',d,uid,typ==6)
        except Exception as ex: print('F1:',ex)
def gt_loop(port=33740):
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.settimeout(.2)
    try: s.bind(('0.0.0.0',port))
    except OSError as e: E.error='GT7 UDP: '+str(e); return
    last=0; target=''
    while True:
        try:
            if E.mode!='GT7' or not E.gt_ip: time.sleep(.2); continue
            ip=E.gt_ip
            if time.monotonic()-last>5 or ip!=target:
                s.sendto(b'A',(ip,33739)); last=time.monotonic(); target=ip
            try: b,addr=s.recvfrom(4096)
            except socket.timeout: continue
            if addr[0]!=ip: continue
            d=decode_gt(b)
            if d: E.ingest('GT7',d)
        except Exception as ex: E.error='GT7: '+str(ex); time.sleep(.2)
def curve(lap,n=201):
    s=lap['samples']; if_bad=len(s)<3
    if if_bad: return []
    low=s[0]['distance']; length=max(x['distance'] for x in s)-low
    if length<100: return []
    good=[]; prev=-1
    for x in s:
        p=(x['distance']-low)/length
        if p>prev: good.append((p,x)); prev=p
    if len(good)<3: return []
    out=[]; j=0
    for i in range(n):
        p=i/(n-1)
        while j+1<len(good)-1 and good[j+1][0]<p: j+=1
        a,x=good[j]; b,y=good[j+1]; f=clamp((p-a)/(b-a))
        z={k:x[k]+(y[k]-x[k])*f for k in ('speed','throttle','brake','lap_time')}
        z['p']=p; out.append(z)
    start=out[0]['lap_time']; elapsed=out[-1]['lap_time']-start
    for z in out: z['lap_time']=(z['lap_time']-start)*lap['time']/max(.01,elapsed)
    return out
def compare(a,b):
    if a['group']!=b['group'] or a['game']!=b['game'] or a['track']!=b['track'] or a.get('car')!=b.get('car'): raise ValueError('Choose laps from the same session and car.')
    A,B=curve(a),curve(b)
    if not A or not B: raise ValueError('Not enough reliable distance samples.')
    segments=[]
    for i in range(10):
        j,k=i*20,(i+1)*20
        loss=(A[k]['lap_time']-A[j]['lap_time'])-(B[k]['lap_time']-B[j]['lap_time'])
        segments.append(dict(segment=i+1,start=i*10,end=(i+1)*10,loss=round(loss,3),speed=round(mean(x['speed'] for x in A[j:k+1])-mean(x['speed'] for x in B[j:k+1]),1),throttle=round(100*(mean(x['throttle'] for x in A[j:k+1])-mean(x['throttle'] for x in B[j:k+1])),1),brake=round(100*(mean(x['brake'] for x in A[j:k+1])-mean(x['brake'] for x in B[j:k+1])),1)))
    return dict(a=A,b=B,segments=segments,delta=a['time']-b['time'],approx=True,valid=a['valid'] and b['valid'],setup_a=a.get('setup'),setup_b=b.get('setup'),setup_changed=bool(a.get('setup_changed') or b.get('setup_changed')))
def overlay_snapshot(status):
    """Only display data: no console IP, local paths, raw laps or setup values."""
    mode=status['mode']; s=status.get('state') or {}; demo=mode=='Demo'
    fresh=status.get('fresh') or {}; connected=bool(status.get('connected'))
    driving=connected and (demo or (fresh.get('telemetry',999)<2 and s.get('active') is not False)) and not s.get('paused')
    group=lambda keys,ok: {key:s.get(key) if ok else None for key in keys}
    values=group(('speed','gear','rpm','throttle','brake','tyres'),driving)
    values.update(group(('lap','lap_time','last_lap','position','total_laps'),connected and (demo or fresh.get('lap',999)<2)))
    values.update(group(('fuel',),connected and (demo or fresh.get('car_status',999)<2)))
    f1=mode=='F1 25'; modern=f1 and s.get('packet_format')==2026 and s.get('regulations_2026') is True
    if f1:
        values.update(group(('ers_energy','ers_mode','compound','drs_allowed','brake_bias','max_rpm','fuel_laps'),connected and fresh.get('car_status',999)<2))
        setup=s.get('setup') if connected and fresh.get('setup',999)<5 else None
        values['diff_setting']=setup.get('on_diff') if isinstance(setup,dict) else None
        values.update(group(('wear',),connected and fresh.get('damage',999)<2))
        if modern:values.update(group(('active_aero','overtake_active'),connected and fresh.get('aero',999)<2))
        else:values.update(group(('drs',),driving))
    return dict(mode=mode,connected=connected,driving=driving,modern=modern,state=values)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,content,typ='application/json',code=200):
        if not isinstance(content,bytes): content=json.dumps(content,allow_nan=False).encode()
        self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(content))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(content)
    def do_GET(self):
        u=urlparse(self.path); q=parse_qs(u.query)
        try:
            if u.path=='/api/status': self.send(E.status()); return
            if u.path=='/api/overlay': self.send(overlay_snapshot(E.status())); return
            if u.path=='/api/engineer': self.send(E.engineer()); return
            if u.path=='/api/advisor':
                st=E.status(); result=recommend(st,q.get('goal',['Race'])[0],q.get('issue',['None'])[0],q.get('track',[''])[0])
                result['observed_trials']=[]; result['driving_evidence']=None
                try:
                    eng=E.engineer(); result['observed_trials']=eng.get('setup_trials',[]); result['driving_evidence']=eng.get('setup_trend')
                except Exception:
                    logging.exception('Adaptive setup evidence unavailable'); result['note']+=' Lap-based evidence is temporarily unavailable; baseline suggestions are still shown.'
                if st['state'].get('session_type') in (15,16,17) and st['mode']!='Demo':
                    result['note']+=' During a race, do not treat garage-only changes as available. Review them after the session; use in-game permitted controls only.'
                self.send(result); return
            if u.path=='/api/laps': self.send([{k:v for k,v in r.items() if k!='samples'} for r in E.laps()]); return
            if u.path in ('/api/lap','/api/csv','/api/compare'):
                rows={r['id']:r for r in E.laps()}
                if u.path=='/api/compare': self.send(compare(rows[q['a'][0]],rows[q['b'][0]])); return
                r=rows[q['id'][0]]
                if u.path=='/api/lap': self.send(r); return
                buf=io.StringIO(); w=csv.DictWriter(buf,fieldnames=list(r['samples'][0])); w.writeheader(); w.writerows(r['samples'])
                body=buf.getvalue().encode(); self.send_response(200); self.send_header('Content-Type','text/csv'); self.send_header('Content-Disposition','attachment; filename="apex-lap.csv"'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
            if u.path=='/guide': self.send((ROOT/'START_HERE.html').read_bytes(),'text/html; charset=utf-8'); return
            static={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/style.css':'style.css','/icon.svg':'icon.svg','/overlay':'overlay.html','/overlay/hud':'overlay.html','/overlay/pedals':'pedals.html','/overlay.css':'overlay.css','/overlay.js':'overlay.js'}
            if u.path in static:
                name=static[u.path]; typ={'html':'text/html; charset=utf-8','js':'application/javascript','css':'text/css','svg':'image/svg+xml'}[name.split('.')[-1]]
                self.send((ROOT/'web'/name).read_bytes(),typ); return
            self.send({'error':'Not found'},code=404)
        except (KeyError,ValueError,IndexError) as e: self.send({'error':str(e)},code=400)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_POST(self):
        # Only accept same-origin JSON settings changes.
        if self.path!='/api/mode' or self.headers.get('Content-Type','').split(';')[0]!='application/json': self.send({'error':'Invalid request'},code=400); return
        origin=self.headers.get('Origin')
        if origin and urlparse(origin).netloc!=self.headers.get('Host'): self.send({'error':'Origin mismatch'},code=403); return
        try:
            size=int(self.headers.get('Content-Length',0))
            if size>2048: raise ValueError('Request too large')
            r=json.loads(self.rfile.read(size)); mode=r['mode']
            if mode not in MODES: raise ValueError('Unknown mode')
            with LOCK:
                # Switching away from GT7 should retain its configured console address.
                ip=checked_ip(r.get('ip','')) or E.gt_ip
                save_settings(SETTINGS,mode,ip)
                E.select(mode,ip)
            self.send({'ok':True})
        except Exception as e: self.send({'error':str(e)},code=400)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8765)
    p.add_argument('--f1-port',type=int,default=20777);p.add_argument('--gt-port',type=int,default=33740)
    p.add_argument('--settings',type=Path,default=SETTINGS);args=p.parse_args()
    SETTINGS=args.settings.resolve()
    E.select(*load_settings(SETTINGS))
    for fn,port in ((f1_loop,args.f1_port),(gt_loop,args.gt_port)): threading.Thread(target=fn,args=(port,),daemon=True).start()
    http=ThreadingHTTPServer(('0.0.0.0',args.port),Handler)
    local_url=f'http://127.0.0.1:{http.server_port}'
    lan_url=f'http://{ip_address()}:{http.server_port}'
    print(
        '\nPOLARBEAR TELEMETRY • Server running\n'
        f'  Mac / this computer : {local_url}\n'
        f'  iPad / LAN devices  : {lan_url}\n'
        f'  OBS Wheel HUD       : {local_url}/overlay/hud\n'
        f'  OBS Pedal Trace     : {local_url}/overlay/pedals\n'
        '\nKeep this window open. Ctrl+C to stop.\n',
        flush=True)
    try: http.serve_forever()
    except KeyboardInterrupt: pass
