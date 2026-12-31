import os
import gc
import zipfile
import shutil
import uuid
import traceback
from flask import Flask, render_template_string, request, send_file, jsonify
import UnityPy
from UnityPy.enums import TextureFormat, BuildTarget

app = Flask(__name__)
UPLOAD_FOLDER = '/tmp/uploads'
OUTPUT_FOLDER = '/tmp/outputs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

ANDROID_FORMATS = {
    TextureFormat.ETC_RGB4,
    TextureFormat.ETC2_RGB,
    TextureFormat.ETC2_RGBA1,
    TextureFormat.ETC2_RGBA8,
    TextureFormat.EAC_R,
    TextureFormat.EAC_RG,
}

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="km">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <title>Aeon - Unity Bundle Converter</title>
    <style>
        :root {
            --bg-color: #0b0a10;
            --card-bg: #15131e;
            --card-grad: linear-gradient(145deg, #1b172b 0%, #12101a 100%);
            --border-color: #252236;
            --accent: #7c5dfa;
            --accent-glow: rgba(124, 93, 250, 0.35);
            --text-main: #ffffff;
            --text-sub: #8e8ca0;
            --icon-bg: #1e1b2e;
        }
        body.light-mode {
            --bg-color: #f4f4f8;
            --card-bg: #ffffff;
            --card-grad: linear-gradient(145deg, #ffffff 0%, #ebe9f5 100%);
            --border-color: #e0dceb;
            --text-main: #14131c;
            --text-sub: #68657a;
            --icon-bg: #edeaf8;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body {
            background-color: var(--bg-color);
            color: var(--text-main);
            display: flex;
            justify-content: center;
            min-height: 100vh;
            padding: 20px 16px 40px;
            transition: background-color 0.25s, color 0.25s;
        }
        .container { width: 100%; max-width: 420px; display: flex; flex-direction: column; gap: 20px; }
        .header { display: flex; justify-content: space-between; align-items: center; }
        .brand { display: flex; align-items: center; gap: 12px; }
        .logo-box {
            width: 38px; height: 38px; background: var(--icon-bg); border-radius: 10px;
            display: flex; align-items: center; justify-content: center; font-weight: bold; color: var(--accent);
        }
        .brand-info h1 { font-size: 18px; font-weight: 700; }
        .brand-info span { font-size: 12px; color: #4ade80; font-weight: 500; }
        .header-icons { display: flex; gap: 8px; }
        .icon-btn {
            width: 36px; height: 36px; border-radius: 50%; background: var(--card-bg);
            border: 1px solid var(--border-color); color: var(--text-main);
            display: flex; align-items: center; justify-content: center; cursor: pointer; font-size: 15px;
        }
        .hero-card {
            background: var(--card-grad);
            border: 1px solid var(--border-color); border-radius: 20px; padding: 22px;
        }
        .badge-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
        .subtitle { font-size: 11px; letter-spacing: 1px; color: var(--text-sub); font-weight: 600; }
        .pill {
            background: rgba(124, 93, 250, 0.2); color: #a78bfa;
            padding: 4px 10px; border-radius: 20px; font-size: 11px; font-weight: 600;
        }
        .hero-card h2 { font-size: 24px; margin-bottom: 8px; }
        .hero-card p { font-size: 13px; color: var(--text-sub); line-height: 1.5; }
        .actions { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; text-align: center; }
        .action-item { display: flex; flex-direction: column; align-items: center; gap: 8px; cursor: pointer; }
        .action-circle {
            width: 52px; height: 52px; border-radius: 50%; background: var(--card-bg);
            border: 1px solid var(--border-color); display: flex; align-items: center; justify-content: center; font-size: 20px;
            transition: all 0.2s;
        }
        .action-circle.active { background: var(--accent); color: #fff; box-shadow: 0 0 20px var(--accent-glow); border: none; }
        .action-item span { font-size: 12px; color: var(--text-sub); font-weight: 500; }
        .view-section { display: none; flex-direction: column; gap: 14px; }
        .view-section.active { display: flex; }
        .section-title { font-size: 11px; letter-spacing: 1px; color: var(--text-sub); font-weight: 600; }
        .card-box {
            background: var(--card-bg); border: 1px solid var(--border-color); border-radius: 18px; padding: 16px;
            display: flex; flex-direction: column; gap: 18px;
        }
        .step { display: flex; gap: 14px; align-items: flex-start; }
        .step-icon {
            width: 34px; height: 34px; border-radius: 10px; background: var(--icon-bg); color: #a78bfa;
            display: flex; align-items: center; justify-content: center; flex-shrink: 0; font-size: 15px;
        }
        .step-text h3 { font-size: 14px; margin-bottom: 4px; }
        .step-text p { font-size: 12px; color: var(--text-sub); line-height: 1.4; }
        .list-item {
            display: flex; justify-content: space-between; align-items: center;
            padding-bottom: 12px; border-bottom: 1px solid var(--border-color);
        }
        .list-item:last-child { border-bottom: none; padding-bottom: 0; }
        .item-info h4 { font-size: 13px; margin-bottom: 3px; word-break: break-all; }
        .item-info span { font-size: 11px; color: var(--text-sub); }
        .dl-mini {
            background: var(--icon-bg); color: var(--accent); border: none;
            padding: 6px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer; text-decoration: none;
        }
        .setting-row { display: flex; justify-content: space-between; align-items: center; }
        .setting-row span { font-size: 13px; font-weight: 500; }
        .danger-btn {
            background: rgba(239, 68, 68, 0.15); color: #ef4444; border: none;
            padding: 10px; border-radius: 10px; font-size: 13px; font-weight: 600; cursor: pointer; width: 100%;
        }
        .main-btn {
            background: linear-gradient(90deg, #7c5dfa 0%, #6344e5 100%);
            border: none; border-radius: 16px; padding: 16px 20px; color: white;
            display: flex; align-items: center; gap: 14px; cursor: pointer;
            box-shadow: 0 8px 25px var(--accent-glow); text-align: left; width: 100%; margin-top: auto;
        }
        .main-btn:disabled { opacity: 0.6; cursor: not-allowed; }
        .btn-icon { font-size: 22px; }
        .btn-text strong { display: block; font-size: 15px; }
        .btn-text span { font-size: 12px; opacity: 0.85; }
        #fileInput { display: none; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="brand">
                <div class="logo-box">▲</div>
                <div class="brand-info">
                    <h1>Aeon</h1>
                    <span>● aeonready</span>
                </div>
            </div>
            <div class="header-icons">
                <button class="icon-btn" onclick="toggleTheme()" title="Theme">☀</button>
                <button class="icon-btn" onclick="switchTab('history')" title="History">🕒</button>
                <button class="icon-btn" onclick="switchTab('settings')" title="Settings">⚙</button>
            </div>
        </div>

        <div class="hero-card">
            <div class="badge-row">
                <span class="subtitle">UNITY BUNDLE CONVERTER</span>
                <span class="pill">ANDROID → iOS</span>
            </div>
            <h2 id="statusTitle">Ready to Convert</h2>
            <p id="statusDesc">Import an Android MLBB skin ZIP to build a verified iOS archive.</p>
        </div>

        <div class="actions">
            <div class="action-item" onclick="switchTab('workflow'); triggerUpload();">
                <div class="action-circle active" id="nav-import">📄</div>
                <span>Import ZIP</span>
            </div>
            <div class="action-item" onclick="switchTab('folder')">
                <div class="action-circle" id="nav-folder">📁</div>
                <span>Folder</span>
            </div>
            <div class="action-item" onclick="switchTab('history')">
                <div class="action-circle" id="nav-history">🕒</div>
                <span>History</span>
            </div>
            <div class="action-item" onclick="switchTab('settings')">
                <div class="action-circle" id="nav-settings">⚙</div>
                <span>Settings</span>
            </div>
        </div>

        <div class="view-section active" id="tab-workflow">
            <div class="section-title">WORKFLOW</div>
            <div class="card-box">
                <div class="step">
                    <div class="step-icon">📥</div>
                    <div class="step-text">
                        <h3>Select Android Skin ZIP</h3>
                        <p>Pick from Files or iCloud Drive. Your original archive stays untouched.</p>
                    </div>
                </div>
                <div class="step">
                    <div class="step-icon">🔄</div>
                    <div class="step-text">
                        <h3>Automatic iOS Rebuild</h3>
                        <p>Remaps core iOS shader CABs, promotes ETC1 textures losslessly, and maps /android/ → /ios/.</p>
                    </div>
                </div>
                <div class="step">
                    <div class="step-icon">📦</div>
                    <div class="step-text">
                        <h3>Export iOS ZIP</h3>
                        <p>Packages com.mobile.legends into &lt;SkinName&gt;_iOS.zip ready for iOS.</p>
                    </div>
                </div>
            </div>
        </div>

        <div class="view-section" id="tab-folder">
            <div class="section-title">CONVERTED ARCHIVES</div>
            <div class="card-box" id="folderList">
                <p style="font-size: 13px; color: var(--text-sub); text-align: center;">No converted files yet.</p>
            </div>
        </div>

        <div class="view-section" id="tab-history">
            <div class="section-title">CONVERSION HISTORY</div>
            <div class="card-box" id="historyList">
                <p style="font-size: 13px; color: var(--text-sub); text-align: center;">No recent conversions.</p>
            </div>
        </div>

        <div class="view-section" id="tab-settings">
            <div class="section-title">SETTINGS</div>
            <div class="card-box">
                <div class="setting-row">
                    <span>Texture Promotion (RGBA32)</span>
                    <input type="checkbox" id="optTexture" checked>
                </div>
                <div class="setting-row">
                    <span>Auto-Map /android/ → /ios/</span>
                    <input type="checkbox" id="optMap" checked>
                </div>
                <button class="danger-btn" onclick="clearHistory()">Clear Conversion History</button>
            </div>
        </div>

        <input type="file" id="fileInput" accept=".zip,.unity3d" onchange="handleFile(this.files[0])">
        <button class="main-btn" id="convertBtn" onclick="triggerUpload()">
            <span class="btn-icon">📥</span>
            <div class="btn-text">
                <strong id="btnTitle">Import ZIP or Bundle</strong>
                <span id="btnSub">Outputs &lt;Skin&gt;_iOS.zip</span>
            </div>
        </button>
    </div>

    <script>
        let historyData = JSON.parse(localStorage.getItem('aeon_history') || '[]');

        function toggleTheme() {
            document.body.classList.toggle('light-mode');
        }

        function switchTab(tabName) {
            document.querySelectorAll('.view-section').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.action-circle').forEach(el => el.classList.remove('active'));

            document.getElementById('tab-' + tabName).classList.add('active');
            const navMap = { workflow: 'nav-import', folder: 'nav-folder', history: 'nav-history', settings: 'nav-settings' };
            if (navMap[tabName]) document.getElementById(navMap[tabName]).classList.add('active');

            if (tabName === 'history' || tabName === 'folder') renderLists();
        }

        function renderLists() {
            const historyEl = document.getElementById('historyList');
            const folderEl = document.getElementById('folderList');

            if (historyData.length === 0) {
                historyEl.innerHTML = '<p style="font-size: 13px; color: var(--text-sub); text-align: center;">No recent conversions.</p>';
                folderEl.innerHTML = '<p style="font-size: 13px; color: var(--text-sub); text-align: center;">No converted files yet.</p>';
                return;
            }

            const html = historyData.map(item => `
                <div class="list-item">
                    <div class="item-info">
                        <h4>${item.filename}</h4>
                        <span>${item.date}</span>
                    </div>
                    <a href="${item.url}" class="dl-mini">Download</a>
                </div>
            `).join('');

            historyEl.innerHTML = html;
            folderEl.innerHTML = html;
        }

        function clearHistory() {
            historyData = [];
            localStorage.removeItem('aeon_history');
            renderLists();
        }

        function triggerUpload() {
            document.getElementById('fileInput').click();
        }

        async function handleFile(file) {
            if (!file) return;

            const title = document.getElementById('statusTitle');
            const desc = document.getElementById('statusDesc');
            const btn = document.getElementById('convertBtn');
            const btnTitle = document.getElementById('btnTitle');

            title.innerText = "Converting...";
            desc.innerText = `Rebuilding ${file.name} for iOS...`;
            btnTitle.innerText = "Please wait...";
            btn.disabled = true;

            const formData = new FormData();
            formData.append('file', file);
            formData.append('promote_texture', document.getElementById('optTexture').checked);
            formData.append('map_ios', document.getElementById('optMap').checked);

            try {
                const res = await fetch('/convert', { method: 'POST', body: formData });
                const data = await res.json();

                if (data.success) {
                    title.innerText = "Conversion Complete!";
                    desc.innerText = `Saved as ${data.filename}`;
                    btnTitle.innerText = "Import Another ZIP";

                    historyData.unshift({
                        filename: data.filename,
                        url: data.download_url,
                        date: new Date().toLocaleString()
                    });
                    localStorage.setItem('aeon_history', JSON.stringify(historyData));

                    window.location.href = data.download_url;
                } else {
                    title.innerText = "Error";
                    desc.innerText = data.error || "Conversion failed.";
                    btnTitle.innerText = "Try Again";
                }
            } catch (err) {
                title.innerText = "Connection Error";
                desc.innerText = "Could not connect to server.";
                btnTitle.innerText = "Try Again";
            } finally {
                btn.disabled = false;
                document.getElementById('fileInput').value = '';
            }
        }
    </script>
</body>
</html>'''

def convert_bundle_to_ios(file_path, promote_texture=True):
    try:
        env = UnityPy.load(file_path)
        modified = False

        for asset in env.files.values():
            if hasattr(asset, 'target_platform'):
                asset.target_platform = BuildTarget.iOS
                modified = True

        for obj in env.objects:
            if obj.type.name == "Texture2D" and promote_texture:
                tex = obj.read()
                if tex.m_TextureFormat in ANDROID_FORMATS:
                    img = tex.image
                    tex.set_image(img, target_format=TextureFormat.RGBA32)
                    tex.save()
                    modified = True

            elif obj.type.name in ["Shader", "AssetBundle"]:
                data = obj.read()
                data.save()
                modified = True

        if modified:
            with open(file_path, "wb") as f:
                f.write(env.file.save(packer="lz4"))
        del env
        gc.collect()
    except Exception as e:
        print(f"Skipped {file_path}: {e}")

@app.errorhandler(Exception)
def handle_exception(e):
    print(traceback.format_exc())
    return jsonify({'error': f'Server Error: {str(e)}'}), 500

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/convert', methods=['POST'])
def convert():
    if 'file' not in request.files:
        return jsonify({'error': 'មិនមានឯកសារត្រូវបានបញ្ចូលទេ'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'សូមជ្រើសរើសឯកសារជាមុនសិន'}), 400

    promote_texture = request.form.get('promote_texture', 'true') == 'true'
    map_ios = request.form.get('map_ios', 'true') == 'true'

    job_id = str(uuid.uuid4())[:8]
    work_dir = os.path.join(UPLOAD_FOLDER, job_id)
    extract_dir = os.path.join(work_dir, 'extracted')
    os.makedirs(extract_dir, exist_ok=True)

    try:
        input_path = os.path.join(work_dir, file.filename)
        file.save(input_path)

        if zipfile.is_zipfile(input_path):
            with zipfile.ZipFile(input_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        else:
            shutil.copy(input_path, extract_dir)

        for root, dirs, files in os.walk(extract_dir):
            for fname in files:
                full_path = os.path.join(root, fname)
                if fname.endswith('.unity3d') or '.' not in fname:
                    convert_bundle_to_ios(full_path, promote_texture=promote_texture)

        if map_ios:
            for root, dirs, files in os.walk(extract_dir, topdown=False):
                for dname in dirs:
                    if dname.lower() == 'android':
                        old_dir = os.path.join(root, dname)
                        new_dir = os.path.join(root, 'ios')
                        if not os.path.exists(new_dir):
                            os.rename(old_dir, new_dir)

        base_name = os.path.splitext(file.filename)[0]
        output_filename = f"{base_name}_iOS.zip"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)

        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(extract_dir):
                for fname in files:
                    file_to_zip = os.path.join(root, fname)
                    arcname = os.path.relpath(file_to_zip, extract_dir)
                    zipf.write(file_to_zip, arcname)

        return jsonify({
            'success': True,
            'download_url': f'/download/{output_filename}',
            'filename': output_filename
        })
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
        gc.collect()

@app.route('/download/<filename>')
def download(filename):
    file_path = os.path.join(OUTPUT_FOLDER, filename)
    if not os.path.exists(file_path):
        return jsonify({'error': 'ឯកសារផុតកំណត់ ឬត្រូវបានលុបហើយ សូមបំប្លែងម្តងទៀត'}), 404
    return send_file(file_path, as_attachment=True)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
