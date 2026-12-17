"""Medição offline do controlador de teclas, sem transporte ou áudio."""
import time,resource,sys,statistics,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"plugin"))
from fluxer.panel import Panel
from fluxer import ID, themes
from fluxer.render import cached
from fluxer_local.validacao import CONECTADO
from gi.repository import GLib

with tempfile.TemporaryDirectory() as tmp:
    total=0
    def send(packet):
        global total
        total+=1
    panel=Panel(send,None,themes.Library(Path(tmp)))
    for n in range(4):
        panel.event({"event":"willAppear","action":ID+(".mic" if n%2 else ".deaf"),"context":str(n),
                     "payload":{"settings":{"fluxer":{"size":"wide" if n>=2 else "square"}}}})
    def state(active):
        return {"microfone":"ativo" if active else "silenciado","ensurdecimento":"inativo" if active else "ativo",
                "chamada":CONECTADO,"aplicativo":"aberto","fonte":"menu lido"}
    samples=[]
    for i in range(102):
        start=time.perf_counter()
        panel.update(state(i%2))
        samples.append((time.perf_counter()-start)*1000)
    print("4 teclas · ms (primeiros dois estados)",samples[:2],"mediana em cache",statistics.median(samples[2:]))
    before=total
    meta=cached.cache_info()
    for i in range(1000):
        panel.update(state(True)|{"revisão":i})
    assert total==before and cached.cache_info()==meta
    print("1000 revisões equivalentes · zero desenhos e envios",meta)
    loop=GLib.MainLoop()
    GLib.timeout_add(2000,loop.quit)
    start=time.process_time()
    loop.run()
    print("Repouso 2 s · CPU s",time.process_time()-start,"pico RSS KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
