import requests
import sys

url = 'http://localhost:5000/api/auth/debug/stream'
try:
    r = requests.post(url, json={'prompt':'Streaming test — please respond in a few short chunks.'}, stream=True, timeout=60)
    if r.status_code != 200:
        print('status', r.status_code, r.text)
        sys.exit(1)
    print('connected, streaming...')
    for line in r.iter_lines(decode_unicode=True):
        if line:
            # SSE 'data: <chunk>' lines
            if line.startswith('data:'):
                print('chunk:', line.replace('data:','').strip())
            else:
                print('line:', line)
except Exception as e:
    print('error', e)
