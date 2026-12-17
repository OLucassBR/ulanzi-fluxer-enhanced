"""Parse SDK arguments before loading any native runtime dependency."""
import argparse
import os
import sys


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("-port",required=True,type=int)
    parser.add_argument("-pluginUUID",required=True)
    parser.add_argument("-registerEvent",choices=["registerPlugin"],required=True)
    parser.add_argument("-info")
    args=parser.parse_args()
    if not 0<args.port<65536:
        parser.error("Porta inválida")
    if os.getuid()==0:
        sys.exit("Inicie pelo Taurilanzi como usuário comum.")
    from .host import Host
    os.umask(0o077)
    Host(args).run()


if __name__=="__main__":
    main()
