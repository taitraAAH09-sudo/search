# 每天抓幾個字的 Google 搜尋趨勢（各國熱度），存進 trends.json 給 seo.html 用。
# 用的是 Google 趨勢網頁自己的非正式介面；Google 說太多次（429）就停，不硬抓，下次再接著。
import datetime, http.cookiejar, json, os, random, sys, time, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get('TRENDS_BASE', 'https://trends.google.com')
WAIT = float(os.environ.get('TRENDS_WAIT', '25'))   # 每個字中間休息幾秒
PER_RUN = 10                                        # 一次最多抓幾個字
FILE = 'trends.json'
# 想多追蹤的字加在這裡（英文、小寫）
WORDS = [
 "cnc machine",
 "stationery",
 "fitness equipment",
 "server",
 "medical device",
 "food",
 "electronic components",
 "solar panel",
 "drone",
 "fasteners",
 "woodworking machine",
 "water treatment",
 "yacht",
 "invention",
 "coffee",
 "figurine",
 "dg taiwan",
 "coffee machine",
 "taipei cycle",
 "taipei ampa",
 "taipeiplas",
 "computex",
 "injection molding machine",
 "road bike",
 "auto parts",
 "plastic processing",
 "rpet",
 "recycled plastic",
 "plastic machinery",
 "peek plastic",
 "injection molding",
 "bioplastic",
 "usmca",
 "car modification",
 "adas calibration",
 "ev repair",
 "auto repair",
 "hand tools",
 "automotive aftermarket",
 "electric vehicle",
 "adas",
 "green energy",
 "automotive cybersecurity",
 "maas",
 "automotive chip",
 "ev battery",
 "hydrogen bus",
 "intelligent transportation",
 "software defined vehicle",
 "bike accessories",
 "cycling route",
 "cycling jersey",
 "triathlon",
 "engineering plastics",
 "contact lenses",
 "electric bike",
 "bike parts",
 "bicycle",
 "tires",
 "plastic resin",
 "plastic products",
 "rubber products",
 "bearings",
 "industrial robot",
 "semiconductor equipment",
 "dram",
 "semiconductor",
 "laptop",
 "router",
 "smartphone",
 "pcb",
 "capacitor",
 "led light",
 "battery",
 "electric motor",
 "lcd panel",
 "textile machinery",
 "fabric",
 "shoes",
 "printing machine",
 "seafood",
 "fruit",
 "beverage",
 "home appliances",
 "furniture",
 "steel",
 "glass",
 "jewelry"
]

jar = http.cookiejar.CookieJar()
web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
web.addheaders = [('User-Agent', 'Mozilla/5.0 (compatible; taitra-seo-tool)'), ('Accept-Language', 'zh-TW,en;q=0.8')]

def get(path, **q):
    url = BASE + path + ('?' + urllib.parse.urlencode(q) if q else '')
    with web.open(url, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')

def data(text):
    return json.loads(text[text.index('{'):])

def fetch(word):
    req = {'comparisonItem': [{'keyword': word, 'geo': '', 'time': 'today 12-m'}], 'category': 0, 'property': ''}
    ws = data(get('/trends/api/explore', hl='zh-TW', tz='-480', req=json.dumps(req)))['widgets']
    g = next(x for x in ws if x['id'].startswith('GEO_MAP'))
    m = data(get('/trends/api/widgetdata/comparedgeo', hl='zh-TW', tz='-480', req=json.dumps(g['request']), token=g['token']))
    out = {}
    for x in m['default']['geoMapData']:
        if x.get('hasData', [False])[0] and len(x.get('geoCode', '')) == 2:
            out[x['geoCode']] = x['value'][0] or 0.5        # Google 寫 <1 的存 0.5
    return dict(sorted(out.items(), key=lambda x: -x[1]))

def main():
    try:
        old = json.load(open(FILE, encoding='utf-8'))
    except FileNotFoundError:
        old = {}
    done, tried = old.get('words', {}), old.get('tried', {})
    today = datetime.date.today().isoformat()
    last = lambda w: max(done.get(w, {}).get('d', ''), tried.get(w, ''))
    todo = sorted(WORDS, key=last)[:PER_RUN]                # 最久沒更新的先抓
    ok, blocked = 0, False
    try:
        get('/trends/')                                     # 先開首頁
    except urllib.error.URLError:
        pass
    for i, w in enumerate(todo):
        if i:
            time.sleep(WAIT + random.random() * WAIT / 2)
        try:
            v = fetch(w)
        except urllib.error.HTTPError as e:
            print(w, 'HTTP', e.code)
            if e.code in (429, 403):
                blocked = True
                break
            tried[w] = today
            continue
        except Exception as e:
            print(w, '失敗：', type(e).__name__, e)
            tried[w] = today
            continue
        if v:
            done[w] = {'d': today, 'v': v}
            tried.pop(w, None)
            ok += 1
            print(w, len(v), '國')
        else:
            tried[w] = today                                # 搜的人太少，保留舊數字
            print(w, '資料不足')
    if ok:
        old['auto'] = True
    if ok or tried != old.get('tried', {}) or 'tried' in old:
        old.update(words=done, tried=tried)
        with open(FILE, 'w', encoding='utf-8') as f:
            json.dump(old, f, ensure_ascii=False, separators=(',', ':'))
    print('更新', ok, '個字')
    if blocked and not ok:
        sys.exit('Google 這次不給抓，舊數字沒有動，下次會再試')

if __name__ == '__main__':
    main()
