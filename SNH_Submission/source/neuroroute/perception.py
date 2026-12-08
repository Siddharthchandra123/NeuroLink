"""Optional offline perception worker. Only predefined model identifiers may be used."""
import asyncio
import base64
import json
import os
import sys
from pathlib import Path

async def perceive(req,kind,seconds):
    attachment=req.attachments[0]
    if attachment.media_type not in {"image/jpeg","image/png","audio/wav"}: raise ValueError("Supported inputs are PNG, JPEG and 16-kHz mono PCM WAV.")
    raw=base64.b64decode(req.media_base64,validate=True)
    if not raw or len(raw)>2000000: raise ValueError("Invalid attachment size.")
    python=os.getenv("NEUROROUTE_MEDIA_PYTHON",sys.executable)
    proc=await asyncio.create_subprocess_exec(python,"-B",str(Path(__file__).resolve()),kind,
        stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,
        env={**os.environ,"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","USE_TF":"0"})
    try:
        async with asyncio.timeout(seconds):
            out,_=await proc.communicate(raw)
        if proc.returncode: raise ValueError("Offline media model or compatible input unavailable.")
        return json.loads(out)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()

def worker(kind,raw):
    import io
    import torch
    torch.set_num_threads(4)
    if kind=="vision":
        from PIL import Image
        from transformers import AutoImageProcessor,AutoModelForImageClassification
        model="google/vit-base-patch16-224"
        im=Image.open(io.BytesIO(raw))
        if im.format not in {"JPEG","PNG"} or im.width*im.height>4000000: raise ValueError("Unsupported image.")
        processor=AutoImageProcessor.from_pretrained(model,local_files_only=True)
        m=AutoModelForImageClassification.from_pretrained(model,local_files_only=True).eval()
        with torch.inference_mode():
            scores=m(**processor(images=im.convert("RGB"),return_tensors="pt")).logits.softmax(-1)[0]
        idx=int(scores.argmax())
        return {"model":model,"task":"ImageNet classification","label":m.config.id2label[idx],"softmax":float(scores[idx])}
    import wave
    import numpy as np
    from transformers import AutoProcessor,WhisperForConditionalGeneration
    with wave.open(io.BytesIO(raw)) as wav:
        if (wav.getnchannels(),wav.getsampwidth(),wav.getframerate())!=(1,2,16000) or wav.getnframes()>16000*20: raise ValueError("Expected mono PCM16 at 16 kHz, up to 20 seconds.")
        samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").astype("float32")/32768
    model="openai/whisper-large-v3-turbo"
    processor=AutoProcessor.from_pretrained(model,local_files_only=True)
    m=WhisperForConditionalGeneration.from_pretrained(model,local_files_only=True,dtype=torch.float32).eval()
    features=processor(samples,sampling_rate=16000,return_attention_mask=True,return_tensors="pt")
    with torch.inference_mode():
        ids=m.generate(features.input_features,attention_mask=features.attention_mask,
                       language="en",task="transcribe",max_new_tokens=64)
    return {"model":model,"task":"English transcription","text":processor.batch_decode(ids,skip_special_tokens=True)[0].strip(),"decoder_tokens":int(ids.shape[-1])}
if __name__=="__main__":
    print(json.dumps(worker(sys.argv[1],sys.stdin.buffer.read())))
