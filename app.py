import os
import zipfile
import shutil
import uuid
from flask import Flask, render_template, request, send_file, jsonify
import UnityPy
from UnityPy.enums import TextureFormat, BuildTarget

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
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

def convert_bundle_to_ios(file_path):
    try:
        env = UnityPy.load(file_path)
        modified = False

        for asset in env.files.values():
            if hasattr(asset, 'target_platform'):
                asset.target_platform = BuildTarget.iOS
                modified = True

        for obj in env.objects:
            if obj.type.name == "Texture2D":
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
    except Exception as e:
        print(f"Skipped {file_path}: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert():
    if 'file' not in request.files:
        return jsonify({'error': 'មិនមានឯកសារត្រូវបានបញ្ចូលទេ'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'សូមជ្រើសរើសឯកសារជាមុនសិន'}), 400

    job_id = str(uuid.uuid4())[:8]
    work_dir = os.path.join(UPLOAD_FOLDER, job_id)
    extract_dir = os.path.join(work_dir, 'extracted')
    os.makedirs(extract_dir, exist_ok=True)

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
                convert_bundle_to_ios(full_path)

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

    shutil.rmtree(work_dir, ignore_errors=True)

    return jsonify({
        'success': True,
        'download_url': f'/download/{output_filename}',
        'filename': output_filename
    })

@app.route('/download/<filename>')
def download(filename):
    return send_file(os.path.join(OUTPUT_FOLDER, filename), as_attachment=True)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
