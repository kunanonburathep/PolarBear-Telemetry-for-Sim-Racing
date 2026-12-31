"""Simulator setup heuristics and attributed community reference values."""
import json
from pathlib import Path

try:
    COMMUNITY = json.loads(Path(__file__).with_name("setup_baselines.json").read_text())
except (OSError, ValueError):
    COMMUNITY = {}
# track: (name, aero demand, feature)
SETUP_TRACKS={
0:('Melbourne','Medium','Fast direction changes and traction zones'),
2:('Shanghai','Medium','Long straight and sustained cornering'),
3:('Bahrain','Medium','Heavy braking and traction out of slow corners'),
4:('Barcelona','High','Long loaded corners and front-end grip'),
5:('Monaco','Maximum','Low-speed rotation and short straights'),
6:('Montreal','Low','Long straights, chicanes and kerbs'),
7:('Silverstone','High','Fast linked corners and high-speed stability'),
9:('Hungaroring','Maximum','Tight linked corners, limited straight-line time'),
10:('Spa','Medium-low','Long straights balanced against the middle sector'),
11:('Monza','Minimum','Long straights and hard braking into chicanes'),
12:('Singapore','Maximum','Slow corners, bumps and traction'),
13:('Suzuka','High','Fast direction changes and sustained cornering'),
14:('Abu Dhabi','Medium','Long straights plus technical final sector'),
15:('Austin','Medium-high','High-speed esses and slow traction zones'),
16:('Interlagos','Medium-high','Elevation, technical middle sector and main straight'),
17:('Austria','Medium-low','Short lap, long straights and braking zones'),
19:('Mexico City','High','Low-density air, braking and technical sector'),
20:('Baku','Low','Very long straight and slow street corners'),
26:('Zandvoort','High','Banked, flowing corners and limited passing'),
27:('Imola','Medium-high','Kerbs, chicanes and quick changes of direction'),
29:('Jeddah','Medium-low','Fast street corners and extended full-throttle sections'),
30:('Miami','Medium-low','Long straight, slow technical section and traction'),
31:('Las Vegas','Minimum','Long straight-line zones and hard braking'),
32:('Lusail','High','Sustained high-speed cornering and tyre loads'),
39:('Silverstone Reverse','High','Fast linked corners; reverse layout'),
40:('Austria Reverse','Medium-low','Braking and traction; reverse layout'),
41:('Zandvoort Reverse','High','Banking and flowing corners; reverse layout'),
42:('Madrid','Medium','Mixed street circuit; use community reference when available')}
TEAM_IDS={0:'Mercedes',1:'Ferrari',2:'Red Bull Racing',3:'Williams',4:'Aston Martin',5:'Alpine',6:'Racing Bulls',7:'Haas',8:'McLaren',9:'Sauber',41:'F1 Generic',104:'My Team',129:'Konnersport',142:'APXGP 2024',154:'APXGP',155:'Konnersport 2024',255:'Not selected'}
for i in range(10): TEAM_IDS[185+i]=TEAM_IDS[i]+' 2024'
WEATHER={0:'Clear',1:'Light cloud',2:'Overcast',3:'Light rain',4:'Heavy rain',5:'Storm'}
# Approximate starting bands, not empirically optimized values.
AERO={'Minimum':(0,12),'Low':(10,22),'Medium-low':(16,28),'Medium':(22,34),'Medium-high':(27,39),'High':(32,44),'Maximum':(40,50)}
# Directions are experiments, not a vehicle-specific tuning database.
SYMPTOMS={
    'Understeer': ('Front grip', 'Increase front grip / rotation', 'Try a softer front anti-roll bar or more front aero if the car supports it. Compare the corner where the car pushes wide.'),
    'Oversteer': ('Rear stability', 'Increase rear grip', 'Try a softer rear anti-roll bar or more rear aero if available; compare entry and exit stability.'),
    'Wheelspin': ('Exit traction', 'Reduce power-side differential locking', 'Test slightly less locking if adjustable and compare throttle application and corner exit traction.'),
    'Front lockup': ('Brake balance', 'Shift balance slightly rearward', 'Check for rear locking and compare braking distances at the same tyre condition.'),
    'Kerbs': ('Suspension compliance', 'Try slightly softer suspension', 'Increase compliance or ride height if bottoming out; compare the same kerb at the same speed.'),
}
def recommendation(name,target,reason):
    return dict(name=name,current=None,target=target,reason=reason)
def community_baseline(status, goal):
    st=status.get('state') or {}
    def unavailable(reason): return dict(available=False, reason=reason)
    if status.get('mode')!='F1 25' or not status.get('connected'):
        return unavailable('Connect F1 with the 2026 Red Bull Racing car to see community values.')
    if st.get('packet_format')!=2026 or not (st.get('team_id')==478 or st.get('team')=='Red Bull Racing 26'):
        return unavailable('The research covers Red Bull Racing 2026 only, not other teams or F1 25 cars.')
    if st.get('weather') not in ('Clear','Light cloud','Overcast'):
        return unavailable('Dry setups only. Waiting for confirmed dry session weather.')
    track=COMMUNITY.get('tracks',{}).get(str(st.get('track_id')), {})
    sample_goal='Race' if goal=='Race' else 'Time Trial'
    sample=track.get(sample_goal)
    if not sample: return unavailable('No verified dry community sample for this layout.')
    return dict(available=True,track=track['track'],session=sample_goal,proxy=goal=='Qualifying',
                conditions=COMMUNITY['conditions'],retrieved=COMMUNITY['retrieved'],team=COMMUNITY['team'],
                **sample)

def recommend(status,goal='Race',issue='None',manual_track=''):
    st=status.get('state') or {}; mode=status.get('mode'); connected=bool(status.get('connected'))
    setup=st.get('setup') if connected else None
    if not isinstance(setup,dict) or not setup: setup=None
    goal=goal if goal in ('Race','Qualifying','Time Trial') else 'Race'
    community=community_baseline(status,goal)
    symptom=SYMPTOMS.get(issue)
    profile=SETUP_TRACKS.get(st.get('track_id')) if connected else None
    recs=[]
    if mode=='GT7':
        recs.append(recommendation('Transmission','Check top gear at the longest straight','Adjust gearing only if available: avoid hitting the limiter before braking, while preserving acceleration.'))
        recs.append(recommendation('Aerodynamics','Compare higher vs lower downforce','If adjustable, test one small change and compare straight-line and corner speeds.'))
        if symptom: recs.insert(0,recommendation(*symptom))
        else:
            recs.append(recommendation('Suspension','Baseline vs softer anti-roll setting','If the tuning sheet allows it, compare rotation and traction with one small change; start with a repeatable baseline.'))
        recs.append(recommendation('Test plan','Consistent race stints' if goal=='Race' else 'Clean flying laps','Use matching tyres, fuel and weather and compare lap times before keeping changes.'))
        return dict(track=manual_track or 'Unknown GT7 circuit',team='Car ID '+str(st['car']) if connected and st.get('car') is not None else 'Waiting for car',weather='Not exposed',goal=goal,profile='GT7 · manual experiments',feature='Tuning availability depends on car and installed parts.',setup=None,recommendations=recs,note='GT7 telemetry does not expose the tuning sheet. These are directional experiments, not automatic numeric values.')
    if mode=='Demo': profile=SETUP_TRACKS[7]
    name=('Silverstone (example)' if mode=='Demo' else profile[0]) if profile else (st.get('track') or 'Unknown track')
    demand=profile[1] if profile else 'Unknown'
    wet=st.get('weather') in ('Light rain','Heavy rain','Storm')
    # Recognize known modern formula categories and explicitly reported 2026 regulations.
    # Unknown categories get directional advice instead of guessed numeric limits.
    modern=mode=='Demo' or st.get('formula') in (0,3,8,9) or (st.get('packet_format')==2026 and (st.get('formula')==13 or st.get('regulations_2026') is True))
    def change(key,label,delta,lo,hi,reason):
        cur=setup.get(key) if setup else None
        if not isinstance(cur,(int,float)) or not lo<=cur<=hi:return False
        target=max(lo,min(hi,cur+delta))
        if target==cur:return False
        recs.append(dict(key=key,name=label,current=cur,target=target,reason=reason));return True
    if modern and setup:
        if profile and not community['available']:
            low,high=AERO[demand]
            for key,label in [('rear_wing','Rear wing'),('front_wing','Front wing')]:
                cur=setup.get(key)
                if not isinstance(cur,(int,float)):continue
                if wet and key=='rear_wing':change(key,label,2,0,50,'Wet conditions: test greater rear stability.')
                elif not wet and cur<low:change(key,label,2,0,50,'Circuit profile favors more downforce; compare corner gains against drag.')
                elif not wet and cur>high:change(key,label,-2,0,50,'Circuit profile favors straight-line speed; compare drag reduction against corner stability.')
        changes={
            'Understeer':('front_wing','Front wing',1,0,50,'Driver reports understeer: test more front grip in faster corners.'),
            'Oversteer':('rear_wing','Rear wing',2,0,50,'Driver reports oversteer: test rear stability at speed.'),
            'Wheelspin':('on_diff','On-throttle differential',-5,10,100,'Driver reports exit wheelspin: trial less locking; compare traction.'),
            'Front lockup':('brake_bias','Front brake bias',-1,50,70,'Trial a small rearward shift; watch for rear instability.'),
            'Kerbs':('front_suspension','Front suspension',-1,1,41,'Trial a slightly softer front suspension over the same kerb.'),
        }
        if issue in changes:change(*changes[issue])
        recs=list({r['key']:r for r in recs}.values())
    if symptom and not any(r.get('key')=={'Understeer':'front_wing','Oversteer':'rear_wing','Wheelspin':'on_diff','Front lockup':'brake_bias','Kerbs':'front_suspension'}.get(issue) for r in recs):
        recs.insert(0,recommendation(*symptom))
    if profile and not community['available'] and not any(r.get('key') in ('front_wing','rear_wing') for r in recs):
        recs.append(recommendation('Aerodynamics',demand+' downforce · A/B test','Circuit profile: '+profile[2]+'. Compare a small aero change if the setup menu permits it; retain the baseline if no gain.'))
    if not setup:
        recs.append(recommendation('Car setup data','Waiting for setup packet' if connected else 'Connect the game','Numeric values need the player car setup packet. Enable UDP, use 2025/2026 format, and enter a session or garage. Directional experiments remain available.'))
    elif not modern:
        recs.append(recommendation('Setup limits','Review in-game limits','The vehicle category is not confirmed. Use directional changes only, not assumed numeric limits.'))
    if community['available'] and not symptom:
        recs.append(recommendation('Community starting point','Test the reference setup first','Set the community values manually, then refine one parameter at a time based on your handling feedback.'))
    elif not any(r.get('key') for r in recs) and not symptom:
        recs.append(recommendation('Handling balance','Compare baseline vs one small change','Identify whether time is lost on entry, mid-corner or exit; test front grip, rear stability or differential as appropriate.'))
    recs.append(recommendation('Test plan','Repeatable race pace' if goal=='Race' else 'Clean single-lap pace','Compare matching valid laps with equivalent tyres, fuel and weather, changing one setting at a time.'))
    return dict(track=name,team=st.get('team') or 'Waiting for team',weather=st.get('weather') or 'Waiting for weather',track_temp=st.get('track_temp'),air_temp=st.get('air_temp'),goal=goal,community=community,profile='Community baseline available' if community['available'] else (demand+' downforce' if profile else 'Circuit profile unavailable'),feature=profile[2] if profile else 'Directional experiments available while waiting for session data.',setup=setup,recommendations=recs,note='Suggestions are conservative experiments, not proven fastest settings. Check in-game limits and parc fermé. Recommendations never modify the game automatically.')
