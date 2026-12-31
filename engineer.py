"""Local simulator race engineer. Advisory only; no game input or external AI."""
import math
from statistics import median

def number(x): return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)
def ok(x,lo=0,hi=1e6): return number(x) and lo<=x<=hi
def is_rain(w): return w in ('Light rain','Heavy rain','Storm')
def same_conditions(a,s,mode):
    if not a.get('valid') or a.get('race',{}).get('pit_or_caution') or not a.get('samples'): return False
    if a.get('track')!=s.get('track') or a.get('car')!=s.get('car'): return False
    if mode=='F1 25':
        r=a.get('race',{})
        if r.get('compound') is None or s.get('compound') is None or r['compound']!=s['compound']: return False
        if a.get('weather') is None or s.get('weather') is None or is_rain(a['weather'])!=is_rain(s['weather']): return False
    return True
def fmt_lap(t):
    return f'{int(t//60)}:{t%60:06.3f}' if ok(t,1,100000) else '—'

def build(status, rows, curve, compare, group):
    s=dict(status['state']); mode=status['mode']; connected=status['connected']
    lap=s.get('lap') or 0; total=s.get('total_laps'); race=mode=='Demo' or (mode=='F1 25' and s.get('session_type') in (15,16,17)) or (mode=='GT7' and ok(total,1,999) and total>=lap)
    fresh=status.get('fresh',{})
    if mode!='Demo':
        # Avoid speaking from telemetry values that stopped updating.
        if fresh.get('lap',999)>3:
            for k in ('gap_ahead','gap_behind','gap_leader','pit_status','penalties','warnings','pit_stops','result_status'): s[k]=None
        if fresh.get('car_status',999)>3:
            for k in ('fuel_laps','fuel','ers_energy','compound','tyre_age','drs_allowed','limiter','ers_mode','fia_flag'): s[k]=None
        if fresh.get('damage',999)>4:
            for k in ('wear','tyre_damage','wing_damage','floor_damage'): s[k]=None
        if fresh.get('session',999)>4:
            for k in ('pit_ideal','pit_latest','pit_rejoin','safety_car','weather','forecast','pit_speed'): s[k]=None
            if mode=='F1 25': race=False;total=None
    length=s.get('track_length'); dist=s.get('distance')
    frac=max(0,min(1,dist/length)) if ok(length,100,100000) and ok(dist,0,100000) else 0
    remaining=max(0,total-lap+1-frac) if race and ok(total,1,999) and 1<=lap<=total else None
    if s.get('result_status') in (3,4,5,6,7): remaining=0
    notes=[]
    def say(key,category,title,detail,priority=1,radio=None):
        notes.append(dict(id=f'{group}:{lap}:{key}',category=category,title=title,detail=detail,priority=priority,radio=radio))
    rows=[r for r in rows if r.get('group')==group and r.get('lap',0)<lap]
    rows.sort(key=lambda r:r['lap'])
    matching=[r for r in rows if same_conditions(r,s,mode)]
    best=min(matching,key=lambda r:r['time']) if matching else None
    last=rows[-1] if rows else None
    live_delta=None; summary=None; setup_trend=None; setup_trials=[]
    active=connected and s.get('active',True) and not s.get('paused') and s.get('result_status') not in (3,4,5,6,7) and lap>0
    if mode!='Demo' and (fresh.get('lap',999)>3 or fresh.get('telemetry',999)>3): active=False
    caution=s.get('safety_car') in (1,2,3) or s.get('fia_flag')==3
    pit=s.get('pit_status') in (1,2)
    fuel_laps=s.get('fuel_laps') if mode in ('F1 25','Demo') else None
    if mode=='GT7' and ok(s.get('fuel')):
        used=[r.get('race',{}).get('fuel_used') for r in matching[-5:]]
        used=[x for x in used if ok(x,.03,1000)]
        if len(used)>=2: fuel_laps=s['fuel']/median(used)
    if not ok(fuel_laps,0,2000): fuel_laps=None
    fuel_margin=fuel_laps-remaining if fuel_laps is not None and remaining is not None else None
    ers=s.get('ers_energy')
    ers_pct=max(0,min(100,ers/40000)) if mode in ('F1 25','Demo') and s.get('formula') in (0,3,8,9,13) and ok(ers,0,4.1e6) else None
    wear=s.get('wear')
    wear=wear if isinstance(wear,list) and len(wear)==4 and all(ok(x,0,100) for x in wear) else None
    maxwear=max(wear) if wear else None
    wear_rate=None
    if maxwear is not None and mode=='F1 25' and s.get('compound') is not None and s.get('pit_stops') is not None:
        points=[(r['lap'],max(r['race']['wear_end'])) for r in matching if r.get('race',{}).get('pit_stops')==s['pit_stops'] and isinstance(r.get('race',{}).get('wear_end'),list) and len(r['race']['wear_end'])==4 and all(ok(x,0,100) for x in r['race']['wear_end'])]
        increments=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(points,points[1:]) if b[0]>a[0] and b[1]>a[1]]
        if len(increments)>=2: wear_rate=median(increments[-4:])
    if active:
        sc=s.get('safety_car')
        if sc in (1,2,3):
            label={1:'Safety car',2:'Virtual safety car',3:'Formation lap'}[sc]
            say('sc'+str(sc),'Race control',label,'Follow in-game instructions and delta. Do not overtake under restrictions.',4,label+'. Follow the game delta.')
        elif sc is not None and s.get('fia_flag')==3:
            say('yellow','Race control','Yellow flag','Follow the in-game flag restrictions.',4,'Yellow flag. Follow game instructions.')
        if pit and s.get('limiter')==0 and s.get('pit_status')==2 and ok(s.get('pit_speed'),1,200):
            if ok(s.get('speed'),1,400) and s['speed']>s['pit_speed']-5:
                say('pitlimit','Pit','Pit speed limit',f"Pit limit {s['pit_speed']} km/h; limiter reported off. Check game guidance.",4,'Pit limiter. Check your speed.')
        if race and remaining is not None and remaining>0:
            if fuel_margin is not None and fuel_margin<.65:
                title='Fuel saving needed' if fuel_margin<0 else 'Fuel margin low'
                say('fuel'+('negative' if fuel_margin<0 else 'low'),'Fuel',title,f'Estimated margin {fuel_margin:+.1f} laps. Consider lift and coast; recheck consumption.',3,'Fuel margin '+('negative. Save fuel.' if fuel_margin<0 else 'low. Monitor consumption.'))
            if maxwear is not None and wear_rate is not None and maxwear<65 and maxwear+wear_rate*min(remaining,4)>=65:
                say('weartrend','Tyres','Wear trend rising',f'Recent wear increased about {wear_rate:.1f} percentage points per lap. The 65% advisory band may be reached in about {(65-maxwear)/wear_rate:.1f} laps if the trend continues; check actual grip.',2,'Tyre wear trend rising. Review the strategy.')
            if maxwear is not None and maxwear>=65:
                say('wear'+str(int(maxwear//10)),'Tyres','Tyre wear rising',f'Most worn tyre {maxwear:.0f}%. Review pace and pit window; this is a warning band, not a puncture prediction.',3 if maxwear>=75 else 2,f'Tyre wear {maxwear:.0f} percent. Review pit strategy.')
            lo=s.get('pit_ideal'); hi=s.get('pit_latest')
            if ok(lo,1,total) and ok(hi,lo,total) and lo<=lap<=hi and not pit:
                say('pitwindow','Strategy','In planned pit window',f'Game strategy: lap {lo}–{hi}. Check traffic, tyres and rules before deciding.',2,'Inside the planned pit window.')
            if ers_pct is not None and ers_pct<20:
                say('erslow','ERS','Battery low',f'ERS store approximately {ers_pct:.0f}%. Consider reducing overtake use to recover charge.',2,'Battery low. Manage deployment.')
            forecast=s.get('forecast') or []
            rain=next((r for r in forecast if 0<r.get('minutes',0)<=15 and r.get('rain',0)>=50 and is_rain(r.get('weather'))),None)
            if rain and not is_rain(s.get('weather')):
                say('rain','Weather','Rain forecast',f"Game prediction: {rain['weather']} in {rain['minutes']} min ({rain['rain']}% rain chance). Monitor grip; no automatic tyre change.",2,'Rain predicted. Monitor grip.')
            if is_rain(s.get('weather')) and s.get('compound') in (16,17,18):
                say('slickrain','Weather','Rain on slicks','Rain reported while on slicks. Check conditions and consider the appropriate wet-weather tyre.',3,'Rain on slicks. Check tyre choice.')
            if ok(s.get('gap_ahead'),.01,1.0) and not caution and not pit:
                say('closeahead','Traffic','Car ahead within one second',f"Gap ahead {s['gap_ahead']:.2f}s. Actual passing aid availability is shown separately.",1,None)
            if ok(s.get('gap_behind'),.01,1.0) and not caution and not pit:
                say('closebehind','Traffic','Car behind within one second',f"Gap behind {s['gap_behind']:.2f}s. Monitor in-game proximity.",1,None)
        damage=s.get('wing_damage')
        if isinstance(damage,list) and len(damage)>=2 and all(ok(x,0,100) for x in damage) and max(damage[:2])>=15:
            say('wing'+str(int(max(damage[:2])//15)),'Damage','Front wing damage',f'Highest front-wing damage {max(damage[:2])}%. Check handling and repair options at a stop.',3,'Front wing damage. Check repair options.')
        if ok(s.get('penalties'),1,255):
            say('penalty'+str(s['penalties']),'Race control','Time penalty',f"{s['penalties']} seconds of penalties reported. Follow in-game rules.",2,f"{s['penalties']} seconds of penalties.")
    if last:
        refs=[r for r in matching if r['lap']<last['lap']]
        ref=min(refs,key=lambda r:r['time']) if refs else None
        summary=dict(lap=last['lap'],time=last['time'],valid=last['valid'],reference=None,delta=None,segment=None,tip='Finish another comparable clean lap to establish a reference.')
        if ref and same_conditions(last,s,mode):
            try:
                result=compare(last,ref); worst=max(result['segments'],key=lambda r:r['loss'])
                summary.update(reference=ref['lap'],delta=result['delta'],segment=worst,tip=(f"Review brake and throttle traces at {worst['start']}–{worst['end']}% of lap; lost {worst['loss']:+.2f}s." if worst['loss']>.03 else 'No clear loss segment; repeat the lap under matching conditions.'))
                if active and not caution and not pit and lap==last['lap']+1:
                    say('lapreview','Lap coach',f"Lap {last['lap']}: {fmt_lap(last['time'])}",f"{result['delta']:+.2f}s vs lap {ref['lap']}. {summary['tip']}",1,f"Last lap {abs(result['delta']):.1f} seconds {'slower' if result['delta']>=0 else 'faster'} than reference.")
            except (ValueError,KeyError): pass
    # Real-time distance cue, only for a reliable F1 track length and a clean comparable reference.
    if best and active and not caution and not pit and s.get('valid',True) and mode in ('F1 25','Demo') and (mode=='Demo' or (fresh.get('lap',999)<1 and fresh.get('telemetry',999)<1)) and ok(length,100,100000) and ok(dist,0,length) and ok(s.get('lap_time'),0,100000):
        refcurve=curve(best)
        if refcurve:
            i=min(199,int(frac*200)); f=frac*200-i
            live_delta=s['lap_time']-(refcurve[i]['lap_time']*(1-f)+refcurve[i+1]['lap_time']*f)
            if ok(s.get('speed'),90,400) and ok(s.get('brake'),0,.1):
                for j in range(max(2,i+1),min(199,i+20)):
                    if refcurve[j-1]['brake']<.25<=refcurve[j]['brake'] and refcurve[j+1]['brake']>=.25:
                        meters=(j/200-frac)*length
                        if 85<=meters<=250:
                            say('brake'+str(j),'Driving coach','Reference braking zone ahead',f'Approx. {round(meters/10)*10} m to the reference braking onset. Use the game and traffic as the primary guide.',1,'Reference braking zone ahead.')
                        break
    # Repeated evidence rather than inventing a diagnosis from a single trace.
    if len(matching)>=3:
        ref=min(matching,key=lambda r:r['time'])
        recent=[r for r in matching[-4:] if r['id']!=ref['id']]
        loss_counts={}
        for r in recent:
            try:
                for seg in compare(r,ref)['segments']:
                    if seg['loss']>.15: loss_counts[seg['segment']]=loss_counts.get(seg['segment'],0)+1
            except (ValueError,KeyError): pass
        if loss_counts:
            seg,n=max(loss_counts.items(),key=lambda x:x[1])
            if n>=2: setup_trend=dict(title=f'Repeated loss at {(seg-1)*10}–{seg*10}% of lap',detail=f'{n} comparable laps lost more than 0.15s in this segment. Review the traces; report the handling symptom in Car Setup before changing settings.')
        setups={}
        for r in matching:
            stp=r.get('setup')
            if stp and not r.get('setup_changed'):
                key=tuple(sorted((k,round(v,3)) for k,v in stp.items() if k!='fuel_load' and number(v)))
                if key: setups.setdefault(key,[]).append(r['time'])
        groups=[(k,v) for k,v in setups.items() if len(v)>=2]
        if len(groups)>=2:
            groups.sort(key=lambda p:median(p[1])); a,b=groups[:2];diff=median(b[1])-median(a[1])
            changed=[f'{k.replace("_"," ")} {dict(b[0]).get(k,"—")} → {v}' for k,v in a[0] if dict(b[0]).get(k)!=v]
            setup_trend=dict(title=f'Setup comparison · {diff:.2f}s median difference',detail=f'{len(a[1])} vs {len(b[1])} laps. Faster observed setup: '+', '.join(changed[:3])+'. Observational only; fuel, traffic and tyre age can confound results.')
    # Compare a tested alternative to the CURRENT setup, on one setting only.
    # Restrict to comparable fuel/tyre age and track temperatures. Do not infer causality.
    if mode=='F1 25' and s.get('setup'):
        def signature(st): return {k:round(v,3) for k,v in st.items() if k!='fuel_load' and number(v)}
        current=signature(s['setup'])
        base_rows=[r for r in matching if r.get('setup') and not r.get('setup_changed') and signature(r['setup'])==current]
        alternatives={}
        for r in matching:
            if not r.get('setup') or r.get('setup_changed'): continue
            candidate=signature(r['setup'])
            if candidate.keys()!=current.keys(): continue
            diffs=[k for k in current if current[k]!=candidate[k]]
            if len(diffs)==1: alternatives.setdefault((diffs[0],candidate[diffs[0]]),[]).append(r)
        def comparable(a,b):
            ra,rb=a.get('race',{}),b.get('race',{})
            return all(number(x) and number(y) and abs(x-y)<=limit for x,y,limit in [(ra.get('fuel_start'),rb.get('fuel_start'),4),(ra.get('tyre_age'),rb.get('tyre_age'),3),(a.get('track_temp'),b.get('track_temp'),5)])
        for (k,v),rr in alternatives.items():
            aa=[r for r in base_rows if any(comparable(r,x) for x in rr)]
            bb=[r for r in rr if any(comparable(r,x) for x in base_rows)]
            if len(aa)>=2 and len(bb)>=2:
                improvement=median(r['time'] for r in aa)-median(r['time'] for r in bb)
                if improvement>=.15: setup_trials.append(dict(name=k.replace('_',' ').title(),key=k,current=current[k],target=v,improvement=round(improvement,3),counts=[len(aa),len(bb)],reason=f'Tested alternative was {improvement:.2f}s faster in median across {len(bb)} vs {len(aa)} comparable laps. Retest under matching conditions; observational, not causal.'))
        setup_trials.sort(key=lambda a:-a['improvement'])
    notes.sort(key=lambda a:-a['priority'])
    return dict(mode=mode,connected=connected,active=active,group=group,lap=lap,total=total if race else None,remaining=remaining,position=s.get('position'),gap_ahead=s.get('gap_ahead'),gap_behind=s.get('gap_behind'),gap_leader=s.get('gap_leader'),fuel=s.get('fuel'),fuel_laps=fuel_laps,fuel_margin=fuel_margin,ers=ers_pct,ers_mode=s.get('ers_mode'),wear=wear,wear_rate=wear_rate,tyre_age=s.get('tyre_age'),compound=s.get('compound'),drs_allowed=s.get('drs_allowed'),pit_ideal=s.get('pit_ideal') if race else None,pit_latest=s.get('pit_latest') if race else None,pit_rejoin=s.get('pit_rejoin') if race else None,pit_stops=s.get('pit_stops'),weather=s.get('weather'),safety_car=s.get('safety_car'),penalties=s.get('penalties'),warnings=s.get('warnings'),notes=notes if active else [],best=fmt_lap(best['time']) if best else None,live_delta=live_delta,summary=summary,setup_trend=setup_trend,setup_trials=setup_trials,completed=len(rows))
