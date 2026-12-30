# 每天抓幾個字的 Google 搜尋趨勢（各國熱度、一起搜的字），存進 trends.json 給 seo.html 用。
# 用的是 Google 趨勢網頁自己的非正式介面；Google 說太多次（429）就停，不硬抓，下次再接著。
import datetime, http.cookiejar, json, os, random, sys, time, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get('TRENDS_BASE', 'https://trends.google.com')
WAIT = float(os.environ.get('TRENDS_WAIT', '25'))   # 每個字中間休息幾秒
PER_RUN = 20                                        # 一次最多抓幾個字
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
 "screws",
 "pickleball",
 "tea",
 "brake pads",
 "car headlight",
 "mountain bike",
 "folding bike",
 "cycling shoes",
 "bike helmet",
 "badminton",
 "tennis",
 "table tennis",
 "golf",
 "yoga",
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

# 台灣的人用中文搜的字，只抓「一起搜的字」
WORDS_TW = [
 "工具機",
 "公路車",
 "汽車零配件",
 "文具",
 "健身器材",
 "伺服器",
 "醫療器材",
 "食品",
 "無人機",
 "發明專利",
 "電子零組件",
 "太陽能",
 "水處理",
 "扣件",
 "射出成型機",
 "木工機",
 "遊艇",
 "咖啡",
 "模型公仔",
 "匹克球",
 "羽球",
 "網球",
 "塑膠加工",
 "rpet",
 "再生塑膠",
 "塑橡膠",
 "peek",
 "塑膠射出成型",
 "生物基塑膠",
 "usmca",
 "汽車改裝",
 "adas 校正",
 "電動車維修",
 "汽車維修廠",
 "手工具",
 "汽車售後市場",
 "中東電動車",
 "adas",
 "綠電",
 "日本汽車市場",
 "車載資安",
 "maas",
 "歐洲汽車產業",
 "車用晶片",
 "電動車電池",
 "氫能巴士",
 "智慧交通",
 "軟體定義汽車",
 "自行車配件",
 "自行車路線",
 "車衣",
 "鐵人三項",
 "工程塑膠",
 "自行車",
 "汽車零件",
 "汽車材料",
 "單車",
 "cnc",
 "五金工具",
 "螺絲",
 "塑膠射出",
 "塑膠材料",
 "咖啡機"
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

def widgets(word, geo):
    req = {'comparisonItem': [{'keyword': word, 'geo': geo, 'time': 'today 12-m'}], 'category': 0, 'property': ''}
    return data(get('/trends/api/explore', hl='zh-TW', tz='-480', req=json.dumps(req)))['widgets']

def countries(ws):
    g = next(x for x in ws if x['id'].startswith('GEO_MAP'))
    m = data(get('/trends/api/widgetdata/comparedgeo', hl='zh-TW', tz='-480', req=json.dumps(g['request']), token=g['token']))
    out = {}
    for x in m['default']['geoMapData']:
        if x.get('hasData', [False])[0] and len(x.get('geoCode', '')) == 2:
            out[x['geoCode']] = x['value'][0] or 0.5        # Google 寫 <1 的存 0.5
    return dict(sorted(out.items(), key=lambda x: -x[1]))

def related(ws):
    g = next(x for x in ws if x['id'].startswith('RELATED_QUERIES'))
    m = data(get('/trends/api/widgetdata/relatedsearches', hl='zh-TW', tz='-480', req=json.dumps(g['request']), token=g['token']))
    top = (m['default'].get('rankedList') or [{}])[0].get('rankedKeyword', [])      # 第一份是「熱門」，第二份是「竄升」
    return [[x['query'], x['value']] for x in top][:25]

def main():
    try:
        old = json.load(open(FILE, encoding='utf-8'))
    except FileNotFoundError:
        old = {}
    done, tried, rel = old.get('words', {}), old.get('tried', {}), old.get('rel', {})
    today = datetime.date.today().isoformat()
    jobs = [x for i in range(max(len(WORDS), len(WORDS_TW)))
            for x in [('', w) for w in WORDS[i:i + 1]] + [('TW', w) for w in WORDS_TW[i:i + 1]]]
    last = lambda j: max(rel.get('|'.join(j), {}).get('d', ''), tried.get('|'.join(j), ''))
    todo = sorted(jobs, key=last)[:PER_RUN]                 # 沒抓過的先抓，再來是最久沒更新的
    ok, blocked = 0, False
    try:
        get('/trends/')                                     # 先開首頁
    except urllib.error.URLError:
        pass
    for i, (geo, w) in enumerate(todo):
        key = geo + '|' + w
        if i:
            time.sleep(WAIT + random.random() * WAIT / 2)
        try:
            ws = widgets(w, geo)
            if not geo:
                v = countries(ws)
                if v:
                    done[w] = {'d': today, 'v': v}
                    ok += 1
                time.sleep(WAIT / 5)
            q = related(ws)
        except urllib.error.HTTPError as e:
            print(key, 'HTTP', e.code)
            if e.code in (429, 403):
                blocked = True
                break
            tried[key] = today
            continue
        except Exception as e:
            print(key, '失敗：', type(e).__name__, e)
            tried[key] = today
            continue
        if q:
            rel[key] = {'d': today, 'q': q}
            tried.pop(key, None)
            ok += 1
        else:
            tried[key] = today                              # 搜的人太少，保留舊數字
        print(key, len(q), '個相關字')
    if ok:
        old['auto'] = True
    old.update(words=done, tried=tried, rel=rel)
    with open(FILE, 'w', encoding='utf-8') as f:
        json.dump(old, f, ensure_ascii=False, separators=(',', ':'))
    print('更新', ok, '筆')
    if blocked and not ok:
        sys.exit('Google 這次不給抓，舊數字沒有動，下次會再試')

if __name__ == '__main__':
    main()
