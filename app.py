import os
import requests
import threading
from flask import Flask

app = Flask(__name__)

MIXDROP_EMAIL = os.environ.get("MIXDROP_EMAIL")
MIXDROP_KEY = os.environ.get("MIXDROP_KEY")

def get_videos():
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
    return videos

# --- Keepalive එක පිටිපස්සෙන් දුවවන Function එක ---
def do_ping_in_background():
    try:
        videos = get_videos()
        for v in videos:
            try:
                requests.get(v['embed'], timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
            except:
                pass
    except:
        pass

@app.route('/')
def home():
    videos = get_videos()
    
    cards = ""
    for v in videos:
        cards += f"""
        <div class="card">
            <div class="video-box">
                <iframe src="{v['embed']}" frameborder="0" allowfullscreen loading="lazy"></iframe>
            </div>
            <div class="card-body">
                <h3>{v['title']}</h3>
                <a href="{v['link']}" target="_blank" class="btn">▶ Watch / Download</a>
            </div>
        </div>
        """

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>MLBB Videos</title>
        <style>
            * {{ margin:0; padding:0; box-sizing:border-box; font-family:'Segoe UI', Arial, sans-serif; }}
            body {{ background:#0f0f0f; color:white; padding-bottom:50px; }}
            header {{ background: linear-gradient(135deg, #ff2d55, #7b2ff7); padding:25px 15px; text-align:center; position:sticky; top:0; z-index:10; box-shadow:0 4px 20px rgba(0,0,0,0.5); }}
            header h1 {{ font-size:24px; letter-spacing:1px; }}
            header p {{ opacity:0.9; font-size:13px; margin-top:5px; }}
            .search-box {{ max-width:600px; margin:20px auto; padding:0 15px; }}
            .search-box input {{ width:100%; padding:14px 18px; border-radius:30px; border:1px solid #333; background:#1e1e1e; color:white; font-size:15px; outline:none; }}
            .search-box input:focus {{ border-color:#ff2d55; }}
            .grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap:20px; padding:0 15px; max-width:1200px; margin:0 auto; }}
            .card {{ background:#1a1a1a; border-radius:15px; overflow:hidden; border:1px solid #2a2a2a; transition:0.2s; }}
            .card:active {{ transform:scale(0.98); }}
            .video-box {{ position:relative; width:100%; padding-top:56.25%; background:#000; }}
            .video-box iframe {{ position:absolute; top:0; left:0; width:100%; height:100%; }}
            .card-body {{ padding:14px; }}
            .card-body h3 {{ font-size:15px; line-height:1.4; height:42px; overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; margin-bottom:12px; }}
            .btn {{ display:block; text-align:center; background:#ff2d55; color:white; text-decoration:none; padding:10px; border-radius:10px; font-weight:bold; font-size:14px; }}
            .empty {{ text-align:center; padding:50px 20px; color:#888; }}
            @media (max-width:600px) {{ .grid {{ grid-template-columns:1fr; }} header h1 {{ font-size:20px; }} }}
        </style>
    </head>
    <body>
        <header>
            <h1>🎬 MLBB VIDEOS</h1>
            <p>Total: {len(videos)} Videos • Auto Updated</p>
        </header>
        <div class="search-box">
            <input type="text" id="search" placeholder="🔍 Search video..." onkeyup="filterVideos()">
        </div>
        <div class="grid" id="grid">
            {cards if cards else '<div class="empty">No videos found</div>'}
        </div>
        <script>
            function filterVideos() {{
                let q = document.getElementById('search').value.toLowerCase();
                document.querySelectorAll('.card').forEach(c => {{
                    let t = c.querySelector('h3').innerText.toLowerCase();
                    c.style.display = t.includes(q) ? '' : 'none';
                }});
            }}
        </script>
    </body>
    </html>
    """
    return html

@app.route('/keepalive')
def keepalive():
    # UptimeRobot එකට ඉක්මනට උත්තර දීලා, පිටිපස්සෙන් Ping කරනවා
    thread = threading.Thread(target=do_ping_in_background)
    thread.start()
    return "OK - Keepalive Started in Background"

@app.route('/api/videos')
def api_videos():
    v = get_videos()
    return {{"total": len(v), "videos": v}}

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
