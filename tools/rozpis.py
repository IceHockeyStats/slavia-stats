# probe: download raw pages for inspection
import urllib.request, os
os.makedirs('tools/debug', exist_ok=True)
B='https://zapasy.ceskyhokej.cz/seznam-zapasu?filter[season]=2026&filter[league]=81&filter[team]=1497&filter[teamType]=all&filter[timeShortcut]=&filter[direction]=ASC'
for name,u in [('list',B),('list200',B+'&start=0&count=200&do=more&actionType=default')]:
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
        open('tools/debug/'+name+'.html','wb').write(r)
    except Exception as e:
        open('tools/debug/'+name+'.err','w').write(repr(e))
open('rozpis.json','w').write('{}')
