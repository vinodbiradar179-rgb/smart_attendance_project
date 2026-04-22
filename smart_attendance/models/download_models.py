"""
models/download_models.py
Downloads required pre-trained model files for face detection and recognition.
Run: python models/download_models.py
"""

import os
import urllib.request

MODELS_DIR = os.path.dirname(os.path.abspath(__file__))

MODELS = [
    {
        'name': 'SSD-ResNet10 face detector prototxt',
        'url': 'https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt',
        'filename': 'deploy.prototxt'
    },
    {
        'name': 'SSD-ResNet10 face detector weights',
        'url': 'https://github.com/opencv/opencv_3rdparty/raw/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel',
        'filename': 'res10_300x300_ssd_iter_140000.caffemodel'
    },
    {
        'name': 'OpenFace embedding model (FaceNet-style)',
        'url': 'https://storage.cmusatyalab.org/openface-models/nn4.small2.v1.t7',
        'filename': 'openface_nn4.small2.v1.t7'
    },
]

def download(url, dest, name):
    if os.path.exists(dest):
        print(f'  [✓] {name} already exists.')
        return
    print(f'  [↓] Downloading {name}...')
    try:
        urllib.request.urlretrieve(url, dest)
        size = os.path.getsize(dest) / (1024*1024)
        print(f'  [✓] {name} ({size:.1f} MB)')
    except Exception as e:
        print(f'  [✗] Failed: {e}')
        print(f'      Manual download: {url}')

if __name__ == '__main__':
    print('Downloading face recognition model files...\n')
    for m in MODELS:
        dest = os.path.join(MODELS_DIR, m['filename'])
        download(m['url'], dest, m['name'])
    print('\nAll models ready. You can now run the application.')
