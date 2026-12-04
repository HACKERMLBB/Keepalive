import os
import requests
import threading
import time
import random
from datetime import date
from flask import Flask, request

app = Flask(__name__)

MIXDROP_EMAIL = os.environ.get("MIXDROP_EMAIL")
MIXDROP_KEY = os.environ.get("MIXDROP_KEY")

# Cache - පැය 1ක් Videos ටික මතකයේ තියාගන්නවා
CACHE = {"videos": [], "time": 0}

def get_videos():
    if time.time() - CACHE["time"] < 3600 and CACHE["videos"]:
        return CACHE["videos"]

    videos = []
    seen = set()

    def fetch_all_folders(folder_id=0):
        page = 1
        while True:
            url = f"https://api.mixdrop.ag/folderlist?email={MIXDROP_EMAIL}&key={MIXDROP_KEY}&id={folder_id}&page={page}"
            try:
                data = requests.get(url, timeout=20).json()
            except:
                break
            if not data.get('success'):
                break
            result = data.get('result', {})
            for f in result.get('files', []):
                fileref = f.get('fileref')
                if fileref and fileref not in seen:
                    seen.add(fileref)
                    videos.append({
                        'title': f.get('title', 'No Title'),
                        'embed': f.get('embedurl') or f"https://mixdrop.ag/e/{fileref}",
                        'link': f.get('url') or f"https://mixdrop.ag/f/{fileref}",
                        'folder_id': folder_id
                    })
            for folder in result.get('folders', []):
                fid = folder.get('id')
                if fid is not None:
                    fetch_all_folders(folder_id=fid)
            total_pages = data.get('pages', 1)
            if page >= total_pages:
                break
            page += 1

    fetch_all_folders(folder_id=0)
    CACHE["videos"] = videos
    CACHE["time"] = time.time()
    return videos

# --- 60 Days Inactivity එකට හරියන Active Checker එක ---
def do_ping_in_background():
    try:
        videos = get_videos()
        if not videos:
            return

        total = len(videos)
        # 20000 / 55 = දවසට 364යි
        # 10000 / 55 = දවසට 182යි
        # තනියම ගණන් හදනවා
        per_day = max(1, total // 55)

        day_num = date.today().toordinal()
        start = (day_num * per_day) % total

        batch = []
        for i in range(per_day):
            batch.append(videos[(start + i) % total])

        random.shuffle(batch)

        for v in batch:
            try:
                # HEAD නෙවෙයි, 1KB විතරක් ඇත්තටම ගන්නවා
                # මේක තමයි Mixdrop එක Activity එකක් විදිහට ගණන් ගන්නේ
                headers = {
                    'User-Agent': 'Mozilla/5.0',
                    'Range': 'bytes=0-1023'
                }
                # stream=True නිසා Full Video එක Download වෙන්නේ නෑ
                r = requests.get(v['embed'], timeout=10, headers=headers, stream=True)
                # 1KB විතරක් කියවලා වහනවා
                try:
                    next(r.iter_content(chunk_size=1024), None)
                except:
                    pass
                r.close()
            except:
                pass
            # වැදගත්ම ටික - තත්පර 3ක් නවතිනවා, Too Many Requests එන්නේ නෑ
            time.sleep(3)
    except:
        pass

@app.route('/')
def home():
    videos = get_videos()
    page = int(request.args.get('page', 1))
    per_page = 12
    total_pages = max(1, (len(videos) + per_page - 1) // per_page)
    page_videos = videos[(page-1)*per_page : page*per_page]

    cards = ""
    for v in page_videos:
        cards += f"""
        <div class="card">
            <div class="video-box" onclick="this.innerHTML='<iframe src=\\'{v['embed']}\\' frameborder=\\'0\\' allowfullscreen></iframe>'">
                <div class="play-btn">▶</div>
                <p style="font-size:13px;">Click to Play</p>
            </div>
            <div class="card-body">
                <h3>{v['title']}</h3>
                <a href="{v['link']}" target="_blank" class="btn">▶ Watch / Download</a>
            </div>
        </div>
        """

    html = f"""
    <!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MLBB Videos</title>
    <style>
        * {{ margin:0; padding:0; box-sizing:border-box; font-family:Arial; }}
        body {{ background:#0f0f0f; color:white; }}
        header {{ background: linear-gradient(135deg, #ff2d55, #7b2ff7); padding:22px 15px; text-align:center; position:sticky; top:0; z-index:10; }}
        .grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap:18px; padding:18px 15px; max-width:1200px; margin:0 auto; }}
        .card {{ background:#1a1a1a; border-radius:15px; overflow:hidden; }}
        .video-box {{ position:relative; width:100%; padding-top:56.25%; background:#000; cursor:pointer; display:flex; align-items:center; justify-content:center; flex-direction:column; gap:10px; }}
        .video-box iframe {{ position:absolute; top:0; left:0; width:100%; height:100%; }}
        .play-btn {{ font-size:50px; color:#ff2d55; }}
        .card-body {{ padding:14px; }} .card-body h3 {{ font-size:15px; height:42px; overflow:hidden; }}
        .btn {{ display:block; text-align:center; background:#ff2d55; color:white; text-decoration:none; padding:10px; border-radius:10px; font-weight:bold; margin-top:10px; }}
        .pages {{ text-align:center; padding:20px; }} .pages a {{ color:white; background:#222; padding:10px 18px; margin:5px; border-radius:20px; text-decoration:none; display:inline-block; }}
        @media (max-width:600px) {{ .grid {{ grid-template-columns:1fr; }} }}
    </style></head>
    <body><header><h1>🎬 MLBB VIDEOS</h1><p>Total: {len(videos)} Videos • Page {page}/{total_pages}</p></header>
    <div class="grid">{cards}</div>
    <div class="pages"><a href="/?page={max(1,page-1)}">⬅ Prev</a><a href="/?page={min(total_pages,page+1)}">Next ➡</a></div>
    </body></html>
    """
    return html

@app.route('/keepalive')
def keepalive():
    thread = threading.Thread(target=do_ping_in_background)
    thread.start()
    return "OK - Active Check Started - Slow Mode"

@app.route('/api/videos')
def api_videos():
    v = get_videos()
    return {"total": len(v), "videos": v}

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
