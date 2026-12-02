---
name: yerel-video
description: "Bilgisayarda ücretsiz ve yerel olarak yazıdan video üretir (ComfyUI + Lightricks LTX-Video 2B; deneysel olarak LTX 2.3), RTX 3050 6 GB. Kullanıcı 'video üret', 'yazıdan video', 'yerel video', 'LTX ile video', 'şunun videosunu yap', 'kısa klip üret', 'ComfyUI ile video' dediğinde ya da animasyon/reels için B-roll klibi gerektiğinde kullan. Kredi ya da API anahtarı istemez."
---

# Yerel video üretimi (ComfyUI + LTX)

Kullanıcı Türkçe konuşur. Kısa cevap ver.

Kurulum: `%USERPROFILE%\ComfyUI\` (2026-11-30).
- `ComfyUI_windows_portable\`: ComfyUI v0.46.0 (kendi Python'u `python_embeded\`, PyTorch cu130) + eklentiler `ComfyUI-GGUF`, `ComfyUI-KJNodes`.
- `ltx_uret.py`: iş gönderen betik. `ComfyUI Baslat.bat`: arayüzü açar (masaüstünde "ComfyUI (LTX video)" kısayolu).
- Modeller `ComfyUI_windows_portable\ComfyUI\models\` altında:
  - **2b** (varsayılan, güvenilir): `checkpoints\ltxv-2b-0.9.8-distilled-fp8.safetensors` + `text_encoders\t5xxl_fp8_e4m3fn_scaled.safetensors`. Ses yok.
  - **2.3** (deneysel, reel'deki model): `unet\ltx-2.3-22b-distilled-1.1-Q3_K_S.gguf`, `text_encoders\gemma-3-12b-it-qat-Q3_K_S.gguf` + `ltx-2.3-22b-distilled_embeddings_connectors.safetensors`, `vae\ltx-2.3-22b-distilled_video_vae.safetensors` + `..._audio_vae.safetensors`. Görüntüyle birlikte ses de üretir.

## Akış
1. **ComfyUI açık mı?** `Invoke-RestMethod http://127.0.0.1:8188/system_stats`. Kapalıysa arka planda başlat (`run_in_background`), sonra "To see the GUI go to" satırını Monitor ile bekle:
   ```powershell
   Set-Location $env:USERPROFILE\ComfyUI\ComfyUI_windows_portable; & .\python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build --disable-auto-launch 2>&1 | Tee-Object -FilePath $env:USERPROFILE\ComfyUI\comfyui.log
   ```
   PowerShell normal INFO satırlarını "NativeCommandError" diye gösterir; bu hata değildir. KJNodes'un "triton" uyarısı da önemsizdir.
2. **Prompt'u İngilizce yaz:** konu + hareket + ortam + ışık + kamera hareketi (dolly, pan, handheld, close-up) + stil. Tek sahne, tek hareket; 3–4 saniyede olabilecek kadar.
3. **Üret** (arka planda çalıştır, bitince bildirim gelir):
   ```powershell
   python $env:USERPROFILE\ComfyUI\ltx_uret.py --model 2b --prompt "..." [--w 768 --h 512 --frames 97 --fps 25 --seed 42]
   ```
   - Dikey reels için `--w 512 --h 768`. Kenarlar 32'nin katına, kare sayısı 8k+1'e (49, 97, 121) yuvarlanır.
   - Son satır `BITTI (x dk): <yol>`. Çıktı: `%USERPROFILE%\Videos\Yerel Videolar\`.
4. **Kontrol et:** `ffmpeg -i video.mp4 -vf "fps=2,scale=384:-1,tile=4x2" -frames:v 1 sheet.jpg` ile kare sheet'i çıkar ve `Read` ile bak. İstekle uyuşmuyorsa prompt'u düzeltip farklı seed'le bir kez daha dene.
5. `SendUserFile` ile gönder; seed'i ve süreyi yaz.

## Süreler (RTX 3050 6 GB, 15 GB RAM)
- **2b:** 768×512, 97 kare (3,9 sn) ≈ **3,5 dk**. İlk iş model yüklediği için biraz daha uzun sürer.
- **2.3:** 512×320, 49 kare (2 sn, sesli) ≈ **9 dk**.

## LTX 2.3 (deneysel)
22 milyar parametre; bu bilgisayar için en küçük ayarlarla kuruldu (Q3, tek aşama, 8 adım). Varsayılan 512×320, 49 kare.
- **Test (2026-11-30):** 512×320, 49 kare (2 sn) + 48 kHz ses = **8,9 dk**. Çökme yok. Gemma kodlayıcı ~10 GB RAM'e taşınıyor, LTX modeli 3,6 GB GPU + 5,9 GB RAM. Görüntü temiz ve tutarlı; aynı prompt'ta 2b gerçekçi, 2.3 daha çizgi film tarzı çıktı. Ses kısık (en yüksek −29 dB): kullanırken `ffmpeg -af loudnorm` ile yükselt.
- Ne zaman 2.3: ses gerekiyorsa ya da prompt'a sadakat önemliyse. Hızlı deneme ve uzun klip için 2b.
- Daha büyük çözünürlük/uzunluk denenmedi; süre kare ve piksel sayısıyla kabaca doğru orantılı artar, bellek sınırına yakın.

## Sorun giderme
- **Bellek hatası (OOM) / ComfyUI kapanması:** ekran kartı kullanan programları (oyun, Open Generative AI, yerel görsel üretimi) kapat; çözünürlüğü ya da kare sayısını düşür. 2.3 için önce `--frames 25` dene.
- **"ComfyUI isi reddetti" ve eksik düğüm/dosya:** hata metni hangi model dosyası ya da düğüm eksikse onu söyler; dosya adlarını yukarıdaki listeyle karşılaştır.
- **Güncelleme:** `ComfyUI_windows_portable\update\update_comfyui.bat`. Eklentiler `ComfyUI\custom_nodes\` içinde `git pull` ile güncellenir.
- Büyük dosya indirirken Kaspersky dosyayı bitene kadar tutup 0 bayt gösterebilir; `%USERPROFILE%\ComfyUI\indir.py` (8 parçalı, kaldığı yerden devam eden indirici) bu sorunu yaşamaz: `python indir.py liste.txt`, her satır `<url> <hedef yol>`.
