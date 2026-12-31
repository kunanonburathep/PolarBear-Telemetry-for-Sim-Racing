import unittest, struct, time, json, subprocess, urllib.request, socket, sys, tempfile
from pathlib import Path
import server
def f1_packet(typ,body,idx=0,fmt=2025):
    return struct.pack('<HBBBBBQfIIBB',fmt,25,1,0,1,typ,123,1.0,1,1,idx,255)+body
class Tests(unittest.TestCase):
    def test_salsa(self):
        self.assertEqual(server.salsa20(bytes(64),bytes(32),bytes(8)).hex(),'9a97f65b9b4c721b960a672145fca8d4e32e67f9111ea979ce9c4826806aeee63de9c0da2bd7f91ebcb2639bf989c6251b29bf38d39a9bdce7c55f4b2ac12a39')
    def test_f1(self):
        b=bytearray(1323); o=60
        struct.pack_into('<Hf',b,o,245,.83); struct.pack_into('<f',b,o+10,.2);struct.pack_into('<bH',b,o+15,6,10500)
        uid,typ,d=server.decode_f1(f1_packet(6,b,1))
        self.assertEqual(d['speed'],245);self.assertEqual(d['gear'],6);self.assertAlmostEqual(d['throttle'],.83)
    def test_gt7_encrypted(self):
        b=bytearray(296); struct.pack_into('<I',b,0,0x47375330);struct.pack_into('<f',b,0x4c,50.0);struct.pack_into('<h',b,0x74,3);struct.pack_into('<H',b,0x8e,1);b[0x90]=4;b[0x91]=128
        iv=1234; key=b'Simulator Interface Packet GT7 ver 0.0'[:32]; nonce=struct.pack('<II',iv^0xDEADBEAF,iv)
        enc=bytearray(server.salsa20(b,key,nonce));struct.pack_into('<I',enc,0x40,iv)
        d=server.decode_gt(bytes(enc));self.assertEqual(d['speed'],180);self.assertEqual(d['gear'],4);self.assertEqual(d['lap'],3)
    def test_analysis(self):
        a,b=server.E.demo[2],server.E.demo[0];r=server.compare(a,b)
        self.assertAlmostEqual(r['delta'],1.6);self.assertAlmostEqual(sum(s['loss'] for s in r['segments']),1.6,places=2);self.assertEqual(len(r['a']),201)
    def test_setup_and_team_context(self):
        b=bytearray(1104);o=50
        b[o:o+4]=bytes([25,23,70,50])
        struct.pack_into('<4f',b,o+4,-3.2,-1.5,.05,.2)
        b[o+20:o+29]=bytes([32,10,9,7,24,45,100,56,60])
        struct.pack_into('<4f',b,o+29,22.5,22.5,24.5,24.5)
        struct.pack_into('<f',b,o+46,20)
        setup=server.decode_f1(f1_packet(5,b,1))[2]['setup']
        self.assertEqual(setup['front_wing'],25);self.assertEqual(setup['brake_bias'],56)
        self.assertAlmostEqual(setup['pressure_fl'],24.5)
        participants=bytearray(1255);participants[1+57+3]=2
        self.assertEqual(server.decode_f1(f1_packet(4,participants,1))[2]['team'],'Red Bull Racing')
        session=bytearray(724);session[0]=3;session[1]=32;session[2]=23;session[7]=7
        d=server.decode_f1(f1_packet(1,session))[2]
        self.assertEqual(d['track'],'Silverstone');self.assertEqual(d['weather'],'Light rain')
    def test_advisor(self):
        status=server.E.status()
        result=server.recommend(status,'Qualifying','Understeer')
        self.assertEqual(result['track'],'Silverstone (example)')
        self.assertTrue(any(x['name']=='Front wing' and x['target']==26 for x in result['recommendations']))
        gt=server.recommend({'mode':'GT7','connected':True,'state':{'car':123}},'Race','Wheelspin','Suzuka')
        self.assertEqual(gt['track'],'Suzuka');self.assertIsNone(gt['setup'])
    def test_advisor_2026_and_missing_context(self):
        status={'mode':'F1 25','connected':True,'state':{'track_id':7,'packet_format':2026,'formula':13,'setup':{'front_wing':25,'rear_wing':23,'on_diff':75}}}
        d=server.recommend(status,'Race','Wheelspin')
        self.assertTrue(any(r.get('key')=='on_diff' and r['target']==70 for r in d['recommendations']))
        self.assertTrue(any(r.get('key')=='front_wing' for r in d['recommendations']))
        status['state']['track_id']=999
        self.assertTrue(any(r.get('key')=='on_diff' for r in server.recommend(status,'Race','Wheelspin')['recommendations']))
        status['state']['formula']=999
        self.assertTrue(any(r['target']=='Reduce power-side differential locking' for r in server.recommend(status,'Race','Wheelspin')['recommendations']))
        status['connected']=False
        d=server.recommend(status,'Race','Understeer')
        self.assertIsNone(d['setup'])
        self.assertTrue(any(r['target']=='Connect the game' for r in d['recommendations']))
        self.assertTrue(any('front' in r['reason'].lower() for r in d['recommendations']))
    def test_rb_community_baseline(self):
        from advisor import COMMUNITY
        self.assertEqual(len(COMMUNITY['tracks']),25)
        for t in COMMUNITY['tracks'].values():
            for goal in ('Race','Time Trial'):
                sample=t[goal]
                self.assertEqual(len(sample['sources']),sample['count'])
                self.assertEqual(len(sample['values']),20)
                for key,value in sample['values'].items():
                    lo,hi=sample['ranges'][key]; self.assertTrue(lo<=value<=hi)
        status={'mode':'F1 25','connected':True,'state':{'track_id':7,'team_id':478,'packet_format':2026,'formula':13,'weather':'Clear','setup':{'front_wing':25,'rear_wing':23}}}
        d=server.recommend(status,'Time Trial','None')
        self.assertTrue(d['community']['available'])
        self.assertEqual(d['community']['values']['front_wing'],17)
        self.assertFalse(any(r.get('key') in ('front_wing','rear_wing') for r in d['recommendations']))
        d=server.recommend(status,'Time Trial','Understeer')
        self.assertTrue(any(r.get('key')=='front_wing' and r['target']==26 for r in d['recommendations']))
        self.assertTrue(server.recommend(status,'Qualifying')['community']['proxy'])
        status['state']['track_id']=42
        self.assertTrue(server.recommend(status,'Race')['community']['available'])
        for key,val in [('weather','Heavy rain'),('packet_format',2025),('team_id',482),('track_id',39)]:
            old=status['state'][key];status['state'][key]=val
            self.assertFalse(server.recommend(status,'Race')['community']['available'])
            status['state'][key]=old
    def test_overlay_privacy_and_game_fields(self):
        d=server.overlay_snapshot({'mode':'GT7','connected':True,'gt_ip':'private','ip':'private','fresh':{'telemetry':0,'lap':0,'car_status':0},'state':{'speed':230,'throttle':.8,'brake':.2,'gear':6,'active':True,'ers_energy':1000000,'fuel':12,'brake_bias':56}})
        self.assertEqual(d['state']['speed'],230)
        self.assertNotIn('ers_energy',d['state']);self.assertNotIn('brake_bias',d['state'])
        self.assertNotIn('gt_ip',d)
        self.assertNotIn('ip',d)
        f1={'mode':'F1 25','connected':True,'fresh':{'telemetry':0,'lap':0,'car_status':0,'aero':0,'setup':0},'state':{'brake_bias':56,'max_rpm':15000,'setup':{'on_diff':75},'packet_format':2026,'regulations_2026':True,'active_aero':True,'ers_energy':2000000,'speed':223,'throttle':.9}}
        d=server.overlay_snapshot(f1)
        self.assertTrue(d['modern']);self.assertTrue(d['state']['active_aero']);self.assertEqual(d['state']['ers_energy'],2000000)
        self.assertEqual(d['state']['brake_bias'],56);self.assertEqual(d['state']['diff_setting'],75)
        f1['fresh']['setup']=6;self.assertIsNone(server.overlay_snapshot(f1)['state']['diff_setting'])
        f1['fresh']['telemetry']=5
        self.assertIsNone(server.overlay_snapshot(f1)['state']['throttle'])
        f1['connected']=False
        self.assertIsNone(server.overlay_snapshot(f1)['state']['ers_energy'])
    def test_race_packets(self):
        # Real 2025 packet layout, independent fixture offsets.
        b=bytearray(1210);o=55
        b[o+3]=56;struct.pack_into('<H',b,o+17,15000);struct.pack_into('<fff',b,o+5,18.0,100.0,9.5);b[o+22]=1;b[o+26]=17;b[o+27]=9;struct.pack_into('<f',b,o+37,2000000)
        d=server.decode_f1(f1_packet(7,b,1))[2];self.assertEqual(d['fuel_laps'],9.5);self.assertEqual(d['ers_energy'],2000000);self.assertEqual(d['compound'],17);self.assertTrue(d['drs_allowed']);self.assertEqual(d['brake_bias'],56);self.assertEqual(d['max_rpm'],15000)
        b=bytearray(1012);struct.pack_into('<4f',b,46,65,60,55,50);b[46+28]=20
        d=server.decode_f1(f1_packet(10,b,1))[2];self.assertEqual(d['wear'][0],65);self.assertEqual(d['wing_damage'][0],20)
        b=bytearray(724);b[32-29]=26;b[35-29]=15;b[153-29]=2;b[682-29]=12;b[683-29]=15;b[684-29]=7;b[155-29]=1;b[156-29:164-29]=bytes([15,5,3,30,0,22,0,70])
        d=server.decode_f1(f1_packet(1,b))[2];self.assertEqual(d['total_laps'],26);self.assertEqual(d['safety_car'],2);self.assertEqual(d['pit_ideal'],12);self.assertEqual(d['forecast'][0]['rain'],70)
        b=bytearray(1256);o=57;struct.pack_into('<H',b,o+14,850);b[o+32]=3;b[o+33]=12;b[o+45]=2;struct.pack_into('<H',b,114+14,1250);b[114+32]=4;b[114+45]=2
        d=server.decode_f1(f1_packet(2,b,1))[2];self.assertAlmostEqual(d['gap_ahead'],.85);self.assertAlmostEqual(d['gap_behind'],1.25)
    def test_engineer_demo_and_stale(self):
        d=server.E.engineer();self.assertEqual(d['total'],26);self.assertTrue(0<=d['ers']<=100);self.assertAlmostEqual(d['summary']['delta'],1.6);self.assertTrue(d['active']);self.assertIsNotNone(d['fuel_margin'])
        e=server.Engine();e.select('F1 25','');d=e.engineer();self.assertFalse(d['active']);self.assertEqual(d['notes'],[])
    def test_adaptive_trials(self):
        from copy import deepcopy
        from engineer import build
        status=server.E.status();status['mode']='F1 25';status['fresh']={k:0 for k in ('session','lap','telemetry','car_status','damage')};st=status['state'];st.update(game='F1 25',lap=6,setup={'front_wing':25,'rear_wing':23},compound=17,weather='Clear',track_temp=32,active=True)
        rows=[]
        for i,v in enumerate([25,25,27,27],1):
            r=deepcopy(server.E.demo[0]);r.update(id=str(i),lap=i,game='F1 25',group='g',time=84 if v==25 else 83.5,weather='Clear',track_temp=32,setup={'front_wing':v,'rear_wing':23},race={'compound':17,'tyre_age':3,'fuel_start':20,'pit_or_caution':False})
            rows.append(r)
        d=build(status,rows,server.curve,server.compare,'g');self.assertEqual(d['setup_trials'][0]['target'],27);self.assertAlmostEqual(d['setup_trials'][0]['improvement'],.5)
        rows[-1]['race']['fuel_start']=3
        d=build(status,rows,server.curve,server.compare,'g');self.assertEqual(d['setup_trials'],[])
    def test_2026_packets(self):
        b=bytearray(1416);o=23*59
        struct.pack_into('<f',b,o+37,2400000);b[o+41]=3
        struct.pack_into('<4f',b,o+42,1200000,0,8000000,3000000)
        d=server.decode_f1(f1_packet(7,b,23,2026))[2]
        self.assertEqual(d['ers_deployed'],3000000);self.assertEqual(d['ers_harvest_limit'],8000000)
        self.assertEqual(d['ers_mode'],3);self.assertEqual(d['packet_format'],2026)
        b=bytearray(240);b[230:240]=bytes([1,1,0,0,1,0,0,0,1,0])
        d=server.decode_f1(f1_packet(16,b,23,2026))[2]
        self.assertTrue(d['overtake_available']);self.assertTrue(d['regulations_2026'])
        b=bytearray(1441);struct.pack_into('<H',b,1+23*60+5,478)
        self.assertEqual(server.decode_f1(f1_packet(4,b,23,2026))[2]['team'],'Red Bull Racing 26')
        b=bytearray(1419);struct.pack_into('<H',b,23*59,333)
        self.assertEqual(server.decode_f1(f1_packet(6,b,23,2026))[2]['speed'],333)
        self.assertIsNone(server.decode_f1(f1_packet(6,b,23,2025)))
    def test_energy_plan(self):
        from energy import build,profile
        s=server.E.status()
        d=build(s,server.E.demo);self.assertEqual(len(d['segments']),20);self.assertEqual(d['reference'],1)
        self.assertTrue(any(r['action']=='DEPLOY' for r in d['segments']))
        s['state']['ers_energy']=200000;self.assertEqual(build(s,server.E.demo)['action'],'CONSERVE')
        s['state']['pit_status']=2;self.assertEqual(build(s,server.E.demo)['action'],'HOLD')
        s['connected']=False;self.assertFalse(build(s,server.E.demo)['available'])
        from copy import deepcopy
        r=deepcopy(server.E.demo[0]);r['samples'][250]['ers_deployed']=0
        self.assertIsNone(profile(r,4900))
    def test_settings_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'settings.local.json'
            self.assertEqual(server.load_settings(path),('Demo',''))
            server.save_settings(path,'GT7','192.0.2.10')
            self.assertEqual(server.load_settings(path),('GT7','192.0.2.10'))
            server.save_settings(path,'F1 25','192.0.2.10')
            self.assertEqual(server.load_settings(path),('F1 25','192.0.2.10'))
            with self.assertRaises((ValueError,OSError)):server.save_settings(path,'GT7','not-an-ip')
            self.assertEqual(server.load_settings(path),('F1 25','192.0.2.10'))
    def test_http_and_udp(self):
        def freeport(socktype):
            with socket.socket(socket.AF_INET,socktype) as sock:
                sock.bind(('127.0.0.1',0));return sock.getsockname()[1]
        http_port=freeport(socket.SOCK_STREAM)
        f1_port=freeport(socket.SOCK_DGRAM);gt_port=freeport(socket.SOCK_DGRAM)
        while gt_port==f1_port:gt_port=freeport(socket.SOCK_DGRAM)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        config=Path(tmp.name)/'settings.local.json'
        p=subprocess.Popen([sys.executable,'server.py','--port',str(http_port),'--f1-port',str(f1_port),'--gt-port',str(gt_port),'--settings',str(config)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        base='http://127.0.0.1:'+str(http_port)
        def get(path): return json.load(urllib.request.urlopen(base+path,timeout=2))
        try:
            for _ in range(30):
                try: get('/api/status');break
                except OSError: time.sleep(.1)
            self.assertEqual(get('/api/status')['mode'],'Demo')
            self.assertIn(b'APEX',urllib.request.urlopen(base).read())
            self.assertIn(b'MAX EDITION',urllib.request.urlopen(base+'/guide').read())
            self.assertEqual(len(get('/api/laps')),3)
            self.assertEqual(get('/api/advisor')['track'],'Silverstone (example)')
            self.assertEqual(get('/api/overlay')['mode'],'Demo')
            self.assertIn(b'WHEEL DASH',urllib.request.urlopen(base+'/overlay/hud').read())
            self.assertIn(b'LAST 15S',urllib.request.urlopen(base+'/overlay/pedals').read())
            self.assertEqual(get('/api/engineer')['total'],26)
            self.assertEqual(len(get('/api/engineer')['energy']['segments']),20)
            req=urllib.request.Request(base+'/api/mode',data=b'{"mode":"F1 25"}',headers={'Content-Type':'application/json'})
            self.assertTrue(json.load(urllib.request.urlopen(req))['ok']);self.assertEqual(server.load_settings(config),('F1 25',''))
            b=bytearray(1323);struct.pack_into('<H',b,0,222)
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
                s.sendto(f1_packet(6,b),('127.0.0.1',f1_port))
            time.sleep(.2);self.assertEqual(get('/api/status')['state']['speed'],222)
        finally: p.terminate();p.wait(timeout=3)
if __name__=='__main__': unittest.main()
