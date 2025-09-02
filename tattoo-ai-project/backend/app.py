import sqlite3
import json
import os
import random
import requests
import uuid
import websocket
import urllib.parse

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# --- App Config ---
app = Flask(__name__)
CORS(app)

# --- Server and DB Config ---
COMFYUI_SERVER_ADDRESS = "127.0.0.1:8188"
CLIENT_ID = str(uuid.uuid4())
DATABASE_NAME = 'database.db'
IMAGE_DIR = os.path.join(os.path.dirname(__file__), 'generated_images')

# --- Database Functions ---
def get_db_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def add_tattoo_to_db(prompt, image_path):
    conn = get_db_connection()
    conn.execute('INSERT INTO tattoos (prompt, image_path) VALUES (?, ?)', (prompt, image_path))
    conn.commit()
    conn.close()

# --- ComfyUI API Functions ---
def get_image(prompt_id):
    ws_url = f"ws://{COMFYUI_SERVER_ADDRESS}/ws?clientId={CLIENT_ID}"
    ws = websocket.WebSocket()
    ws.connect(ws_url)

    while True:
        try:
            out = ws.recv()
            if isinstance(out, str):
                message = json.loads(out)
                if message['type'] == 'executing':
                    data = message['data']
                    if data['node'] is None and data['prompt_id'] == prompt_id:
                        break # Execution is done
        except websocket.WebSocketConnectionClosedException:
            break # Connection closed
    ws.close()

    # After generation, fetch history to get the output filename
    history_url = f"http://{COMFYUI_SERVER_ADDRESS}/history/{prompt_id}"
    response = requests.get(history_url)
    data = response.json()

    if prompt_id in data and 'outputs' in data[prompt_id]:
        # Find the SaveImage node output
        for node_id, node_output in data[prompt_id]['outputs'].items():
            if 'images' in node_output:
                image_data = node_output['images'][0]
                return image_data['filename']
    return None


def queue_prompt(prompt_text):
    # This is the JSON workflow for a basic text-to-image generation.
    # It's what you would get if you export the default workflow from ComfyUI.
    prompt_workflow = {
      "3": {
        "inputs": {
          "seed": random.randint(1, 1500000000000000),
          "steps": 20,
          "cfg": 8,
          "sampler_name": "euler",
          "scheduler": "normal",
          "denoise": 1,
          "model": ["4", 0],
          "positive": ["6", 0],
          "negative": ["7", 0],
          "latent_image": ["5", 0]
        },
        "class_type": "KSampler"
      },
      "4": {
        "inputs": {
          "ckpt_name": "v1-5-pruned-emaonly.safetensors"
        },
        "class_type": "CheckpointLoaderSimple"
      },
      "5": {
        "inputs": {
          "width": 512,
          "height": 512,
          "batch_size": 1
        },
        "class_type": "EmptyLatentImage"
      },
      "6": {
        "inputs": {
          "text": f"a clean tattoo design of {prompt_text}, simple, elegant, black and white",
          "clip": ["4", 1]
        },
        "class_type": "CLIPTextEncode"
      },
      "7": {
        "inputs": {
          "text": "text, watermark, ugly, blurry, bad anatomy",
          "clip": ["4", 1]
        },
        "class_type": "CLIPTextEncode"
      },
      "8": {
        "inputs": {
          "filename_prefix": "Tattoo",
          "images": ["3", 0]
        },
        "class_type": "SaveImage"
      }
    }

    p = {"prompt": prompt_workflow, "client_id": CLIENT_ID}
    data = json.dumps(p).encode('utf-8')
    req = urllib.request.Request(f"http://{COMFYUI_SERVER_ADDRESS}/prompt", data=data)

    try:
        response = urllib.request.urlopen(req)
        return response.read()
    except Exception as e:
        print(f"Error queueing prompt: {e}")
        return None

# --- Flask Routes ---
@app.route('/generate-tattoo', methods=['POST'])
def generate_tattoo():
    data = request.get_json()
    prompt_text = data.get('prompt')
    if not prompt_text:
        return jsonify({"error": "Prompt is required."}), 400

    # Queue the prompt and get the response
    queue_response = queue_prompt(prompt_text)
    if not queue_response:
        return jsonify({"error": "Failed to queue prompt with ComfyUI."}), 500

    prompt_id = json.loads(queue_response).get('prompt_id')

    # Wait for the image to be generated and get the filename
    image_filename = get_image(prompt_id)
    if not image_filename:
        return jsonify({"error": "Failed to retrieve generated image from ComfyUI."}), 500

    # Save to DB
    image_url = f"/images/{image_filename}"
    add_tattoo_to_db(prompt_text, image_url)

    # Return the URL to the frontend
    full_image_url = request.host_url.strip('/') + image_url
    return jsonify({"image_url": full_image_url})

@app.route('/images/<path:filename>')
def serve_image(filename):
    # ComfyUI saves images to its own output directory.
    # We need to find the ComfyUI base path to locate the output folder.
    # This is a bit of a hack. A better solution would be to get the full path from the API
    # or configure ComfyUI to save to a known shared directory.
    # For now, let's assume a common setup.
    try:
        import folder_paths
        comfyui_output_dir = folder_paths.get_output_directory()
    except (ImportError, AttributeError):
        # Fallback if the above method doesn't work (e.g., not running in the same env)
        # This path might need to be adjusted by the user.
        # We'll assume the ComfyUI directory is a sibling to our project directory for now.
        # ../../ComfyUI/output
        comfyui_base_path = os.path.join(os.path.dirname(__file__), '..', '..', 'ComfyUI')
        comfyui_output_dir = os.path.join(comfyui_base_path, 'output')

    return send_from_directory(comfyui_output_dir, filename)

def init_db():
    """Initializes the database and creates the tattoos table if it doesn't exist."""
    if not os.path.exists(IMAGE_DIR):
        os.makedirs(IMAGE_DIR)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tattoos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prompt TEXT NOT NULL,
            image_path TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print("Database initialized.")

from PIL import Image, ImageDraw

# --- ComfyUI Input/Output Directories ---
# This assumes the ComfyUI directory is a sibling to our project directory.
# Adjust this path if your ComfyUI installation is elsewhere.
COMFYUI_BASE_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'ComfyUI')
COMFYUI_INPUT_DIR = os.path.join(COMFYUI_BASE_PATH, 'input')
COMFYUI_OUTPUT_DIR = os.path.join(COMFYUI_BASE_PATH, 'output')

# --- New Try-On Workflow ---
def queue_try_on_prompt(body_photo_filename, tattoo_design_filename, mask_filename):
    """Queues the ControlNet Inpainting workflow."""

    # Note to user: Ensure you have the following models in your ComfyUI/models/ directory:
    # Checkpoints: v1-5-pruned-inpainting.safetensors (or any other inpainting model)
    # ControlNet: control_v11p_sd15_canny.pth

    prompt_workflow = {
      "10": { "class_type": "KSampler", "inputs": { "cfg": 8, "denoise": 1, "latent_image": ["15", 0], "model": ["13", 0], "negative": ["7", 1], "positive": ["6", 1], "seed": random.randint(1, 1500000000000000), "sampler_name": "euler", "scheduler": "normal", "steps": 20 }},
      "13": { "class_type": "CheckpointLoaderSimple", "inputs": { "ckpt_name": "v1-5-pruned-inpainting.safetensors" }},
      "6": { "class_type": "CLIPTextEncode", "inputs": { "clip": ["13", 1], "text": "a high quality tattoo on skin, detailed, sharp" }},
      "7": { "class_type": "CLIPTextEncode", "inputs": { "clip": ["13", 1], "text": "blurry, deformed, bad quality" }},
      "15": { "class_type": "VAEEncodeForInpaint", "inputs": { "grow_mask_by": 6, "mask": ["29", 1], "pixels": ["5", 0], "vae": ["13", 2] }},
      "5": { "class_type": "LoadImage", "inputs": { "image": body_photo_filename }},
      "29": { "class_type": "LoadImage", "inputs": { "channel": "alpha", "image": mask_filename }},
      "3": { "class_type": "ControlNetApply", "inputs": { "conditioning": ["6", 0], "control_net": ["4", 0], "image": ["30", 0] }},
      "4": { "class_type": "ControlNetLoader", "inputs": { "control_net_name": "control_v11p_sd15_canny.pth" }},
      "30": { "class_type": "Canny", "inputs": { "high_threshold": 0.4, "image": ["31", 0], "low_threshold": 0.1 }},
      "31": { "class_type": "LoadImage", "inputs": { "image": tattoo_design_filename }},
      "9": { "class_type": "SaveImage", "inputs": { "filename_prefix": "TattooTryOn", "images": ["8", 0] }},
      "8": { "class_type": "VAEDecode", "inputs": { "samples": ["10", 0], "vae": ["13", 2] }}
    }

    p = {"prompt": prompt_workflow, "client_id": CLIENT_ID}
    data = json.dumps(p).encode('utf-8')
    req = urllib.request.Request(f"http://{COMFYUI_SERVER_ADDRESS}/prompt", data=data)

    try:
        response = urllib.request.urlopen(req)
        return response.read()
    except Exception as e:
        print(f"Error queueing prompt: {e}")
        return None

def create_center_mask(width, height, mask_width, mask_height):
    """Creates a black image with a white rectangle in the center."""
    img = Image.new('L', (width, height), 0) # 'L' for 8-bit pixels, black and white
    draw = ImageDraw.Draw(img)
    left = (width - mask_width) // 2
    top = (height - mask_height) // 2
    right = left + mask_width
    bottom = top + mask_height
    draw.rectangle([left, top, right, bottom], fill=255)

    mask_filename = f"mask_{uuid.uuid4()}.png"
    img.save(os.path.join(COMFYUI_INPUT_DIR, mask_filename))
    return mask_filename

@app.route('/virtual-try-on', methods=['POST'])
def virtual_try_on():
    if 'body_photo' not in request.files or 'tattoo_image_url' not in request.form:
        return jsonify({"error": "Missing body_photo or tattoo_image_url"}), 400

    body_photo = request.files['body_photo']
    tattoo_url = request.form['tattoo_image_url']

    # Save body photo to ComfyUI input directory
    body_photo_filename = f"body_{uuid.uuid4()}.png"
    body_photo_path = os.path.join(COMFYUI_INPUT_DIR, body_photo_filename)
    body_photo.save(body_photo_path)

    # Download tattoo design and save to ComfyUI input directory
    tattoo_design_filename = f"tattoo_{uuid.uuid4()}.png"
    tattoo_design_path = os.path.join(COMFYUI_INPUT_DIR, tattoo_design_filename)
    r = requests.get(tattoo_url, stream=True)
    if r.status_code == 200:
        with open(tattoo_design_path, 'wb') as f:
            for chunk in r:
                f.write(chunk)
    else:
        return jsonify({"error": "Failed to download tattoo image"}), 500

    # Create a mask
    with Image.open(body_photo_path) as img:
        width, height = img.size
    # Let's make the mask cover 50% of the body photo's dimensions
    mask_filename = create_center_mask(width, height, width // 2, height // 2)

    # Queue prompt
    queue_response = queue_try_on_prompt(body_photo_filename, tattoo_design_filename, mask_filename)
    if not queue_response:
        return jsonify({"error": "Failed to queue prompt with ComfyUI."}), 500

    prompt_id = json.loads(queue_response).get('prompt_id')

    # Get final image
    final_image_filename = get_image(prompt_id)
    if not final_image_filename:
        return jsonify({"error": "Failed to retrieve generated image from ComfyUI."}), 500

    full_image_url = request.host_url.strip('/') + f"/images/{final_image_filename}"
    return jsonify({"image_url": full_image_url})


@app.route('/get-gallery-images', methods=['GET'])
def get_gallery_images():
    conn = get_db_connection()
    tattoos = conn.execute('SELECT prompt, image_path FROM tattoos ORDER BY created_at DESC').fetchall()
    conn.close()

    tattoo_list = []
    for tattoo in tattoos:
        tattoo_list.append({
            "prompt": tattoo['prompt'],
            "image_url": request.host_url.strip('/') + tattoo['image_path']
        })

    return jsonify(tattoo_list)

@app.route('/')
def index():
    return "Python Backend is running!"

# --- Main Execution ---
if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)
