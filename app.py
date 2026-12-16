import tkinter as tk
from tkinter import ttk, filedialog
import time, json, threading, ctypes, queue
from pynput import keyboard, mouse
from pathlib import Path
root=tk.Tk(); root.title('MINCRAFT MACRO — Iron Golem Edition'); root.geometry('940x760'); root.minsize(800,680); root.configure(bg='#241c19')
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
 if recording and (not valid() or time.monotonic()>=deadline): finish()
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
def keyname(k):
 if isinstance(k,keyboard.Key): return k.name
 return k.char if k.char and k.char.isprintable() else None

def start():
 global recording,started,target,events,move_enabled,last_move,deadline
 if worker and worker.is_alive(): return
 h,t=foreground()
 if 'minecraft' not in t.lower() or 'macro' in t.lower(): say('Active Minecraft avant F8'); return
 if recording:return
 target=h; events=[]; started=time.monotonic(); stop.clear(); move_enabled=capture_move.get(); last_move=0; recording=True; say('● REC — Minecraft')
 try: seconds=min(3600,max(1,int(duration.get())))
 except: seconds=60
 deadline=started+seconds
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
 if mode.get()=="Auto": return auto_play(h)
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
def auto_play(h):
 global worker,target
 target=h; stop.clear()
 try: rate=max(1,min(100,float(cps.get())))
 except ValueError: rate=20
 mapping={'Attaquer / Miner':('mouse',mouse.Button.left),'Utiliser / Placer':('mouse',mouse.Button.right),'Bloc (molette)':('mouse',mouse.Button.middle),'Avancer':('key','z' if layout.get()=='AZERTY' else 'w'),'Gauche':('key','q' if layout.get()=='AZERTY' else 'a'),'Reculer':('key','s'),'Droite':('key','d'),'Sauter':('key',keyboard.Key.space),'Sprint':('key',keyboard.Key.ctrl_l),'Sneak':('key',keyboard.Key.shift_l),'Inventaire':('key','e'),'Jeter':('key','a' if layout.get()=='AZERTY' else 'q')}
 mapping.update({f'Slot {i}':('key',str(i)) for i in range(1,10)})
 selected={mapping[k.get()]:m.get() for k,m,f in rows}
 if not selected: say('Ajoute une action'); return
 def run():
  active=set()
  def press(item):
   kind,k=item; (kb if kind=='key' else ms).press(k); active.add(item)
  def release(item):
   kind,k=item; (kb if kind=='key' else ms).release(k); active.discard(item)
  try:
   say('Autoclicker actif')
   for item,m in selected.items():
    if m=='Maintenir' and valid() and not stop.is_set(): press(item)
   while valid() and not stop.is_set():
    begin=time.monotonic(); repeated=[i for i,m in selected.items() if m=='Répéter']
    for i in repeated:
     if valid() and not stop.is_set(): press(i)
    stop.wait(min(.008,.5/rate))
    for i in repeated:
     if i in active: release(i)
    stop.wait(max(.002,1/rate-(time.monotonic()-begin)))
  except Exception as e: say(str(e))
  finally:
   for i in list(active):
    try: release(i)
    except Exception: pass
   say('Arrêté — touches relâchées')
 worker=threading.Thread(target=run,daemon=True); worker.start()
BG='#201918'; PANEL='#382724'; GOLD='#ffcf58'; RED='#ef4b36'; CREAM='#fff3d4'
root.configure(bg=BG)
style=ttk.Style(); style.theme_use('clam'); style.configure('TNotebook',background=BG,borderwidth=0); style.configure('TNotebook.Tab',background=PANEL,foreground=CREAM,padding=(24,12),font=('Segoe UI',12,'bold')); style.map('TNotebook.Tab',background=[('selected',GOLD)],foreground=[('selected',BG)])
def label(parent,t,size=12,bg=PANEL): return tk.Label(parent,text=t,font=('Segoe UI',size,'bold'),bg=bg,fg=CREAM)
def button(parent,t,fn,c=GOLD): return tk.Button(parent,text=t,command=fn,bg=c,fg=BG,font=('Segoe UI',11,'bold'),relief='flat',padx=15,pady=9,activebackground=CREAM,cursor='hand2')
header=tk.Canvas(root,height=145,bg=BG,highlightthickness=0);header.pack(fill='x',padx=18,pady=10)
for r,c in [(72,RED),(57,'#ff8b38'),(42,GOLD),(30,PANEL)]: header.create_oval(85-r,72-r,85+r,72+r,fill=c,outline=BG,width=3)
# original block-style iron golem portrait
header.create_rectangle(53,34,117,105,fill='#d4cbb2',outline=BG,width=4);header.create_rectangle(58,45,112,65,fill='#a59c85',outline='');header.create_rectangle(62,65,78,74,fill='#a82727',outline=BG,width=2);header.create_rectangle(92,65,108,74,fill='#a82727',outline=BG,width=2);header.create_rectangle(79,70,91,93,fill='#b8ad96',outline=BG,width=2);header.create_rectangle(53,34,65,50,fill='#68864c',outline='');header.create_text(180,48,anchor='w',text='MINCRAFT MACRO',font=('Segoe UI Black',29,'bold'),fill=GOLD);header.create_text(182,90,anchor='w',text='IRON GOLEM  /  CARTOON EDITION  •  V3.0',font=('Segoe UI',13,'bold'),fill=CREAM)
bar=tk.Frame(root,bg=PANEL);bar.pack(fill='x',padx=20,pady=(0,12));label(bar,'+  Lecture     −  Stop     F8  REC     F9  Fin     F12  Urgence',12).pack(pady=12)
mode=tk.StringVar(value='Auto');cps=tk.StringVar(value='20');layout=tk.StringVar(value='AZERTY');rows=[]
nb=ttk.Notebook(root);nb.pack(fill='both',expand=True,padx=20);auto=tk.Frame(nb,bg=PANEL);rec=tk.Frame(nb,bg=PANEL);nb.add(auto,text='01   AUTOCLICKER');nb.add(rec,text='02   MACRO RECORDER');nb.bind('<<NotebookTabChanged>>',lambda e:mode.set('Auto' if nb.index(nb.select())==0 else 'Macro'))
settings=tk.Frame(auto,bg=PANEL);settings.pack(fill='x',padx=18,pady=14);label(settings,'Vitesse (CPS)').pack(side='left');tk.Spinbox(settings,from_=1,to=100,textvariable=cps,width=5,font=('Segoe UI',14)).pack(side='left',padx=10);ttk.Combobox(settings,textvariable=layout,values=['AZERTY','QWERTY'],state='readonly',width=12).pack(side='right')
label(auto,'ACTIONS SIMULTANÉES',15).pack(anchor='w',padx=18)
wrap=tk.Frame(auto,bg=PANEL);wrap.pack(fill='both',expand=True,padx=18,pady=8);canvas=tk.Canvas(wrap,bg=PANEL,highlightthickness=0);scroll=ttk.Scrollbar(wrap,command=canvas.yview);canvas.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True);body=tk.Frame(canvas,bg=PANEL);win=canvas.create_window((0,0),window=body,anchor='nw');body.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(win,width=e.width))
choices=['Attaquer / Miner','Utiliser / Placer','Bloc (molette)','Avancer','Reculer','Gauche','Droite','Sauter','Sprint','Sneak','Inventaire','Jeter']+[f'Slot {i}' for i in range(1,10)]
def add(k='Attaquer / Miner',m='Répéter'):
 f=tk.Frame(body,bg=PANEL);f.pack(fill='x',pady=4);kv=tk.StringVar(value=k);mv=tk.StringVar(value=m);item=(kv,mv,f);rows.append(item);ttk.Combobox(f,textvariable=kv,values=choices,state='readonly',width=30,font=('Segoe UI',12)).pack(side='left',fill='x',expand=True,padx=4);ttk.Combobox(f,textvariable=mv,values=['Répéter','Maintenir'],state='readonly',width=14).pack(side='left',padx=8);button(f,'×',lambda:(rows.remove(item),f.destroy()),RED).pack(side='right')
add();add('Avancer','Maintenir');button(auto,'+ Ajouter une action',add).pack(anchor='w',padx=18,pady=8)
label(rec,'ENREGISTRE TON PARCOURS',20).pack(pady=15);label(rec,'Durée (secondes)').pack();tk.Spinbox(rec,from_=1,to=3600,textvariable=duration,width=8,font=('Segoe UI',15)).pack(pady=8)
for t,v in [('Lecture en boucle',loop),('Capturer / rejouer les mouvements (positions absolues)',capture_move)]:tk.Checkbutton(rec,text=t,variable=v,bg=PANEL,fg=CREAM,selectcolor=BG,activebackground=PANEL,activeforeground=CREAM,font=('Segoe UI',11)).pack(pady=6)
label(rec,'Active Minecraft puis F8 pour enregistrer. F9 pour terminer.',11).pack(pady=10)
files=tk.Frame(rec,bg=PANEL);files.pack(pady=10);button(files,'Sauvegarder',save).pack(side='left',padx=8);button(files,'Charger',load).pack(side='left',padx=8)
footer=tk.Frame(root,bg=BG);footer.pack(fill='x',padx=20,pady=12);button(footer,'STOP  /  F12',halt,RED).pack(side='right');tk.Label(footer,textvariable=status,bg=BG,fg=GOLD,font=('Segoe UI',12,'bold'),wraplength=620).pack(side='left')
kl=keyboard.Listener(on_press=lambda k:onkey(k,True),on_release=lambda k:onkey(k,False));ml=mouse.Listener(on_click=lambda x,y,b,p:record('click',b.name,p),on_move=lambda x,y:record('move',x,y),on_scroll=lambda x,y,dx,dy:record('scroll',dx,dy));kl.start();ml.start()
def close():
 global closing
 closing=True; halt(); kl.stop(); ml.stop(); root.after(250,root.destroy)
root.protocol('WM_DELETE_WINDOW',close);root.after(20,poll);root.mainloop()
