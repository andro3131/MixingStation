#!/usr/bin/env python3
"""
Generator scene za WING rack: HAMO & TRIBUTE 2 LOVE SHOW.
Vhod:  Adi-Smolar-.msz  (kot template + vir za vokal/bas/kit/kick stripe)
Izhod: HAMO-Tribute-2-Love-Show.msz
"""

import json
import copy
import zipfile
import time
import os

SRC = '/workspaces/MixingStation/Adi-Smolar-.msz'
OUT = '/workspaces/MixingStation/HAMO-Tribute-2-Love-FINAL.msz'
TMP = '/tmp/hamo_build'

# Wing color palette (per existing scene): 0=white, 1=red, 3=orange,
# 4=yellow, 5=magenta/pink, 6=green, 8=gray, 11=blue
COL_DRUMS_KICK = 1
COL_DRUMS_REST = 3
COL_OH = 4
COL_BASS = 1
COL_GUITAR = 6
COL_KEYS = 11
COL_VOCAL = 5
COL_AMB = 8
COL_SPARE = 0

# Send tap codes used in source scene:
#   .tap=4  -> pre-EQ      (monitor sends in old scene)
#   .tap=5  -> post-EQ pre-fader  (FX sends in old scene)
TAP_MON = 4
TAP_FX = 5

# Channel definition list (DSP CH 1..24 -> ch[0..23], all type=0)
# fields:
#   name, color, template (which old strip to copy), starter (override?),
#   gain (preamp), p48 (phantom), hpf (Hz or None), pan (-100..100),
#   own_iem (which MON bus index 0..4 this player's own IEM is on, for -10 boost)
CHANNELS = [
    # CH1 Kick -> kopija starega "Kick" (ch[10]), gate vklopljen
    {'name': 'Kick',           'color': COL_DRUMS_KICK,'tpl': 'kick',  'gain': 25.0, 'p48': False, 'hpf': 44.0,  'pan': 0,    'own_iem': None,
     'gate': {'thr':-30,'range':30,'on':True}},
    # CH2 Snare T - starter
    {'name': 'Snare T',        'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 30.0, 'p48': False, 'hpf': 80.0,  'pan': 0,    'own_iem': None,
     'eq': [(2,200,1.0,0),(5,400,1.5,-5.5),(0,1500,1.0,0),(0,3000,1.0,0),(3,5000,1.5,0),(5,12000,1.0,0)],
     'dyn': {'thr':-18,'ratio':4.0,'attack':5,'release':80,'on':True},
     'gate': {'thr':-35,'range':40,'on':True}},
    # CH3 Snare B - starter, faza inv (dynamic mic, more gain than top)
    {'name': 'Snare B',        'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 24.0, 'p48': False, 'hpf': 150.0, 'pan': 0,    'own_iem': None, 'inv': True,
     'eq': [(0,200,1.0,0),(5,400,1.2,-3.5),(0,1500,1.0,0),(0,3000,1.0,0),(3,4000,1.5,2.5),(5,12000,1.0,0)],
     'dyn': {'thr':-20,'ratio':4.0,'attack':5,'release':80,'on':True},
     'gate': {'thr':-40,'range':35,'on':True}},
    # CH4 HH (condenser, less gain)
    {'name': 'HH',             'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 15.0, 'p48': True,  'hpf': 200.0, 'pan': 0,    'own_iem': None,
     'eq': [(0,250,1.0,0),(5,600,1.2,-3.0),(0,2000,1.0,0),(0,5000,1.0,0),(3,8000,1.0,2.0),(5,12000,1.0,1.0)],
     'dyn': {'thr':-10,'ratio':2.0,'attack':10,'release':80,'on':False},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH5 Tom 1 (highest rack)
    {'name': 'Tom 1',          'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 28.0, 'p48': False, 'hpf': 70.0,  'pan': -30,  'own_iem': None,
     'eq': [(2,130,1.0,2.0),(5,400,1.2,-4.0),(0,1500,1.0,0),(0,3000,1.0,0),(3,4500,1.2,2.0),(5,12000,1.0,0)],
     'dyn': {'thr':-18,'ratio':3.0,'attack':10,'release':100,'on':True},
     'gate': {'thr':-35,'range':40,'on':True}},
    # CH6 Tom 2
    {'name': 'Tom 2',          'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 28.0, 'p48': False, 'hpf': 60.0,  'pan': -10,  'own_iem': None,
     'eq': [(2,110,1.0,2.0),(5,400,1.2,-4.0),(0,1500,1.0,0),(0,3000,1.0,0),(3,4000,1.2,2.0),(5,12000,1.0,0)],
     'dyn': {'thr':-18,'ratio':3.0,'attack':10,'release':100,'on':True},
     'gate': {'thr':-35,'range':40,'on':True}},
    # CH7 Tom 3
    {'name': 'Tom 3',          'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 28.0, 'p48': False, 'hpf': 55.0,  'pan': 10,   'own_iem': None,
     'eq': [(2,95,1.0,2.0),(5,350,1.2,-4.0),(0,1500,1.0,0),(0,3000,1.0,0),(3,3500,1.2,2.0),(5,12000,1.0,0)],
     'dyn': {'thr':-18,'ratio':3.0,'attack':10,'release':100,'on':True},
     'gate': {'thr':-35,'range':40,'on':True}},
    # CH8 Tom 4 (floor)
    {'name': 'Tom 4',          'color': COL_DRUMS_REST,'tpl': 'gen',   'gain': 28.0, 'p48': False, 'hpf': 45.0,  'pan': 30,   'own_iem': None,
     'eq': [(2,75,1.0,2.5),(5,300,1.2,-4.0),(0,1500,1.0,0),(0,3000,1.0,0),(3,3000,1.2,2.0),(5,12000,1.0,0)],
     'dyn': {'thr':-18,'ratio':3.0,'attack':10,'release':100,'on':True},
     'gate': {'thr':-35,'range':40,'on':True}},
    # CH9 OH stereo - L leg of stereo pair (controls 9+10 via Wing channel link).
    {'name': 'OH stereo',      'color': COL_OH,        'tpl': 'gen',   'gain': 15.0, 'p48': True,  'hpf': 200.0, 'pan': 0, 'own_iem': None,
     'eq': [(0,150,1.0,0),(5,400,1.0,-2.0),(0,1500,1.0,0),(0,3000,1.0,0),(0,8000,1.0,0),(5,10000,1.0,2.0)],
     'dyn': {'thr':-10,'ratio':2.0,'attack':10,'release':80,'on':False},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH10 OH R - inactive R leg of stereo pair (CH9 controls). Mute + fader down + pan 0.
    {'name': 'OH R',           'color': COL_OH,        'tpl': 'gen',   'gain': 15.0, 'p48': True,  'hpf': 200.0, 'pan': 0,  'own_iem': None, 'stereo_r': True,
     'eq': [(0,150,1.0,0),(5,400,1.0,-2.0),(0,1500,1.0,0),(0,3000,1.0,0),(0,8000,1.0,0),(5,10000,1.0,2.0)],
     'dyn': {'thr':-10,'ratio':2.0,'attack':10,'release':80,'on':False},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH11 Bas DI -> kopija starega "Bas"
    {'name': 'Bas DI',         'color': COL_BASS,      'tpl': 'bas',   'gain': 20.0, 'p48': False, 'hpf': None,  'pan': 0,    'own_iem': 2},  # MON 3 = Hipi
    # CH12 Kitara Dekleva -> kopija starega "2 kitara"
    {'name': 'Kit Dekleva',    'color': COL_GUITAR,    'tpl': 'kit',   'gain': 27.5, 'p48': True,  'hpf': 112.0, 'pan': 0,    'own_iem': 1},  # MON 2
    # CH13 Kitara Hamo -> kopija starega "2 kitara"
    {'name': 'Kit Hamo',       'color': COL_GUITAR,    'tpl': 'kit',   'gain': 27.5, 'p48': True,  'hpf': 112.0, 'pan': 0,    'own_iem': 0},  # MON 1
    # CH14 spare
    {'name': '(spare)',        'color': COL_SPARE,     'tpl': 'gen',   'gain': 0.0,  'p48': False, 'hpf': 100.0, 'pan': 0,    'own_iem': None, 'mute': True,
     'eq': [(0,200,1.0,0),(0,500,1.0,0),(0,1500,1.0,0),(0,3000,1.0,0),(0,5000,1.0,0),(0,10000,1.0,0)],
     'dyn': {'thr':-10,'ratio':2.0,'attack':10,'release':80,'on':False},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH15 Hammond stereo - L leg of stereo pair (controls 15+16).
    {'name': 'Hammond st',     'color': COL_KEYS,      'tpl': 'gen',   'gain': 20.0, 'p48': False, 'hpf': 80.0,  'pan': 0,  'own_iem': 3,  # MON 4 = Duki
     'eq': [(0,150,1.0,0),(5,300,1.0,-1.5),(0,1000,1.0,0),(0,2500,1.0,0),(3,4000,1.0,1.5),(5,10000,1.0,1.0)],
     'dyn': {'thr':-15,'ratio':2.5,'attack':20,'release':120,'on':True},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH16 Hammond R - inactive R leg of stereo pair (CH15 controls).
    {'name': 'Hammond R',      'color': COL_KEYS,      'tpl': 'gen',   'gain': 20.0, 'p48': False, 'hpf': 80.0,  'pan': 0,   'own_iem': 3, 'stereo_r': True,
     'eq': [(0,150,1.0,0),(5,300,1.0,-1.5),(0,1000,1.0,0),(0,2500,1.0,0),(3,4000,1.0,1.5),(5,10000,1.0,1.0)],
     'dyn': {'thr':-15,'ratio':2.5,'attack':20,'release':120,'on':True},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH17 Vokal Hipi (Bas) -> kopija starega "vokal"
    {'name': 'Vox Hipi',       'color': COL_VOCAL,     'tpl': 'vok',   'gain': 32.5, 'p48': False, 'hpf': 96.0,  'pan': 0,    'own_iem': 2},  # MON 3
    # CH18 Vokal Dekleva -> kopija starega "vokal"
    {'name': 'Vox Dekleva',    'color': COL_VOCAL,     'tpl': 'vok',   'gain': 32.5, 'p48': False, 'hpf': 96.0,  'pan': 0,    'own_iem': 1},  # MON 2
    # CH19 Vokal Hamo -> kopija starega "vokal"
    {'name': 'Vox Hamo',       'color': COL_VOCAL,     'tpl': 'vok',   'gain': 32.5, 'p48': False, 'hpf': 96.0,  'pan': 0,    'own_iem': 0},  # MON 1
    # CH20 Vokal Duki -> kopija starega "vokal"
    {'name': 'Vox Duki',       'color': COL_VOCAL,     'tpl': 'vok',   'gain': 32.5, 'p48': False, 'hpf': 96.0,  'pan': 0,    'own_iem': 3},  # MON 4
    # CH21 Rhodes stereo - L leg of stereo pair (controls 21+22).
    {'name': 'Rhodes st',      'color': COL_KEYS,      'tpl': 'gen',   'gain': 18.0, 'p48': False, 'hpf': 80.0,  'pan': 0,  'own_iem': 3,
     'eq': [(0,150,1.0,0),(5,400,1.0,-1.5),(0,1000,1.0,0),(0,2500,1.0,0),(3,3500,1.0,1.5),(5,10000,1.0,1.0)],
     'dyn': {'thr':-15,'ratio':2.5,'attack':20,'release':120,'on':True},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH22 Rhodes R - inactive R leg of stereo pair (CH21 controls).
    {'name': 'Rhodes R',       'color': COL_KEYS,      'tpl': 'gen',   'gain': 18.0, 'p48': False, 'hpf': 80.0,  'pan': 0,   'own_iem': 3, 'stereo_r': True,
     'eq': [(0,150,1.0,0),(5,400,1.0,-1.5),(0,1000,1.0,0),(0,2500,1.0,0),(3,3500,1.0,1.5),(5,10000,1.0,1.0)],
     'dyn': {'thr':-15,'ratio':2.5,'attack':20,'release':120,'on':True},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH23 AMB stereo - L leg of stereo pair (controls 23+24), publika v IEM, ne v main.
    {'name': 'AMB stereo',     'color': COL_AMB,       'tpl': 'gen',   'gain': 17.0, 'p48': True,  'hpf': 100.0, 'pan': 0, 'own_iem': None, 'is_amb': True,
     'eq': [(0,200,1.0,0),(5,300,1.0,-3.0),(0,1500,1.0,0),(0,3000,1.0,0),(0,5000,1.0,0),(5,10000,1.0,2.0)],
     'dyn': {'thr':-15,'ratio':2.0,'attack':30,'release':150,'on':True},
     'gate': {'thr':-50,'range':30,'on':False}},
    # CH24 AMB R - inactive R leg of stereo pair (CH23 controls).
    {'name': 'AMB R',          'color': COL_AMB,       'tpl': 'gen',   'gain': 17.0, 'p48': True,  'hpf': 100.0, 'pan': 0,  'own_iem': None, 'is_amb': True, 'stereo_r': True,
     'eq': [(0,200,1.0,0),(5,300,1.0,-3.0),(0,1500,1.0,0),(0,3000,1.0,0),(0,5000,1.0,0),(5,10000,1.0,2.0)],
     'dyn': {'thr':-15,'ratio':2.0,'attack':30,'release':150,'on':True},
     'gate': {'thr':-50,'range':30,'on':False}},
]

assert len(CHANNELS) == 24, f"Expected 24 channels, got {len(CHANNELS)}"

# Bus renames (offset 0..4 = MON, offset 5 = SUB stays, offset 12-15 = FX)
COL_MON = 6  # yellow for all 5 IEM monitor mixes (palette: 4=green, 6=yellow)
BUS_NAMES = {
    0:  ('1 MON Hamo',    COL_MON),
    1:  ('2 MON Dekleva', COL_MON),
    2:  ('3 MON Hipi',    COL_MON),
    3:  ('4 MON Duki',    COL_MON),
    4:  ('5 MON Buco',    COL_MON),
    5:  ('SUB',           COL_DRUMS_KICK),
    12: ('Hall',          11),
    13: ('Hall MON',      11),
    14: ('Delay',         11),
    15: ('Plate',         11),
}

# Channels to mute by default (loaded scene = output silent until manually unmuted)
MUTE_BUS_OFFSETS = [0,1,2,3,4,5, 12,13,14,15]  # MON 1-5, SUB, Hall, HallMON, Delay, Plate
MUTE_MAIN_OFFSETS = [0]  # Main 1 (the only one in use)
MUTE_MATRIX_OFFSETS = [0]  # Matrix 1 = frontfill

# Mute groups (8 available, names 12 char max per Wing UI):
#   MGRP 1 = Vokal (all 4 vocals)
#   MGRP 2 = Drums (kick..OH)
#   MGRP 3 = Inst. (bass + guitars + keys)
#   MGRP 4 = AMB
#   MGRP 5 = FX (Bus 13-16 returns)
MGRP_NAMES = ['Vokal', 'Drums', 'Inst.', 'AMB', 'FX', '', '', '']
# input channel index (0..23) -> set of MGRP indices (0..7) the channel belongs to
MGRP_FOR_INPUT = {
    # Drums CH1-10 -> MGRP 2 (idx 1)
    **{i: {1} for i in range(0, 10)},
    # Bas, Kitare, Hammond, Rhodes -> MGRP 3 (idx 2)
    **{i: {2} for i in [10, 11, 12, 14, 15, 20, 21]},
    # Vokali CH17-20 -> MGRP 1 (idx 0)
    **{i: {0} for i in range(16, 20)},
    # AMB CH23-24 -> MGRP 4 (idx 3)
    **{i: {3} for i in [22, 23]},
    # CH14 spare -> nothing
}
# bus offset (0..15) -> set of MGRP indices for output channels
MGRP_FOR_BUS = {
    12: {4}, 13: {4}, 14: {4}, 15: {4},  # Hall, Hall MON, Delay, Plate -> MGRP 5 (idx 4)
}

# DCA groups (16 available, but we use 8):
#   DCA 1 = Lead Vox (Hamo)
#   DCA 2 = Back Vox (Hipi, Dekleva, Duki)
#   DCA 3 = Drums
#   DCA 4 = Bas
#   DCA 5 = Kitare
#   DCA 6 = Klav.
#   DCA 7 = AMB
#   DCA 8 = FX (Bus 13-16)
DCA_NAMES = ['Lead Vox', 'Back Vox', 'Drums', 'Bas', 'Kitare', 'Klav.', 'AMB', 'FX',
             '', '', '', '', '', '', '', '']
# DCA color hints
DCA_COLORS = [COL_VOCAL, COL_VOCAL, COL_DRUMS_REST, COL_BASS, COL_GUITAR, COL_KEYS, COL_AMB, 11]
DCA_FOR_INPUT = {
    # Lead Vox -> DCA 1 (idx 0): Hamo CH19 only
    18: {0},
    # Back Vox -> DCA 2 (idx 1): Hipi CH17, Dekleva CH18, Duki CH20
    16: {1}, 17: {1}, 19: {1},
    # Drums -> DCA 3 (idx 2): CH1-10
    **{i: {2} for i in range(0, 10)},
    # Bas -> DCA 4 (idx 3): CH11
    10: {3},
    # Kitare -> DCA 5 (idx 4): CH12, 13
    11: {4}, 12: {4},
    # Klaviature -> DCA 6 (idx 5): CH15-16 Hammond + CH21-22 Rhodes
    14: {5}, 15: {5}, 20: {5}, 21: {5},
    # AMB -> DCA 7 (idx 6): CH23-24
    22: {6}, 23: {6},
}
DCA_FOR_BUS = {
    12: {7}, 13: {7}, 14: {7}, 15: {7},  # Hall returns -> DCA 8 (idx 7)
}

def load_src():
    with zipfile.ZipFile(SRC) as z:
        meta = json.loads(z.read('preset_meta_info.json') or b'{}') if 'preset_meta_info.json' in z.namelist() else {}
        # find scene json
        scene_name = [n for n in z.namelist() if n.startswith('scene-')][0]
        scene = json.loads(z.read(scene_name))
    return scene, scene_name

def find_template_indexes(scene):
    """Return ch[] indexes for vokal, 2 kitara, Govor, Bas, Kick in source."""
    tpls = {}
    for i, ch in enumerate(scene['ch']):
        if ch['ref']['type'] != 0:
            continue
        nm = ch['data'].get('name', {}).get('generic', {}).get('name', '')
        if nm == 'vokal':   tpls['vok'] = i
        if nm == '2 kitara':tpls['kit'] = i
        if nm == 'Bas':     tpls['bas'] = i
        if nm == 'Kick':    tpls['kick'] = i
        if nm == 'Govor':   tpls['gov'] = i
    return tpls

def fresh_input_data(template_data):
    """Deep copy a template channel's data block (input channel, type 0)."""
    return copy.deepcopy(template_data)

def apply_eq(data, eq_list):
    """eq_list = [(type,freq,q,gain)] * 6 bands."""
    g = data['eq']['generic']
    for i, (typ, frq, q, gn) in enumerate(eq_list):
        # write into bands.{i}.{prop} keys
        g[f'bands.{i}.freq'] = float(frq)
        g[f'bands.{i}.q'] = float(q)
        g[f'bands.{i}.gain'] = float(gn)
        if f'bands.{i}.type' in g:
            g[f'bands.{i}.type'] = int(typ)
    # also update the bands list if present (just set filterTypes)
    if 'bands' in g and isinstance(g['bands'], list):
        for i, (typ, _, _, _) in enumerate(eq_list):
            if i < len(g['bands']):
                if isinstance(g['bands'][i], dict):
                    g['bands'][i]['filterType'] = int(typ)
    g['on'] = True

def apply_dyn(data, dyn):
    g = data['dyn']['generic']
    g['thr'] = float(dyn['thr'])
    g['ratio'] = float(dyn['ratio'])
    g['attack'] = float(dyn['attack'])
    g['release'] = float(dyn['release'])
    g['on'] = bool(dyn['on'])
    g['autoTime'] = False
    # Wing has TWO on-flags per processor; both must match.
    if 'mixer' in data['dyn']:
        data['dyn']['mixer']['on'] = bool(dyn['on'])

def apply_gate(data, gate):
    g = data['gate']['generic']
    g['thr'] = float(gate['thr'])
    g['range'] = float(gate['range'])
    g['on'] = bool(gate['on'])
    if 'mixer' in data['gate']:
        data['gate']['mixer']['on'] = bool(gate['on'])

def apply_hpf(data, hpf):
    pf = data['eq']['preampFilters']
    if hpf is None:
        pf['0.on'] = False
    else:
        pf['0.on'] = True
        pf['0.freq'] = float(hpf)

def apply_name(data, name, color):
    n = data['name']['generic']
    n['name'] = name
    n['color'] = int(color)
    n['icon'] = 0

def apply_headamp(data, gain, p48):
    h = data['headamp']
    h['gain'] = float(gain)
    h['+48v'] = bool(p48)

def apply_phase_inv(data, inv):
    cfg = data['cfg']['generic']
    cfg['preamp.inv'] = bool(inv)

def apply_input_source(data, local_input_num):
    """Set per-channel primary input source to grp=1 (Local), targeting physical
    Local input number `local_input_num` (1-based: 1..24).

    Wing's cfg.in.0.sink.0.src is **1-indexed** for Local inputs: src=1 → Local 1,
    src=N → Local N. Verified empirically: setting src=0 (a 0-index attempt for
    Local 1) resulted in MS showing both src=0 and src=1 channels on the same
    Local input 1 — proving src=N → Local N with src=0 being a fallback/legacy."""
    r = data['routing']['mixer']
    r['cfg.in.0.sink.0.grp'] = 1
    r['cfg.in.0.sink.0.src'] = int(local_input_num)
    r['cfg.srcSel'] = 0  # primary source active
    # leave alt source (cfg.in.1) untouched for future virtual-soundcheck use

def apply_input_off(data):
    """Disable per-channel input source (for unused/spare channels)."""
    r = data['routing']['mixer']
    r['cfg.in.0.sink.0.grp'] = 0
    r['cfg.in.0.sink.0.src'] = 0
    r['cfg.srcSel'] = 0

def update_physical_input(scene, local_idx, name, color, gain, p48, stereo_pair_l=False):
    """Update routing.local.{idx}.* in inputRouting.mixer to match new channel.
    These properties live at the physical preamp level and show up as the source
    label above each channel in MS, plus drive +48V/gain on the actual hardware
    preamp.

    `stereo_pair_l`: if True, marks this Local input as the L leg of a stereo
    pair (e.g. Local 9 for OH L means Local 9+10 are a stereo pair).
    Implemented via `routing.local.{idx}.source.mode = 1`."""
    ir = scene['console']['inputRouting']['mixer']
    prefix = f'routing.local.{local_idx}.'
    if prefix + 'source.name' in ir:
        ir[prefix + 'source.name'] = name
    if prefix + 'source.color' in ir:
        ir[prefix + 'source.color'] = int(color)
    if prefix + 'source.icon' in ir:
        ir[prefix + 'source.icon'] = 0
    if prefix + 'source.mute' in ir:
        ir[prefix + 'source.mute'] = False
    if prefix + 'source.inv' in ir:
        ir[prefix + 'source.inv'] = False
    if prefix + 'source.mode' in ir:
        ir[prefix + 'source.mode'] = 1 if stereo_pair_l else 0
    if prefix + 'gain' in ir:
        ir[prefix + 'gain'] = float(gain)
    if prefix + '+48v' in ir:
        ir[prefix + '+48v'] = bool(p48)

def clear_physical_input(scene, local_idx):
    """Blank out physical input metadata (for unused inputs)."""
    update_physical_input(scene, local_idx, name='', color=0, gain=0.0, p48=False)

def apply_iem_monitor_eq(bus_data):
    """Basic IEM monitor EQ starter: low cut @ 70 Hz (via band 0 LowShelf),
    -3 dB @ 280 Hz mud cut (band 1 parametric), all other 6 bands flat.
    Bus EQ on Wing has 8 bands (vs 6 on input channels). Rebuild full bands list
    + per-band {freq,gain,q,type} keys so all 5 monitors look identical."""
    # Disable preamp HPF (bus channels don't have a real one — empty bands{})
    pf = bus_data['eq']['preampFilters']
    pf['0.on'] = False

    g = bus_data['eq']['generic']
    g['on'] = True
    g['processingType'] = 1
    # Wing has TWO "on" flags for EQ: eq.generic.on (saved state) AND
    # eq.mixer.on (actual processing engaged). Both must be True for EQ to apply.
    if 'mixer' in bus_data['eq']:
        bus_data['eq']['mixer']['on'] = True

    # Per-band setup: (idx, type, freq, gain, q)
    # type 3 = LowShelf (used for low cut), type 0 = Parametric, type 5 = HiShelf
    bands_setup = [
        (0, 3, 70.0,    -12.0, 1.0),   # low cut: LowShelf -12 dB @ 70 Hz
        (1, 0, 280.0,   -3.0,  1.2),   # mud cut: parametric -3 dB @ 280 Hz
        (2, 0, 500.0,    0.0,  1.0),   # flat reservers below
        (3, 0, 1000.0,   0.0,  1.0),
        (4, 0, 2000.0,   0.0,  1.0),
        (5, 0, 4000.0,   0.0,  1.0),
        (6, 0, 8000.0,   0.0,  1.0),
        (7, 5, 12000.0,  0.0,  1.0),   # HiShelf flat
    ]
    for idx, typ, frq, gn, q in bands_setup:
        g[f'bands.{idx}.type'] = typ
        g[f'bands.{idx}.freq'] = float(frq)
        g[f'bands.{idx}.gain'] = float(gn)
        g[f'bands.{idx}.q'] = float(q)

    # Rebuild bands list with proper filterType entries
    bands_list = [{}] * 8
    bands_list[0] = {'filterType': 3}
    bands_list[7] = {'filterType': 5}
    g['bands'] = bands_list

def set_bus_main_lvl(bus_data, lvl_db):
    """Set the bus master fader level."""
    bus_data['main']['generic']['mix.lvl'] = float(lvl_db)

def mute_channel(ch_data):
    """Mute a channel/bus/main/matrix by setting rawOn=False."""
    ch_data['main']['generic']['mix.rawOn'] = False

def apply_mgrp_dca(ch_data, mgrps, dcas):
    """Set mute group and DCA group membership flags."""
    cfg = ch_data['cfg']['generic']
    # mute groups 0..7
    for i in range(8):
        cfg[f'grp.mute.{i}'] = bool(i in mgrps)
    # DCAs 0..15 (Wing has 16)
    for i in range(16):
        cfg[f'grp.dca.{i}'] = bool(i in dcas)

def apply_main(data, pan, fader_db=-6.0, on=True, route_to_main=True):
    """Configure channel main mix.

    `on`: mute state (rawOn). False = muted.
    `route_to_main`: whether channel sends to Main 1 at all. False = removes the
    routing entirely (e.g. AMB channels that only feed IEMs)."""
    m = data['main']['generic']
    m['mix.rawOn'] = bool(on)
    m['mix.lvl'] = float(fader_db)
    m['mix.pan'] = float(pan)
    m['mix.width'] = 100.0
    m['mix.w'] = 100.0
    # mainSends.0 = send to Main 1 (the PA bus). Separate from rawOn mute.
    m['mix.mainSends.0.on'] = bool(route_to_main)
    m['mix.mainSends.0.lvl'] = 0.0
    m['mix.mainSends.0.tap'] = 5
    # Other mains off
    for i in (1,2,3):
        if f'mix.mainSends.{i}.on' in m:
            m[f'mix.mainSends.{i}.on'] = False

def set_send(sends_dict, bus_idx, on, lvl, tap, pan=None):
    """sends to bus 1..16 -> mix.sends.4_{bus_idx 0..15}.*"""
    sends_dict[f'mix.sends.4_{bus_idx}.on'] = bool(on)
    sends_dict[f'mix.sends.4_{bus_idx}.lvl'] = float(lvl)
    sends_dict[f'mix.sends.4_{bus_idx}.tap'] = int(tap)
    if pan is not None and f'mix.sends.4_{bus_idx}.pan' in sends_dict:
        sends_dict[f'mix.sends.4_{bus_idx}.pan'] = float(pan)
    elif pan is not None:
        sends_dict[f'mix.sends.4_{bus_idx}.pan'] = float(pan)

def apply_sends(data, ch_spec):
    """Apply IEM + SUB + FX sends per the strategy."""
    sends = data['sends']['generic']

    # --- Special case: AMB (audience mics) ---
    # Only into IEMs, NEVER on Main / SUB / FX. Louder than other sends so
    # band hears the crowd clearly.
    if ch_spec.get('is_amb'):
        for bus_idx in range(5):
            set_send(sends, bus_idx, on=True, lvl=-15.0, tap=TAP_MON,
                     pan=ch_spec.get('pan', 0))
        # Bus 6..15 OFF
        for bus_idx in range(5, 16):
            pan_arg = 0 if f'mix.sends.4_{bus_idx}.pan' in sends else None
            set_send(sends, bus_idx, on=False, lvl=-90.0, tap=TAP_MON, pan=pan_arg)
        # Matrix sends OFF
        for mtx_idx in range(8):
            if f'mix.sends.7_{mtx_idx}.on' in sends:
                sends[f'mix.sends.7_{mtx_idx}.on'] = False
                sends[f'mix.sends.7_{mtx_idx}.lvl'] = -90.0
                sends[f'mix.sends.7_{mtx_idx}.tap'] = TAP_MON
        return

    # --- IEM busses 1..5 (idx 0..4) ---
    # default: ON at -20, pan=0; own player's IEM -> -10
    for bus_idx in range(5):
        lvl = -20.0
        if ch_spec.get('own_iem') == bus_idx:
            lvl = -10.0
        # special: drummer (Buco) IEM = bus 4 (MON 5)
        # CH1 Kick, CH2 Snare T, CH11 Bas DI -> -10 for drummer IEM
        set_send(sends, bus_idx, on=True, lvl=lvl, tap=TAP_MON, pan=ch_spec.get('pan', 0))

    # Drummer (MON 5 = bus idx 4) special boosts:
    # Kick (CH1 -> chans index 0), Snare T (CH2 -> idx 1), Bas DI (CH11 -> idx 10) at -10
    # We apply this from generate_channels() because it depends on which channel.

    # --- Bus 6 SUB (idx 5) ---
    sub_on = ch_spec.get('name','') in ('Kick', 'Bas DI')
    set_send(sends, 5, on=sub_on, lvl=-5.0 if sub_on else -90.0, tap=TAP_MON)

    # --- Bus 7..12 (idx 6..11) -> OFF ---
    for bus_idx in range(6, 12):
        set_send(sends, bus_idx, on=False, lvl=-90.0, tap=TAP_MON,
                 pan=0 if f'mix.sends.4_{bus_idx}.pan' in sends else None)

    # --- FX busses 13..16 (idx 12..15) ---
    name = ch_spec['name']
    is_vocal = name.startswith('Vox')
    is_snare_t = (name == 'Snare T')
    is_snare_b = (name == 'Snare B')

    # Bus 13 Hall (main FX1 VSS3)
    is_tom = name in ('Tom 1', 'Tom 2', 'Tom 3', 'Tom 4')
    is_oh = name in ('OH L', 'OH R')
    is_keys = name in ('Hammond L', 'Hammond R', 'Rhodes L', 'Rhodes R')
    if is_vocal:
        set_send(sends, 12, on=True, lvl=-15.0, tap=TAP_FX, pan=0)
    elif is_snare_t:
        set_send(sends, 12, on=True, lvl=-18.0, tap=TAP_FX, pan=0)
    elif is_snare_b:
        set_send(sends, 12, on=True, lvl=-22.0, tap=TAP_FX, pan=0)
    elif is_tom:
        set_send(sends, 12, on=True, lvl=-20.0, tap=TAP_FX, pan=0)
    elif is_oh:
        set_send(sends, 12, on=True, lvl=-25.0, tap=TAP_FX, pan=0)
    elif is_keys:
        set_send(sends, 12, on=True, lvl=-18.0, tap=TAP_FX, pan=0)
    else:
        set_send(sends, 12, on=False, lvl=-90.0, tap=TAP_FX, pan=0)

    # Bus 14 Hall MON (FX2 VSS3 -> samo v IEM-e)
    if is_vocal:
        set_send(sends, 13, on=True, lvl=-15.0, tap=TAP_FX, pan=0)
    else:
        set_send(sends, 13, on=False, lvl=-90.0, tap=TAP_FX, pan=0)

    # Bus 15 Delay (FX3)
    if is_vocal:
        set_send(sends, 14, on=True, lvl=-90.0, tap=TAP_FX, pan=0)  # visible but silent
    else:
        set_send(sends, 14, on=False, lvl=-90.0, tap=TAP_FX, pan=0)

    # Bus 16 Plate (FX4 Blue Plate, for snare)
    if is_snare_t:
        set_send(sends, 15, on=True, lvl=-12.0, tap=TAP_FX, pan=0)
    elif is_snare_b:
        set_send(sends, 15, on=True, lvl=-18.0, tap=TAP_FX, pan=0)
    else:
        set_send(sends, 15, on=False, lvl=-90.0, tap=TAP_FX, pan=0)

    # Matrix sends 7_0..7_7 -> all OFF (matrix is fed from Main 1)
    for mtx_idx in range(8):
        if f'mix.sends.7_{mtx_idx}.on' in sends:
            sends[f'mix.sends.7_{mtx_idx}.on'] = False
            sends[f'mix.sends.7_{mtx_idx}.lvl'] = -90.0
            sends[f'mix.sends.7_{mtx_idx}.tap'] = TAP_MON

def drummer_iem_boost(data, ch_spec):
    """Bobnar MON 5 = bus idx 4: Kick + Snare T + Bas DI -> -10, rest -20."""
    name = ch_spec['name']
    if name in ('Kick', 'Snare T', 'Bas DI'):
        sends = data['sends']['generic']
        sends['mix.sends.4_4.lvl'] = -10.0

def clear_extra_input(data):
    """For unused input channels 25..40, clear name and color."""
    apply_name(data, '', 0)
    # mute it
    cfg = data['cfg']['generic']
    # ensure not in any mute group
    # leave fader at -inf
    m = data['main']['generic']
    m['mix.rawOn'] = False
    m['mix.lvl'] = -90.0

def main():
    scene, scene_name = load_src()
    tpls = find_template_indexes(scene)
    print(f"Templates found: {tpls}")
    assert all(k in tpls for k in ('vok','kit','bas','kick')), \
        f"Missing required template channels: {tpls}"

    # CACHE templates BEFORE writing — otherwise we overwrite ch[0..10]
    # and later channels would read corrupted templates.
    tpl_data = {
        'vok':  copy.deepcopy(scene['ch'][tpls['vok']]['data']),
        'kit':  copy.deepcopy(scene['ch'][tpls['kit']]['data']),
        'bas':  copy.deepcopy(scene['ch'][tpls['bas']]['data']),
        'kick': copy.deepcopy(scene['ch'][tpls['kick']]['data']),
    }

    # Build new ch[] for inputs 0..23 (DSP CH 1..24)
    for i, spec in enumerate(CHANNELS):
        tpl_key = spec.get('tpl', 'gen')
        if tpl_key in tpl_data:
            new_data = copy.deepcopy(tpl_data[tpl_key])
        else:
            # 'gen' = generic input, use cached Kick template (has all fields)
            new_data = copy.deepcopy(tpl_data['kick'])

        apply_name(new_data, spec['name'], spec['color'])
        apply_headamp(new_data, spec['gain'], spec['p48'])
        apply_hpf(new_data, spec['hpf'])
        if 'inv' in spec:
            apply_phase_inv(new_data, spec['inv'])
        else:
            apply_phase_inv(new_data, False)

        # If starter EQ/dyn/gate provided (i.e. tpl='gen' with overrides), apply them
        if 'eq' in spec:
            apply_eq(new_data, spec['eq'])
        if 'dyn' in spec:
            apply_dyn(new_data, spec['dyn'])
        if 'gate' in spec:
            apply_gate(new_data, spec['gate'])

        # Per-channel input source: sequential CH 1..24 -> Local 1..24.
        # Spare channel (CH14) still gets its source assigned, just muted via main.
        apply_input_source(new_data, i + 1)  # 1-based Local input number

        # Main level + pan. AMB is unmuted but has no Main routing (only IEMs).
        # stereo_r channels (CH10, 16, 22, 24) are inactive R legs of stereo pairs:
        # mute + fader down + pan center (already 0 in spec).
        is_amb = spec.get('is_amb', False)
        is_stereo_r = spec.get('stereo_r', False)
        if is_stereo_r:
            fader = -90.0
            on = False  # muted; R leg inactive
        elif spec.get('mute'):
            fader = -90.0
            on = False
        else:
            fader = -6.0
            on = True  # AMB L stays unmuted (rawOn=True), only main routing is off
        # AMB has no Main routing at all (mainSends.0.on=False); spare keeps default routing but is muted
        route_to_main = not is_amb
        apply_main(new_data, pan=spec['pan'], fader_db=fader, on=on, route_to_main=route_to_main)

        # Sends
        apply_sends(new_data, spec)
        drummer_iem_boost(new_data, spec)

        # Mute group + DCA membership for input channel i
        mgrps = MGRP_FOR_INPUT.get(i, set())
        dcas = DCA_FOR_INPUT.get(i, set())
        apply_mgrp_dca(new_data, mgrps, dcas)

        # Spare channel: OFF all sends (not just muted)
        if spec.get('mute'):
            s = new_data['sends']['generic']
            for bus_idx in range(16):
                if f'mix.sends.4_{bus_idx}.on' in s:
                    s[f'mix.sends.4_{bus_idx}.on'] = False
                    s[f'mix.sends.4_{bus_idx}.lvl'] = -90.0

        # Replace in scene
        scene['ch'][i]['data'] = new_data

    # Clear ch[24..39] (DSP CH 25..40)
    for i in range(24, 40):
        # Use cached kick template as base for unused (has all keys), then blank
        new_data = copy.deepcopy(tpl_data['kick'])
        clear_extra_input(new_data)
        apply_input_off(new_data)
        # Disable all sends
        sends = new_data['sends']['generic']
        for bus_idx in range(16):
            if f'mix.sends.4_{bus_idx}.on' in sends:
                sends[f'mix.sends.4_{bus_idx}.on'] = False
                sends[f'mix.sends.4_{bus_idx}.lvl'] = -90.0
        for mtx_idx in range(8):
            if f'mix.sends.7_{mtx_idx}.on' in sends:
                sends[f'mix.sends.7_{mtx_idx}.on'] = False
                sends[f'mix.sends.7_{mtx_idx}.lvl'] = -90.0
        # Reset headamp
        new_data['headamp']['gain'] = 0.0
        new_data['headamp']['+48v'] = False
        # Reset HPF
        new_data['eq']['preampFilters']['0.on'] = False
        scene['ch'][i]['data'] = new_data

    # Update physical input metadata (routing.local.X.*) to match new channels.
    # These names appear above each channel in MS, and gain/+48V here drives the
    # actual hardware preamp. Spare channel still gets its physical input defined.
    # Stereo pair L channels (OH L, Hammond L, Rhodes L, AMB L) get source.mode=1
    # which makes the next channel a paired R leg (Wing channel link).
    STEREO_L_INDICES = {8, 14, 20, 22}  # 0-indexed: CH9 OH L, CH15 Hammond L, CH21 Rhodes L, CH23 AMB L
    for i, spec in enumerate(CHANNELS):
        update_physical_input(scene, i,
                              name=spec['name'],
                              color=spec['color'],
                              gain=spec['gain'],
                              p48=spec['p48'],
                              stereo_pair_l=(i in STEREO_L_INDICES))
    # Clear physical inputs 24..47 (Wing exposes up to 24+ local slots logically)
    for i in range(24, 48):
        clear_physical_input(scene, i)

    # Rename busses ch[48..63] (type=4 offset 0..15) + apply mute + IEM EQ + groups
    for ch in scene['ch']:
        t = ch['ref']['type']
        off = ch['ref']['offset']
        if t == 4:  # bus
            if off in BUS_NAMES:
                name, color = BUS_NAMES[off]
                apply_name(ch['data'], name, color)
            # IEM monitor EQ + fader -10 dB for MON 1-5
            if 0 <= off <= 4:
                apply_iem_monitor_eq(ch['data'])
                set_bus_main_lvl(ch['data'], -10.0)
            # Mute MON 1-5, SUB, FX returns
            if off in MUTE_BUS_OFFSETS:
                mute_channel(ch['data'])
            # MGRP / DCA for FX return busses
            mgrps = MGRP_FOR_BUS.get(off, set())
            dcas = DCA_FOR_BUS.get(off, set())
            if mgrps or dcas:
                apply_mgrp_dca(ch['data'], mgrps, dcas)
        elif t == 6:  # main
            if off in MUTE_MAIN_OFFSETS:
                mute_channel(ch['data'])
            # Main 1 fader -> 0 dB
            if off == 0:
                ch['data']['main']['generic']['mix.lvl'] = 0.0
        elif t == 7:  # matrix
            if off in MUTE_MATRIX_OFFSETS:
                mute_channel(ch['data'])
        elif t == 8:  # DCA channels (ch[76..91])
            if off < len(DCA_NAMES) and DCA_NAMES[off]:
                apply_name(ch['data'], DCA_NAMES[off], DCA_COLORS[off] if off < len(DCA_COLORS) else 0)
                # All DCAs at 0 dB, not muted
                m = ch['data']['main']['generic']
                m['mix.rawOn'] = True
                m['mix.lvl'] = 0.0

    # Mute group names (in console.console.generic.mutegrp.X.name)
    cgen = scene['console']['console']['generic']
    for i, nm in enumerate(MGRP_NAMES):
        if f'mutegrp.{i}.name' in cgen:
            cgen[f'mutegrp.{i}.name'] = nm

    # ---- Update outputRouting: AES50A OUT 1 (idx 0) -> Bus 5 L (src=9, srcGrp=13)
    out = scene['console']['outputRouting']['mixer']
    out['outRouting.aesA.0.srcGrp'] = 13
    out['outRouting.aesA.0.src'] = 9
    # Mark AES50A 1..5 as off (they were Bus 8..12 in old scene, unused now)
    for i in range(1, 6):
        out[f'outRouting.aesA.{i}.srcGrp'] = 0
        out[f'outRouting.aesA.{i}.src'] = 1

    # ---- Update meta
    scene['meta']['name'] = 'HAMO Tribute 2 Love Show'
    scene['meta']['lastModified'] = int(time.time() * 1000)

    # ---- Write archive
    os.makedirs(TMP, exist_ok=True)
    scene_out = os.path.join(TMP, 'scene-HAMO-Tribute-2-Love-Show.json')
    with open(scene_out, 'w', encoding='utf-8') as f:
        json.dump(scene, f, ensure_ascii=False, separators=(',', ':'))

    meta_out = os.path.join(TMP, 'preset_meta_info.json')
    with open(meta_out, 'w') as f:
        f.write('')

    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(meta_out, 'preset_meta_info.json')
        z.write(scene_out, 'scene-HAMO-Tribute-2-Love-Show.json')

    print(f"Wrote: {OUT}")
    print(f"Size:  {os.path.getsize(OUT)} bytes")

if __name__ == '__main__':
    main()
