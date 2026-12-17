"""Fluxer Enhanced para Taurilanzi SDK 2."""
import json
from pathlib import Path

ID = "io.github.taurilanzi.fluxerenhanced"
VERSION = json.loads((Path(__file__).resolve().parents[1] / "manifest.json").read_text(encoding="utf-8"))["Version"]
ACTIONS = dict(mic="Microfone",deaf="Ensurdecimento",timer="Cronômetro de chamada",
               channel="Canal de voz",summary="Resumo da chamada")
