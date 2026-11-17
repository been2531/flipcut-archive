import json,os,urllib.request,urllib.parse
tok=json.load(open(os.path.expanduser('~/.config/shorts-labs/youtube_token.json')))
cs=json.load(open(os.path.expanduser('~/.config/shorts-labs/client_secret.json')));cs=cs.get('installed') or cs.get('web')
_d=urllib.parse.urlencode(dict(client_id=cs['client_id'],client_secret=cs['client_secret'],refresh_token=tok['refresh_token'],grant_type='refresh_token')).encode()
AT=json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token',_d))['access_token']
def api(method,url,params=None,body=None):
    u=url+('?'+urllib.parse.urlencode(params) if params else '')
    r=urllib.request.Request(u,method=method,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json'})
    try:
        x=urllib.request.urlopen(r).read();return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {'error':e.code,'msg':e.read().decode()[:400]}
Y='https://www.googleapis.com/youtube/v3/'
