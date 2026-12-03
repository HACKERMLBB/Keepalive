import os
import requests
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

            # 1. මේ Folder එකේ Files ටික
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

            # 2. ඇතුලේ තව Folders තියෙනවනම් ඒවත් ඇතුලට ගිහින් බලනවා
            for folder in result.get('folders', []):
                fid = folder.get('id')
                if fid is not None:
                    fetch_all_folders(folder_id=fid)

            # 3. තව Pages තියෙනවද?
            total_pages = data.get('pages', 1)
            if page >= total_pages:
                break
            page += 1

    fetch_all_folders(folder_id=0)
    return videos

@app.route('/')
def home():
    videos = get_videos()
    html = f"""
    <html><head><title>MLBB Videos</title></head>
    <body style='background:#111;color:white;text-align:center;font-family:Arial'>
    <h1>MLBB Videos - Total: {len(videos)}</h1>
    <p>Auto Updated from Mixdrop - All Folders</p>
    """
    for v in videos:
        html += f"""
        <div style='margin:20px'>
            <h3>{v['title']}</h3>
            <iframe src="{v['embed']}" width="640" height="360" frameborder="0" allowfullscreen loading="lazy"></iframe>
        </div>
        """
    html += "</body></html>"
    return html

@app.route('/keepalive')
def keepalive():
    videos = get_videos()
    count = 0
    for v in videos:
        try:
            requests.get(v['embed'], timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
            count += 1
        except:
            pass
    return f"OK - Pinged: {count} | Total: {len(videos)}"

@app.route('/api/videos')
def api_videos():
    v = get_videos()
    return {"total": len(v), "videos": v}

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
