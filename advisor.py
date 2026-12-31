"""Original, conservative simulator-only setup heuristics. Not a database of tested setups."""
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
41:('Zandvoort Reverse','High','Banking and flowing corners; reverse layout')}
TEAM_IDS={0:'Mercedes',1:'Ferrari',2:'Red Bull Racing',3:'Williams',4:'Aston Martin',5:'Alpine',6:'Racing Bulls',7:'Haas',8:'McLaren',9:'Sauber',41:'F1 Generic',104:'My Team',129:'Konnersport',142:'APXGP 2024',154:'APXGP',155:'Konnersport 2024',255:'Not selected'}
for i in range(10): TEAM_IDS[185+i]=TEAM_IDS[i]+' 2024'
WEATHER={0:'Clear',1:'Light cloud',2:'Overcast',3:'Light rain',4:'Heavy rain',5:'Storm'}
# Approximate starting bands, not empirically optimized values.
AERO={'Minimum':(0,12),'Low':(10,22),'Medium-low':(16,28),'Medium':(22,34),'Medium-high':(27,39),'High':(32,44),'Maximum':(40,50)}
def recommend(status,goal='Race',issue='None',manual_track=''):
    st=status['state']; mode=status['mode']; setup=st.get('setup') if status['connected'] else None
    profile=SETUP_TRACKS.get(st.get('track_id'))
    if mode=='GT7':
        return dict(track=manual_track or 'Unknown GT7 circuit',team='Car ID '+str(st.get('car')) if st.get('car') is not None and status['connected'] else 'Waiting for car',weather='Not exposed',goal=goal,profile='GT7 · manual context',feature='Car-specific setup limits vary by model.',setup=None,recommendations=[dict(name='Transmission / aero',current=None,target='Manual review',reason='GT7 standard telemetry does not expose the tuning sheet. Set the target speed and gearing for the longest straight; preserve corner stability.'),dict(name='Handling',current=None,target='Test one adjustment',reason={'Understeer':'If the car pushes wide, review front grip and anti-roll balance.','Oversteer':'If the rear rotates too quickly, review rear stability and differential.','Wheelspin':'If the driven wheels spin on exit, review differential and traction.','Kerbs':'If the car bounces over kerbs, review suspension travel and ride height.','Front lockup':'Review brake balance and entry technique.'}.get(issue,'Identify the handling issue from your laps before changing settings.'))],note='GT7 advice is qualitative. Enter the circuit manually; no automatic numeric tuning-sheet values.')
    if mode=='Demo': profile=SETUP_TRACKS[7]
    name=('Silverstone (example)' if mode=='Demo' else profile[0]) if profile else st.get('track','Unknown track')
    demand=profile[1] if profile else 'Unknown'
    wet=st.get('weather') in ('Light rain','Heavy rain','Storm')
    recs=[]
    def change(key,name,delta,lo,hi,reason):
        cur=setup.get(key) if setup else None
        if cur is None:return
        target=max(lo,min(hi,cur+delta))
        if target!=cur: recs.append(dict(key=key,name=name,current=cur,target=target,reason=reason))
    if setup and profile and st.get('formula') in (0,3,8,9):
        low,high=AERO[demand]
        rear=setup['rear_wing']; front=setup['front_wing']
        if wet:
            change('rear_wing','Rear wing',2,0,50,'Wet conditions: test greater rear stability; check straight-line cost.')
        elif rear<low:
            change('rear_wing','Rear wing',2,0,50,'This circuit rewards downforce; try a small increase before chasing lap time.')
        elif rear>high:
            change('rear_wing','Rear wing',-2,0,50,'This circuit rewards straight-line speed; test a small drag reduction and compare corner loss.')
        if not wet and front<low and issue not in ('Oversteer','Wheelspin'):
            change('front_wing','Front wing',2,0,50,'Test slightly more front grip for the circuit demand.')
        elif not wet and front>high and issue!='Understeer':
            change('front_wing','Front wing',-2,0,50,'Test a small front-wing reduction if straight-line speed is limited.')
        if issue=='Understeer': change('front_wing','Front wing',1,0,50,'Driver reports understeer: test a little more front aero; check faster corners first.')
        elif issue=='Oversteer': change('rear_wing','Rear wing',2,0,50,'Driver reports oversteer: test greater rear aero stability, particularly at speed.')
        elif issue=='Wheelspin': change('on_diff','On-throttle differential',-5,10,100,'Driver reports exit wheelspin: test less locking and compare traction; response depends on driving style.')
        elif issue=='Front lockup': change('brake_bias','Front brake bias',-1,50,70,'Driver reports front lockups: trial a small rearward shift; watch for rear instability.')
        elif issue=='Kerbs': change('front_suspension','Front suspension',-1,1,41,'Driver reports kerb harshness: test a slightly softer front suspension.')
        # Remove conflicting suggestions and favor the explicit driver-reported symptom.
        recs=list({r['key']:r for r in recs}.values())
    if not recs: recs=[dict(name='Baseline',current=None,target='Keep current values' if setup else 'Waiting for setup packet',reason='No specific change is justified by current context. Complete comparable laps and choose a handling symptom if needed.')]
    return dict(track=name,team=st.get('team') or 'Waiting for team',weather=st.get('weather') or 'Waiting for weather',track_temp=st.get('track_temp'),air_temp=st.get('air_temp'),goal=goal,profile=(demand+' downforce') if profile else 'Unknown circuit profile',feature=(profile[2]+('. Race: prioritize stable handling and repeatable pace over several laps.' if goal=='Race' else '. Qualifying: compare clean single laps with equivalent tyres and fuel.')) if profile else 'Waiting for session data',setup=setup,recommendations=recs,note='Demo values and heuristic circuit profiles are starting experiments, not proven fastest setups. Change one setting, then compare matching valid laps. Check in-game limits; suggestions never modify the game automatically.' if mode=='Demo' else 'Heuristic setup experiments, not proven optimal. Change one setting and compare matching valid laps. Team is read from the game; no artificial team-specific multiplier is assumed. Check in-game limits and parc fermé restrictions.')
