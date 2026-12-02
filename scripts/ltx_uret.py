"""ComfyUI ile yerel video üretimi (LTX-Video 2B ve LTX 2.3).

Kullanim:
  python ltx_uret.py --model 2b  --prompt "..." [--w 768 --h 512 --frames 97 --fps 25 --seed 42 --out klasor]
  python ltx_uret.py --model 2.3 --prompt "..." [--w 512 --h 320 --frames 49 ...]

ComfyUI'nin http://127.0.0.1:8188 adresinde calisiyor olmasi gerekir (ComfyUI Baslat.bat).
Cikti MP4, --out klasorune kopyalanir (varsayilan: %USERPROFILE%\\Videos\\Yerel Videolar).
"""
import argparse, json, os, random, shutil, sys, time, urllib.request, urllib.error, uuid

HOST = "http://127.0.0.1:8188"
ROOT = os.path.dirname(os.path.abspath(__file__))
COMFY_OUT = os.path.join(ROOT, "ComfyUI_windows_portable", "ComfyUI", "output")
NEG = ("blurry, low quality, still frame, frames, watermark, overlay, titles, "
       "has blurbox, has subtitles, worst quality, inconsistent motion, jittery, distorted")
# LTX distilled modelleri icin 8 adimlik sigma tablosu (Lightricks'in onerdigi)
DISTILLED_SIGMAS = "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"


def graph_2b(a):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "ltxv-2b-0.9.8-distilled-fp8.safetensors"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "t5xxl_fp8_e4m3fn_scaled.safetensors", "type": "ltxv", "device": "default"}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": a.prompt, "clip": ["2", 0]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": a.negative, "clip": ["2", 0]}},
        "5": {"class_type": "LTXVConditioning", "inputs": {"frame_rate": float(a.fps), "positive": ["3", 0], "negative": ["4", 0]}},
        "6": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": a.w, "height": a.h, "length": a.frames, "batch_size": 1}},
        "7": {"class_type": "RandomNoise", "inputs": {"noise_seed": a.seed}},
        "8": {"class_type": "CFGGuider", "inputs": {"cfg": 1.0, "model": ["1", 0], "positive": ["5", 0], "negative": ["5", 1]}},
        "9": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "10": {"class_type": "ManualSigmas", "inputs": {"sigmas": DISTILLED_SIGMAS}},
        "11": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["7", 0], "guider": ["8", 0], "sampler": ["9", 0], "sigmas": ["10", 0], "latent_image": ["6", 0]}},
        "12": {"class_type": "VAEDecodeTiled", "inputs": {"tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8, "samples": ["11", 1], "vae": ["1", 2]}},
        "13": {"class_type": "CreateVideo", "inputs": {"fps": float(a.fps), "images": ["12", 0]}},
        "14": {"class_type": "SaveVideo", "inputs": {"filename_prefix": "video/ltx2b", "format": "mp4", "codec": "auto", "video": ["13", 0]}},
    }


def graph_23(a):
    return {
        "1": {"class_type": "VAELoaderKJ", "inputs": {"vae_name": "ltx-2.3-22b-distilled_audio_vae.safetensors", "device": "main_device", "weight_dtype": "bf16"}},
        "2": {"class_type": "VAELoaderKJ", "inputs": {"vae_name": "ltx-2.3-22b-distilled_video_vae.safetensors", "device": "main_device", "weight_dtype": "bf16"}},
        "3": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "ltx-2.3-22b-distilled-1.1-Q3_K_S.gguf"}},
        "4": {"class_type": "DualCLIPLoaderGGUF", "inputs": {"clip_name1": "gemma-3-12b-it-qat-Q3_K_S.gguf", "clip_name2": "ltx-2.3-22b-distilled_embeddings_connectors.safetensors", "type": "ltxv"}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": a.prompt, "clip": ["4", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": a.negative, "clip": ["4", 0]}},
        "7": {"class_type": "LTXVConditioning", "inputs": {"frame_rate": float(a.fps), "positive": ["5", 0], "negative": ["6", 0]}},
        "8": {"class_type": "LTXVEmptyLatentAudio", "inputs": {"frames_number": a.frames, "frame_rate": a.fps, "batch_size": 1, "audio_vae": ["1", 0]}},
        "9": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": a.w, "height": a.h, "length": a.frames, "batch_size": 1}},
        "10": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["9", 0], "audio_latent": ["8", 0]}},
        "11": {"class_type": "RandomNoise", "inputs": {"noise_seed": a.seed}},
        "12": {"class_type": "CFGGuider", "inputs": {"cfg": 1.0, "model": ["3", 0], "positive": ["7", 0], "negative": ["7", 1]}},
        "13": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "14": {"class_type": "ManualSigmas", "inputs": {"sigmas": DISTILLED_SIGMAS}},
        "15": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["11", 0], "guider": ["12", 0], "sampler": ["13", 0], "sigmas": ["14", 0], "latent_image": ["10", 0]}},
        "16": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["15", 1]}},
        "17": {"class_type": "VAEDecodeTiled", "inputs": {"tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8, "samples": ["16", 0], "vae": ["2", 0]}},
        "18": {"class_type": "LTXVAudioVAEDecode", "inputs": {"samples": ["16", 1], "audio_vae": ["1", 0]}},
        "19": {"class_type": "CreateVideo", "inputs": {"fps": float(a.fps), "images": ["17", 0], "audio": ["18", 0]}},
        "20": {"class_type": "SaveVideo", "inputs": {"filename_prefix": "video/ltx23", "format": "mp4", "codec": "auto", "video": ["19", 0]}},
    }


def post(path, data):
    req = urllib.request.Request(HOST + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def get(path):
    return json.loads(urllib.request.urlopen(HOST + path, timeout=30).read())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=["2b", "2.3"], default="2b")
    p.add_argument("--prompt", required=True)
    p.add_argument("--negative", default=NEG)
    p.add_argument("--w", type=int)
    p.add_argument("--h", type=int)
    p.add_argument("--frames", type=int, help="8k+1 olmali (49, 97, 121...)")
    p.add_argument("--fps", type=int, default=25)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "Videos", "Yerel Videolar"))
    a = p.parse_args()
    big = a.model == "2.3"
    a.w = a.w or (512 if big else 768)
    a.h = a.h or (320 if big else 512)
    a.frames = a.frames or (49 if big else 97)
    a.frames = (a.frames - 1) // 8 * 8 + 1
    a.w, a.h = a.w // 32 * 32, a.h // 32 * 32
    a.seed = a.seed if a.seed is not None else random.randint(0, 2**31)

    try:
        get("/system_stats")
    except Exception:
        sys.exit("ComfyUI calismiyor. Once 'ComfyUI Baslat.bat' ile ac.")

    graph = graph_23(a) if big else graph_2b(a)
    t0 = time.time()
    try:
        pid = post("/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})["prompt_id"]
    except urllib.error.HTTPError as e:
        sys.exit("ComfyUI isi reddetti: " + e.read().decode(errors="replace")[:2000])
    print(f"Is gonderildi ({a.model}, {a.w}x{a.h}, {a.frames} kare, seed {a.seed}). Bekleniyor...", flush=True)
    while True:
        time.sleep(5)
        h = get(f"/history/{pid}")
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                msgs = [m for m in st.get("messages", []) if m[0] == "execution_error"]
                sys.exit("HATA: " + json.dumps(msgs, ensure_ascii=False)[:3000])
            for node in h[pid]["outputs"].values():
                for key in ("images", "videos", "gifs"):
                    for f in node.get(key, []):
                        src = os.path.join(COMFY_OUT, f.get("subfolder", ""), f["filename"])
                        if src.lower().endswith(".mp4"):
                            os.makedirs(a.out, exist_ok=True)
                            dst = os.path.join(a.out, f"{time.strftime('%Y-%m-%d_%H%M%S')}_ltx{a.model}.mp4")
                            shutil.copy2(src, dst)
                            print(f"BITTI ({(time.time() - t0) / 60:.1f} dk): {dst}")
                            return
            sys.exit("Is bitti ama MP4 bulunamadi: " + json.dumps(h[pid]["outputs"])[:1000])


if __name__ == "__main__":
    main()
