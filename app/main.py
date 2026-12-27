import os, uuid, re, json
from datetime import date, timedelta
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
from .db import init_db, conn, rowdict
from .tms import TMSClient
from .agent import TEXT, detect_language, opening, classify, mask_pii
load_dotenv(); CONV_KEYS={}; app=FastAPI(title='Dellivery NDR Rescue AI',version='1.0.0')
app.mount('/static',StaticFiles(directory='app/static'),name='static')
@app.on_event('startup')
def startup(): init_db()
class Start(BaseModel): awb:str; tms_api_key:str|None=None
class Message(BaseModel): text:str
class Settings(BaseModel): tone:str='friendly'; languages:list[str]=['en','hi','hinglish','ta']
def log(awb,cid,typ,detail):
    with conn() as c: c.execute('INSERT INTO events(awb,conversation_id,event_type,detail) VALUES(?,?,?,?)',(awb,cid,typ,detail))
def save_msg(cid,sender,text):
    with conn() as c: c.execute('INSERT INTO messages(conversation_id,sender,text) VALUES(?,?,?)',(cid,sender,text))
def get_conv(cid):
    with conn() as c: return rowdict(c.execute('SELECT * FROM conversations WHERE id=?',(cid,)).fetchone())
def set_conv(cid,**kw):
    with conn() as c:
        for k,v in kw.items(): c.execute(f'UPDATE conversations SET {k}=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(v,cid))
async def writeback(tms,awb,action,payload,cid):
    idem=f'ndr-{awb}-{action}-{cid}'
    with conn() as c:
        if c.execute('SELECT 1 FROM writebacks WHERE idempotency_key=?',(idem,)).fetchone(): return {'idempotent_replay':True}
    result=await tms.write(awb,action,payload,idem)
    with conn() as c: c.execute('INSERT OR IGNORE INTO writebacks VALUES(?,?,?,?,CURRENT_TIMESTAMP)',(idem,awb,action,json.dumps(result)))
    log(awb,cid,'tms_writeback',action); return result
@app.get('/',response_class=HTMLResponse)
def home(): return open('app/static/index.html', encoding='utf-8').read()
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/api/ndr')
async def ndr(api_key:str|None=None):
    t=TMSClient(api_key=api_key)
    try: return {'items':await t.list_ndrs()}
    except Exception as e: raise HTTPException(502,str(e))
@app.get('/api/conversations')
def conversations():
    with conn() as c: rows=c.execute('SELECT * FROM conversations ORDER BY updated_at DESC').fetchall()
    return [dict(r) for r in rows]
@app.get('/api/conversations/{cid}')
def conversation(cid):
    cv=get_conv(cid)
    if not cv: raise HTTPException(404,'Conversation not found')
    with conn() as c: msgs=[dict(x) for x in c.execute('SELECT * FROM messages WHERE conversation_id=? ORDER BY id',(cid,))]
    return {'conversation':cv,'messages':msgs}
@app.get('/api/timeline/{awb}')
def timeline(awb):
    with conn() as c: return [dict(x) for x in c.execute('SELECT * FROM events WHERE awb=? ORDER BY id',(awb,))]
@app.post('/api/conversations/start')
async def start(body:Start):
    t=TMSClient(api_key=body.tms_api_key); data=await t.shipment(body.awb)
    ndr=data.get('ndr') or data
    name=ndr.get('customer_name') or data.get('customer_name') or 'Customer'; reason=ndr.get('reason_code') or data.get('reason_code') or 'delivery failed'
    lang=ndr.get('language') or 'en'; lang=lang if lang in TEXT else 'en'; cid=str(uuid.uuid4())
    with conn() as c: c.execute('INSERT INTO conversations(id,awb,language,customer_name) VALUES(?,?,?,?)',(cid,body.awb,lang,name))
    CONV_KEYS[cid]=body.tms_api_key or os.getenv('TMS_API_KEY','')
    msg=opening(body.awb,name,reason,lang); save_msg(cid,'agent',msg); log(body.awb,cid,'conversation_started',reason)
    return {'conversation_id':cid,'messages':[{'text':msg}]}
@app.post('/api/eval/conversations')
async def eval_start(body:Start):
    if os.getenv('ENABLE_EVAL','true').lower()!='true': raise HTTPException(404,'Evaluation disabled')
    return await start(body)
async def handle_message(cid,text,api_key=None):
    cv=get_conv(cid)
    if not cv: raise HTTPException(404,'Conversation not found')
    lang=cv['language'] if cv['language'] in TEXT else detect_language(text); d=TEXT[lang]
    save_msg(cid,'customer',mask_pii(text)); log(cv['awb'],cid,'customer_message',mask_pii(text))
    if cv['opted_out']: return []
    if cv['takeover']: return [{'text':'A support agent has taken over this conversation. Please wait.'}]
    kind=classify(text); t=TMSClient(api_key=api_key)
    if kind=='optout':
        await writeback(t,cv['awb'],'optout',{},cid); set_conv(cid,opted_out=1,status='closed',outcome='opt_out'); replies=[d['stop']]
    elif kind=='abuse': set_conv(cid,status='human_review',outcome='abuse'); log(cv['awb'],cid,'human_review','abusive message'); replies=[d['abuse']]
    elif kind=='refuse':
        await writeback(t,cv['awb'],'rto',{'reason':'customer refused delivery'},cid); set_conv(cid,status='closed',outcome='rto_confirmed'); replies=[d['refuse']]
    elif kind in ('reschedule','slot'):
        m=re.search(r'\b(20\d\d-\d\d-\d\d)\b',text); dt=m.group(1) if m else (date.today()+timedelta(days=1)).isoformat()
        if date.fromisoformat(dt)>date.today()+timedelta(days=3) or date.fromisoformat(dt)<date.today() or date.fromisoformat(dt).endswith('??'):
            replies=[d['ask_slot']]
        else:
            slot=next((x for x in ['morning','afternoon','evening'] if x in text.lower()),'morning')
            await writeback(t,cv['awb'],'reattempt',{'date':dt,'slot':slot,'note':'Customer confirmed via NDR Rescue AI'},cid)
            set_conv(cid,status='resolved',outcome='reattempt_scheduled'); replies=[d['done']]
    elif kind=='address':
        pin=re.search(r'\b[1-9][0-9]{5}\b',text)
        if not pin: replies=[d['ask_address']]
        else:
            service=await t.pincode(pin.group(0)); ok=service.get('serviceable',service.get('is_serviceable',True))
            if not ok: replies=[f"Pincode {pin.group(0)} is not serviceable. Please provide another pincode."]
            else:
                # Do not invent missing address fields; collect them in follow-up.
                line=re.sub(r'\b[1-9][0-9]{5}\b','',text).strip()
                if len(line)<8: replies=[d['ask_address']]
                else:
                    await writeback(t,cv['awb'],'address',{'line1':line,'landmark':'','city':'','pincode':pin.group(0)},cid)
                    set_conv(cid,status='resolved',outcome='address_updated'); replies=[d['done']]
    elif kind=='prepaid':
        if text.strip().lower() not in ('yes','yes prepaid','ஆம்','हाँ','haan') and 'yes' not in text.lower(): replies=[d['ask_prepaid']]
        else:
            await writeback(t,cv['awb'],'prepaid',{},cid); set_conv(cid,status='resolved',outcome='prepaid'); replies=[d['done']]
    else: replies=[d['fallback']]
    for r in replies: save_msg(cid,'agent',r)
    return [{'text':x} for x in replies]
@app.post('/api/conversations/{cid}/messages')
async def send(cid,body:Message): return {'messages':await handle_message(cid,body.text,CONV_KEYS.get(cid))}
@app.post('/api/eval/conversations/{cid}/messages')
async def eval_send(cid,body:Message):
    if os.getenv('ENABLE_EVAL','true').lower()!='true': raise HTTPException(404,'Evaluation disabled')
    return {'messages':await handle_message(cid,body.text,CONV_KEYS.get(cid))}
@app.post('/api/conversations/{cid}/takeover')
def takeover(cid):
    cv=get_conv(cid)
    if not cv: raise HTTPException(404,'Not found')
    set_conv(cid,takeover=1,status='human_takeover'); log(cv['awb'],cid,'human_takeover','Operator took over'); return {'ok':True}
@app.post('/api/conversations/{cid}/release')
def release(cid): set_conv(cid,takeover=0,status='active'); return {'ok':True}
@app.post('/api/reminders/run')
def reminders():
    # One reminder per active conversation; production deployment should schedule this endpoint with a worker.
    count=0
    with conn() as c: rows=c.execute("SELECT * FROM conversations WHERE status='active' AND reminder_sent=0 AND opted_out=0").fetchall()
    for cv in rows:
        msg=TEXT[cv['language']]['fallback']; save_msg(cv['id'],'agent',msg); set_conv(cv['id'],reminder_sent=1); log(cv['awb'],cv['id'],'reminder_sent','single reminder'); count+=1
    return {'reminders_sent':count}
@app.get('/api/metrics')
def metrics():
    with conn() as c:
        total=c.execute('SELECT COUNT(*) n FROM conversations').fetchone()['n']; resolved=c.execute("SELECT COUNT(*) n FROM conversations WHERE status='resolved'").fetchone()['n']; contacted=total
        return {'contacted':contacted,'resolved':resolved,'rescued_percent':round(100*resolved/total,1) if total else 0,'total_conversations':total}
