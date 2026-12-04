#!/usr/bin/env python3
"""Encrypt docs/new_keywords.json -> docs/new_kw.bin (UAE1 framing, AES-256-CBC).
Site-side: after main bins load, fetch new_kw.bin and merge into CORP + drawer data."""
import gzip, json, os, hashlib, secrets
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

pw = os.environ['UAE_PW']
rows = json.load(open('docs/new_keywords.json', encoding='utf-8'))
salt = secrets.token_bytes(16)
iv = secrets.token_bytes(16)
key = hashlib.pbkdf2_hmac('sha256', pw.encode(), salt, 120000, dklen=32)
padder = padding.PKCS7(128).padder()
raw = gzip.compress(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode(), compresslevel=6)
padded = padder.update(raw) + padder.finalize()
enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
ct = enc.update(padded) + enc.finalize()
open('docs/new_kw.bin', 'wb').write(b'UAE1' + salt + iv + ct)
print('new_kw.bin written:', os.path.getsize('docs/new_kw.bin'), 'bytes |', len(rows), 'keywords')
