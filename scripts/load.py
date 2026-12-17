"""Medição sem desktop, rede, voz nem saída para o dispositivo."""
import sys, time, tempfile, resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"plugin"))
from fluxer import ID, ACTIONS, themes
from fluxer.panel import Panel
from fluxer_local.validacao import CONECTADO
from gi.repository import GLib
from collections import Counter

with tempfile.TemporaryDirectory() as tmp:
    sends=Counter()
    def send(packet):
        sends[packet["context"]]+=1
    panel=Panel(send,None,themes.Library(Path(tmp)))
    for i,key in enumerate([*ACTIONS,"timer","channel","summary","timer"]):
        config=dict(size="wide" if i%2 else "square",options={"duration":True,"seconds":i!=8})
        panel.event(dict(event="willAppear",context=str(i),action=ID+"."+key,
                         payload=dict(settings={"fluxer020":config})))
    panel.update(dict(chamada=CONECTADO,canal="Teste",microfone="ativo",ensurdecimento="inativo",
                      presença="online",janela="visível"))
    sends.clear()
    loop=GLib.MainLoop()
    GLib.timeout_add(5200,loop.quit)
    cpu=time.process_time()
    t=time.monotonic()
    loop.run()
    duration=time.monotonic()-t
    usage=time.process_time()-cpu
    print("9 teclas",dict(sends),round(duration,3),"s · CPU",round(usage,4),"s",
          round(100*usage/duration,2),"% de um núcleo · pico KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    assert set(sends)=={"2","3","4","5","6","7"}
    assert max(sends.values())<=int(duration)+1
    panel.stop()
    assert not panel.timer
