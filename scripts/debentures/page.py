import sys, os, gzip, base64
tpl, data, out = sys.argv[1:4]
pre = sys.argv[4] if len(sys.argv) > 4 else ''   # prefixo dos links do Raio-X ('' no GitHub Pages)
z = gzip.compress(open(data, 'rb').read(), 9)
senha = os.environ.get('CREDITDASH_SENHA')  # com senha: dados em AES-256-GCM, chave PBKDF2-SHA256 (a senha nunca vai para o repositório)
if senha:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    IT = 600000; salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=IT).derive(senha.encode())
    d = 'ENC1:%d:%s' % (IT, base64.b64encode(salt + iv + AESGCM(key).encrypt(iv, z, None)).decode())
else:
    d = base64.b64encode(z).decode()
s = open(tpl).read().replace("/*DATA*/''", "'" + d + "'")
import re
if pre: s = re.sub(r'href="(index|companhias|morning|curva|mercado|ofertas|bancarios|fundos|detentores)\.html', lambda m: 'href="' + pre + m.group(1) + '.html', s)
open(out, 'w').write(s)
