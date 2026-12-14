import os
import secrets
import hmac
import threading
import time
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)
rooms = {}
lock = threading.Lock()

PAGE = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Quiz Buzzers</title><style>
:root{font-family:system-ui,Arial;background:#101827;color:#f7fafc}*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:18px}.card{width:min(100%,640px);background:#1c2940;border:1px solid #364862;border-radius:20px;padding:26px;box-shadow:0 20px 60px #0005}h1{margin:0 0 8px;font-size:2rem}p{color:#cbd5e1;line-height:1.5}label{display:block;margin:16px 0 6px}input{width:100%;padding:13px;border-radius:10px;border:1px solid #64748b;background:#0f172a;color:white;font:inherit}button{font:inherit;font-weight:700;padding:14px 18px;border:0;border-radius:12px;cursor:pointer;background:#38bdf8;color:#082f49}button:disabled{opacity:.45;cursor:not-allowed}.row{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}.row>*{flex:1}.secondary{background:#334155;color:white}.danger{background:#f87171;color:#450a0a}.hidden{display:none!important}.code{font-size:2.5rem;font-weight:900;letter-spacing:.15em;color:#7dd3fc}.winner{background:#102f25;border:2px solid #34d399;border-radius:16px;padding:18px;text-align:center;font-size:2rem;font-weight:900;margin:18px 0;overflow-wrap:anywhere}.waiting{border-color:#64748b;background:#17243a;color:#cbd5e1}.buzz{width:100%;min-height:190px;font-size:3rem;border-radius:100px;background:#fb7185;color:#500724;box-shadow:0 10px 0 #be123c}.buzz:active:not(:disabled){transform:translateY(6px);box-shadow:0 4px 0 #be123c}.muted{font-size:.9rem}.status{min-height:1.5em;color:#fcd34d}.players{padding-left:20px;color:#cbd5e1}a{color:#7dd3fc}
</style></head><body><main class="card"><section id="start"><h1>⚡ Quiz Buzzers</h1><p>One person hosts. Everyone else joins on their phone. The first buzz locks in and appears on the host's screen.</p><label for="hostPassword">Host password (only when creating a room)</label><input id="hostPassword" type="password" autocomplete="off" placeholder="Enter host password"><label for="name">Your name</label><input id="name" maxlength="30" placeholder="e.g. Thomas" autocomplete="nickname"><label for="code">Room code (only if joining)</label><input id="code" maxlength="6" placeholder="e.g. ABC123" autocapitalize="characters"><div class="row"><button id="create">Create room (host)</button><button id="join" class="secondary">Join room</button></div></section><section id="game" class="hidden"><h1 id="title">Quiz Buzzers</h1><p id="instructions"></p><div id="roomCode" class="code"></div><p id="share" class="muted"></p><div id="winner" class="winner waiting" aria-live="polite">Waiting for a buzz...</div><button id="buzz" class="buzz hidden">BUZZ!</button><div id="hostButtons" class="row hidden"><button id="reset">Reset buzzers</button><button id="lock" class="secondary">Lock buzzers</button></div><h3>Players</h3><ul id="players" class="players"></ul><p class="muted">Host: reset between questions. Only the first buzz counts. Keep this tab open.</p></section><p id="message" class="status" role="status"></p></main><script>
const $=id=>document.getElementById(id);let room='',token='',playerId='',isHost=false,lastRound=-1;const params=new URLSearchParams(location.search);if(params.get('room'))$('code').value=params.get('room').toUpperCase();
async function api(path,data){let r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});let j=await r.json();if(!r.ok)throw Error(j.error||'Request failed');return j}
function error(e){$('message').textContent=e.message||String(e)}
function show(){ $('start').classList.add('hidden');$('game').classList.remove('hidden');$('hostButtons').classList.toggle('hidden',!isHost);$('buzz').classList.toggle('hidden',isHost);$('roomCode').textContent=room;$('title').textContent=isHost?'Host screen':'Player buzzer';$('instructions').textContent=isHost?'Share the room code or link with your friends.':'Tap BUZZ as soon as you know the answer.';if(isHost){const url=new URL(location.href);url.searchParams.set('room',room);$('share').textContent='Join link: '+url.href}else $('share').textContent='Room '+room;poll();setInterval(poll,700)}
$('create').addEventListener('click',async()=>{try{let j=await api('create',{password:$('hostPassword').value});room=j.room;token=j.token;isHost=true;show()}catch(e){error(e)}});
$('join').addEventListener('click',async()=>{try{const name=$('name').value.trim(),code=$('code').value.trim().toUpperCase();if(!name||!code)throw Error('Enter your name and room code.');let j=await api('join',{name,room:code});room=j.room;token=j.token;playerId=j.player_id;show()}catch(e){error(e)}});
$('buzz').addEventListener('click',async()=>{try{let j=await api('buzz',{room,token});if(!j.accepted)$('message').textContent='Too late, or buzzers are locked.';poll()}catch(e){error(e)}});
$('reset').addEventListener('click',async()=>{try{await api('reset',{room,token});poll()}catch(e){error(e)}});
$('lock').addEventListener('click',async()=>{try{await api('lock',{room,token});poll()}catch(e){error(e)}});
async function poll(){if(!room)return;try{let r=await fetch('/api/state/'+encodeURIComponent(room));let j=await r.json();if(!r.ok)throw Error(j.error||'Room unavailable');let won=j.winner!==null;$('winner').textContent=won?'🏆 '+j.winner+' buzzed first!':j.open?'Waiting for a buzz...':'Buzzers locked';$('winner').classList.toggle('waiting',!won);$('buzz').disabled = won || !j.open ||
    (j.players.find(p => p.id === playerId)?.locked ?? false);$('lock').textContent=j.open?'Lock buzzers':'Unlock buzzers';$('players').replaceChildren(...j.players.map(p => {
    let li = document.createElement('li');

    li.textContent = p.name + (p.locked ? ' (Locked)' : '');

    if (isHost) {
        let btn = document.createElement('button');

        btn.textContent = p.locked ? 'Unlock' : 'Lock';

        btn.style.marginLeft = '10px';

        btn.addEventListener('click', async () => {
            try {
                await api('player-lock', {
                    room,
                    token,
                    player_id: p.id,
                    locked: !p.locked
                });

                poll();
            } catch (e) {
                error(e);
            }
        });

        li.appendChild(btn);
    }

    return li;
}));
if(j.round!==lastRound){lastRound=j.round;$('message').textContent=''}}catch(e){error(e)}}
</script></body></html>'''

def get_room(code):
    r = rooms.get(str(code).upper())
    if not r:
        return None
    r['last_seen'] = time.monotonic()
    return r

@app.get('/')
def index():
    return render_template_string(PAGE)

@app.post('/api/create')
def create():
    d = request.get_json(silent=True) or {}
    expected = os.environ.get('HOST_PASSWORD', '')
    provided = str(d.get('password', ''))
    if not expected:
        return jsonify(error='Host password is not configured on the server.'), 503
    if not hmac.compare_digest(provided, expected):
        return jsonify(error='Incorrect host password.'), 403
    with lock:
        code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
        while code in rooms:
            code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
        token = secrets.token_urlsafe(24)
        rooms[code] = {'host':token,'players':{},'winner':None,'open':True,'round':0,'last_seen':time.monotonic()}
    return jsonify(room=code,token=token)

@app.post('/api/join')
def join():
    d=request.get_json(silent=True) or {}
    name=str(d.get('name','')).strip()[:30]
    if not name:
        return jsonify(error='Enter your name.'),400
    with lock:
        r=get_room(d.get('room',''))
        if not r:
            return jsonify(error='Room not found. Check the code.'),404
        token=secrets.token_urlsafe(24)
        player_id = secrets.token_urlsafe(10)
        r['players'][token] = {
    'id': player_id,
    'name': name,
    'locked': False
}
    return jsonify(
    room=str(d['room']).upper(),
    token=token,
    player_id=player_id
)

@app.post('/api/buzz')
def buzz():
    d=request.get_json(silent=True) or {}
    with lock:
        r=get_room(d.get('room',''))
        if not r or d.get('token') not in r['players']:
            return jsonify(error='Not in this room.'),403
        accepted = (
    r['open']
    and r['winner'] is None
    and not r['players'][d['token']]['locked']
)
        if accepted:
            r['winner'] = r['players'][d['token']]['name']
            r['open']=False
    return jsonify(accepted=accepted)

@app.post('/api/reset')
def reset():
    d=request.get_json(silent=True) or {}
    with lock:
        r=get_room(d.get('room',''))
        if not r or d.get('token')!=r['host']:
            return jsonify(error='Host only.'),403
        r['winner']=None;r['open']=True;r['round']+=1
    return jsonify(ok=True)

@app.post('/api/lock')
def toggle_lock():
    d=request.get_json(silent=True) or {}
    with lock:
        r=get_room(d.get('room',''))
        if not r or d.get('token')!=r['host']:
            return jsonify(error='Host only.'),403
        if r['winner'] is None:r['open']=not r['open']
    return jsonify(ok=True)
@app.post('/api/player-lock')
def player_lock():
    d = request.get_json(silent=True) or {}

    with lock:
        r = get_room(d.get('room', ''))

        if not r or d.get('token') != r['host']:
            return jsonify(error='Host only.'), 403

        for player in r['players'].values():
            if player['id'] == d.get('player_id'):
                if not isinstance(d.get('locked'), bool):
                    return jsonify(error='Invalid lock state.'), 400

                player['locked'] = d['locked']
                return jsonify(ok=True)

        return jsonify(error='Player not found.'), 404
@app.get('/api/state/<code>')
def state(code):
    with lock:
        r=get_room(code)
        if not r:return jsonify(error='Room not found.'),404
        return jsonify(winner=r['winner'],open=r['open'],round=r['round'],players=list(r['players'].values()))

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)))
