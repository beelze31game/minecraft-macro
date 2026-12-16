import tkinter as tk
from tkinter import ttk, filedialog
import time, json, threading, ctypes, queue
from pynput import keyboard, mouse
from pathlib import Path
root=tk.Tk(); root.title('MINCRAFT MACRO — Iron Golem Edition'); root.geometry('620x620'); root.configure(bg='#241c19')
try: root.iconbitmap(str(Path(__file__).with_name('golem.ico')))
except Exception: pass
status=tk.StringVar(value='Prêt'); duration=tk.StringVar(value='60'); loop=tk.BooleanVar(value=True)
capture_move=tk.BooleanVar(value=False); move_enabled=False; last_move=0; messages=queue.SimpleQueue(); commands=queue.SimpleQueue(); closing=False
events=[]; recording=False; started=0; stop=threading.Event(); worker=None; target=0
kb=keyboard.Controller(); ms=mouse.Controller(); held=set(); lock=threading.Lock()
u=ctypes.windll.user32
u.GetForegroundWindow.restype=ctypes.c_void_p
def foreground():
 h=u.GetForegroundWindow(); b=ctypes.create_unicode_buffer(512); u.GetWindowTextW(ctypes.c_void_p(h),b,512); return h,b.value

def say(s): messages.put(s)
def poll():
 while not commands.empty(): commands.get()()
 while not messages.empty(): status.set(messages.get())
 if recording and not valid(): finish()
 if not closing: root.after(20,poll)
def valid():
 h,t=foreground(); return h==target and 'minecraft' in t.lower() and 'macro' not in t.lower()
def record(kind,*args):
 global last_move
 if not recording or stop.is_set(): return
 now=time.monotonic()
 if kind=='move':
  if not move_enabled or now-last_move<1/60: return
  last_move=now
 if not valid(): return
 with lock:
  if recording and len(events)<100000: events.append([now-started,kind,*args])
def keyname(k): return k.name if isinstance(k,keyboard.Key) else k.char

def start():
 global recording,started,target,events,move_enabled,last_move
 if worker and worker.is_alive(): return
 h,t=foreground()
 if 'minecraft' not in t.lower() or 'macro' in t.lower(): say('Active Minecraft avant F8'); return
 if recording:return
 target=h; events=[]; started=time.monotonic(); stop.clear(); move_enabled=capture_move.get(); last_move=0; recording=True; say('● REC — Minecraft')
 try: seconds=min(3600,max(1,int(duration.get())))
 except: seconds=60
 root.after(seconds*1000,lambda: finish() if recording and time.monotonic()-started>=seconds-0.1 else None)
def finish():
 global recording
 with lock: recording=False
 say(f'{len(events)} événements enregistrés')
def resolve(k): return getattr(keyboard.Key,k,k)
def play():
 global worker,target
 if recording or (worker and worker.is_alive()):return
 h,t=foreground()
 if 'minecraft' not in t.lower() or 'macro' in t.lower():say('Active Minecraft avant +');return
 if not events: say("Aucune macro enregistrée"); return
 target=h; stop.clear(); repeat=loop.get(); data=list(events); allow_moves=capture_move.get()
 def run():
  say('Lecture active')
  try:
   while not stop.is_set() and valid():
    prev=0
    for ts,kind,*a in data:
     if stop.wait(max(0.002,ts-prev)) or not valid():return
     prev=ts
     if kind=='key':
      k=resolve(a[0]); (kb.press if a[1] else kb.release)(k); (held.add if a[1] else held.discard)(('key',k))
     elif kind=='click':
      b=getattr(mouse.Button,a[0]); (ms.press if a[1] else ms.release)(b); (held.add if a[1] else held.discard)(('mouse',b))
     elif kind=='move':
      if allow_moves: ms.position=tuple(a)
     elif kind=='scroll':ms.scroll(*a)
    for kind,k in list(held): (kb.release if kind=='key' else ms.release)(k)
    held.clear()
    if not repeat or stop.wait(0.1):break
  finally:
   for kind,k in list(held): (kb.release if kind=='key' else ms.release)(k)
   held.clear();say('Arrêté')
 worker=threading.Thread(target=run,daemon=True);worker.start()
def halt():stop.set();finish() if recording else None

def onkey(k,down):
 if k in (keyboard.Key.f8,keyboard.Key.f9,keyboard.Key.f12) or getattr(k,'vk',None) in (107,109):
  if down:
   if k==keyboard.Key.f12 or getattr(k,'vk',None)==109: stop.set(); commands.put(halt)
   else: commands.put(start if k==keyboard.Key.f8 else finish if k==keyboard.Key.f9 else play)
  return
 n=keyname(k)
 if n:record('key',n,down)
def save():
 p=filedialog.asksaveasfilename(defaultextension='.json');
 if p:Path(p).write_text(json.dumps(events),encoding='utf8')
def load():
 global events
 p=filedialog.askopenfilename(filetypes=[('Macro','*.json')]);
 if p:
  try:events=json.loads(Path(p).read_text());say(f'{len(events)} événements chargés')
  except Exception:say('Fichier invalide')
def label(t,size=12):tk.Label(root,text=t,font=('Segoe UI',size,'bold'),bg='#241c19',fg='#ffd45c').pack(pady=8)
label('MINCRAFT MACRO',28);label('IRON GOLEM • CARTOON EDITION');label('F8 REC   F9 FIN   + PLAY   − STOP   F12 URGENCE');label('Durée (secondes)');tk.Entry(root,textvariable=duration,justify='center').pack();tk.Checkbutton(root,text='Lecture en boucle',variable=loop,bg='#241c19',fg='white',selectcolor='#241c19').pack(pady=12)
tk.Checkbutton(root,text='Capturer / rejouer les mouvements (optionnel)',variable=capture_move,bg='#241c19',fg='white',selectcolor='#241c19').pack(pady=5)
for t,fn,c in [('SAUVEGARDER',save,'#ffb52e'),('CHARGER',load,'#ffb52e'),('STOP',halt,'#f14d39')]:tk.Button(root,text=t,command=fn,bg=c,fg='#241c19',font=('Segoe UI',12,'bold'),relief='flat',width=25).pack(pady=5)
tk.Label(root,textvariable=status,bg='#241c19',fg='white').pack(pady=12)
kl=keyboard.Listener(on_press=lambda k:onkey(k,True),on_release=lambda k:onkey(k,False));ml=mouse.Listener(on_click=lambda x,y,b,p:record('click',b.name,p),on_move=lambda x,y:record('move',x,y),on_scroll=lambda x,y,dx,dy:record('scroll',dx,dy));kl.start();ml.start()
def close():
 global closing
 closing=True; halt(); kl.stop(); ml.stop(); root.after(250,root.destroy)
root.protocol('WM_DELETE_WINDOW',close);root.after(20,poll);root.mainloop()
