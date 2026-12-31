"""Energy strategy based on recorded laps, not a pre-authored track map."""
import math
from statistics import median

def finite(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def valid(x,lo,hi): return finite(x) and lo<=x<=hi
def mj(x): return round(x/1e6,3) if finite(x) else None

def profile(row,length):
    """Fixed distance bins, using measured cumulative energy at interpolated boundaries."""
    pts=[]
    keys=('distance','lap_time','ers_energy','ers_deployed','ers_harvest_k','ers_harvest_h','speed','throttle','brake','gear')
    for s in row.get('samples',[]):
        if not all(finite(s.get(k)) for k in keys): continue
        if not 0<=s['distance']<=length*1.01: continue
        if pts and s['distance']<=pts[-1]['distance']: continue
        pts.append(s)
    if len(pts)<50 or pts[0]['distance']>length*.015 or pts[-1]['distance']<length*.985:return None
    # Reject missing spans, counter resets or flashback discontinuities.
    counters=('ers_deployed','ers_harvest_k','ers_harvest_h')
    if any(b['distance']-a['distance']>length*.035 or b['lap_time']<a['lap_time'] or any(b[k]<a[k]-2000 for k in counters) for a,b in zip(pts,pts[1:])):return None
    def at(d):
        import bisect
        j=bisect.bisect_left(distances,d)
        if j==0:return pts[0]
        if j>=len(pts):return pts[-1]
        a,b=pts[j-1],pts[j];f=(d-a['distance'])/(b['distance']-a['distance'])
        return {k:a[k]+f*(b[k]-a[k]) for k in keys}
    distances=[s['distance'] for s in pts]
    bounds=[at(length*i/20) for i in range(21)]
    bins=[]
    for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
        seg=[s for s in pts if i/20*length<=s['distance']<(i+1)/20*length]
        if not seg:return None
        deploy=max(0,b['ers_deployed']-a['ers_deployed'])
        harvest=sum(max(0,b[k]-a[k]) for k in counters[1:])
        # Candidate launch out of a slower corner, sustained throttle and acceleration.
        launch=any(s['throttle']>.8 and s['brake']<.1 and 3<=s['gear']<=6 and at(s['distance']+min(100,length*.025))['speed']-s['speed']>12 for s in seg)
        recover=harvest>deploy+25000
        bins.append(dict(start=round(i*length/20),end=round((i+1)*length/20),deploy=mj(deploy),harvest=mj(harvest),battery=round(b['ers_energy']/40000,1),time=round(b['lap_time']-a['lap_time'],3),action='DEPLOY' if launch else 'RECOVER' if recover else 'MANAGE'))
    return bins

def build(status,rows):
    s=status['state']; demo=status['mode']=='Demo'; fmt=s.get('packet_format')
    out=dict(track=s.get('track'),available=False,segments=[],reference=None,action='WAIT',detail='Connect F1 telemetry and start a timed lap.',battery=None,deploy=None,harvest=None,harvest_limit=None,power=None,mode=None,overtake=None,aero=None,current=None,forecast=None,comparison=None)
    if status['mode']=='GT7':
        out['detail']='GT7 does not expose the F1 energy deployment controls.';return out
    fresh=status.get('fresh',{})
    if not status['connected'] or (not demo and any(fresh.get(k,999)>2 for k in ('car_status','lap','session','telemetry'))):return out
    if not demo and s.get('formula') not in (0,3,8,9,13):out['detail']='No supported F1 hybrid formula reported.';return out
    if not valid(s.get('ers_energy'),0,4.1e6):return out
    out.update(available=True,battery=round(s['ers_energy']/40000,1),deploy=mj(s.get('ers_deployed')),power=round(s['mguk_power']/1000) if finite(s.get('mguk_power')) else None,mode={0:'None',1:'Medium',2:'Hot lap',3:'Boost' if fmt==2026 and s.get('formula')==13 else 'Overtake'}.get(s.get('ers_mode')),harvest_limit=mj(s.get('ers_harvest_limit')))
    if all(finite(s.get(k)) for k in ('ers_harvest_k','ers_harvest_h')):out['harvest']=mj(s['ers_harvest_k']+s['ers_harvest_h'])
    if fmt==2026 and fresh.get('aero',999)<2 and s.get('regulations_2026'):
        out.update(overtake='Active' if s.get('overtake_active') else 'Available' if s.get('overtake_available') else 'Unavailable',aero='Straight' if s.get('active_aero') else 'Corner')
    length=s.get('track_length');d=s.get('distance')
    if not valid(length,100,100000) or not valid(d,0,length):return out
    i=min(19,int(20*d/length));out['current']=i
    candidates=[]
    for r in rows[-15:]:
        if not r.get('valid') or r.get('race',{}).get('pit_or_caution') or r.get('setup_changed') or r.get('lap',0)>=s.get('lap',0) or r.get('track')!=s.get('track') or r.get('car')!=s.get('car'):continue
        if not demo and (r.get('packet_format')!=fmt or r.get('formula')!=s.get('formula') or not s.get('car') or s.get('compound') is None or s.get('weather') is None or r.get('race',{}).get('compound')!=s.get('compound') or r.get('weather')!=s.get('weather')):continue
        p=profile(r,length)
        if p:candidates.append((r,p))
    if candidates:
        ref,segments=min(candidates,key=lambda v:v[0]['time'])
        out.update(reference=ref['lap'],segments=segments)
        # Estimate battery at finish if repeating reference's remaining net energy; no guarantee.
        rem=segments[i:]; frac=1-(20*d/length-i)
        net=sum(x['harvest']-x['deploy'] for x in rem[1:])+frac*(rem[0]['harvest']-rem[0]['deploy'])
        out['forecast']=round(max(0,min(100,out['battery']+net*25)),1)
        if len(candidates)>1:
            other,op=candidates[-1] if candidates[-1][0]['id']!=ref['id'] else candidates[-2]
            options=[]
            for j,(a,b) in enumerate(zip(op,segments)):
                if abs(a['deploy']-b['deploy'])>=.04:options.append((abs(a['time']-b['time']),j,a,b))
            if options:
                _,j,a,b=max(options,key=lambda v:v[0])
                out['comparison']=dict(lap=other['lap'],start=a['start'],end=a['end'],delta=round(a['time']-b['time'],3),deploy_delta=round(a['deploy']-b['deploy'],3))
    if s.get('paused') or s.get('wrong_way') or not s.get('active',True) or s.get('result_status') in (3,4,5,6,7) or s.get('pit_status') in (1,2) or s.get('safety_car') in (1,2,3) or s.get('fia_flag')==3 or not s.get('valid',True):
        out.update(action='HOLD',detail='Strategy cues paused: follow game instructions.');return out
    if out['battery']<20 or (out['forecast'] is not None and out['forecast']<15):
        out.update(action='CONSERVE',detail='Low battery or projected finish reserve. Reduce manual deployment and let the game recover energy.')
    elif finite(s.get('brake')) and s['brake']>.2:
        out.update(action='RECOVER',detail='Braking phase. Let normal harvesting work; do not compromise braking for energy.')
    elif candidates and segments[i]['action']=='DEPLOY' and s.get('throttle',0)>.8 and s.get('brake',1)<.1 and 3<=s.get('gear',0)<=6 and out['battery']>30:
        out.update(action='DEPLOY CANDIDATE',detail='Reference acceleration zone. Test a short boost if traction, traffic and game controls permit.')
    elif candidates:
        out.update(action='MANAGE',detail='Follow reference energy plan; save manual boost for acceleration zones or an actual passing opportunity.')
    else:
        out.update(action='LEARNING',detail='Record a complete clean lap with energy telemetry to learn this circuit.')
    return out
