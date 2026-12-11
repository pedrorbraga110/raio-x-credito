"""Sai com código 0 se o JSON mudou em relação ao último commit (ignorando o carimbo 'gen'), 1 se não mudou."""
import json, subprocess, sys

arq = sys.argv[1]
try:
    velho = json.loads(subprocess.run(['git', 'show', 'HEAD:' + arq], capture_output=True, check=True).stdout)
except Exception:
    sys.exit(0)
novo = json.load(open(arq))
for d in (velho, novo):
    d.pop('gen', None)
sys.exit(0 if velho != novo else 1)
